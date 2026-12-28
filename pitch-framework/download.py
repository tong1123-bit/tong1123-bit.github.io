"""Download public regular-season Statcast CSVs; never fabricate missing data."""
import argparse, concurrent.futures, json, pathlib, urllib.parse, urllib.request, time
ROOT=pathlib.Path(__file__).resolve().parent
def url(pid,season):
    return "https://baseballsavant.mlb.com/statcast_search/csv?" + urllib.parse.urlencode({
        "all":"true","type":"details","player_type":"pitcher","game_date_gt":f"{season}-01-01",
        "game_date_lt":f"{season}-12-31","hfGT":"R|","pitchers_lookup[]":pid})
def get(p, y, dest):
    out=dest/f"{p['key']}-{y}.csv"
    u=url(p["id"],y)
    if out.exists():
        print(f"Using cached {out.name}",flush=True)
        return
    with urllib.request.urlopen(u,timeout=120) as r:
        data=r.read()
    if b"pitch_type" not in data[:4096] or len(data)<1000:
        raise ValueError(f"Unexpected response for {p['name']} {y}")
    tmp=out.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(out)
    print(f"Downloaded {out.name} ({len(data):,} bytes)",flush=True)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--config",type=pathlib.Path,default=ROOT/"cohort.json")
    ap.add_argument("--out",type=pathlib.Path,default=ROOT/"raw")
    ap.add_argument("--workers",type=int,default=2)
    a=ap.parse_args(); c=json.loads(a.config.read_text()); a.out.mkdir(parents=True,exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        tasks=[pool.submit(get,p,y,a.out) for p in c["pitchers"] for y in c["seasons"]]
        for f in tasks: f.result()
if __name__=="__main__": main()
