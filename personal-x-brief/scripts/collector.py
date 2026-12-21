#!/usr/bin/env python3
"""Private read-only X digest collector, stdlib only. Does not post to X."""
import argparse, concurrent.futures, datetime as dt, email.utils, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
UTC=dt.timezone.utc
API_HOST="api.fxtwitter.com"
RSS_HOST="fxtwitter.com"
MAX_BYTES=3_000_000
HN=re.compile(r"[A-Za-z0-9_]{1,15}\Z")
POST=re.compile(r"/([A-Za-z0-9_]{1,15})/status/([0-9]{10,22})(?:/[^?#]*)?\Z")
AD=re.compile(r"(?:^|\s)#ad\b|(?:^|\s)#sponsored\b|\b(?:sponsored post|affiliate link|use (?:promo )?code|paid partnership|limited.time coupon)\b",re.I)
HOLD={401,403,429}
class Text(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.words=[]; self.links=[]; self.ignore=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"): self.ignore+=1
        if not self.ignore and tag in ("br","p","li","div"): self.words.append(" ")
        if not self.ignore and tag=="a":
            q=dict(attrs).get("href","")
            if safe_ref(q): self.links.append(q)
    def handle_endtag(self,tag):
        if tag in ("script","style") and self.ignore: self.ignore-=1
    def handle_data(self,data):
        if not self.ignore: self.words.append(data)
def safe_ref(url):
    try:
        u=urllib.parse.urlsplit(url)
        return u.scheme=="https" and bool(u.hostname and "." in u.hostname) and not u.username and not u.password and len(url)<1024
    except (TypeError, ValueError): return False
def original(url):
    if not safe_ref(url): return None
    u=urllib.parse.urlsplit(url)
    if u.hostname.lower() not in ("x.com","twitter.com","www.x.com","www.twitter.com"): return None
    m=POST.fullmatch(u.path)
    return m.groups() if m else None
def date(s):
    try:
        if isinstance(s,(float,int)) and not isinstance(s,bool):
            return dt.datetime.fromtimestamp(s/(1000 if s>=10**12 else 1),UTC)
        if isinstance(s,str):
            try: t=dt.datetime.fromisoformat(s.replace("Z","+00:00"))
            except ValueError:
                try: t=email.utils.parsedate_to_datetime(s)
                except (ValueError,TypeError): t=dt.datetime.strptime(s,"%a %b %d %H:%M:%S %z %Y")
            return t.astimezone(UTC) if t.tzinfo else None
    except (ValueError,TypeError,OverflowError,OSError): pass
    return None
def row(h,id,ts,words,links,transport,lo,hi,reply=False):
    if not ts or not lo<=ts<hi or not isinstance(words,str): return None
    words=re.sub(r"\s+"," ",html.unescape(words)).strip()
    if not words or len(words)<12 or AD.search(words) or words.startswith("RT @") or reply: return None
    return dict(id=id,url=f"https://x.com/{h}/status/{id}",author=h,utc=ts.isoformat(),excerpt=words[:1000],references=list(dict.fromkeys(u for u in links if safe_ref(u)))[:8],transport=transport)
def api_items(data,h,lo,hi):
    if not isinstance(data,dict) or str(data.get("code"))!="200" or not isinstance(data.get("results"),list): raise ValueError("unexpected_timeline_schema")
    out=[]
    for d in data["results"]:
        if not isinstance(d,dict) or d.get("type") not in (None,"status") or d.get("sensitive") is True: continue
        owner=d.get("author")
        if not isinstance(owner,dict) or owner.get("protected") is True: continue
        claimed=str(owner.get("screen_name","")).lower()
        pair=original(d.get("url",""))
        if not pair or claimed!=h.lower() or pair[0].lower()!=h.lower() or pair[1]!=str(d.get("id")): continue
        raw=d.get("raw_text")
        facets=raw.get("facets",[]) if isinstance(raw,dict) else []
        links=[e.get("replacement","") for e in facets if isinstance(e,dict) and e.get("type")=="url"] if isinstance(facets,list) else []
        txt=d.get("text") or (raw.get("text") if isinstance(raw,dict) else "")
        if isinstance(txt,str): links+=re.findall(r"https://[^ \])>]+",txt)
        rr=row(pair[0],pair[1],date(d.get("created_timestamp") or d.get("created_at")),txt,links,"fx_api",lo,hi,bool(d.get("replying_to") or d.get("replying_to_status")))
        if rr: out.append(rr)
    return out
def rss_items(payload,h,lo,hi):
    if re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b",payload,re.I): raise ValueError("unexpected_dtd")
    root=ET.fromstring(payload)
    if root.tag!="rss" or root.find("channel") is None: raise ValueError("unexpected_rss_schema")
    out=[]
    for d in root.findall("channel/item"):
        pair=original(d.findtext("guid") or d.findtext("link") or "")
        if not pair or pair[0].lower()!=h.lower(): continue
        p=Text();p.feed(d.findtext("description") or d.findtext("title") or "");p.close()
        words="".join(p.words)
        rr=row(pair[0],pair[1],date(d.findtext("pubDate")),words,p.links,"fx_rss",lo,hi)
        if rr: out.append(rr)
    return out
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
def get(host,path):
    url=f"https://{host}{path}"
    req=urllib.request.Request(url,headers={"User-Agent":"PersonalPublicFeed/1.0","Accept":"application/json" if host==API_HOST else "application/rss+xml,application/xml;q=0.9"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=7) as r:
            if r.status==204:return (204,b"")
            data=r.read(MAX_BYTES+1)
            if len(data)>MAX_BYTES:return ("oversize",b"")
            return (r.status,data)
    except urllib.error.HTTPError as e:return (e.code,b"")
    except (urllib.error.URLError,TimeoutError,OSError): return ("unreachable",b"")
def coverage_code(used, posts, partial):
    statuses = [used.get("rss"), used.get("api")]
    if any(s in HOLD for s in statuses):
        return "restricted"
    if not any(s in (200, 204) for s in statuses):
        return "unavailable"
    if partial:
        return "readable_partial"
    return "readable_with_items" if posts else "readable_no_eligible_items"

def collect(h,lo,hi,mode,transport):
    if not HN.fullmatch(h): raise ValueError("bad_handle")
    count=50 if mode=="daily" else 25
    detail={}
    def inspect(name, status, seen, reasons=()):
        detail[name]={"status":status, "entries_observed":seen, "coverage_notes":list(dict.fromkeys(reasons))}
        return detail[name]
    def api():
        feed=f"/2/profile/{h}/statuses?count={count}"+(f"&since={int(lo.timestamp())-1}" if mode=="daily" else "")
        rows=[]; cursor=None; cursors=set(); total=0
        for _ in range(3 if mode=="daily" else 1):
            qs=feed+(f"&cursor={urllib.parse.quote(cursor,safe='')}" if cursor else "")
            s,payload=get(API_HOST,qs)
            if s==204:
                return inspect("api",204,total),rows
            if s!=200:
                return inspect("api",s,total,["interrupted"] if total else []),rows
            try:
                d=json.loads(payload)
                rows.extend(api_items(d,h,lo,hi))
                entries=d["results"]
                total+=len(entries)
                cursor_block=d.get("cursor")
                if cursor_block is not None and not isinstance(cursor_block,dict):
                    return inspect("api",200,total,["invalid_cursor"]),rows
                nxt=(cursor_block or {}).get("bottom")
                if not nxt:return inspect("api",200,total),rows
                if mode=="audit":return inspect("api",200,total,["audit_single_page"]),rows
                if not isinstance(nxt,str) or len(nxt)>2048 or nxt in cursors:
                    return inspect("api",200,total,["invalid_or_repeated_cursor"]),rows
                # Provider timestamps can be out of order. Do not stop when one old post appears.
                cursors.add(nxt);cursor=nxt
            except (ValueError,TypeError,AttributeError,UnicodeError):
                return inspect("api","schema",total,["interrupted"] if total else []),rows
        return inspect("api",200,total,["page_cap"]),rows
    def rss():
        limit=90 if mode=="daily" else 25
        s,payload=get(RSS_HOST,f"/{h}/feed.xml?count={limit}&safe=1")
        if s!=200:return inspect("rss",s,0),[]
        try:
            rows=rss_items(payload,h,lo,hi)
            entries=ET.fromstring(payload).findall("channel/item")
            dates=[date(d.findtext("pubDate")) for d in entries]
            reasons=["rss_window_boundary_unproven"] if entries and not any(x and x<lo for x in dates) else []
            if len(entries)>=limit:
                reasons.append("rss_item_cap")
            return inspect("rss",200,len(entries),reasons),rows
        except (ValueError,TypeError,ET.ParseError,UnicodeError):
            return inspect("rss","schema",0),[]
    retryable=("unreachable","schema",500,502,503,504)
    def try_other(d):
        return d["status"] not in HOLD and (d["status"] in retryable or d["status"]==200 and bool(d["coverage_notes"]))
    if transport in ("rss-first","rss"):
        r,rrows=rss(); a,arows=api() if transport=="rss-first" and try_other(r) else ({},[])
    else:
        a,arows=api();r,rrows=rss() if transport=="auto" and try_other(a) else ({},[])
    used={k:d.get("status") for k,d in (("api",a),("rss",r))}
    posts=list({p["id"]:p for p in [*rrows,*arows]}.values())
    readable=any(s in (200,204) for s in used.values()) or bool(posts)
    # Prefer an exhausted API timeline as stronger evidence than a bounded RSS snapshot.
    exhausted_api=a.get("status") in (200,204) and not a.get("coverage_notes")
    partial=(readable and not exhausted_api and any(d["coverage_notes"] for d in detail.values()))
    reasons=list(dict.fromkeys(reason for d in detail.values() for reason in d["coverage_notes"]))
    code=coverage_code(used,posts,partial)
    if code=="unavailable" and readable:code="readable_partial"
    return dict(handle=h,**used,readable=readable,partial=partial,boundary=",".join(reasons) or None,
                coverage=code,transport_checks=detail,posts=posts)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("sources",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--mode",choices=("daily","audit"),default="daily")
    p.add_argument("--transport",choices=("rss-first","auto","api","rss"),default="rss-first")
    p.add_argument("--end",help="ISO datetime (scheduled actual cutoff)")
    args=p.parse_args()
    src=json.loads(args.sources.read_text())
    a=src if isinstance(src,list) else src.get("sources",[])
    hs=list(dict.fromkeys((x["handle"] if isinstance(x,dict) else x).lstrip("@").lower() for x in a))
    if not hs or len(hs)>100 or any(not HN.fullmatch(h) for h in hs): raise SystemExit("invalid source list")
    hi=date(args.end) if args.end else dt.datetime.now(UTC)
    if hi is None:raise SystemExit("invalid cutoff")
    lo=hi-dt.timedelta(days=1 if args.mode=="daily" else 30)
    out=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for i in range(0,len(hs),3):
            batch=pool.map(lambda h:collect(h,lo,hi,args.mode,args.transport),hs[i:i+3]); out.extend(batch)
            # Stop a run after provider policy/rate limits, rather than repeatedly contacting it.
            if any(r["api"] in HOLD or r["rss"] in HOLD for r in out[-3:]):break
            if i+3<len(hs):time.sleep(.45)
    items={p["id"]:p for source in out for p in source["posts"]}
    count_good=sum(r["readable"] for r in out)
    counts={}
    for r in out: counts[r["coverage"]]=counts.get(r["coverage"],0)+1
    counts["not_attempted"]=len(hs)-len(out)
    artifact=dict(schema=2,coverage_counts=counts,mode=args.mode,from_utc=lo.isoformat(),to_utc=hi.isoformat(),listed=len(hs),attempted=len(out),available=count_good,not_run=len(hs)-len(out),partial=[r["handle"] for r in out if r["partial"]],failures=[{k:v for k,v in r.items() if k!="posts"} for r in out if r["coverage"] in ("unavailable","restricted")],source_checks=[{**{k:v for k,v in r.items() if k!="posts"},"kept":len(r["posts"])} for r in out],items=sorted(items.values(),key=lambda p:p["utc"],reverse=True))
    args.output.write_text(json.dumps(artifact,ensure_ascii=False,indent=2))
    print(json.dumps({**{k:v for k,v in artifact.items() if k not in ("items","source_checks")},"items":len(items)},ensure_ascii=False))
if __name__=="__main__":main()
