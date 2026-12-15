"""Local, conservative claim/source review. Findings never certify factual truth."""
import hashlib
import re
from .text import units,tokens

_DIGITS=str.maketrans('০১২৩৪৫৬৭৮৯','0123456789')
_STOP={'the','a','an','is','are','of','to','and','in','for','with','it','this','that','uses','use','has','on','as'}

def terms(text:str) -> set[str]:
    return {w for w in tokens(text) if len(w)>1 and not w[0].isdigit() and w not in _STOP}

def quantities(text:str) -> dict[str,set[str]]:
    text=text.translate(_DIGITS).casefold();result={}
    pattern=r'(?P<prefix>port|পোর্ট)\s*[:=]?\s*(?P<port>\d+)|(?P<number>\d+(?:\.\d+)?)\s*(?P<unit>milliseconds?|seconds?|bytes?|kb|mb|gb|tb|ghz|mhz|hz|ms|%|শতাংশ|সেকেন্ড|বাইট)(?![a-z])'
    aliases={'milliseconds':'ms','millisecond':'ms','seconds':'seconds','second':'seconds','সেকেন্ড':'seconds','bytes':'bytes','byte':'bytes','বাইট':'bytes','শতাংশ':'%','পোর্ট':'port'}
    for match in re.finditer(pattern,text):
        unit=match['prefix'] or match['unit'];unit=aliases.get(unit,unit)
        result.setdefault(unit,set()).add(str(float(match['port'] or match['number'])))
    return result

def review(script:str,sources:list[dict],captions:list[dict]|None=None) -> dict:
    from .evidence import topics
    references=[];seen=set()
    for source in sources[:24]:
        url=source.get('url','')
        if not url or url in seen:continue
        seen.add(url);content=source.get('summary') or source.get('excerpt','')
        references.append({**source,'id':source.get('id') or 'ref_'+hashlib.sha256(url.encode()).hexdigest()[:12],
                           'text':content[:12000],'terms':terms(content)})
    claims=[]
    for index,sentence in enumerate(units(script)[:1000]):
        words=terms(sentence);ranked=[];topic_urls={url for _,url in topics(sentence) if url}
        for ref in references:
            shared=words&ref['terms']
            if len(shared)>=2:ranked.append((len(shared)/max(1,len(words)),ref,'lexical_overlap'))
            elif ref['url'] in topic_urls:ranked.append((.01,ref,'topic_reference'))
        ranked.sort(key=lambda item:-item[0]);matches=[];findings=[]
        for score,ref,basis in ranked[:3]:
            # Compare only sentences sharing the claim's context, never unrelated page numbers.
            relevant=[line for line in units(ref['text']) if len(words&terms(line))>=2]
            context=' '.join(relevant)[:2200];assertions=quantities(sentence);reported=quantities(context) if basis=='lexical_overlap' else {}
            for unit,values in assertions.items():
                if unit in reported and values.isdisjoint(reported[unit]):
                    findings.append({'kind':'quantity_mismatch','unit':unit,'narration':sorted(values),'reference':sorted(reported[unit]),'source_id':ref['id']})
            matches.append({'id':ref['id'],'url':ref['url'],'title':ref.get('title',''),'overlap':round(score,3),
                            'match_basis':basis,'excerpt':' '.join((context or ref['text']).split()[:20]),'retrieved_at':ref.get('retrieved_at')})
        if re.search(r'\b(always|never|guaranteed|100%)\b|সবসময়|কখনোই',sentence,re.I):findings.append({'kind':'absolute_claim','message':'Check scope and exceptions against a primary source.'})
        claims.append({'id':f'claim_{index+1:04}','text':sentence,'status':'possible_mismatch' if findings else 'reference_found' if matches else 'no_reference',
                       'sources':matches,'findings':findings})
    uncertain=[{'text':c['text'],'startMs':c['startMs'],'endMs':c['endMs'],'confidence':c.get('confidence'),'approximate':c.get('approximate',False)} for c in captions or [] if c.get('approximate') or (c.get('confidence') or 0)<.7]
    return {'schema_version':1,'claims':claims,'uncertain_captions':uncertain,
            'counts':{status:sum(c['status']==status for c in claims) for status in ('possible_mismatch','reference_found','no_reference')},
            'notice':'Reference overlap is not factual verification. Multilingual topic links identify relevant documentation, not verified claims. Quantity differences are review flags, not proven errors. Original narration remains unchanged.'}
