import unittest
from source_health import compact,review
class SourceHealthTests(unittest.TestCase):
    def test_one_unavailable_day_not_inactive(self):
        r=review([{"day":"2026-12-22","coverage_by_handle":{"s":"unavailable"}}],"2026-12-22")["sources"]["s"]
        self.assertEqual(r["status"],"insufficient_access_evidence")
        self.assertEqual(r["not_observed_days"],6)
    def test_three_failed_days_and_restrictions(self):
        x=[{"day":f"2026-12-{d}","coverage_by_handle":{"a":"unavailable","b":"restricted","c":"readable_no_eligible_items"}} for d in (20,21,22)]
        p=review(x,"2026-12-22")["sources"]
        self.assertEqual([p[k]["status"] for k in ("a","b","c")],["unavailable_on_observed_days","restriction_seen","readable_snapshots"])
    def test_invalid_duplicate_excluded(self):
        x={"day":"2026-12-22","coverage_by_handle":{"a":"readable_partial"}}
        with self.assertRaises(ValueError):review([x,x],"2026-12-22")
    def test_compact_never_includes_post_content(self):
        x=compact({"schema":2,"source_checks":[{"handle":"Example","coverage":"readable_with_items","secret":"must not leak"}],"items":["omitted"]},"2026-12-22")
        self.assertEqual(x,{"day":"2026-12-22","coverage_by_handle":{"example":"readable_with_items"}})
if __name__=="__main__":unittest.main()
