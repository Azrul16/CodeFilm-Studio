"""Bounded, script-triggered research. Downloaded code is reference data, never executed."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'assets/technology-library'

def entry(name, aliases, docs, icon, example, code='', license_url=''):
    return dict(name=name, aliases=aliases, docs=docs, logo=icon, example=example, code=code, license=license_url)

DEVICON = 'https://raw.githubusercontent.com/devicons/devicon/master/icons/'
CATALOG = {
 'flutter': entry('Flutter',['flutter'],'https://docs.flutter.dev/resources/architectural-overview','https://flutter.dev/assets/flutter-logo.0982ab0744cbcd305bfb59e364e0b006.svg', ["MaterialApp(","  home: Scaffold(","    body: Center(","      child: Text('Hello, world!'),", "    ),", "  ),", ")"], 'https://raw.githubusercontent.com/flutter/flutter/master/examples/hello_world/lib/main.dart','https://raw.githubusercontent.com/flutter/flutter/master/LICENSE'),
 'dart': entry('Dart',['dart'],'https://dart.dev/language','https://dart.dev/assets/img/logo/dart-192.svg',["void main() {", "  final screens = ['mobile', 'web'];", "  for (final screen in screens) {", "    print(screen);", "  }", "}"],license_url='https://dart.dev/terms'),
 'react-native': entry('React Native',['react native'],'https://reactnative.dev/docs/getting-started','https://raw.githubusercontent.com/facebook/react-native-website/main/website/static/img/header_logo.svg',["function App() {", "  return (", "    <View>", "      <Text>Hello, world!</Text>", "    </View>", "  );", "}"],license_url='https://github.com/facebook/react-native/blob/main/LICENSE'),
 'react': entry('React',['react'],'https://react.dev/learn','https://raw.githubusercontent.com/facebook/react/main/fixtures/dom/public/react-logo.svg',["function Welcome() {", "  return <h1>Hello, world!</h1>;", "}"],license_url='https://github.com/facebook/react/blob/main/LICENSE'),
 'android': entry('Android',['android'],'https://developer.android.com/guide','https://developer.android.com/images/brand/Android_Robot.png',["setContent {", "  Text(\"Hello, Android!\")", "}"],license_url='https://developer.android.com/distribute/marketing-tools/brand-guidelines'),
 'swift': entry('Swift',['swift'],'https://www.swift.org/documentation/','https://www.swift.org/assets/images/icon-swift.svg',["let platforms = [\"iOS\", \"macOS\"]", "for platform in platforms {", "    print(platform)", "}"],license_url='https://www.swift.org/about/'),
 'kotlin': entry('Kotlin',['kotlin'],'https://kotlinlang.org/docs/basic-syntax.html',DEVICON+'kotlin/kotlin-original.svg',["fun main() {", "    val message = \"Hello, Kotlin!\"", "    println(message)", "}"],'https://raw.githubusercontent.com/JetBrains/kotlin-web-site/master/docs/topics/basic-syntax.md','https://kotlinlang.org/docs/kotlin-brand-assets.html'),
 'java': entry('Java',['java','java me'],'https://dev.java/learn/',DEVICON+'java/java-original.svg',["class HelloWorld {", "  public static void main(String[] args) {", "    System.out.println(\"Hello, world!\");", "  }", "}"],license_url='https://www.oracle.com/legal/trademarks.html'),
 'javascript': entry('JavaScript',['javascript'],'https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide',DEVICON+'javascript/javascript-original.svg',["const screens = ['mobile', 'web'];", "screens.forEach(screen => {", "  console.log(screen);", "});"],license_url='https://github.com/devicons/devicon/blob/master/LICENSE'),
 'typescript': entry('TypeScript',['typescript'],'https://www.typescriptlang.org/docs/',DEVICON+'typescript/typescript-original.svg',["type Screen = 'mobile' | 'web';", "const target: Screen = 'web';"],license_url='https://github.com/devicons/devicon/blob/master/LICENSE'),
 'objective-c': entry('Objective-C',['objective-c','objective c'],'https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ProgrammingWithObjectiveC/Introduction/Introduction.html',DEVICON+'objectivec/objectivec-plain.svg',["@autoreleasepool {", "  NSLog(@\"Hello, world!\");", "}"],license_url='https://github.com/devicons/devicon/blob/master/LICENSE'),
 'cordova': entry('Apache Cordova',['cordova','phonegap'],'https://cordova.apache.org/docs/en/latest/guide/overview/','https://cordova.apache.org/static/img/cordova-logo-newbrand.svg',["document.addEventListener(", "  'deviceready',", "  () => console.log('Device ready')", ");"],license_url='https://www.apache.org/licenses/LICENSE-2.0'),
 'ios': entry('iOS',['ios','iphone'],'https://developer.apple.com/ios/', '', [],license_url='https://www.apple.com/legal/intellectual-property/guidelinesfor3rdparties.html'),
}
CATALOG['android']['logo']=DEVICON+'android/android-original.svg'
CATALOG['flutter']['diagram']='https://docs.flutter.dev/assets/images/docs/arch-overview/render-pipeline.png'
CATALOG['flutter']['diagramTerms']='https://docs.flutter.dev/tos'
CATALOG['symbian']=entry('Symbian',['symbian'],'https://github.com/SymbianSource','',[])
CATALOG['palm']=entry('Palm Pilot',['palm pilot','palm os'],'https://www.computerhistory.org/revolution/mobile-computing/18/310','',[])
CATALOG['windows']=entry('Windows',['windows'],'https://learn.microsoft.com/en-us/windows/apps/',DEVICON+'windows11/windows11-original.svg',[],license_url='https://www.microsoft.com/en-us/legal/intellectualproperty/trademarks')
CATALOG['macos']=entry('macOS',['macos','mac os'],'https://developer.apple.com/macos/','',[],license_url='https://www.apple.com/legal/intellectual-property/guidelinesfor3rdparties.html')
CATALOG['linux']=entry('Linux',['linux'],'https://www.kernel.org/doc/html/latest/',DEVICON+'linux/linux-original.svg',[],license_url='https://github.com/devicons/devicon/blob/master/LICENSE')
CATALOG['flutter']['referenceDocs']='https://docs.flutter.dev/tools/hot-reload'
for key,name,docs in [('python','Python','https://docs.python.org/3/tutorial/'),('nodejs','Node.js','https://nodejs.org/en/learn'),('vuejs','Vue','https://vuejs.org/guide/introduction.html'),('angular','Angular','https://angular.dev/overview'),('electron','Electron','https://www.electronjs.org/docs/latest/'),('rust','Rust','https://doc.rust-lang.org/book/'),('go','Go','https://go.dev/doc/'),('docker','Docker','https://docs.docker.com/get-started/'),('unity','Unity','https://docs.unity3d.com/Manual/'),('svelte','Svelte','https://svelte.dev/docs/svelte/overview')]:
    CATALOG[key] = entry(name,[name.lower()] if key!='go' else ['golang','go language'],docs,DEVICON+f'{key}/{key}-original.svg',[],license_url='https://github.com/devicons/devicon/blob/master/LICENSE')

def identify(text):
    found = []
    for key, item in CATALOG.items():
        matches = [m.start() for alias in item['aliases'] for m in re.finditer(r'(?<![\w])'+re.escape(alias)+r'(?![\w])',text,re.I)]
        if matches:
            # "React Native" and "JavaScript" must not cause unrelated matches.
            if key=='react':
                matches=[m.start() for m in re.finditer(r'\breact\b(?!\s+native)',text,re.I)]
                if not matches:continue
            found.append((min(matches),key))
    return [key for _,key in sorted(found)]

def fetch(url, limit=2_000_000):
    request=urllib.request.Request(url,headers={'User-Agent':'CodeFilmStudio/2.1 (reference asset collection)'})
    with urllib.request.urlopen(request,timeout=10) as response:
        data=response.read(limit+1)
        if len(data)>limit: raise ValueError('Reference exceeds download limit')
        return data, response.geturl()

def atomic(path,data):
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        temp.write_bytes(data);temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)

class Text(HTMLParser):
    def __init__(self): super().__init__();self.parts=[];self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):self.skip+=1
    def handle_endtag(self,tag):
        if tag in ('script','style'):self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip and data.strip():self.parts.append(data.strip())

def collect_one(key,cache,download):
    item=CATALOG[key]; folder=cache/key;folder.mkdir(parents=True,exist_ok=True)
    old={}
    try:old=json.loads((folder/'record.json').read_text(encoding='utf8'))
    except (FileNotFoundError,ValueError):pass
    record=dict(id=key,name=item['name'],docs=item['docs'],brandTerms=item['license'],example=item['example'],exampleKind='Studio-authored illustrative fragment; not a complete application',resources=[],warnings=[])
    resources=[('documentation',item['docs'],'documentation.html'),('logo',item['logo'],'logo.svg' if '.svg' in item['logo'] else 'logo.png'),('source-code',item['code'],'upstream-source.txt'),('license-or-brand-terms',item['license'],'terms.txt'),('diagram',item.get('diagram',''),'diagram.png'),('reference-documentation',item.get('referenceDocs',''),'reference.html')]
    for kind,url,filename in resources:
        if not url:continue
        target=folder/filename
        previous=next((r for r in old.get('resources',[]) if r['kind']==kind and r['url']==url),None)
        try:
            if target.exists() and previous:
                data=target.read_bytes();final=previous['resolvedUrl'];stamp=previous['downloadedAt'];status='cached'
                if hashlib.sha256(data).hexdigest()!=previous['sha256']:raise ValueError('Cached asset checksum mismatch')
            elif download:
                data,final=fetch(url);stamp=datetime.now(timezone.utc).isoformat();status='downloaded'
                if kind=='logo':
                    if filename.endswith('.svg'):
                        if b'<svg' not in data or re.search(rb'<script|<!ENTITY|\bon\w+\s*=|(?:href|src)\s*=\s*["\'](?:https?:|//|data:)',data,re.I):raise ValueError('Unsupported or active SVG')
                    elif not data.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('Expected PNG logo')
                atomic(target,data)
            else:raise ValueError('Unavailable offline')
            resource=dict(kind=kind,url=url,resolvedUrl=final,path=str(target.resolve()),sha256=hashlib.sha256(data).hexdigest(),downloadedAt=stamp,status=status)
            record['resources'].append(resource)
            if kind=='logo':record['logo']=resource['path'];record['logoProvider']='Devicon community asset' if '/devicons/' in url else 'Publisher-hosted asset'
            if kind=='documentation':
                parser=Text();parser.feed(data.decode('utf8','replace'))
                atomic(folder/'research-notes.txt',('\n'.join(parser.parts[:250])).encode('utf8'))
            if kind=='source-code':
                record['downloadedCode']=resource['path']
                text=data.decode('utf8','replace')
                if key=='flutter':
                    # A short actual upstream fragment, with full file and copyright retained.
                    start=text.find('void main()')
                    if start>=0:
                        record['example']=text[start:].splitlines()[:7]
                        record['exampleKind']='Excerpt downloaded from the Flutter hello_world example; see upstream-source.txt and terms.txt'
                elif key=='kotlin':
                    match=re.search(r'```kotlin\s*\n(fun main\(.*?)(?:\n```)',text,re.S)
                    if match:record['example']=match[1].splitlines()[:7];record['exampleKind']='Excerpt downloaded from Kotlin documentation; see upstream-source.txt and terms.txt'
            if kind=='diagram':record['diagram']=resource['path'];record['diagramTerms']=item.get('diagramTerms',item['docs'])
        except Exception as exc:record['warnings'].append(f'{kind}: {exc}')
    if download:atomic(folder/'record.json',json.dumps(record,indent=2).encode('utf8'))
    return record

def research(script, destination, emit=print, cache=CACHE, download=True):
    keys=identify(script)[:24]
    emit(f'Technology research: detected {", ".join(CATALOG[k]["name"] for k in keys) or "no catalogued technologies"}.')
    with ThreadPoolExecutor(max_workers=4) as pool:
        records=list(pool.map(lambda key:collect_one(key,Path(cache),download),keys))
    for r in records:
        assets=', '.join(x['kind']+' '+x['status'] for x in r['resources']) or 'text fallback'
        emit(f'{r["name"]}: {assets}.')
        for warning in r['warnings']:emit(f'{r["name"]}: {warning}; continuing with available assets.')
    report=dict(technologies=records,unmatchedPolicy='Unrecognised technologies retain script labels; no guessed logo.',privacy='Only fixed public resource URLs are requested. Audio and script are not uploaded.',networkEnabled=download)
    Path(destination).write_text(json.dumps(report,indent=2),encoding='utf8')
    credits=['CodeFilm Studio — technology sources','Logos identify the discussed technologies; no endorsement is implied.','Downloaded source is reference material and is never executed.','']
    for r in records:
        credits += [r['name'], 'Documentation: '+r['docs'], 'Brand/license terms: '+r['brandTerms'], 'Code: '+r['exampleKind']]
        for asset in r['resources']:credits.append(asset['kind']+': '+asset['resolvedUrl'])
        if r.get('logoProvider')=='Devicon community asset':credits.append('Community icon source and license: https://github.com/devicons/devicon/blob/master/LICENSE')
        if r.get('diagramTerms'):credits.append('Documentation image terms: '+r['diagramTerms'])
        if r['id']=='flutter':credits.append('Flutter and the related logo are trademarks of Google LLC.')
        if r['id']=='dart':credits.append('Dart and the related logo are trademarks of Google LLC.')
        credits.append('')
    Path(destination).with_name('credits.txt').write_text('\n'.join(credits),encoding='utf8')
    return report

def enrich(board,report):
    records={r['id']:r for r in report['technologies']}
    active=[]
    for beat in board['beats']:
        ids=[k for k in identify(beat.get('narration','')) if k in records]
        # Limited pronoun carry-over supports "its widgets" without unrelated logos.
        if ids:active=ids
        elif re.search(r'\b(its|this framework|this language|hot reload|widgets)\b',beat.get('narration',''),re.I):ids=active[:1]
        beat['technologies']=[records[k] for k in ids[:3]]
        if ids:
            beat['labels']=[records[k]['name'] for k in ids[:3]]
            beat['text']=' / '.join(beat['labels'][:2])
            code=next((records[k] for k in ids if records[k].get('example')),None)
            sentence=beat.get('narration','').lower()
            if beat.get('visual')=='comparison' and not re.search(r'\b(different|separate|versus|compared|twice|two|but)\b',sentence):
                beat['visual']='pipeline'
            if code and beat.get('visual')=='pipeline':
                beat['codeExample']=code['example'];beat['codeLanguage']=code['name'];beat['codeSource']=code['exampleKind']
            diagram=next((records[k] for k in ids if records[k].get('diagram')),None)
            if diagram and re.search(r'\brender(?:ing)?\b|engine|layout',sentence):
                beat.pop('codeExample',None);beat['referenceImage']=diagram['diagram'];beat['referenceLabel']=diagram['name']+' render pipeline · official documentation'
            if re.search(r'\b(19|20)\d{2}',sentence):beat['text']=re.search(r'\b(?:19|20)\d{2}',sentence).group(0)+' · '+beat['text']
    return board

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('script');parser.add_argument('report');args=parser.parse_args()
    research(Path(args.script).read_text(encoding='utf8'),args.report)
