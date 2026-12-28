"""Download public Statcast detail CSVs by pitcher over the configured range; split by season."""
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,urllib.parse,urllib.request
import pandas as pd
ROOT=Path(__file__).resolve().parent
def fetch(p,seasons,out):
    year0,year1=min(seasons),max(seasons)
    name,pid=p['key'],p['id']
    f=out/f'{name}-{year0}-{year1}-range.csv'
    if not f.exists():
        q=urllib.parse.urlencode({'all':'true','type':'details','player_type':'pitcher','game_date_gt':f'{year0}-01-01','game_date_lt':f'{year1}-12-31','hfGT':'R|','pitchers_lookup[]':pid})
        with urllib.request.urlopen('https://baseballsavant.mlb.com/statcast_search/csv?'+q,timeout=180) as r: data=r.read()
        if b'pitch_type' not in data[:4096]:raise ValueError(f'Unexpected response: {name}')
        tmp=f.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(f)
    d=pd.read_csv(f,low_memory=False)
    if d.empty or set(d.pitcher)!={pid} or set(d.game_type)!={'R'} or not d.game_year.between(year0,year1).all():
        raise ValueError(f'Invalid/empty source: {name}')
    if d.duplicated(['pitcher','game_pk','at_bat_number','pitch_number']).any():
        raise ValueError(f'Duplicate source pitches: {name}')
    counts={}
    for y,g in d.groupby('game_year'):
        if int(y) in seasons:
            dest=out/f'{name}-{y}.csv';g.to_csv(dest,index=False);counts[int(y)]=len(g)
    return {'key':name,'source_file':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'source_rows':len(d),'observed_seasons':counts}
def main():
    a=argparse.ArgumentParser();a.add_argument('--config',type=Path,default=ROOT/'cohort-v2.json');a.add_argument('--out',type=Path,default=ROOT/'raw');a.add_argument('--workers',type=int,default=3);args=a.parse_args()
    c=json.loads(args.config.read_text());args.out.mkdir(parents=True,exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as e:
        rows=list(e.map(lambda p:fetch(p,c['seasons'],args.out),c['pitchers']))
    (args.out/'download-manifest.json').write_text(json.dumps(rows,indent=2)+'\n')
    for row in rows:print(row['key'],row['source_rows'],row['observed_seasons'],flush=True)
if __name__=='__main__':main()
