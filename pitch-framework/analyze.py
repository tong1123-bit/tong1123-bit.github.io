"""Cross-pitcher Statcast analysis (M01–M05). Units: ft, mph, inches, percentage points."""
import argparse, hashlib, json, pathlib
import numpy as np
import pandas as pd
ROOT=pathlib.Path(__file__).resolve().parent
KEY=["pitcher","game_pk","at_bat_number","pitch_number"]
TRACK=["release_pos_x","release_pos_y","release_pos_z","vx0","vy0","vz0","ax","ay","az","plate_x","plate_z"]
REQ=KEY+["game_year","game_type","pitch_type","description","stand","p_throws","balls","strikes","release_speed","pfx_x","pfx_z"]+TRACK
FRONT=17/12  # coordinate origin at back point of plate; front edge 17 inches away
def clean(raw,pid,season):
    missing=set(REQ)-set(raw.columns)
    if missing: raise ValueError(f"Missing required fields: {sorted(missing)}")
    if raw.empty or set(raw.pitcher.dropna().astype(int))!={pid} or set(raw.game_year.dropna().astype(int))!={season} or set(raw.game_type.dropna())!={"R"}:
        raise ValueError("Unexpected player, season or game type")
    if raw[KEY].isna().any().any() or raw.duplicated(KEY).any():
        raise ValueError("Incomplete or duplicate pitch keys")
    auto=raw.description.fillna("").str.startswith("automatic_")
    unclassified=raw.pitch_type.isna() | raw.pitch_type.fillna("").astype(str).str.strip().eq("")
    valid=raw.loc[~(auto|unclassified)].copy()
    valid=valid.sort_values(KEY).reset_index(drop=True)
    valid["arm_pfx_in"]=12*valid.pfx_x*np.where(valid.p_throws.eq("R"),-1,1)
    valid["arm_release_in"]=12*valid.release_pos_x*np.where(valid.p_throws.eq("R"),-1,1)
    valid["vertical_pfx_in"]=12*valid.pfx_z
    return valid, {"raw":len(raw),"valid":len(valid),"automatic":int(auto.sum()),"unclassified_non_auto":int((unclassified&~auto).sum()),"games":int(valid.game_pk.nunique())}
def med(s):
    a=np.asarray(s,dtype=float);a=a[np.isfinite(a)]
    return float(np.median(a)) if len(a) else None
def pct(s):
    a=np.asarray(s,dtype=float);a=a[np.isfinite(a)]
    if len(a)==0: return [None,None,None]
    return np.quantile(a,[.25,.5,.75]).tolist()
def r(x,n=3):
    return round(float(x),n) if x is not None and np.isfinite(x) else None
def profile(d):
    out=[]
    for pt,g in d.groupby("pitch_type"):
        out.append(dict(pitch=str(pt),n=len(g),usage_pct=r(100*len(g)/len(d)),mph=r(med(g.release_speed)),arm_movement_in=r(med(g.arm_pfx_in)),vertical_movement_in=r(med(g.vertical_pfx_in)),arm_release_in=r(med(g.arm_release_in)),release_height_in=r(med(12*g.release_pos_z)),velocity_n=int(g.release_speed.notna().sum()),movement_n=int(g[["pfx_x","pfx_z"]].notna().all(axis=1).sum()),release_n=int(g[["release_pos_x","release_pos_z"]].notna().all(axis=1).sum())))
    return sorted(out,key=lambda x:-x["n"])
def adjacent(d):
    prev=d.shift(1)
    same=(d.pitcher.eq(prev.pitcher)&d.game_pk.eq(prev.game_pk)&d.at_bat_number.eq(prev.at_bat_number)&d.pitch_number.eq(prev.pitch_number+1))
    a=d.loc[same].copy(); b=prev.loc[same]
    a["prev_idx"]=a.index-1
    a["prev_type"]=b.pitch_type.values
    a["pair"]=a.prev_type+"→"+a.pitch_type
    a["unordered"]=["/".join(sorted((x,y))) for x,y in zip(a.prev_type,a.pitch_type)]
    a["velocity_diff"]=abs(a.release_speed.to_numpy()-b.release_speed.to_numpy())
    a["release_diff_in"]=12*np.hypot(a.release_pos_x.to_numpy()-b.release_pos_x.to_numpy(),a.release_pos_z.to_numpy()-b.release_pos_z.to_numpy())
    a["vertical_diff_in"]=12*abs(a.pfx_z.to_numpy()-b.pfx_z.to_numpy())
    return a
