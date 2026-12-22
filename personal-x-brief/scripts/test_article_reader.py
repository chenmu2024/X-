import unittest
from article_reader import review
U="https://x.com/example/status/123456789012"
def payload(a=None):
 return {"code":200,"status":{"id":"123456789012","url":U,"author":{"screen_name":"example"},"article":a}}
class ReaderTests(unittest.TestCase):
 def test_extract_body(self):
  a={"id":"123456789013","title":"Synthetic","content":{"blocks":[{"type":"header-two","text":"heading fixture"},{"text":"paragraph fixture"},{"text":""}]}}
  out=review(payload(a),U)
  self.assertEqual((out["article_state"],len(out["text_blocks"]),out["text_blocks"][0]["format"]),("readable",2,"heading"))
 def test_body_missing_not_empty_article(self):
  self.assertEqual(review(payload({"id":"123456789013"}),U)["article_state"],"body_unavailable")
  self.assertEqual(review(payload(),U)["article_state"],"missing_article")
 def test_reject_wrong_author_or_post(self):
  x=payload();x["status"]["author"]["screen_name"]="other"
  with self.assertRaises(ValueError):review(x,U)
  with self.assertRaises(ValueError):review(payload(),U+"9")
 def test_protected_post_not_read(self):
  x=payload();x["status"]["author"]["protected"]=True
  with self.assertRaises(ValueError):review(x,U)
if __name__=="__main__":unittest.main()
