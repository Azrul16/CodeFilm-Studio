"""Local script timing, storyboard planning, and theme-library audio mixing."""
import difflib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import os
import tempfile
import wave
from speech_tools import normalize, display_word, split_words, match, plan_edits, apply_edits


def ensure_pcm_duration(filename, duration):
    """Correct small decoder/filter tail differences without shifting speech cues."""
    filename = Path(filename)
    with wave.open(str(filename), "rb") as source:
        params = source.getparams()
        target = round(duration * params.framerate)
        delta = target - params.nframes
        if not delta:
            return
        if abs(delta) > params.framerate // 4:
            raise ValueError(f"Processed audio differs from the timeline by {delta / params.framerate:.3f}s; refusing to conceal a substantial duration mismatch.")
        handle = tempfile.NamedTemporaryFile(dir=filename.parent, prefix=".audio-tail-", suffix=".wav", delete=False)
        staged = Path(handle.name); handle.close()
        try:
            with wave.open(str(staged), "wb") as output:
                output.setparams(params)
                remaining = min(target, params.nframes)
                while remaining:
                    count = min(remaining, 32768)
                    output.writeframesraw(source.readframes(count)); remaining -= count
                padding = max(0, delta)
                while padding:
                    count = min(padding, 32768)
                    output.writeframesraw(bytes(count * params.nchannels * params.sampwidth)); padding -= count
            # On Windows the source must be closed before replacing its owned output.
        except Exception:
            staged.unlink(missing_ok=True)
            raise
    try:
        os.replace(staged, filename)
    finally:
        staged.unlink(missing_ok=True)
    log(f"Matched processed audio to the timeline at sample precision ({delta:+d} tail samples).")


def log(message, **extra):
    print(json.dumps({"event": "media", "message": message, **extra}, ensure_ascii=True), flush=True)


