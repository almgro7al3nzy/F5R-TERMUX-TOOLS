import unittest
from app.modules.social_analytics import PostSnapshot, engagement_rate, compare_snapshots, import_csv

class SocialAnalyticsTests(unittest.TestCase):
    def test_engagement_rate(self):
        self.assertEqual(engagement_rate(PostSnapshot("p1","2027-01-01",1000,100,20,10)),13.0)
    def test_zero_views(self):
        self.assertIsNone(engagement_rate(PostSnapshot("p1","t",0,0,0,0)))
    def test_snapshot_growth(self):
        rows=[PostSnapshot("p1","2027-01-01",100,10,2),PostSnapshot("p1","2027-01-02",150,12,3)]
        result=compare_snapshots(rows)[0]
        self.assertEqual(result["views_delta"],50)
        self.assertEqual(result["views_change_percent"],50.0)
    def test_csv_import(self):
        rows=import_csv("post_id,captured_at,views,likes,comments\\np1,2027-01-01,100,10,2")
        self.assertEqual(len(rows),1)
    def test_negative_values_rejected(self):
        with self.assertRaises(ValueError): PostSnapshot("p1","t",-1,0,0)
    def test_missing_csv_columns_rejected(self):
        with self.assertRaises(ValueError): import_csv("id,views\\np1,4")
if __name__=="__main__": unittest.main()
