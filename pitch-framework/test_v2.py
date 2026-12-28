import json,pathlib,unittest,numpy as np,pandas as pd
from analyze import paths,FRONT,TRACK
from analyze_v2 import choose_multi
R=pathlib.Path(__file__).resolve().parent/'results-v2'
class ExpandedTests(unittest.TestCase):
 def test_multiseason_candidate(self):
  def make(a,b):return pd.DataFrame({'prev_type':['A']*a+['B']*b,'pitch_type':['C']*(a+b),'unordered':['A/C']*a+['B/C']*b})
  self.assertEqual(choose_multi([make(100,50),make(10,45),make(5,0)],40,2),'B/C')
 def test_midpoint_observation_preserves_report_plane(self):
  # Straight synthetic path with a z slope; plate observation is evaluated at midpoint.
  data=dict(release_pos_x=0,release_pos_y=55,release_pos_z=6,vx0=0,vy0=-130,vz0=-10,ax=0,ay=0,az=0,plate_x=0,plate_z=6+(-10)*(55-FRONT/2)/130)
  d=pd.DataFrame([data]);arr,valid,resid=paths(d,[50,25,0],.25,plate_observation_y=FRONT/2)
  self.assertTrue(valid[0]);self.assertLess(resid[0],1e-9)
  self.assertAlmostEqual(arr[0,-1,1],12*(6-10*(55-FRONT)/130))
 def test_snapshot(self):
  idx=json.loads((R/'cohort-index.json').read_text());self.assertEqual(idx['case_count'],20)
  self.assertEqual(idx['year_range'],[2022,2023,2024,2025,2026])
  self.assertEqual(idx['observed_pitcher_seasons'],93)
  total=0;pairs=0
  for p in idx['cases']:
   case=json.loads((R/p['file']).read_text())
   self.assertEqual(set(s['year'] for s in case['seasons'])|set(case['missing_seasons']),set(idx['year_range']))
   for s in case['seasons']:
    y=s['year'];q=s['qa'];total+=q['valid'];pairs+=sum(t['n'] for t in s['trajectory'])
    self.assertEqual(sum(x['n'] for x in s['profile']),q['valid'])
    self.assertEqual(sum(x['n'] for x in s['pairs']),q['adjacent_pairs'])
    self.assertEqual(q['plate_observation_plane'],'midpoint' if y==2026 else 'front')
    if y==2026:self.assertGreater(q['tracking_qualified']/q['valid'],.9)
    for t in s['trajectory']:self.assertLessEqual(t['n'],t['eligible'])
   if p['key']=='cole':self.assertEqual(sum(t['n'] for s in case['seasons'] if s['year'] in [2022,2023] for t in s['trajectory']),596)
  self.assertEqual(total,idx['total_pitches']);self.assertEqual(pairs,idx['total_qualified_pairs'])
if __name__=='__main__':unittest.main()
