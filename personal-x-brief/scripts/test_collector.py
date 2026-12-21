"""Synthetic parser fixtures; not real posts or digest evidence."""
import json
import unittest
from unittest.mock import patch
from collector import collect, date, API_HOST, RSS_HOST, rss_items

LO = date("2026-12-21T00:00:00Z")
HI = date("2026-12-22T00:00:00Z")

def sample(i, ts, author="sample", **extra):
    return {"id":i, "url":f"https://x.com/{author}/status/{i}", "author":{"screen_name":author},
            "created_at":ts, "text":"Synthetic fixture, not an actual post", **extra}

def page(rows=(), cursor=None):
    return (200, json.dumps({"code":200,"results":list(rows), "cursor":{"bottom":cursor}}).encode())

def run(responses, transport="api"):
    with patch("collector.get",side_effect=responses) as get:
        outcome=collect("sample",LO,HI,"daily",transport)
        return outcome,get

class CollectorTests(unittest.TestCase):
    def test_out_of_order_page(self):
        old=sample("10000000001","2026-12-20T23:00:00Z")
        wanted=sample("10000000002","2026-12-21T23:00:00Z")
        out, get=run([page([old],"next"),page([wanted])])
        self.assertEqual(get.call_count,2)
        self.assertEqual([p["id"] for p in out["posts"]],["10000000002"])
    def test_window_author_and_dedup(self):
        valid=sample("10000000001",LO.isoformat())
        end=sample("10000000002",HI.isoformat())
        alien=sample("10000000003",LO.isoformat(),"other")
        reply=sample("10000000004",LO.isoformat(),replying_to="other")
        out,_=run([page([valid,end,alien,reply],"tail"),page([valid])])
        self.assertEqual([p["id"] for p in out["posts"]],["10000000001"])
    def test_429_never_falls_back(self):
        out,get=run([(429,b"")],"rss-first")
        self.assertEqual(out["coverage"],"restricted")
        self.assertEqual(get.call_count,1)
    def test_500_allows_one_alternate_source(self):
        out,get=run([(500,b""),page()],"rss-first")
        self.assertEqual(out["coverage"],"readable_no_eligible_items")
        self.assertEqual([c.args[0] for c in get.call_args_list],[RSS_HOST,API_HOST])
    def test_no_response_not_empty(self):
        out,_=run([(500,b""),(500,b"")],"rss-first")
        self.assertEqual(out["coverage"],"unavailable")
    def test_repeat_and_page_cap(self):
        out,get=run([page([],"repeat"),page([],"repeat")])
        self.assertEqual(get.call_count,2)
        self.assertEqual(out["coverage"],"readable_partial")
        out,get=run([page([],"a"),page([],"b"),page([],"c")])
        self.assertEqual(out["boundary"],"page_cap")
        self.assertEqual(get.call_count,3)
    def test_dtd_rejected(self):
        with self.assertRaises(ValueError):
            rss_items(b'<!DOCTYPE rss [<!ENTITY e "not a real post">]><rss><channel/></rss>',"sample",LO,HI)
    def test_readable_sparse_rss_is_partial(self):
        payload=b"<rss><channel><item><guid>https://x.com/sample/status/10000000001</guid><pubDate>Mon, 21 Dec 2026 23:00:00 GMT</pubDate><title>Synthetic fixture, not an actual post</title></item></channel></rss>"
        out,_=run([(200,payload)],"rss")
        self.assertEqual(out["coverage"],"readable_partial")
        self.assertEqual(len(out["posts"]),1)
    def test_no_fallback_on_missing(self):
        out,get=run([(404,b"")],"rss-first")
        self.assertEqual(out["coverage"],"unavailable")
        self.assertEqual(get.call_count,1)
if __name__=="__main__": unittest.main()
