"""W07: descriptive, game-clustered, count-standardized case study (not causal)."""
from pathlib import Path
import argparse, hashlib, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
SWING={'swinging_strike','swinging_strike_blocked','foul','foul_tip','hit_into_play'}
MISS={'swinging_strike','swinging_strike_blocked'}
KEY=['game_pk','at_bat_number','pitch_number']
YEARS=[2022,2023,2024,2025]
def load(data):
    src=json.loads((data/'gilbert_sources.json').read_text())
    frames=[]; audit=[]
    for x in src:
        p=data/x['file']; assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256']
        a=pd.read_csv(p,low_memory=False)
        assert a.pitcher.eq(669302).all() and a.game_type.eq('R').all() and a.game_year.eq(x['year']).all()
        assert not a.duplicated(KEY).any()
        no=a.description.isin(['automatic_ball','automatic_strike'])
        d=a.loc[~no].copy()
        assert d.pitch_type.notna().all() and d.release_speed.notna().all()
        assert d.stand.isin(['L','R']).all() and d.balls.between(0,3).all() and d.strikes.between(0,2).all()
        assert d.delta_run_exp.notna().all() and d.delta_pitcher_run_exp.notna().all()
        assert np.allclose(d.delta_run_exp,-d.delta_pitcher_run_exp)
        audit.append(dict(year=x['year'],raw=len(a),automatic=int(no.sum()),pitches=len(d),games=d.game_pk.nunique(),min_date=d.game_date.min(),max_date=d.game_date.max(),sha256=x['sha256']))
        frames.append(d)
    d=pd.concat(frames,ignore_index=True)
    d['swing']=d.description.isin(SWING).astype(int)
    d['whiff']=d.description.isin(MISS).astype(int)
    d['bbe']=d.description.eq('hit_into_play')
    d['bbe_ev']=d.bbe & d.launch_speed.notna()
    d['hard']=d.bbe_ev & d.launch_speed.ge(95)
    d['rv']=d.delta_pitcher_run_exp
    d['hbreak']=12*d.pfx_x
    d['vbreak']=12*d.pfx_z
    d['count']=d.balls.astype(str)+'-'+d.strikes.astype(str)
    d['stage']=np.where(d.strikes.eq(2),'2 strikes',np.where(d.strikes.eq(1),'1 strike','0 strikes'))
    return d,audit

def summary(g):
    n=len(g); sw=g.swing.sum(); wh=g.whiff.sum(); b=g.bbe.sum(); ev=g.bbe_ev.sum()
    return pd.Series(dict(n=n,games=g.game_pk.nunique(),swings=sw,whiffs=wh,whiff_pct=100*wh/sw if sw else np.nan,swstr_pct=100*wh/n,swing_pct=100*sw/n,bbe=b,bbe_ev=ev,hard_hits=g.hard.sum(),hard_hit_pct=100*g.hard.sum()/ev if ev else np.nan,rv100=100*g.rv.mean(),velocity=g.release_speed.mean(),hbreak=g.hbreak.mean(),vbreak=g.vbreak.mean(),spin=g.release_spin_rate.mean(),extension=g.release_extension.mean(),xwobacon=g.loc[g.bbe,'estimated_woba_using_speedangle'].mean(),xwobacon_n=g.loc[g.bbe,'estimated_woba_using_speedangle'].notna().sum()))

def summarize(d,keys):
    return d.groupby(keys,dropna=False,sort=True).apply(summary,include_groups=False).reset_index()

def prep(g, key, levels):
    # game-by-stratum sufficient statistics for cluster resampling
    dat=g.assign(n=1).groupby(['game_pk',key])[['n','swing','whiff','rv']].sum()
    idx=pd.MultiIndex.from_product([sorted(g.game_pk.unique()),levels],names=['game_pk',key])
    return dat.reindex(idx,fill_value=0).to_numpy().reshape(-1,len(levels),4)

def metric(s,w):
    with np.errstate(divide='ignore',invalid='ignore'):
        rate=s[...,1:]/s[...,:1]
        v=(rate*w[...,None]).sum(axis=-2)
        return np.stack([100*v[...,1]/v[...,0],100*v[...,1],100*v[...,2]],axis=-1)

