"""Unicode-aware analysis and conservative script-to-ASR alignment."""
import re
import unicodedata
from collections import Counter
from .schemas import Caption,Word
from .matching import match_tokens

TECH = re.compile(r'\b(?:AI|LLM|API|DNS|HTTP|TCP|GPU|CPU|RAM|SQL|Flutter|Dart|Python|JavaScript|Docker|Kubernetes|Git|Linux|Windows|Transformer|Internet|Web|React|Cloud|DevOps)\b',re.I)
STOPWORDS={'the','and','for','with','that','this','when','from','into','your','then','are','was','has','একটি','এবং','জন্য','যখন','তখন','করে'}
_SPOKEN_TECH={
 'dns':['ডিএনএস'],'http':['এইচটিটিপি'],'https':['এইচটিটিপিএস'],
 'html':['এইচটিএমএল'],'css':['সিএসএস'],'javascript':['জাভাস্ক্রিপ্ট'],
 'google':['গুগল'],'com':['কম'],'enter':['এন্টার','ইন্টার'],
 'ip':['আইপি'],'address':['অ্যাড্রেস'],'domain':['ডোমেইন','ডোমেন'],
 'name':['নেম'],'system':['সিস্টেম'],'request':['রিকোয়েস্ট'],
 'response':['রেসপন্স','রেসপন্স'],'database':['ডেটাবেস','ডাটাবেস'],
 'server':['সার্ভার'],'browser':['ব্রাউজার'],'packet':['প্যাকেট'],
 'router':['রাউটার'],'cache':['ক্যাশ'],'memory':['মেমরি'],
 'cpu':['সিপিইউ'],'gpu':['জিপিইউ'],'web':['ওয়েব'],'network':['নেটওয়ার্ক']}
_ALIASES={unicodedata.normalize('NFC',spelling):name for name,spellings in _SPOKEN_TECH.items() for spelling in spellings}

def normalize(text: str) -> str:
    return unicodedata.normalize('NFC',text).replace('\ufeff','').strip()

def units(text: str) -> list[str]:
    normalized=normalize(text)
    return [s.strip() for s in re.split(r'(?<=[।!?])\s*|(?<=\.)\s+|\n{2,}',normalized) if s.strip()]

def tokens(text: str) -> list[str]:
    return re.findall(r'[^\W_]+(?:[\u0980-\u09ff]*[^\W_]*)?',normalize(text).casefold(),re.UNICODE)

def analyze(text: str) -> dict:
    return {'units':units(text),'entities':list(dict.fromkeys(TECH.findall(text))),
            'numbers':re.findall(r'[0-9০-৯]+(?:[.,][0-9০-৯]+)*(?:%|\s*(?:GB|MB|GHz|ms|seconds))?',text),
            'keywords':[w for w,_ in Counter(tokens(text)).most_common(24) if len(w)>2 and w not in STOPWORDS][:16],
            'languages':(['bn'] if re.search('[\u0980-\u09ff]',text) else [])+(['en'] if re.search('[A-Za-z]',text) else []),
            'code_blocks':re.findall(r'```(?:\w+)?\n(.*?)```',text,re.S),
            'chronological':bool(re.search(r'\b(?:19|20)\d{2}\b|প্রথম|তারপর|finally',text,re.I))}

