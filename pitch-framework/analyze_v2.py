"""Expanded cohort snapshot with per-player results and dynamically generated index."""
import argparse,hashlib,json,pathlib
import numpy as np
import pandas as pd
from analyze import FRONT,clean,profile,adjacent,pairs_summary,count_usage,contrasts,trajectory
ROOT=pathlib.Path(__file__).resolve().parent
V1_TARGETS={'cole':'FF/KC','wheeler':'FC/FF','webb':'CH/SI','fried':'CU/FF','rogers':'SI/SL'}
def choose_multi(all_pairs,min_n,min_seasons):
    counts=[]
    for a in all_pairs:counts.append(a[a.prev_type.ne(a.pitch_type)].unordered.value_counts())
    if not counts:return None
    ct=pd.concat(counts,axis=1).fillna(0)
    # At least two observed seasons with a meaningful count; missing seasons are not zero-pitch evidence.
    eligible=ct[(ct.ge(min_n).sum(axis=1)>=min_seasons)]
    return str(eligible.sum(axis=1).sort_values(ascending=False,kind='stable').index[0]) if len(eligible) else None
def proven_range(data,p,cfg):
    """For a missing per-year file require a successful range export covering it."""
    candidates=list(data.glob(f"{p['key']}-*-*-range.csv"))
    observed=set();ranges=[];verified=[]
    for f in candidates:
        start,end=map(int,f.stem.split('-')[-3:-1])
        cols=['pitcher','game_year','game_type','game_pk','at_bat_number','pitch_number']
        raw=pd.read_csv(f,usecols=cols)
        if raw.empty or set(raw.pitcher)!={p['id']} or set(raw.game_type)!={'R'} or not raw.game_year.between(start,end).all():
            raise ValueError(f'Bad range source {f}')
        if raw.duplicated(cols[::1]).any():raise ValueError(f'Duplicate range source {f}')
        years=set(map(int,raw.game_year.unique()))
        observed|=years
        ranges+=list(range(start,end+1))
        verified.append(dict(source=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),observed_seasons=sorted(years),rows=len(raw)))
    missed=[]
    for y in cfg['seasons']:
        if not (data/f"{p['key']}-{y}.csv").exists():
            if y not in ranges or y in observed:raise FileNotFoundError(f'Unverified missing season {p["key"]} {y}')
            missed.append(y)
    return missed,verified