def compare(d,key,min_n,seed=723,rep=5000):
    cohorts={y:d[(d.game_year==y)&(d.pitch_type==('CH' if y==2022 else 'FS'))&(d.stand=='L')] for y in YEARS}
    counts=pd.concat({y:g[key].value_counts() for y,g in cohorts.items()},axis=1).fillna(0).astype(int).sort_index()
    keep=counts.index[(counts>=min_n).all(axis=1)].tolist()
    assert len(keep)>0
    w=counts.loc[keep,2022].to_numpy(float);w/=w.sum()
    counts['included']=counts.index.isin(keep);counts['weight']=pd.Series(w,index=keep).reindex(counts.index,fill_value=0)
    rng=np.random.default_rng(seed)
    obs={};boots={};n_in={};gs={}
    for y,g in cohorts.items():
        a=prep(g,key,keep); obs[y]=metric(a.sum(axis=0),w)
        ix=rng.integers(0,len(a),size=(rep,len(a)))
        b=a[ix].sum(axis=1)
        boots[y]=metric(b,w)
        n_in[y]=int(g[key].isin(keep).sum());gs[y]=g.game_pk.nunique()
    r=[]
    for y in YEARS:
        for i,name in enumerate(['whiff_pct','swstr_pct','rv100']):
            delta=boots[y][:,i]-boots[2022][:,i]
            good=delta[np.isfinite(delta)]
            q=np.quantile(good,[.025,.975]) if len(good) else [np.nan,np.nan]
            r.append(dict(year=y,pitch='CH' if y==2022 else 'FS',metric=name,estimate=obs[y][i],difference=obs[y][i]-obs[2022][i],lo=q[0],hi=q[1],bootstrap_valid=len(good),total=len(cohorts[y]),included=n_in[y],coverage=n_in[y]/len(cohorts[y]),games=gs[y],strata=len(keep)))
    return pd.DataFrame(r),counts.reset_index().rename(columns={'index':key})

def main(data,out):
    out.mkdir(parents=True,exist_ok=True)
    d,audit=load(data)
    pd.DataFrame(audit).to_csv(out/'data_audit.csv',index=False)
    all_y=summarize(d,['game_year','pitch_type'])
    all_y['usage_pct']=100*all_y.n/all_y.game_year.map(d.groupby('game_year').size())
    all_y.to_csv(out/'pitch_year.csv',index=False)
    side=summarize(d,['game_year','pitch_type','stand'])
    side['usage_pct']=100*side.n/[len(d[(d.game_year==y)&(d.stand==s)]) for y,s in zip(side.game_year,side.stand)]
    side.to_csv(out/'pitch_year_side.csv',index=False)
    s=d[(d.pitch_type=='SL')&d.game_year.isin([2021,2022])].copy()
    s['phase']=np.where(s.game_date>=s.game_year.map({2021:'2021-08-01',2022:'2022-09-01'}),'late','early')
    summarize(s,['game_year','phase']).to_csv(out/'slider_replication.csv',index=False)
    r,c=compare(d,'stage',5)
    r.to_csv(out/'standardized_strike_count.csv',index=False);c.to_csv(out/'strike_strata.csv',index=False)
    r2,c2=compare(d,'count',5)
    r2.to_csv(out/'standardized_exact_count.csv',index=False);c2.to_csv(out/'exact_strata.csv',index=False)
    target=side[(side.stand=='L')&(((side.game_year==2022)&(side.pitch_type=='CH'))|((side.game_year>=2023)&(side.pitch_type=='FS')))].sort_values('game_year')
    labels=['2022 CH','2023 FS','2024 FS','2025 FS']
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    colors=['#94a3b8','#0e7490','#0e7490','#0e7490']
    ax=axes[0,0]; ax.bar(labels,target.usage_pct,color=colors);ax.set(title='Usage vs left-handed batters',ylabel='% of all pitches to LHB')
    for a in ax.patches: ax.text(a.get_x()+a.get_width()/2,a.get_height(),f'{a.get_height():.1f}%',ha='center',va='bottom')
    ax=axes[0,1]; ax.bar(labels,target.vbreak,color=colors);ax.axhline(0,color='black',lw=.7);ax.set(title='Vertical movement (gravity excluded)',ylabel='inches')
    for m,ax,title in [('whiff_pct',axes[1,0],'Whiff rate difference'),('rv100',axes[1,1],'Pitcher run value difference')]:
        g=r[(r.metric==m)&(r.year>2022)]
        ax.errorbar(g.year,g.difference,yerr=[g.difference-g.lo,g.hi-g.difference],fmt='o',color='#0e7490',capsize=5)
        ax.set_xticks([2023,2024,2025]);ax.axhline(0,ls='--',color='gray');ax.set(title=title+' vs 2022 CH',ylabel='percentage points' if m=='whiff_pct' else 'runs / 100 pitches')
    for ax in axes.flat: ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Logan Gilbert | Offspeed redesign, 2022–2025\nBottom: strike-count-standardized contrasts; game-cluster 95% intervals',fontsize=14)
    fig.savefig(out/'gilbert_changeup_splitter.png',dpi=160);plt.close(fig)
    print(pd.DataFrame(audit).to_string(index=False))
    print(target[['game_year','pitch_type','n','usage_pct','swings','whiffs','whiff_pct','swstr_pct','bbe_ev','hard_hit_pct','rv100','velocity','hbreak','vbreak']].round(2).to_string(index=False))
    print('standardized:');print(r.round(3).to_string(index=False));print('exact sensitivity');print(r2.round(3).to_string(index=False))
    print('slider');print(pd.read_csv(out/'slider_replication.csv').round(3).to_string(index=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=ROOT/'data');p.add_argument('--out',type=Path,default=ROOT/'output_w07');a=p.parse_args();main(a.data,a.out)
