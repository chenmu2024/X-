"""Summarize already-collected X source health without any network requests."""
import argparse
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path
import re

HANDLE=re.compile(r"[a-zA-Z0-9_]{1,15}\Z")
ALLOWED={"restricted","unavailable","readable_partial","readable_with_items","readable_no_eligible_items"}

def compact(raw, day):
    date.fromisoformat(day)
    if raw.get("schema")!=2 or not isinstance(raw.get("source_checks"),list):
        raise ValueError("expected schema 2 collection health")
    seen={}
    for r in raw["source_checks"]:
        h=r.get("handle"); code=r.get("coverage")
        if not isinstance(h,str) or not HANDLE.fullmatch(h) or code not in ALLOWED or h.lower() in seen:
            raise ValueError("invalid or repeated source check")
        seen[h.lower()]=code
    return {"day":day,"coverage_by_handle":seen}

def review(rows, end):
    end=date.fromisoformat(end)
    first=end-timedelta(days=6)
    records={}
    for r in rows:
        t=date.fromisoformat(r["day"])
        if not first<=t<=end: continue
        if t in records: raise ValueError("duplicate date")
        m=r.get("coverage_by_handle")
        if not isinstance(m,dict) or any(not HANDLE.fullmatch(h) or v not in ALLOWED for h,v in m.items()):
            raise ValueError("invalid compact source checks")
        records[t]=m
    handles={h for m in records.values() for h in m}
    out={}
    for h in sorted(handles):
        hist=Counter(m[h] for m in records.values() if h in m)
        checked=sum(hist.values())
        if hist["restricted"]:
            status="restriction_seen"
        elif checked>=3 and hist["unavailable"]==checked:
            status="unavailable_on_observed_days"
        elif hist["unavailable"]==checked:
            status="insufficient_access_evidence"
        elif hist["unavailable"]:
            status="mixed_access"
        elif hist["readable_partial"]:
            status="partial_on_observed_days"
        else:
            status="readable_snapshots"
        out[h]={"checked_days":checked,"not_observed_days":7-checked,"status":status,"results":dict(sorted(hist.items()))}
    return {"window_days":7,"days_with_snapshots":len(records),"sources":out}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="action",required=True)
    a=sub.add_parser("compact");a.add_argument("day");a.add_argument("collection",type=Path)
    a=sub.add_parser("review");a.add_argument("day");a.add_argument("snapshots",type=Path)
    x=cli.parse_args(); content=json.loads((x.collection if x.action=="compact" else x.snapshots).read_text(encoding="utf-8"))
    o=compact(content,x.day) if x.action=="compact" else review(content,x.day)
    print(json.dumps(o,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