def analyze_v2(config,data,out,retrieved_on):
    cfg=json.loads(config.read_text());out.mkdir(parents=True,exist_ok=True);(out/'cases').mkdir(exist_ok=True)
    all_cases=[];qa_rows=[]
    for p in cfg['pitchers']:
        # Per-pitcher deterministic seed allows the cohort to grow without changing other intervals.
        rng=np.random.default_rng(cfg['seed']+p['id'])
        missing,sources=proven_range(data,p,cfg)
        data_tables=[];pairs=[];seasons=[]
        for year in cfg['seasons']:
            if year in missing:continue
            f=data/f"{p['key']}-{year}.csv"
            raw=pd.read_csv(f,low_memory=False);d,qa=clean(raw,p['id'],year)
            if set(d.p_throws.dropna())!={p['hand']}:
                raise ValueError(f'Pitching hand mismatch: {p["name"]} {year}')
            adj=adjacent(d);qa['adjacent_pairs']=len(adj);qa['sha256']=hashlib.sha256(f.read_bytes()).hexdigest()
            seasons.append(dict(year=year,qa=qa));data_tables.append(d);pairs.append(adj)
        target=V1_TARGETS.get(p['key']) or choose_multi(pairs,cfg['min_pair_per_season'],cfg['min_supported_seasons'])
        rule='Frozen V1 candidate' if p['key'] in V1_TARGETS else 'Highest aggregate frequency among distinct adjacent pairs with >=40 observations in >=2 seasons'
        for s,d,a in zip(seasons,data_tables,pairs):
            s.update(profile=profile(d),pairs=pairs_summary(d,a,cfg['min_overlap_per_type_per_game']),counts=count_usage(d),contrasts=contrasts(d,cfg,rng))
            obs_y=FRONT/2 if s['year']>=2026 else FRONT
            qual,t=trajectory(d,a,target,cfg,rng,plate_observation_y=obs_y)
            qual['plate_observation_plane']='midpoint' if s['year']>=2026 else 'front'
            s['qa'].update(qual);s['trajectory']=t
            qa_rows.append(dict(pitcher=p['name'],id=p['id'],season=s['year'],status='observed',target=target,**s['qa']))
            print(p['name'],s['year'],s['qa']['valid'],'valid pitches;',sum(x['n'] for x in t),'qualified target pairs',flush=True)
        for y in missing:qa_rows.append(dict(pitcher=p['name'],id=p['id'],season=y,status='no recorded pitching rows',target=target))
        case=dict(**p,target_pair_selected=target,selection_rule=rule,missing_seasons=missing,sources=sources,seasons=seasons)
        (out/'cases'/f"{p['key']}.json").write_text(json.dumps(case,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
        all_cases.append(case)
    # Split player JSON for fast lazy loading on the web. Index has only summary metrics and paths.
    index_cases=[]
    for p in all_cases:
        ss=[]
        for s in p['seasons']:
            t=s['trajectory']
            ss.append(dict(year=s['year'],valid=s['qa']['valid'],games=s['qa']['games'],qualified_pairs=sum(x['n'] for x in t),target_pair=p['target_pair_selected'],
                plate_gaps=[dict(order=x['order'],median_in=x['planes']['0'][1]) for x in t]))
        index_cases.append(dict(key=p['key'],id=p['id'],name=p['name'],hand=p['hand'],role=p['role'],target_pair=p['target_pair_selected'],missing_seasons=p['missing_seasons'],file=f"cases/{p['key']}.json",seasons=ss,total_pitches=sum(x['valid'] for x in ss),qualified_pairs=sum(x['qualified_pairs'] for x in ss)))
    index=dict(schema_version=2,source='MLB Baseball Savant Statcast CSV',retrieved_utc=retrieved_on,year_range=cfg['seasons'],case_count=len(index_cases),total_pitches=sum(p['total_pitches'] for p in index_cases),total_qualified_pairs=sum(p['qualified_pairs'] for p in index_cases),observed_pitcher_seasons=sum(len(p['seasons']) for p in index_cases),cases=index_cases)
    (out/'cohort-index.json').write_text(json.dumps(index,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
    pd.DataFrame(qa_rows).sort_values(['pitcher','season']).to_csv(out/'qa.csv',index=False)
    rows=[]
    for p in all_cases:
        for s in p['seasons']:
            for t in s['trajectory']:
                for plane,q in t['planes'].items():
                    rows.append(dict(pitcher=p['name'],id=p['id'],season=s['year'],order=t['order'],eligible=t['eligible'],n=t['n'],games=t['games'],growth_median_in=t['growth_median_in'],growth_positive_n=t['growth_positive_n'],growth_lo95_in=t['growth_lo95_in'],growth_hi95_in=t['growth_hi95_in'],plane_ft=int(plane),q25_in=q[0],median_in=q[1],q75_in=q[2]))
    pd.DataFrame(rows).to_csv(out/'m_trajectory.csv',index=False)
    for n in ['profile','pairs','counts','contrasts']:
        rows=[dict(pitcher_id=p['id'],pitcher=p['name'],season=s['year'],**r) for p in all_cases for s in p['seasons'] for r in s[n]]
        pd.DataFrame(rows).to_csv(out/f'm_{n}.csv',index=False)
    print(json.dumps({k:v for k,v in index.items() if k!='cases'}),flush=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--config',type=pathlib.Path,default=ROOT/'cohort-v2.json');ap.add_argument('--data',type=pathlib.Path,default=ROOT/'raw');ap.add_argument('--out',type=pathlib.Path,default=ROOT/'results-v2');ap.add_argument('--retrieved-on',required=True)
    a=ap.parse_args();analyze_v2(a.config,a.data,a.out,a.retrieved_on)
if __name__=='__main__':main()
