"""Run with python -m unittest discover -s pitch-framework -p 'test_*.py'."""
import json, pathlib, unittest
import numpy as np
import pandas as pd
from analyze import adjacent, clean, paths, solve_time, choose_pair, REQ
ROOT=pathlib.Path(__file__).resolve().parent
class FrameworkTests(unittest.TestCase):
    def test_time_solution(self):
        y=np.array([45.0,55.0]);vy=np.array([-130.,-130.]);ay=np.array([25.,25.])
        t=solve_time(y,vy,ay)
        np.testing.assert_allclose(50+vy*t+.5*ay*t*t,y)
        self.assertGreater(t[0],0);self.assertLess(t[1],0)
    def test_pair_boundaries(self):
        # Pitch 2 was excluded; 1 and 3 cannot form a pair.
        rows=[]
        for game,pa,pn,pt in [(1,1,1,"FF"),(1,1,3,"SL"),(1,1,4,"FF"),(1,2,1,"CH"),(2,1,1,"FF")]:
            rows.append(dict(pitcher=9,game_pk=game,at_bat_number=pa,pitch_number=pn,pitch_type=pt,
                             release_speed=90,release_pos_x=-2,release_pos_z=6,pfx_z=1))
        result=adjacent(pd.DataFrame(rows))
        self.assertEqual(result.pair.tolist(),["SL→FF"])
        self.assertEqual(result.prev_idx.tolist(),[1])
    def test_candidate_requires_each_season(self):
        a=pd.DataFrame({"prev_type":["A"]*100+["B"]*45,"pitch_type":["C"]*145,"unordered":["A/C"]*100+["B/C"]*45})
        b=pd.DataFrame({"prev_type":["A"]*39+["B"]*41,"pitch_type":["C"]*80,"unordered":["A/C"]*39+["B/C"]*41})
        self.assertEqual(choose_pair([a,b],None,40),"B/C")
    def test_snapshot(self):
        d=json.loads((ROOT/"results/cohort-results.json").read_text())
        self.assertEqual(len(d["cases"]),5)
        c=d["cases"][0];a,b=c["seasons"]
        self.assertEqual([a["qa"]["valid"],b["qa"]["valid"]],[3274,3281])
        self.assertEqual(b["qa"]["adjacent_pairs"],2456)
        self.assertEqual(sum(t["n"] for s in c["seasons"] for t in s["trajectory"]),596)
        self.assertEqual(sum(t["growth_positive_n"] for s in c["seasons"] for t in s["trajectory"]),415)
        expected={(2022,"FF→KC"):(126,2.49,9.88,20.00),(2022,"KC→FF"):(159,2.70,10.18,19.61),(2023,"FF→KC"):(155,2.65,8.98,18.01),(2023,"KC→FF"):(156,2.56,8.88,20.04)}
        for s in c["seasons"]:
            for t in s["trajectory"]:
                n,*gaps=expected[(s["year"],t["order"])]
                self.assertEqual(t["n"],n)
                for ft,gap in zip([50,25,0],gaps):self.assertAlmostEqual(t["planes"][str(ft)][1],gap,places=2)
        for p in d["cases"]:
            for s in p["seasons"]:
                self.assertEqual(sum(x["n"] for x in s["profile"]),s["qa"]["valid"])
                self.assertEqual(sum(x["n"] for x in s["pairs"]),s["qa"]["adjacent_pairs"])
                self.assertTrue(all(t["n"]<=t["eligible"] for t in s["trajectory"]))
                self.assertAlmostEqual(sum(x["usage_pct"] for x in s["profile"]),100,places=1)
if __name__=="__main__":unittest.main()
