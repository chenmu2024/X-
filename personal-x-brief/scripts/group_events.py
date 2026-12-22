#!/usr/bin/env python3
"""Conservative grouping for verified X and official publisher records."""
import argparse, json, re
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TRACKING={"ref","utm_source","utm_medium","utm_campaign","utm_content","utm_term","gclid","fbclid"}
def canonical(url):
    if not isinstance(url,str):return None
    try:
        u=urlsplit(url)
        host=u.hostname
        if u.scheme!="https" or not host or u.username or u.password or u.port not in (None,443) or "." not in host:
            return None
        if host in ("t.co","goo.gle","bit.ly"):return None
        if host in ("x.com","www.x.com","twitter.com","www.twitter.com"):
            m=re.fullmatch(r"/([a-z0-9_]{1,15})/status/(\d{10,22})/?",u.path,re.I)
            return "x:"+m.group(2) if m else None
        query=[(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if k.lower() not in TRACKING]
        return urlunsplit(("https",host,u.path.rstrip("/") or "/",urlencode(sorted(query)),""))
    except (ValueError,TypeError):return None

def group(x_rows, publisher_rows, reviewed):
    official={}
    for row in publisher_rows:
        k=canonical(row.get("url"))
        if k and not k.startswith("x:") and row.get("source_kind")=="official_publisher_rss":
            official.setdefault(k,row)
    reviewed_ids={}
    for p,u in reviewed.items():
        k=canonical(p);v=canonical(u)
        if k and k.startswith("x:") and v in official:reviewed_ids[k]=v
    by_event=defaultdict(lambda:dict(posts={},source_kind="x_only"))
    for k,row in official.items():
        by_event[k].update(source_kind="official_publisher_rss",primary=row)
    for row in x_rows:
        k=canonical(row.get("url"))
        if not k or not k.startswith("x:") or k[2:]!=str(row.get("id")):continue
        refs={canonical(u) for u in row.get("references", []) if isinstance(u,str)}
        hits=refs.intersection(official)
        picked=reviewed_ids.get(k) or (next(iter(hits)) if len(hits)==1 else k)
        g=by_event[picked];g["posts"].setdefault(k,row)
        if picked!=k:g["source_kind"]="official_plus_x"
    return [{"event_key":k,**{a:(list(b.values()) if a=="posts" else b) for a,b in v.items()}}
            for k,v in sorted(by_event.items())]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("x",type=Path);ap.add_argument("publishers",type=Path);ap.add_argument("out",type=Path)
    ap.add_argument("--reviewed",type=Path,help="optional explicit reviewed X URL to verified official URL mapping")
    args=ap.parse_args()
    read=lambda p:json.loads(p.read_text(encoding="utf-8"))
    result=group(read(args.x)["items"],read(args.publishers)["items"],read(args.reviewed) if args.reviewed else {})
    args.out.write_text(json.dumps({"events":result},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"{len(result)} event groups, {sum(x['source_kind']=='official_plus_x' for x in result)} matched across sources")
if __name__=="__main__":main()
