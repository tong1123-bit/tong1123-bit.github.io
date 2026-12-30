import unittest
from pathlib import Path
import tempfile
import pandas as pd
from analyze_scouting import clean,compute
class ScoutingTest(unittest.TestCase):
    def test_counts(self):
        for y, n, g in [(2025,2156,25),(2026,2983,32)]:
            _,d=clean(Path(f'data/gilbert_{y}_savant.csv'),y)
            self.assertEqual(len(d),n)
            self.assertEqual(d.game_pk.nunique(),g)
            self.assertFalse((d.ahead & d.two).any())
    def test_reproduction(self):
        with tempfile.TemporaryDirectory() as tmp:
            compute(Path('data'),Path(tmp))
            d=pd.read_csv(Path(tmp)/'rule_validation.csv')
            expected={('R1','L'):False,('R1','R'):True,('R2','L'):False,('R2','R'):False,('R3','L'):True,('R3','R'):True,('R4','All'):True}
            self.assertEqual(dict(zip(zip(d.rule,d.side),d.both_years_pass)),expected)
            r=pd.read_csv(Path(tmp)/'rule_metrics.csv')
            q=r[(r.year==2026)&(r.rule=='R4')]
            self.assertEqual(list(zip(q.k.astype(int),q.n)),[(131,131),(35,59)])
if __name__=='__main__':unittest.main()
