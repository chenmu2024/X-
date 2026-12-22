"""Read one explicitly requested public X post and optional X Article."""
import argparse, json, re
from pathlib import Path
from collector import API_HOST, get, original

ART_ID=re.compile(r"[0-9]{10,22}\Z")

def review(payload, supplied):
    match=original(supplied)
    if not match:raise ValueError("expected an original public X status URL")
    handle,id=match
    if not isinstance(payload,dict) or str(payload.get("code"))!="200":
        raise ValueError("status_unavailable")
    p=payload.get("status")
    if not isinstance(p,dict) or str(p.get("id"))!=id:
        raise ValueError("status_id_mismatch")
    author=p.get("author")
    if not isinstance(author,dict) or author.get("protected") is True or str(author.get("screen_name","")).lower()!=handle.lower():
        raise ValueError("unverified_or_protected_author")
    loc=original(p.get("url",""))
    if not loc or loc[0].lower()!=handle.lower() or loc[1]!=id:
        raise ValueError("original_link_mismatch")
    a=p.get("article")
    output={"original_status":f"https://x.com/{handle}/status/{id}","article_state":"missing_article","text_blocks":[]}
    if not isinstance(a,dict):return output
    ai=str(a.get("id",""))
    content=a.get("content")
    blocks=content.get("blocks") if isinstance(content,dict) else None
    if not ART_ID.fullmatch(ai) or not isinstance(blocks,list):
        output["article_state"]="body_unavailable";return output
    keep=[{"format":"heading" if str(x.get("type","")).startswith("header") else "paragraph",
           "text":x["text"][:12000]} for x in blocks[:1500] if isinstance(x,dict) and isinstance(x.get("text"),str) and x["text"].strip()]
    output.update(article_state="readable" if keep else "body_unavailable",article_url=f"https://x.com/i/article/{ai}",
                  title=str(a.get("title",""))[:300],text_blocks=keep)
    return output

def main():
    q=argparse.ArgumentParser(description=__doc__)
    q.add_argument("post_url");q.add_argument("output",type=Path)
    args=q.parse_args()
    pair=original(args.post_url)
    if pair is None:q.error("expected an original public X status URL")
    status,payload=get(API_HOST,f"/2/status/{pair[1]}")
    if status!=200:raise SystemExit(f"unavailable ({status}); did not try alternatives")
    a=review(json.loads(payload),args.post_url)
    with args.output.open("x",encoding="utf-8") as f:json.dump(a,f,ensure_ascii=False)
    print(a["article_state"],len(a["text_blocks"]))
if __name__=="__main__":main()
