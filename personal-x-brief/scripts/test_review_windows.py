import datetime as dt
import unittest
from review_windows import scheduled_reviews
def stamp(s):return dt.datetime.fromisoformat(s)
class ReviewTests(unittest.TestCase):
    def test_sunday_missing_and_coverage_only(self):
        data={"2026-12-24":{"public_archive":"yes","coverage":{"unavailable":1}},
              "2026-12-26":{"visible_chat_message":"yes","x_posts":["example"],"coverage":{"readable_with_items":1,"unavailable":2}},
              "2026-12-27":{"x_posts":["unpublished"]}}
        p=scheduled_reviews(stamp("2026-12-27T00:00:00+00:00"),data)["weekly"]
        self.assertEqual((p["first_daily_issue"],p["last_daily_issue"]),("2026-12-21","2026-12-27"))
        self.assertEqual(p["with_evidence"],["2026-12-26"]);self.assertEqual(p["coverage_only"],["2026-12-24"])
        self.assertEqual(len(p["missing"]),5);self.assertEqual(len(p["limited_coverage"]),2)
    def test_monthly_cross_year_30_days(self):
        p=scheduled_reviews(stamp("2027-01-01T00:00:00+00:00"),{})["monthly"]
        self.assertEqual(p["first_daily_issue"],"2026-12-03")
        self.assertEqual((p["last_daily_issue"],len(p["missing"])),("2027-01-01",30))
    def test_sunday_month_start_returns_both(self):
        u=scheduled_reviews(stamp("2026-11-01T08:00:00+08:00"),{})
        self.assertEqual(set(u),{"weekly","monthly"})
    def test_wrong_cutoff_and_regular_day(self):
        with self.assertRaises(ValueError):scheduled_reviews(stamp("2026-12-27T08:00:00"),{})
        with self.assertRaises(ValueError):scheduled_reviews(stamp("2026-12-27T00:01:00+00:00"),{})
        self.assertEqual(scheduled_reviews(stamp("2026-12-22T00:00:00+00:00"),{}),{})
if __name__=="__main__":unittest.main()
