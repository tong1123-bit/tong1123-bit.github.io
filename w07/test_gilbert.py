from pathlib import Path
import unittest
import numpy as np
import pandas as pd
from analyze_gilbert import load, compare, summary, ROOT
class W07Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d,cls.audit=load(ROOT/'data')
    def test_audit(self):
        self.assertEqual([a['pitches'] for a in self.audit],[2125,3015,2922,3042,2156])
        self.assertEqual(len(self.d),13260)
        self.assertEqual(self.d.game_pk.nunique(),146)
    def test_target_raw(self):
        for year,pitch,n,s,w in [(2022,'CH',219,73,23),(2023,'FS',252,145,47),(2024,'FS',200,80,42),(2025,'FS',217,120,64)]:
            d=self.d[(self.d.game_year==year)&(self.d.pitch_type==pitch)&(self.d.stand=='L')]
            self.assertEqual(len(d),n)
            # Independent explicit counting of observed descriptions
            k=d.description.value_counts()
            self.assertEqual(sum(k.get(x,0) for x in ['swinging_strike','swinging_strike_blocked']),w)
            self.assertEqual(sum(k.get(x,0) for x in ['swinging_strike','swinging_strike_blocked','foul','foul_tip','hit_into_play']),s)
            self.assertAlmostEqual(summary(d)['whiff_pct'],100*w/s)
    def test_manual_standardization(self):
        r,c=compare(self.d,'stage',5,rep=200)
        support=c[c.included]
        for y in [2022,2023,2024,2025]:
            g=self.d[(self.d.game_year==y)&(self.d.pitch_type==('CH' if y==2022 else 'FS'))&(self.d.stand=='L')]
            pwhiff=pswing=rv=0
            for row in support.itertuples(index=False):
                h=g[g.stage==row.stage]
                pwhiff+=row.weight*h.whiff.mean();pswing+=row.weight*h.swing.mean();rv+=row.weight*h.rv.mean()
            for m,v in [('whiff_pct',100*pwhiff/pswing),('swstr_pct',100*pwhiff),('rv100',100*rv)]:
                self.assertAlmostEqual(r.loc[(r.year==y)&(r.metric==m),'estimate'].iloc[0],v)
    def test_reproducibility(self):
        a,_=compare(self.d,'count',5,rep=200);b,_=compare(self.d,'count',5,rep=200)
        pd.testing.assert_frame_equal(a,b)
if __name__=='__main__': unittest.main()