def overlap(d,p1,p2,min_count):
    vals=[]
    for _,g in d[d.pitch_type.isin([p1,p2])].groupby("game_pk"):
        h=[]
        for pt in (p1,p2):
            xy=g.loc[g.pitch_type.eq(pt),["release_pos_x","release_pos_z"]].dropna().to_numpy()
            if len(xy)<min_count:break
            bins=np.floor(xy*12/2).astype(int)  # fixed 2-inch grid
            keys,counts=np.unique(bins,axis=0,return_counts=True)
            h.append({tuple(k):v/len(xy) for k,v in zip(keys,counts)})
        if len(h)==2: vals.append(sum(min(v,h[1].get(k,0)) for k,v in h[0].items()))
    return {"overlap_games":len(vals),"overlap_pct":r(100*med(vals)) if vals else None}
def pairs_summary(d,a,min_overlap):
    out=[];cache={}
    for pair,g in a.groupby("pair"):
        p1,p2=pair.split("→")
        key=tuple(sorted((p1,p2)))
        if p1!=p2 and key not in cache:cache[key]=overlap(d,*key,min_overlap)
        out.append(dict(order=pair,n=len(g),velocity_diff_mph=r(med(g.velocity_diff)),release_gap_in=r(med(g.release_diff_in)),vertical_diff_in=r(med(g.vertical_diff_in)),**(cache[key] if p1!=p2 else {"overlap_games":None,"overlap_pct":None})))
    return sorted(out,key=lambda x:-x["n"])
def count_usage(d):
    pts=sorted(d.pitch_type.unique());out=[]
    for (stand,b,s),g in d[d.stand.isin(["L","R"]) & d.balls.between(0,3)&d.strikes.between(0,2)].groupby(["stand","balls","strikes"]):
        ct=g.pitch_type.value_counts()
        for pt in pts:
            n=int(ct.get(pt,0));out.append(dict(stand=stand,balls=int(b),strikes=int(s),pitch=pt,n=n,denom=len(g),usage_pct=r(100*n/len(g))))
    return out
def contrast_masks(d):
    same=d.stand.eq(d.p_throws);opp=d.stand.isin(["L","R"]) & ~same
    first=d.balls.eq(0)&d.strikes.eq(0);two=d.strikes.eq(2)
    full=d.balls.eq(3)&two;one_two=d.balls.eq(1)&two
    return {"two_strikes_minus_first":(two,first),"full_minus_1_2":(full,one_two),
            "opposite_minus_same_first":(opp&first,same&first),"opposite_minus_same_two_strikes":(opp&two,same&two)}
def contrasts(d,cfg,rng):
    games=np.sort(d.game_pk.unique());ng=len(games);out=[]
    if ng==0:return out
    draws=rng.integers(0,ng,size=(cfg["bootstrap_reps"],ng))
    for name,(m1,m0) in contrast_masks(d).items():
        for pitch in sorted(d.pitch_type.unique()):
            components=[]
            for mask in (m1,m0):
                sub=d.loc[mask]
                den=sub.groupby("game_pk").size().reindex(games,fill_value=0).to_numpy()
                num=sub[sub.pitch_type.eq(pitch)].groupby("game_pk").size().reindex(games,fill_value=0).to_numpy()
                components.append((num,den))
            (n1,d1),(n0,d0)=components
            N1,N0=int(d1.sum()),int(d0.sum())
            if min(N1,N0)<cfg["min_stratum"]:continue
            diff=100*(n1.sum()/N1-n0.sum()/N0)
            su1,su0=d1[draws].sum(axis=1),d0[draws].sum(axis=1)
            keep=(su1>0)&(su0>0)
            boot=100*(n1[draws].sum(axis=1)[keep]/su1[keep]-n0[draws].sum(axis=1)[keep]/su0[keep])
            lo,hi=np.quantile(boot,[.025,.975]) if len(boot) else (np.nan,np.nan)
            out.append(dict(contrast=name,pitch=pitch,denom_a=N1,denom_b=N0,delta_pp=r(diff),lo95_pp=r(lo),hi95_pp=r(hi),valid_bootstraps=len(boot)))
    return out
