#!/usr/bin/env python3
"""Cache verified public manufacturer photo files for the independent demo.
Never send customer information, credentials, or cookies. Do not fetch other hosts."""
import concurrent.futures as cf
import hashlib, json, pathlib, re, time, urllib.parse, urllib.request, urllib.error

root=pathlib.Path(__file__).resolve().parent
html=(root/"index.html").read_text(encoding="utf-8")
base="https://www.satpricep.by/upload/dev2fun.imagecompress/webp/resize_cache/iblock/"
urls=set(re.findall(r"https://www\.satpricep\.by/upload/[A-Za-z0-9_./-]+\.(?:webp|jpg|jpeg|png)",html))
for folder,name in re.findall(r"photo\('([a-f0-9]+)','([a-z0-9]+)'\)",html):
    urls.add(base+folder+"/940_640_0/"+name+".webp")
urls=sorted(urls)
out=root/"media";out.mkdir(exist_ok=True)
manifest={}
try:
    manifest=json.loads((root/"media-manifest.json").read_text())
except (OSError,ValueError):pass

def ext_for(b):
    if b[:4]==b"RIFF" and b[8:12]==b"WEBP":return "webp"
    if b[:3]==b"\xff\xd8\xff":return "jpg"
    if b[:8]==b"\x89PNG\r\n\x1a\n":return "png"
    return None

def candidates(url):
    yield url
    if re.search(r"/(?:330_220_0|220_150_0|940_640_0)/",url):
        for size in ["940_640_0","330_220_0","220_150_0"]:
            yield re.sub(r"/(?:330_220_0|220_150_0|940_640_0)/","/"+size+"/",url)
        yield re.sub(r"/resize_cache/iblock/([^/]+)/[^/]+/","/iblock/"+r"\1"+"/",url)
def fetch(url):
    old=manifest.get(url)
    if old and (root/old).is_file():
        return url,old,"existing"
    for u in dict.fromkeys(candidates(url)):
        try:
            req=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (compatible; SpecAvtoTekhnikaDemo/1.0; public product images)","Accept":"image/webp,image/png,image/jpeg,image/*","Referer":"https://www.satpricep.by/"})
            with urllib.request.urlopen(req,timeout=10) as r:
                if urllib.parse.urlparse(r.geturl()).hostname not in ("www.satpricep.by","satpricep.by"):continue
                b=r.read(8*1024*1024+1)
            ext=ext_for(b)
            if ext and 1000<len(b)<=8*1024*1024:
                name=hashlib.sha256(b).hexdigest()[:24]+"."+ext
                (out/name).write_bytes(b)
                return url,"media/"+name,"downloaded"
        except (OSError,ValueError,urllib.error.URLError):pass
    return url,None,"unavailable"
print("Factory photo candidates:",len(urls),flush=True)
with cf.ThreadPoolExecutor(max_workers=4) as pool:
    for url,local,status in pool.map(fetch,urls):
        print(status,url,flush=True)
        if local:manifest[url]=local
manifest={k:v for k,v in manifest.items() if k in urls and (root/v).is_file()}
(root/"media-manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
(root/"media-manifest.js").write_text("window.FACTORY_MEDIA = "+json.dumps(manifest,ensure_ascii=False)+";\n")
print("Local verified source files:",len(manifest),"/",len(urls),flush=True)
