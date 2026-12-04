import csv, json, os, sys, unittest, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pipeline import attainment
C = json.load(open(os.path.join(ROOT, "data", "cube.json")))
RAW = os.path.join(ROOT, "train.csv")

class CubeInvariants(unittest.TestCase):
    def test_store_and_month_counts(self):
        self.assertEqual(len(C["stores"]), 1115); self.assertEqual(len(C["months"]), 31)
        for s in C["stores"]: self.assertEqual(len(s["s"]), 31)
    def test_cube_total_equals_headline(self):
        self.assertEqual(sum(sum(s["s"]) for s in C["stores"]), C["raw"]["total_sales"])
    def test_no_negative_values(self):
        for s in C["stores"]: self.assertTrue(min(s["s"]) >= 0 and min(s["o"]) >= 0)
    def test_open_days_at_most_days_in_month(self):
        for s in C["stores"]: self.assertTrue(max(s["o"]) <= 31)

class TargetRule(unittest.TestCase):
    def test_target_is_prior_year_times_growth(self):
        r = attainment(actual=1050, prior=1000, growth=0.05); self.assertAlmostEqual(r["target"], 1050); self.assertAlmostEqual(r["pct"], 1.0); self.assertAlmostEqual(r["variance"], 0)
    def test_miss_and_beat(self):
        self.assertLess(attainment(900, 1000, 0.05)["pct"], 0.9); self.assertGreater(attainment(1200, 1000, 0.05)["pct"], 1.1)
    def test_zero_growth(self): self.assertAlmostEqual(attainment(1000, 1000, 0)["pct"], 1.0)
    def test_no_prior_year_gives_none(self): self.assertIsNone(attainment(500, 0, 0.05))
    def test_negative_growth_lowers_target(self): self.assertLess(attainment(1000, 1000, -0.1)["target"], 1000)

@unittest.skipUnless(os.path.exists(RAW), "train.csv not present (download from Kaggle, see README)")
class RawReconciliation(unittest.TestCase):
    def test_against_raw_csv(self):
        tot = 0; rows = 0; per = collections.defaultdict(int)
        for r in csv.DictReader(open(RAW)):
            rows += 1; v = int(r["Sales"]); tot += v
            if r["Store"] in ("1", "262", "817") and r["Date"].startswith("2014-06"): per[r["Store"]] += v
        self.assertEqual(rows, C["raw"]["rows"]); self.assertEqual(tot, C["raw"]["total_sales"])
        mi = C["months"].index("2014-06")
        for sid, v in per.items(): self.assertEqual(C["stores"][int(sid) - 1]["s"][mi], v)

if __name__ == "__main__": unittest.main(verbosity=2)