def solve_time(y,vy,ay):
    """Time relative to y=50ft; choose root close to t=0 (forward flight)."""
    delta=np.asarray(y)-50
    disc=vy*vy+2*ay*delta
    with np.errstate(invalid="ignore",divide="ignore"):
        return np.where((disc>=0)&(vy<0),2*delta/(vy-np.sqrt(np.maximum(disc,0))),np.nan)
def paths(d,planes,gate,plate_observation_y=FRONT):
    x,y,z,vx,vy,vz,ax,ay,az,px,pz=d[TRACK].to_numpy(float).T
    tr=solve_time(y,vy,ay);x0=x-vx*tr-.5*ax*tr**2;z0=z-vz*tr-.5*az*tr**2
    ps=[]
    for dist in planes:
        target=FRONT+dist;t=solve_time(target,vy,ay)
        xx=x0+vx*t+.5*ax*t**2;zz=z0+vz*t+.5*az*t**2
        ps.append(np.where((target<=y)[:,None],np.column_stack([xx,zz]),np.nan))
    arr=np.stack(ps,axis=1)*12
    # Validate against the season-specific observed plate plane; report all spatial gaps at the common front-based planes.
    obs_t=solve_time(plate_observation_y,vy,ay)
    obs_x=x0+vx*obs_t+.5*ax*obs_t**2;obs_z=z0+vz*obs_t+.5*az*obs_t**2
    residual=12*np.hypot(obs_x-px,obs_z-pz)
    valid=np.isfinite(arr).all(axis=(1,2))&np.isfinite(residual)&(residual<=gate)
    return arr,valid,residual
def choose_pair(all_pairs,override,min_n):
    if override:return "/".join(sorted(override))
    counts=[]
    for a in all_pairs:
        counts.append(a[a.prev_type.ne(a.pitch_type)].unordered.value_counts().rename(str(len(counts))))
    ct=pd.concat(counts,axis=1).fillna(0)
    pool=ct[ct.min(axis=1)>=min_n]
    return str(pool.sum(axis=1).idxmax()) if len(pool) else None
def bootstrap_growth(growth,games,rep,rng):
    unique=np.unique(games);groups=[growth[games==g] for g in unique]
    if len(groups)<2:return [None,None]
    v=np.empty(rep)
    for j,draw in enumerate(rng.integers(0,len(groups),size=(rep,len(groups)))):
        v[j]=np.median(np.concatenate([groups[i] for i in draw]))
    return [r(x) for x in np.quantile(v,[.025,.975])]
def trajectory(d,a,target,cfg,rng,plate_observation_y=FRONT):
    planes=cfg["planes_ft_before_plate"]
    arr,valid,residual=paths(d,planes,cfg["max_plate_residual_in"],plate_observation_y)
    qa=dict(tracking_qualified=int(valid.sum()),residual_median_in=r(med(residual),4))
    if target is None:return qa,[]
    q=a[a.unordered.eq(target)].copy()
    q["qualified"]=valid[q.index.to_numpy()]&valid[q.prev_idx.to_numpy(dtype=int)]
    out=[]
    for order,g0 in q.groupby("pair"):
        g=g0[g0.qualified]
        if not len(g):continue
        dist=np.linalg.norm(arr[g.index]-arr[g.prev_idx.to_numpy(dtype=int)],axis=2)
        growth=dist[:,planes.index(0)]-dist[:,planes.index(25)]
        qtiles={str(p):[r(x) for x in pct(dist[:,i])] for i,p in enumerate(planes)}
        out.append(dict(order=order,eligible=len(g0),n=len(g),games=int(g.game_pk.nunique()),planes=qtiles,
                        growth_median_in=r(med(growth)),growth_positive_n=int((growth>0).sum()),
                        growth_lo95_in=None,
                        growth_hi95_in=None))
        # Reuse one draw, not separate lower/upper draws.
        lo,hi=bootstrap_growth(growth,g.game_pk.to_numpy(),cfg["bootstrap_reps"],rng)
        out[-1]["growth_lo95_in"],out[-1]["growth_hi95_in"]=lo,hi
    return qa,out
