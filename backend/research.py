"""Optional query-only research. No user files or complete scripts leave the host."""
from datetime import datetime,timezone
import hashlib
import ipaddress
import json
from pathlib import Path
import socket
import time
from typing import Protocol
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import httpx
from .storage import read_json,write_json
from .public_transport import PublicTransport

class SearchProvider(Protocol):
    def search(self,query:str) -> list[dict]:...

def validate_url(url:str) -> str:
    parsed=urlparse(url)
    if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None,80,443):
        raise ValueError('Research URLs must be public HTTP(S) without credentials')
    if parsed.hostname.lower() in ('localhost','localhost.localdomain'):raise ValueError('Private network blocked')
    addresses=socket.getaddrinfo(parsed.hostname,parsed.port or 443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(entry[4][0]).is_global for entry in addresses):raise ValueError('Private network blocked')
    return url

def fetch_bytes(url:str,limit:int=2_000_000,accept:str='text/html,application/json') -> tuple[bytes,str]:
    # Pin validated numeric addresses at connection time; preserve TLS verification.
    with httpx.Client(transport=PublicTransport(),timeout=20,follow_redirects=False,trust_env=False,headers={'User-Agent':'TechMotionStudio/0.1 (local educational research; https://github.com/Azrul16/CodeFilm-Studio)','Accept':accept}) as client:
        for _ in range(4):
            validate_url(url)
            with client.stream('GET',url) as response:
                if response.is_redirect:
                    from urllib.parse import urljoin
                    url=urljoin(url,response.headers['location']);continue
                response.raise_for_status();parts=[];size=0
                for chunk in response.iter_bytes():
                    size+=len(chunk)
                    if size>limit:raise ValueError('Research response exceeds size limit')
                    parts.append(chunk)
                return b''.join(parts),response.headers.get('content-type','').split(';')[0]
    raise ValueError('Too many redirects')

def fetch(url:str,limit:int=2_000_000) -> str:
    return fetch_bytes(url,limit)[0].decode('utf8',errors='replace')

class WikipediaProvider:
    def search(self,query:str) -> list[dict]:
        from urllib.parse import urlencode
        url='https://en.wikipedia.org/w/api.php?'+urlencode({'action':'query','list':'search','srsearch':query,'srlimit':3,'format':'json'})
        result=json.loads(fetch(url))
        return [{'title':r['title'],'url':f'https://en.wikipedia.org/?curid={r["pageid"]}','publisher':'Wikipedia'} for r in result.get('query',{}).get('search',[])]

def research(queries:list[str],directory:Path,offline:bool=False,provider:SearchProvider|None=None,check=lambda:None) -> dict:
    provider=provider or WikipediaProvider();sources=[];warnings=[];seen=set()
    for query in queries[:3]:
        check();key=hashlib.sha256(query.encode()).hexdigest();cache=directory/f'cache-{key}.json'
        cached=read_json(cache)
        if cached and time.time()-cache.stat().st_mtime<7*86400:
            results=cached
        elif offline:
            warnings.append(f'Offline: query not verified: {query}');continue
        else:
            try:
                results=provider.search(query);extracted=[]
                for result in results[:2]:
                    check();parsed=urlparse(result['url'])
                    robots=RobotFileParser();robots.parse(fetch(f'{parsed.scheme}://{parsed.netloc}/robots.txt',200000).splitlines())
                    if not robots.can_fetch('TechMotionStudio',result['url']):continue
                    time.sleep(.35)
                    html=fetch(result['url'])
                    import trafilatura
                    text=trafilatura.extract(html) or ''
                    metadata=trafilatura.extract_metadata(html)
                    extracted.append({**result,'published_at':metadata.date if metadata else None,'retrieved_at':datetime.now(timezone.utc).isoformat(),
                                      'relevant_claims':[],'summary':text[:2200],
                                      'content_hash':hashlib.sha256(text.encode()).hexdigest(),
                                      'credibility':'secondary reference; verify against primary documentation'})
                results=extracted;write_json(cache,results)
            except (httpx.HTTPError,ValueError,OSError,KeyError) as exc:
                warnings.append(f'Research unavailable for {query}: {type(exc).__name__}');continue
        for result in results:
            if result['content_hash'] in seen:continue
            seen.add(result['content_hash']);result['id']=f'source_{len(sources)+1:03}';sources.append(result)
    warnings.append('Research is reference assistance. No automated claim has been certified as fact; original narration is unchanged.')
    value={'sources':sources,'warnings':warnings};write_json(directory/'sources.json',value);return value
