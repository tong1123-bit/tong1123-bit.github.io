from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from subprocess import run
import json, hashlib, datetime
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'; DATA.mkdir(exist_ok=True)
def fetch(year):
 params={'all':'true','player_type':'pitcher','pitchers_lookup[]':669302,'game_date_gt':f'{year}-03-01','game_date_lt':f'{year}-11-01','hfGT':'R|','group_by':'name','min_pitches':0,'min_results':0,'min_pas':0,'type':'details'}
 url='https://baseballsavant.mlb.com/statcast_search/csv?'+urlencode(params)
 path=DATA/f'gilbert_{year}_savant.csv'
 run(['curl','-fLsS','--retry','2','--max-time','120',url,'-o',str(path)],check=True)
 return {'year':year,'url':url,'file':path.name,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=5) as e: results=list(e.map(fetch,range(2021,2026)))
 (DATA/'gilbert_sources.json').write_text(json.dumps(results,indent=2),encoding='utf-8');print(json.dumps(results,indent=2))