def run(config,data,out,retrieved_on):
    c=json.loads(config.read_text());rng=np.random.default_rng(c["seed"]);all_cases=[]
    for p in c["pitchers"]:
        seasons=[];tables=[];adj=[]
        for y in c["seasons"]:
            f=data/f"{p['key']}-{y}.csv"
            if not f.is_file():raise FileNotFoundError(f)
            raw=pd.read_csv(f,low_memory=False);d,qa=clean(raw,p["id"],y)
            a=adjacent(d);qa["adjacent_pairs"]=len(a)
            qa["sha256"]=hashlib.sha256(f.read_bytes()).hexdigest()
            tables.append(d);adj.append(a);seasons.append(dict(year=y,qa=qa))
        target=choose_pair(adj,p.get("target_pair"),c["min_pair_per_season"])
        for s,d,a in zip(seasons,tables,adj):
            s.update(profile=profile(d),pairs=pairs_summary(d,a,c["min_overlap_per_type_per_game"]),counts=count_usage(d),contrasts=contrasts(d,c,rng))
            qa,curves=trajectory(d,a,target,c,rng);s["qa"].update(qa);s["trajectory"]=curves
            print(p["name"],s["year"],s["qa"]["valid"],"pitches",s["qa"]["tracking_qualified"],"qualified; target",target,"pairs",sum(x["n"] for x in curves),flush=True)
        all_cases.append(dict(**p,target_pair_selected=target,selection_rule="pre-specified reference" if p.get("target_pair") else "highest combined adjacent-pair frequency with minimum support in each season",seasons=seasons))
    result=dict(schema_version=1,source="MLB Baseball Savant Statcast CSV",retrieved_utc=retrieved_on,config=c,cases=all_cases)
    out.mkdir(parents=True,exist_ok=True)
    (out/"cohort-results.json").write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n")
    # Each exported CSV contains explicit pitcher and season keys.
    for name in ["profile","pairs","counts","contrasts"]:
        rows=[dict(pitcher_id=p["id"],pitcher=p["name"],season=s["year"],**row) for p in all_cases for s in p["seasons"] for row in s[name]]
        pd.DataFrame(rows).to_csv(out/f"m_{name}.csv",index=False)
    trajectories=[dict(pitcher=p["name"],id=p["id"],season=s["year"],order=row["order"],eligible=row["eligible"],n=row["n"],games=row["games"],growth_median_in=row["growth_median_in"],growth_positive_n=row["growth_positive_n"],growth_lo95_in=row["growth_lo95_in"],growth_hi95_in=row["growth_hi95_in"],plane_ft=int(plane),q25_in=q[0],median_in=q[1],q75_in=q[2]) for p in all_cases for s in p["seasons"] for row in s["trajectory"] for plane,q in row["planes"].items()]
    pd.DataFrame(trajectories).to_csv(out/"m_trajectory.csv",index=False)
    summary=[dict(pitcher=p["name"],id=p["id"],season=s["year"],target=p["target_pair_selected"],**s["qa"]) for p in all_cases for s in p["seasons"]]
    pd.DataFrame(summary).to_csv(out/"qa.csv",index=False)
    print("Wrote",out,flush=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--config",type=pathlib.Path,default=ROOT/"cohort.json");ap.add_argument("--data",type=pathlib.Path,default=ROOT/"raw");ap.add_argument("--out",type=pathlib.Path,default=ROOT/"results")
    ap.add_argument("--retrieved-on",required=True,help="UTC date when source CSVs were downloaded (YYYY-MM-DD)")
    a=ap.parse_args();run(a.config,a.data,a.out,a.retrieved_on)
if __name__=="__main__":main()