def clean_script(text):
    text = re.sub(r"^\s*#{1,6}\s+.*$", "", text, flags=re.M)
    text = re.sub(r"[*_`]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def norm(word):
    return normalize(word)


def estimated_words(script, duration):
    tokens = clean_script(script).split()
    if not tokens:
        return []
    weights = [max(2, len(t)) + (4 if re.search(r"[.!?]$", t) else 0) for t in tokens]
    total = sum(weights)
    time = 0
    result = []
    for token, weight in zip(tokens, weights):
        end = time + duration * weight / total
        result.append({"text": token, "start": time, "end": end})
        time = end
    return result


def supplied_srt(script):
    segments = []
    pattern = r"(\d\d):(\d\d):(\d\d)[,.](\d{3})\s*-->\s*(\d\d):(\d\d):(\d\d)[,.](\d{3})[^\n]*\n(.*?)(?=\n\s*\n|\Z)"
    for match in re.finditer(pattern, script.strip() + "\n\n", re.S):
        parts = list(map(int, match.groups()[:8]))
        start = parts[0] * 3600 + parts[1] * 60 + parts[2] + parts[3] / 1000
        end = parts[4] * 3600 + parts[5] * 60 + parts[6] + parts[7] / 1000
        if end <= start:
            raise ValueError("SRT captions must have positive durations.")
        words = estimated_words(re.sub(r"<[^>]+>", "", match.group(9)), end - start)
        segments.extend({**w, "start": w["start"] + start, "end": w["end"] + start} for w in words)
    if not segments:
        raise ValueError("No SRT timestamps found. Supply SRT text or choose another timing mode.")
    return segments


def align_script(script, recognized, duration):
    tokens = clean_script(script).split()
    if not tokens:
        return recognized, 1.0
    matcher = difflib.SequenceMatcher(a=[norm(t) for t in tokens], b=[norm(w["text"]) for w in recognized], autojunk=False)
    aligned = [None] * len(tokens)
    matches = 0
    for block in matcher.get_matching_blocks():
        for i in range(block.size):
            word = recognized[block.b + i]
            aligned[block.a + i] = {"text": tokens[block.a + i], "start": word["start"], "end": word["end"]}
            matches += 1
    # Missing script words are interpolated only between available speech anchors.
    i = 0
    while i < len(tokens):
        if aligned[i] is not None:
            i += 1
            continue
        first = i
        while i < len(tokens) and aligned[i] is None:
            i += 1
        start = aligned[first - 1]["end"] if first else 0
        end = aligned[i]["start"] if i < len(tokens) else duration
        end = max(start + .02 * (i - first), end)
        for j in range(first, i):
            aligned[j] = {"text": tokens[j], "start": min(duration, start + (end - start) * (j - first) / (i - first)), "end": min(duration, start + (end - start) * (j - first + 1) / (i - first))}
    return aligned, matches / max(1, len(tokens))


def caption_groups(words, duration):
    groups, group = [], []
    for w in words:
        if w["start"] >= duration:
            break
        group.append(w)
        if len(group) >= 7 or w["end"] - group[0]["start"] > 2.5 or re.search(r"[.!?।]$", w["text"]):
            groups.append({"start": group[0]["start"], "end": min(duration, max(group[-1]["end"], group[0]["start"] + .15)), "words": group})
            group = []
    if group:
        groups.append({"start": group[0]["start"], "end": min(duration, max(group[-1]["end"], group[0]["start"] + .15)), "words": group})
    return groups


def srt_time(t):
    ms = max(0, round(t * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def voice_filters(noise="off", enhancement="off"):
    noise_presets = {"off": None, "light": 6, "balanced": 12, "strong": 20}
    if noise not in noise_presets:
        raise ValueError("Noise reduction must be off, light, balanced, or strong.")
    if enhancement not in {"off", "natural", "presence", "broadcast"}:
        raise ValueError("Voice enhancement must be off, natural, presence, or broadcast.")
    filters = []
    if noise != "off" or enhancement != "off":
        filters.append("highpass=f=70:p=2")
    if noise != "off":
        filters.append(f"afftdn=nr={noise_presets[noise]}:nf=-45:tn=1:gs=6")
    if enhancement != "off":
        presence = {"natural": 1.5, "presence": 3, "broadcast": 2.5}[enhancement]
        ratio = {"natural": 1.6, "presence": 2, "broadcast": 3}[enhancement]
        filters += ["equalizer=f=250:t=q:w=0.8:g=-1.5", f"equalizer=f=3200:t=q:w=0.8:g={presence}", "deesser=i=0.15:m=0.3:f=0.5", f"acompressor=threshold=0.125:ratio={ratio}:attack=15:release=180:makeup=1.2", "alimiter=limit=0.95:level=0:latency=1"]
    return filters


def process_voice(c, folder):
    noise = c.get("noiseReduction", "off")
    enhancement = c.get("voiceEnhancement", "off")
    filters = voice_filters(noise, enhancement)
    if not filters:
        return
    source = Path(c["audio"]).resolve()
    output = (Path(folder) / "cleaned-voice.wav").resolve()
    if source == output:
        raise ValueError("Voice processing must not overwrite its input recording.")
    log(f"Cleaning narration: noise reduction {noise}; voice enhancement {enhancement}. Original recording is preserved.")
    chain = ["aresample=48000", "aformat=channel_layouts=stereo", *filters, f"apad=whole_dur={c['duration']}", f"atrim=0:{c['duration']}"]
    result = subprocess.run([c.get("ffmpeg", "ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-i", str(source), "-af", ",".join(chain), "-ar", "48000", "-c:a", "pcm_s16le", str(output)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError("Voice processing failed: " + result.stderr[-2500:])
    ensure_pcm_duration(output, c["duration"])
    c.setdefault("originalAudio", str(source))
    c["audio"] = str(output)
    c["voiceProcessing"] = {"noiseReduction": noise, "enhancement": enhancement, "filters": filters}
    log("Cleaned narration ready for speech timing and mixing. No silence was removed and no speed change was applied.")


def auto_storyboard(words, duration, asset_folder, accent):
    groups, group = [], []
    for word in words:
        group.append(word)
        if len(group) >= 22 or (len(group) >= 5 and re.search(r"[.!?।]$", word["text"])):
            groups.append(group)
            group = []
    if group:
        if groups and len(group) < 4:
            groups[-1].extend(group)
        else:
            groups.append(group)
    if not groups:
        raise ValueError("Auto scenes need a script or speech transcription. Add a script, or use a project storyboard.")
    images = []
    if asset_folder:
        for p in Path(asset_folder).rglob("*"):
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".svg"}:
                images.append(p)
                if len(images) >= 300:
                    break
    stopwords = set("a an the and of to in on with for is it this that was were are be as at by from could can would their our before after then later now during".split())
    beats = []
    used = set()
    for i, group in enumerate(groups):
        sentence = " ".join(w["text"] for w in group)
        keywords = [norm(w["text"]) for w in group if norm(w["text"]) not in stopwords]
        headline = " ".join(display_word(w) for w in sentence.split() if norm(w) not in stopwords)[:80].split()[:4]
        beat = {"start": 0 if not i else groups[i][0]["start"], "end": groups[i + 1][0]["start"] if i + 1 < len(groups) else duration, "kind": "title", "text": " ".join(headline) or "One idea", "narration": sentence, "accent": accent}
        candidates = sorted(((len(set(re.findall(r"[^\W_]+", p.stem.lower())) & set(keywords)), p) for p in images if str(p) not in used), key=lambda pair: pair[0], reverse=True)
        if candidates and candidates[0][0] > 0:
            beat.update(kind="image", asset=str(candidates[0][1]))
            used.add(beat["asset"])
        elif any(k in keywords for k in ["phone", "phones", "smartphone", "smartphones", "mobile"]):
            beat.update(kind="device", device="phone")
        elif any(k in keywords for k in ["web", "desktop", "computer"]):
            beat.update(kind="device", device="desktop")
        # Visual grammar is selected from the spoken subject, without inventing statistics.
        subject = set(keywords)
        if subject & {"before", "versus", "different", "instead", "but", "separate", "native"}:
            visual = "comparison"
        elif subject & {"year", "years", "history", "evolution", "era", "began", "first", "future"}:
            visual = "timeline"
        elif subject & {"code", "coding", "developer", "developers", "flutter", "react", "framework", "build", "reload"}:
            visual = "pipeline"
        elif subject & {"phone", "phones", "mobile", "app", "apps", "screen", "interface", "web"}:
            visual = "interface"
        elif subject & {"connect", "connected", "share", "shared", "platform", "platforms", "community", "together"}:
            visual = "network"
        else:
            visual = ["focus", "pipeline", "network"][i % 3]
        labels = list(dict.fromkeys(display_word(w['text']) for w in group if len(norm(w["text"])) > 3 and norm(w["text"]) not in stopwords))[:4]
        phrases = ["Palm Pilot", "Java ME", "Symbian", "iPhone", "Android", "iOS", "App Store", "Objective-C", "Swift", "Kotlin", "JavaScript", "React Native", "PhoneGap", "Flutter", "Dart", "widgets", "calculator", "calendar", "contact book", "memory", "processors", "screens", "codebases", "teams", "rendering engine", "hot reload"]
        found = [(sentence.lower().find(p.lower()), p) for p in phrases if re.search(r"(?<!\w)"+re.escape(p)+r"(?!\w)",sentence,re.I)]
        concepts = [p for _,p in sorted(found)]
        dates = re.findall(r"\b(?:19|20)\d{2}s?\b",sentence)
        if concepts:
            labels = list(dict.fromkeys(concepts))[:4]
            beat['text'] = ' / '.join(labels[:2])
        if dates:
            labels = dates + labels[:3]
            visual = 'timeline'
            beat['text'] = dates[0] + '  ·  ' + (concepts[0] if concepts else 'A new chapter')
        beat.update(visual=visual, labels=labels or ["Idea", "Process", "Result"], gesture={"comparison":5,"timeline":3,"pipeline":2,"interface":4,"network":9,"focus":7}[visual],
                    wordCues=[{"text":w["text"],"time":w["start"]-beat["start"]} for w in group])
        if beats and beats[-1].get('gesture') == beat['gesture']:
            beat['gesture'] = {'comparison':2,'timeline':7,'pipeline':4,'interface':2,'network':5,'focus':3}[visual]
        if beat["end"] - beat["start"] < .15:
            continue
        beats.append(beat)
    for i in range(1, len(beats)):
        beats[i - 1]["end"] = beats[i]["start"]
    if beats:
        beats[0]["start"] = 0
        beats[-1]["end"] = duration
    return {"duration": duration, "beats": beats, "planning": "Script-led visual grammar and speech-timed reveals; review automatic scene choices."}


def prepare(config_file):
    c = json.loads(Path(config_file).read_text(encoding="utf-8-sig"))
    folder = Path(config_file).parent
    duration = c["duration"]
    process_voice(c, folder)
    mode = c.get("captionMode", "estimated")
    script = c.get("script", "")
    words, ratio = [], None
    if mode == "srt":
        words = supplied_srt(script)
        log("Using supplied SRT timestamps. Word highlighting inside each SRT cue is interpolated.")
    elif mode == "speech":
        from asr_backend import transcribe
        log('Starting local Conformer speech recognition; extracting audio text before script comparison.')
        recognized,spoken_language,model_name=transcribe(c['audio'],script,folder,log,c.get('ffmpeg','ffmpeg'),c.get('language') or None)
        c['speechLanguage']=spoken_language;c['speechModel']=model_name
        if not recognized:
            raise ValueError("No speech was detected. Check the recording or use supplied SRT/estimated timing.")
        (folder / "speech-words.json").write_text(json.dumps(recognized, ensure_ascii=False, indent=2), encoding="utf-8")
        recognized=split_words(recognized)
        (folder/'transcript.txt').write_text(' '.join(w['text'] for w in recognized),encoding='utf8')
        words,comparison=match(clean_script(script),recognized);ratio=comparison['matchRatio']
        comparison['speechModel']=model_name
        (folder/'script-match.json').write_text(json.dumps(comparison,ensure_ascii=False,indent=2),encoding='utf8')
        log(f"{ratio:.0%} of script words matched spoken content. Audio timestamps remain authoritative; unmatched script text is not inserted.",matchRatio=ratio)
        if ratio<.55:log('Low script match: continuing with the audio transcript. Review recognition and wording before saving; speech will not be replaced by the script.')
        if c.get('speechCleanup'):
            candidates=plan_edits(recognized,clean_script(script),ratio,duration)
            output=folder/'fluent-voice.wav'
            words,edits,new_duration=apply_edits(c['audio'],output,words,candidates)
            (folder/'speech-edits.json').write_text(json.dumps(dict(originalDuration=duration,duration=new_duration,edits=edits,policy='Conservative repeated-attempt/filler removal and measured quiet-pause shortening; ambiguous speech is retained.'),ensure_ascii=False,indent=2),encoding='utf8')
            if edits:c['audio']=str(output);c['duration']=duration=new_duration
            log(f"Speech cleanup: {len(edits)} verified edits; {sum(e['end']-e['start'] for e in edits):.2f}s removed. Ambiguous speech was retained.")
        (folder/'transcript.json').write_text(json.dumps(words,ensure_ascii=False,indent=2),encoding='utf8')
    else:
        words = estimated_words(script, duration)
        if script:
            log("Script timing is estimated, not speech aligned. Review subtitle synchronization.")
    groups = caption_groups(words, duration) if mode != "off" else []
    captions = {"mode": mode, "matchRatio": ratio, "segments": groups}
    captions_file = folder / "captions.json"
    captions_file.write_text(json.dumps(captions, ensure_ascii=False), encoding="utf-8")
    (folder / "captions.srt").write_text("\n\n".join(f"{i+1}\n{srt_time(g['start'])} --> {srt_time(g['end'])}\n{' '.join(w['text'] for w in g['words'])}" for i, g in enumerate(groups)), encoding="utf-8")
    c["captions"] = str(captions_file)
    if c.get("presenterEnabled"):
        import numpy as np
        with wave.open(c["audio"], "rb") as wav:
            rate, channels, width = wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
            if width != 2:
                raise ValueError("Presenter activity requires the prepared 16-bit narration.")
            levels = []
            for _ in range(math.ceil(duration * 12)):
                chunk = np.frombuffer(wav.readframes(rate // 12), dtype="<i2").astype("float32") / 32768
                levels.append(float(np.sqrt(np.mean(chunk * chunk))) if len(chunk) else 0)
        reference = max(float(np.quantile(levels, .76)), .01)
        timeline = folder / "presenter-activity.json"
        timeline.write_text(json.dumps({"fps": 12, "levels": [min(1, level / reference) for level in levels]}), encoding="utf-8")
        c["presenterActivity"] = str(timeline)
        log("Prepared the bundled presenter's speech-driven mouth activity (approximate, not phoneme-perfect lip sync).")
    if c.get("sceneMode") == "auto":
        if c.get('cinematicWorld'):
            from cinematic_planner import internet_plan,write_plan,write_reviewed_captions
            board=internet_plan(script,c.get('originalAudio',c['audio']),duration)
            write_plan(board,folder)
            write_reviewed_captions(board,folder)
            log('Loaded the 52-beat Internet film plan: exact supplied wording, measured letter cues, and one continuous physical environment.')
        else:
            board = auto_storyboard(words, duration, None if c.get("useGlobalTheme") else c.get("kit"), c.get("themeTokens", {}).get("accent_primary", "#0055FF"))
        if c.get('technologyResearch'):
            from technology_research import research, enrich
            research_file=folder/'research.json'
            report=research(script+' '+' '.join(w['text'] for w in words),research_file,log)
            if not c.get('cinematicWorld'):board=enrich(board,report)
            c['researchReport']=str(research_file)
        if c.get("useGlobalTheme"):
            board["planning"] = "Speech-timed script groups, procedural visuals using the bundled global theme, and the supplied presenter. Review the result before saving."
        storyboard = folder / "auto-storyboard.json"
        storyboard.write_text(json.dumps(board, ensure_ascii=False, indent=2), encoding="utf-8")
        c.update(template="storyboard", storyboard=str(storyboard), timing="exact")
        log(f"Planned {len(board['beats'])} scenes using the bundled global theme; review the preview." if c.get("useGlobalTheme") else f"Planned {len(board['beats'])} scenes. Asset matching uses filenames; review the preview.")
    if c.get('speechModel'):
        with (folder/'credits.txt').open('a',encoding='utf8') as credits:
            credits.write('\nSpeech recognition: '+c['speechModel']+'\nBengali source/export: https://huggingface.co/Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8 (MIT; AI4Bharat)\nEnglish source/export: https://huggingface.co/parismitaglobalsolutions/indicconformer-sherpa-onnx (NVIDIA NeMo source: CC-BY-4.0)\n')
    if c.get('cinematicWorld'):
        import hashlib
        root=Path(__file__).resolve().parent
        c['rendererRevision']=hashlib.sha256((root/'src/internet-world.mjs').read_bytes()).hexdigest()
        with (folder/'credits.txt').open('a',encoding='utf8') as credits:credits.write('\n'+(root/'assets/story-worlds/internet-origins/SOURCES.txt').read_text(encoding='utf8'))
    Path(config_file).write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    return c


def mix_audio(config_file, cue_file):
    c = json.loads(Path(config_file).read_text(encoding="utf-8-sig"))
    cues = json.loads(Path(cue_file).read_text(encoding="utf-8"))
    duration = c["duration"]
    args = [c.get("ffmpeg", "ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-i", c["audio"]]
    filters = [f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={duration},atrim=0:{duration},asplit=2[voice][duck]"]
    labels = []
    for i, cue in enumerate(cues, 1):
        args += ["-i", cue["file"]]
        ms = round(cue["time"] * 1000)
        filters.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={cue['gain']},adelay={ms}|{ms}[s{i}]")
        labels.append(f"[s{i}]")
    if c.get("music"):
        args += ["-stream_loop", "-1", "-i", c["music"]]
        i = len(cues) + 1
        filters.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.10,atrim=0:{duration},afade=t=in:d=1,afade=t=out:st={max(0,duration-2)}:d=2[music]")
        labels.append("[music]")
    if labels:
        filters += [f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0,apad=whole_dur={duration},atrim=0:{duration}[fx]", "[fx][duck]sidechaincompress=threshold=0.025:ratio=6:attack=10:release=220[fxduck]", "[voice][fxduck]amix=inputs=2:duration=first:normalize=0[mix]"]
    else:
        filters += ["[duck]anullsink", "[voice]anull[mix]"]
    filters += [f"[mix]loudnorm=I=-14:TP=-1:LRA=11,aresample=48000,apad=whole_dur={duration},atrim=0:{duration}[out]"]
    output = Path(config_file).parent / "mixed-audio.wav"
    graph = Path(config_file).parent / "audio-filter.txt"
    graph.write_text(";".join(filters), encoding="utf-8")
    args += ["-/filter_complex", str(graph), "-map", "[out]", "-c:a", "pcm_s16le", str(output)]
    log(f"Mixing {len(cues)} curated SFX cues with narration ducking.")
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(result.stderr[-3000:])
    ensure_pcm_duration(output, duration)
    c.setdefault("originalAudio", c["audio"])
    c["audio"] = str(output)
    Path(config_file).write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    log("Audio master ready. Spoken content was retained; loudness and effects were mixed locally.")


if __name__ == "__main__":
    try:
        if sys.argv[1] == "mix":
            mix_audio(sys.argv[2], sys.argv[3])
        else:
            prepare(sys.argv[1])
    except Exception as exc:
        print(json.dumps({"event": "error", "message": str(exc)}), flush=True)
        sys.exit(1)
