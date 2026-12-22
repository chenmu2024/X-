"""Private editorial feedback rules. Only verified, explicit votes apply."""
DIMENSIONS=("relevance","action","business","scarcity","credibility")
from collections import Counter

def review_weights(current, votes, prior_ids=(), min_votes=3, budget=4):
    if set(current)!=set(DIMENSIONS) or sum(current.values())!=100 or any(type(w) is not int or not 5<=w<=60 for w in current.values()):
        raise ValueError("invalid editorial weights")
    if type(min_votes) is not int or min_votes<3 or type(budget) is not int or not 1<=budget<=10:
        raise ValueError("invalid bounds")
    seen=set(prior_ids)
    unique={}
    conflicting=set()
    for event in votes:
        key=event.get("message_id")
        target=event.get("dimension")
        delta=event.get("direction")
        # The caller verifies the origin against the owner's private thread.
        if (event.get("authenticated_owner") is not True or event.get("explicit_dimension_vote") is not True
                or not isinstance(key,str) or not key or key in seen or target not in DIMENSIONS
                or type(delta) is not int or delta not in (-1,1)):
            continue
        if key in unique and unique[key]!=(target,delta):conflicting.add(key)
        else:unique[key]=(target,delta)
    for key in conflicting:unique.pop(key,None)
    if len(unique)<min_votes:
        return dict(current),[], "insufficient_feedback"
    tally=Counter()
    for target,delta in unique.values():tally[target]+=delta
    lower=lambda d:current[d]>5 and (d!="credibility" or current[d]>15)
    upper=lambda d:current[d]<60
    positives=sorted((d for d in DIMENSIONS if tally[d]>0 and upper(d)),key=lambda d:(-tally[d],d))
    negatives=sorted((d for d in DIMENSIONS if tally[d]<0 and lower(d)),key=lambda d:(tally[d],d))
    if not positives or not negatives:
        return dict(current),sorted(unique),"no_balanced_direction"
    result=dict(current)
    moved=0
    for raise_d in positives:
        for lower_d in negatives:
            maximum=max(0,min(60-result[raise_d],result[lower_d]-(15 if lower_d=="credibility" else 5),
                              budget-moved,tally[raise_d]-(result[raise_d]-current[raise_d]),
                              -tally[lower_d]-(current[lower_d]-result[lower_d])))
            result[raise_d]+=maximum
            result[lower_d]-=maximum
            moved+=maximum
    return result,sorted(unique),"adjusted" if moved else "protected_or_capped"