def align(script: str, words: list[dict], duration: float) -> dict:
    sentences=units(script)
    if not sentences:
        raise ValueError('Script has no text')
    source=[]; ranges=[]
    for i,sentence in enumerate(sentences):
        part=tokens(sentence);start=len(source);source.extend(part);ranges.append(range(start,len(source)))
    recognized=[]; word_indices=[]
    for i,w in enumerate(words):
        for token in tokens(w['text']):recognized.append(token);word_indices.append(i)
    raw_source=source;raw_recognized=recognized
    source=[_ALIASES.get(token,token) for token in source]
    recognized=[_ALIASES.get(token,token) for token in recognized]
    token_matches,uncertain=match_tokens(source,recognized)
    aliases={i for i,j in token_matches.items() if raw_source[i]!=raw_recognized[j] and (raw_source[i]!=source[i] or raw_recognized[j]!=recognized[j])}
    uncertain|=aliases  # Phonetic equivalence helps anchors but never becomes exact word timing.
    matches={i:word_indices[j] for i,j in token_matches.items()}
    per_sentence=[[matches[j] for j in indices if j in matches] for indices in ranges]
    weighted=[max(1,len(indices)) for indices in ranges]
    # Matched sentence onsets anchor approximate sentence intervals; unmatched spans interpolate.
    anchors={0:0.0,len(sentences):duration}
    for i in range(1,len(sentences)):
        found=[words[j]['start'] for j in per_sentence[i]]
        if found:anchors[i]=max(0,min(duration,min(found)))
    keys=sorted(anchors)
    for left,right in zip(keys,keys[1:]):
        weight=sum(weighted[left:right]);elapsed=0
        for i in range(left+1,right):
            elapsed+=weighted[i-1];anchors[i]=anchors[left]+(anchors[right]-anchors[left])*elapsed/weight
    captions=[];warnings=[]
    for i,sentence in enumerate(sentences):
        start=anchors[i];end=anchors[i+1]
        indices=ranges[i]
        confidence=len(per_sentence[i])/max(1,len(indices))
        if any(j in uncertain for j in indices):confidence=min(confidence,.69)
        aligned_words=[]
        # Preserve script spelling; only actual matched tokens receive precise word times.
        if confidence>=.85 and len(sentence.split())==len(indices) and all(j in matches for j in indices):
            for text,j in zip(sentence.split(),indices):
                w=words[matches[j]]
                if w['end']>w['start'] and w['start']>=start and w['end']<=end+.1:
                    aligned_words.append(Word(text=text,start=w['start'],end=min(end,w['end']),confidence=confidence))
        if end<=start:continue
        captions.append(Caption(text=sentence,startMs=start*1000,endMs=end*1000,confidence=confidence,
                               approximate=not aligned_words,words=aligned_words))
        if confidence<.7:warnings.append(f'Sentence {i+1}: approximate timing, alignment confidence {confidence:.2f}')
    return {'duration_seconds':duration,'captions':[c.model_dump() for c in captions],
            'confidence':sum(.69 if i in uncertain else 1 for i in matches)/max(1,len(source)),
            'method':'sparse-anchors-bounded-local','alias_matched_tokens':len(aliases),'uncertain_tokens':len(uncertain),'unmatched_script_tokens':len(source)-len(matches),
            'extra_transcript_tokens':len(recognized)-len(matches),'warnings':warnings}

def group_captions(captions: list[Caption], limit: int = 72) -> list[Caption]:
    result=[]
    for cap in captions:
        words=cap.text.split();groups=[];current=[]
        for word in words:
            if current and len(' '.join(current+[word]))>limit:groups.append(current);current=[]
            current.append(word)
        if current:groups.append(current)
        if len(groups)<=1:result.append(cap);continue
        offset=0;count=sum(len(g) for g in groups)
        for group in groups:
            fraction=offset/count;offset+=len(group)
            # Approximate phrase timing is explicitly marked when no reliable word boundaries exist.
            selected=cap.words[offset-len(group):offset] if len(cap.words)==len(words) else []
            begin=selected[0].start*1000 if selected else cap.startMs+(cap.endMs-cap.startMs)*fraction
            end=selected[-1].end*1000 if selected else cap.startMs+(cap.endMs-cap.startMs)*offset/count
            result.append(Caption(text=' '.join(group),startMs=begin,endMs=end,confidence=cap.confidence,approximate=not selected,words=selected))
    return result

def subtitle_text(captions: list[Caption], vtt: bool=False) -> str:
    def stamp(ms:float):
        n=round(ms);h,n=divmod(n,3600000);m,n=divmod(n,60000);s,n=divmod(n,1000)
        return f'{h:02}:{m:02}:{s:02}{"." if vtt else ","}{n:03}'
    blocks=[f'{i}\n{stamp(c.startMs)} --> {stamp(c.endMs)}\n{c.text}' for i,c in enumerate(captions,1)]
    return ('WEBVTT\n\n' if vtt else '')+'\n\n'.join(blocks)+'\n'
