"""Validate matching public source roster, Markdown links and OPML without fetching."""
import argparse, collections, datetime as dt, json, re
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as E

HN=re.compile(r"[a-zA-Z0-9_]{1,15}\Z")
XHOST={"x.com","twitter.com","www.x.com","www.twitter.com"}
def audit(roster, markdown, opml):
    if roster.get("schema")!=1 or not isinstance(roster.get("sources"),list):raise ValueError("unknown catalog schema")
    entries={}; counts=collections.defaultdict(lambda:[0,0])
    for s in roster["sources"]:
        handle=s["handle"];cat=s["category"]
        if not HN.fullmatch(handle) or handle.lower() in entries or not cat:raise ValueError("invalid or duplicate handle/category")
        profile=urlsplit(s["profile"]);feed=urlsplit(s["rss"]);api=urlsplit(s["api"])
        if (profile.scheme!="https" or profile.netloc not in XHOST or profile.path.strip("/").lower()!=handle.lower()
            or feed.scheme!="https" or feed.netloc!="fxtwitter.com" or feed.path.lower()!=f"/{handle.lower()}/feed.xml"
            or api.scheme!="https" or api.netloc!="api.fxtwitter.com" or api.path.lower()!=f"/2/profile/{handle.lower()}/statuses"):
            raise ValueError("URL does not refer to listed handle")
        if bool(s.get("last_verified_original_post"))!=bool(s.get("last_verified_orig_date")):
            raise ValueError("verification link and timestamp must be paired")
        if s.get("last_verified_original_post"):
            p=urlsplit(s["last_verified_original_post"])
            pattern=r"/"+re.escape(handle)+r"/status/\d{10,22}/?"
            if p.scheme!="https" or p.netloc not in XHOST or re.fullmatch(pattern,p.path,re.I) is None:
                raise ValueError("verification URL author does not match catalog")
            stamp=dt.datetime.fromisoformat(s["last_verified_orig_date"].replace("Z","+00:00"))
            if stamp.tzinfo is None:raise ValueError("verification timestamp unzoned")
            counts[cat][1]+=1
        counts[cat][0]+=1
        entries[handle.lower()]=(cat,s["profile"],s["rss"])
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b",opml,re.I):raise ValueError("unsafe OPML declaration")
    root=E.fromstring(opml); headings={}
    for c in root.findall("./body/outline"):
        cat=c.get("text")
        for line in c.findall(".//outline[@type='rss']"):
            h=(line.get("text") or "").removeprefix("@").lower()
            if h in headings:raise ValueError("duplicate OPML source")
            headings[h]=(cat,line.get("htmlUrl"),line.get("xmlUrl"))
    if headings!=entries:raise ValueError("OPML differs from source catalog")
    links={}
    for h,profile,rss in re.findall(r"^- \[@([A-Za-z0-9_]+)\]\(([^)]+)\).*\[RSS\]\(([^)]+)\)",markdown,re.M):
        if h.lower() in links:raise ValueError("duplicate Markdown source")
        links[h.lower()]=(profile,rss)
    if links!={h:(p,f) for h,(_,p,f) in entries.items()}:raise ValueError("Markdown differs from source catalog")
    return dict(counts)
def main():
    c=argparse.ArgumentParser(description=__doc__)
    for k in ("roster","markdown","opml"):c.add_argument(k,type=Path)
    r=c.parse_args()
    print(json.dumps(audit(json.loads(r.roster.read_text(encoding="utf-8")),r.markdown.read_text(encoding="utf-8"),r.opml.read_text(encoding="utf-8")),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
