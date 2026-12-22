import unittest
from collector import date
from publisher_rss import parse_records

START, END = date("2026-12-21T00:00:00Z"), date("2026-12-22T00:00:00Z")
def rss_item(link, stamp):
    return f"<item><title>Fictional test fixture</title><link>{link}</link><pubDate>{stamp}</pubDate></item>"
def parse_xml(s):
    return parse_records(s.encode(),"publisher","example.com","/blog/",START,END)
class PublisherTests(unittest.TestCase):
    def test_scope_window_and_duplicates(self):
        rows=[("https://example.com/blog/a","Mon, 21 Dec 2026 00:00:00 GMT"),
              ("https://example.com/blog/a/?lang=en","Mon, 21 Dec 2026 01:00:00 GMT"),
              ("https://example.com/blog/b","Tue, 22 Dec 2026 00:00:00 GMT"),
              ("https://bad.example.com/blog/c","Mon, 21 Dec 2026 01:00:00 GMT"),
              ("http://example.com/blog/c","Mon, 21 Dec 2026 01:00:00 GMT"),
              ("https://other@example.com/blog/c","Mon, 21 Dec 2026 01:00:00 GMT"),
              ("https://example.com/notblog/c","Mon, 21 Dec 2026 01:00:00 GMT"),
              ("https://example.com/blog/d","Mon, 21 Dec 2026 06:00:00")]
        x=parse_xml("<rss><channel>"+"".join(rss_item(*r) for r in rows)+"</channel></rss>")
        self.assertEqual([(z["url"],z["source_kind"]) for z in x],[("https://example.com/blog/a","official_publisher_rss")])
    def test_atom_update_is_not_publish_time(self):
        a='<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Fixture</title><link href="https://example.com/blog/a"/><updated>2026-12-21T04:30:00Z</updated></entry></feed>'
        self.assertEqual(parse_xml(a),[])
        self.assertEqual(len(parse_xml(a.replace("updated","published"))),1)
    def test_external_entity_refused(self):
        with self.assertRaises(ValueError):
            parse_xml('<!DOCTYPE rss [<!ENTITY a "test">]><rss><channel/></rss>')
if __name__=="__main__": unittest.main()
