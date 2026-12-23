#!/usr/bin/env python3
"""Optional official publisher RSS stream; records are not X posts."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
import argparse, datetime as dt, json, re, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from collector import UTC, date, NoRedirect

PUBLISHERS = (
    ("ahrefs_blog", "https://ahrefs.com/blog/feed/", "ahrefs.com", "/blog/"),
    ("buttondown_blog", "https://buttondown.com/rss/blog.xml", "buttondown.com", "/blog/"),
    ("chrome_developers", "https://developer.chrome.com/static/blog/feed.xml", "developer.chrome.com", "/blog/"),
    ("web_dev", "https://web.dev/static/blog/feed.xml", "web.dev", "/blog/"),
    ("cloudflare_blog", "https://blog.cloudflare.com/rss/", "blog.cloudflare.com", "/"),
    ("github_changelog", "https://blog.github.com/changelog/feed/", "blog.github.com", "/changelog/"),
    ("openai_news", "https://openai.com/news/rss.xml", "openai.com", "/index/"),
    ("google_search_central", "https://feeds.feedburner.com/blogspot/amDG", "developers.google.com", "/search/blog/"),
)
MAX = 2_500_000
ATOM = "{http://www.w3.org/2005/Atom}"

def verified_article(link, host, prefix):
    try:
        u=urlsplit(link)
        return u.scheme=="https" and u.netloc.lower()==host and u.path.startswith(prefix) and len(u.path)>len(prefix)
    except (ValueError, AttributeError, TypeError):
        return False

def parse_records(raw, name, host, prefix, start, end):
    if len(raw)>MAX or re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b",raw,re.I):
        raise ValueError("unsafe_or_oversize_xml")
    root=ET.fromstring(raw)
    rows={}
    if root.tag=="rss" and root.find("channel") is not None:
        entries=((e.findtext("title"),e.findtext("link"),e.findtext("pubDate")) for e in root.findall("channel/item"))
    elif root.tag==ATOM+"feed":
        entries=((e.findtext(ATOM+"title"),next((a.get("href") for a in e.findall(ATOM+"link") if a.get("rel","alternate")=="alternate"),None),e.findtext(ATOM+"published")) for e in root.findall(ATOM+"entry"))
    else:
        raise ValueError("unexpected_feed")
    for title,link,pub_date in entries:
        t=date(pub_date)
        if t is None or not start<=t<end or not title or not verified_article(link,host,prefix):
            continue
        u=urlsplit(link)
        canonical=f"https://{host}{u.path.rstrip('/')}"
        rows.setdefault(canonical,{"source_kind":"official_publisher_rss","publisher":name,"url":canonical,"published_utc":t.isoformat(),"title":" ".join(title.split())[:300]})
    return list(rows.values())

def fetch(spec, start, end):
    name, feed, host, prefix=spec
    try:
        q=urllib.request.Request(feed,headers={"User-Agent":"PersonalPublicFeed/1.1","Accept":"application/rss+xml,application/atom+xml,application/xml"})
        with urllib.request.build_opener(NoRedirect()).open(q,timeout=7) as r:
            rows=parse_records(r.read(MAX+1),name,host,prefix,start,end)
        return name, "readable", rows
    except urllib.error.HTTPError as exc:
        return name, f"http_{exc.code}", []
    except (urllib.error.URLError, TimeoutError, OSError):
        return name, "unreachable", []
    except (ValueError,ET.ParseError):
        return name, "schema_rejected", []

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--end",required=True,help="timezone-aware window cutoff")
    args=p.parse_args()
    end=date(args.end)
    if end is None: p.error("invalid timezone-aware cutoff")
    start=end-dt.timedelta(days=1)
    with ThreadPoolExecutor(max_workers=3) as pool:
        data=list(pool.map(lambda s:fetch(s,start,end),PUBLISHERS))
    out={"start_utc":start.isoformat(),"end_utc":end.isoformat(),"sources":[{"publisher":n,"status":s,"item_count":len(items)} for n,s,items in data],"items":[i for _,_,items in data for i in items]}
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(out["sources"],ensure_ascii=False))

if __name__=="__main__":
    main()
