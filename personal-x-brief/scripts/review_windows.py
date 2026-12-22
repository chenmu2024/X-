#!/usr/bin/env python3
"""Compute evidence coverage for weekly/monthly X briefs, never extrapolate."""
import argparse, datetime as dt, json
from pathlib import Path
BJT=dt.timezone(dt.timedelta(hours=8),"Asia/Shanghai")
def date_keys(cutoff, count):
    if cutoff.tzinfo is None or cutoff.utcoffset() is None: raise ValueError("cutoff requires timezone")
    local=cutoff.astimezone(BJT)
    if (local.hour,local.minute,local.second,local.microsecond)!=(8,0,0,0):raise ValueError("cutoff must be an 08:00 Beijing boundary")
    return [(local.date()-dt.timedelta(days=d)).isoformat() for d in reversed(range(count))]
def plan_period(cutoff,count,daily):
    dates=date_keys(cutoff,count); recorded=[]; usable=[]; coverage_only=[]; unknown=[]; low=[]
    for s in dates:
        day=daily.get(s)
        if not isinstance(day,dict):continue
        published=day.get("public_archive") or day.get("visible_chat_message") or day.get("email_receipt")
        if not published:continue
        recorded.append(s)
        if day.get("x_posts") or day.get("publisher_items_confirmed"):
            usable.append(s)
        else:coverage_only.append(s)
        data=day.get("coverage")
        if not isinstance(data,dict) or not data:
            unknown.append(s);continue
        vals={k:v for k,v in data.items() if isinstance(v,int) and not isinstance(v,bool) and v>=0}
        present=sum(vals.get(k,0) for k in ("readable_with_items","readable_no_eligible_items","readable_partial"))
        attempted=present+sum(vals.get(k,0) for k in ("unavailable","restricted","not_attempted"))
        if attempted==0:unknown.append(s)
        elif present*100<attempted*70:low.append(s)
    return {"expected":count,"first_daily_issue":dates[0],"last_daily_issue":dates[-1],"published":recorded,"with_evidence":usable,"coverage_only":coverage_only,"unknown_coverage":unknown,"limited_coverage":low,"missing":[s for s in dates if s not in recorded]}
def scheduled_reviews(cutoff,daily):
    date_keys(cutoff,1)
    local=cutoff.astimezone(BJT)
    out={}
    if local.weekday()==6:out["weekly"]=plan_period(cutoff,7,daily)
    if local.day==1:out["monthly"]=plan_period(cutoff,30,daily)
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("private_state",type=Path)
    p.add_argument("--end",required=True)
    args=p.parse_args()
    t=dt.datetime.fromisoformat(args.end.replace("Z","+00:00"))
    day=json.loads(args.private_state.read_text(encoding="utf-8")).get("daily",{})
    print(json.dumps(scheduled_reviews(t,day),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
