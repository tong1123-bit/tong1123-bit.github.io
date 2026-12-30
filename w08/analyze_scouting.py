"""W08 retrospective temporal holdout scouting. Run from archive root."""
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd

SWING={'swinging_strike','swinging_strike_blocked','foul','foul_tip','hit_into_play'}
MISS={'swinging_strike','swinging_strike_blocked'}
TAKE={'ball','blocked_ball','called_strike'}
BALL={'ball','blocked_ball'}

def clean(path, year):
    d=pd.read_csv(path, low_memory=False)
    assert d.pitcher.eq(669302).all() and d.game_type.eq('R').all()
    assert pd.to_datetime(d.game_date).dt.year.eq(year).all()
    assert not d.duplicated(['game_pk','at_bat_number','pitch_number']).any()
    g=d.loc[d.pitch_type.notna() & d.stand.isin(['L','R']) & d.balls.between(0,3) & d.strikes.between(0,2) & ~d.description.str.startswith('automatic',na=False)].copy()
    g['first']=g.balls.eq(0)&g.strikes.eq(0)
    g['ahead']=g.balls.gt(g.strikes)&g.strikes.lt(2)
    g['two']=g.strikes.eq(2)
    g['low']=g.plate_z.lt(g.sz_bot-.25)
    return d,g

def compute(data, output):
    output.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(20261230)
    rows=[]; audit=[]; mix=[]; clips=[]
    for y in [2025,2026]:
        raw,d=clean(data/f'gilbert_{y}_savant.csv',y)
        games=np.sort(d.game_pk.unique())
        weights=rng.multinomial(len(games),np.full(len(games),1/len(games)),size=5000)
        def rate(den,num):
            n=int(den.sum()); k=int((den&num).sum())
            tab=pd.DataFrame({'den':den.astype(int),'num':(den&num).astype(int),'game_pk':d.game_pk}).groupby('game_pk').sum().reindex(games,fill_value=0)
            dn=weights@tab.den.to_numpy(); nm=weights@tab.num.to_numpy()
            b=np.divide(nm,dn,out=np.full(dn.shape,np.nan,dtype=float),where=dn>0)
            return k,n,k/n if n else np.nan,*np.nanquantile(b,[.025,.975]),b
        def row(rule, side, metric, den, num, threshold, min_n, extra=True):
            k,n,p,lo,hi,b=rate(den,num)
            rows.append(dict(year=y,rule=rule,side=side,metric=metric,k=k,n=n,rate=p,ci_low=lo,ci_high=hi,threshold=threshold,min_n=min_n,pass_rule=bool(n>=min_n and p>=threshold and extra)))
            return p,b,n
        audit.append(dict(year=y,raw_rows=len(raw),valid_pitches=len(d),excluded=len(raw)-len(d),games=len(games),start=d.game_date.min(),end=d.game_date.max()))
        for side in ['L','R']:
            s=d.stand.eq(side)
            for stage,mask in [('0-0',d['first']),('ahead_lt2',d.ahead),('two_strikes',d.two),('lt2',~d.two)]:
                cnt=d.loc[s&mask,'pitch_type'].value_counts()
                for pt,k in cnt.items(): mix.append(dict(year=y,side=side,stage=stage,pitch_type=pt,k=int(k),n=int(cnt.sum()),share=k/cnt.sum()))
            row('R1',side,'FF+SL 0-0',s&d['first'],d.pitch_type.isin(['FF','SL']),.8,30)
            ct=d.loc[s&d.ahead,'pitch_type'].value_counts()
            row('R2',side,'SL ahead <2 strikes',s&d.ahead,d.pitch_type.eq('SL'),.4,30,ct.index[0]=='SL' and (len(ct)<2 or ct.iloc[0]>ct.iloc[1]))
            p1,b1,n1=row('R3',side,'FS two strikes',s&d.two,d.pitch_type.eq('FS'),.3,30)
            p0,b0,n0=row('R3_context',side,'FS <2 strikes',s&~d.two,d.pitch_type.eq('FS'),0,30)
            lo,hi=np.nanquantile(b1-b0,[.025,.975])
            rows.append(dict(year=y,rule='R3',side=side,metric='FS difference: two minus <2',k=np.nan,n=min(n1,n0),rate=p1-p0,ci_low=lo,ci_high=hi,threshold=.2,min_n=30,pass_rule=bool(min(n1,n0)>=30 and p1-p0>=.2)))
        low=d.two & d.pitch_type.eq('FS') & d.low
        row('R4','All','Low FS: ball among takes',low&d.description.isin(TAKE),d.description.isin(BALL),.9,20)
        row('R4','All','Low FS: whiff among swings',low&d.description.isin(SWING),d.description.isin(MISS),.45,20)
        if y==2026:
            for side in ['L','R']:
                s=d.stand.eq(side)
                for name,m in [('first_FF',d['first']&d.pitch_type.eq('FF')),('first_SL',d['first']&d.pitch_type.eq('SL')),('ahead_SL',d.ahead&d.pitch_type.eq('SL')),('low_FS_taken_ball',low&d.description.isin(BALL)),('low_FS_whiff',low&d.description.isin(MISS))]:
                    a=d.loc[s&m].sort_values(['game_date','game_pk','at_bat_number','pitch_number']).head(1).copy()
                    a['case']=name; clips.append(a)
    r=pd.DataFrame(rows)
    r.to_csv(output/'rule_metrics.csv',index=False)
    pd.DataFrame(mix).to_csv(output/'pitch_mix.csv',index=False)
    pd.DataFrame(audit).to_csv(output/'data_audit.csv',index=False)
    tested=r[r.rule.ne('R3_context')].groupby(['rule','side']).pass_rule.all().rename('both_years_pass').reset_index()
    tested.to_csv(output/'rule_validation.csv',index=False)
    c=pd.concat(clips)
    c['gamefeed_url']='https://baseballsavant.mlb.com/gamefeed?gamePk='+c.game_pk.astype(str)
    c[['case','stand','game_date','home_team','away_team','game_pk','at_bat_number','pitch_number','batter','balls','strikes','pitch_type','release_speed','plate_z','sz_bot','description','gamefeed_url']].to_csv(output/'video_review_queue.csv',index=False)
    print(r[['year','rule','side','metric','k','n','rate','ci_low','ci_high','pass_rule']].to_string(index=False))
    print(tested.to_string(index=False))
    print(pd.DataFrame(audit).to_string(index=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=Path('data'));p.add_argument('--output',type=Path,default=Path('output_w08'))
    a=p.parse_args();compute(a.data,a.output)
