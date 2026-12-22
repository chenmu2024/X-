import unittest
from group_events import canonical,group

P = "https://example.org/release"
Q = "https://example.org/other"
X = "https://x.com/alpha/status/123456789012"
def post(link=X,refs=()):
    return {"url":link,"id":"123456789012","references":list(refs)}
def official(link):
    return {"url":link,"source_kind":"official_publisher_rss"}
class MergeTests(unittest.TestCase):
    def test_matching_tracking_variants(self):
        e=group([post(refs=[P+"/?utm_source=rss"])],[official(P)],{})
        self.assertEqual([(x["source_kind"],len(x["posts"])) for x in e],[("official_plus_x",1)])
    def test_references_to_two_articles_do_not_auto_merge(self):
        self.assertEqual(len(group([post(refs=[P,Q])],[official(P),official(Q)],{})),3)
    def test_explicit_pair_cannot_link_unverified_primary(self):
        self.assertEqual(len(group([post()],[official(P)],{X:Q})),2)
        self.assertEqual(len(group([post()],[official(P)],{X:P})),1)
    def test_post_dedup_and_unexpanded_redirect(self):
        self.assertIsNone(canonical("https://t.co/test"))
        dup=post("https://twitter.com/ALPHA/status/123456789012?ref=timeline")
        self.assertEqual(len(group([post(),dup],[],{})[0]["posts"]),1)
    def test_meaningful_query_parameters_preserved(self):
        self.assertNotEqual(canonical(P+"?version=1"),canonical(P+"?version=2"))
if __name__=="__main__":unittest.main()
