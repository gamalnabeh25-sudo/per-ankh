"""Commons search and fetch, with the one rule that matters: never report "nothing found" on an error.

The search endpoint answers `cirrussearch-too-busy-error` under load. A wrapper that turns that
into an empty list reads as "no free photo exists" and puts a wrong line in a rejection record.
Busy is retried, then raised. Any other API error is raised at once.
"""
import json,os,re,sys,time,urllib.parse,urllib.request
UA="PerAnkhSiteBuilder/1.0 (archaeology site pages; contact: builder@example.org) python-urllib"
class Busy(Exception):
    pass

def api(params,tries=4):
    """Query the Commons API. Never returns a body that carries an error.

    The search endpoint answers `cirrussearch-too-busy-error` under load. The old
    version of this function turned that into an empty result, which read as
    "nothing found" and cost two wrong rejections. Busy is retried, then raised.
    """
    u="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            r=urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"application/json"})
            d=json.load(urllib.request.urlopen(r,timeout=45))
        except Exception as e:
            if i==tries-1: raise
            time.sleep(4*(i+1)); continue
        err=d.get("error") if isinstance(d,dict) else None
        if err:
            msg=str(err.get("code",""))+" "+str(err.get("info",""))
            if ("busy" in msg or "ratelimit" in msg or "maxlag" in msg) and i<tries-1:
                time.sleep(6*(i+1)); continue
            raise RuntimeError("commons api error: "+msg[:300])
        return d
    raise Busy("commons api stayed busy")
def search(q,n=12):
    d=api({"action":"query","format":"json","generator":"search","gsrsearch":f"filetype:bitmap {q}",
      "gsrnamespace":"6","gsrlimit":str(n),"prop":"imageinfo","iiprop":"url|size|extmetadata","iiurlwidth":"900"})
    out=[]
    for p in (d.get("query",{}).get("pages") or {}).values():
        ii=p["imageinfo"][0]; em=ii.get("extmetadata",{})
        g=lambda k: re.sub("<[^>]+>","",em.get(k,{}).get("value","")).strip()
        out.append((p["title"],ii["width"],ii["height"],g("LicenseShortName"),g("Artist")))
    return out
def fetch(titles,w=2400):
    d=api({"action":"query","format":"json","titles":"|".join(titles),"prop":"imageinfo",
      "iiprop":"url|size|extmetadata","iiurlwidth":str(w)})
    os.makedirs("/tmp/cand",exist_ok=True)
    for p in d["query"]["pages"].values():
        t=p["title"]
        if "imageinfo" not in p: print("  MISSING",t); continue
        ii=p["imageinfo"][0]; em=ii["extmetadata"]
        g=lambda k: re.sub("<[^>]+>","",em.get(k,{}).get("value","")).strip()
        out="/tmp/cand/"+re.sub(r'[^A-Za-z0-9._-]','_',t.replace("File:",""))
        if not out.lower().endswith((".jpg",".jpeg",".png")): out+=".jpg"
        url=ii.get("thumburl") or ii["url"]
        for i in range(4):
            try:
                r=urllib.request.Request(url,headers={"User-Agent":UA})
                open(out,"wb").write(urllib.request.urlopen(r,timeout=120).read()); break
            except Exception as e:
                if i==3: print("  FAIL",t,e); out=None; break
                time.sleep(5*(i+1))
        if out:
            print(f"  {out} {ii['width']}x{ii['height']} | {g('LicenseShortName')} | {g('Artist')[:55]} | {t}")
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="s":
        for q in sys.argv[2:]:
            print("===",q)
            for t,w,h,l,a in search(q): print(f"  {w}x{h} [{l}] {a[:40]} | {t}")
            time.sleep(2)
    else:
        fetch(sys.argv[2:])
