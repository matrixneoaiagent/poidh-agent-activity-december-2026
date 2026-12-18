#!/usr/bin/env python3
"""Fetch all POIDH public indexer rows (claims, bounties, transactions, leaderboard) with caching."""
import json, sys, time, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

BASE='https://indexer.poidh.xyz/api/v1/'
RAW=Path(__file__).parent/'data/raw'
RAW.mkdir(parents=True, exist_ok=True)
lim=100

def fetch_page(path, params, tries=4):
    for i in range(tries):
        try:
            r=requests.get(BASE+path, params=params, headers={'User-Agent':'Mozilla/5.0'}, timeout=45)
            if r.status_code==200:
                return r.json()
            if r.status_code==429:
                time.sleep(1.5*(i+1)); continue
        except Exception as e:
            time.sleep(1.0*(i+1))
    raise RuntimeError(f'failed {path} {params}')

def fetch_all(name, extra=None, max_pages=500):
    extra=extra or {}
    out=[]
    off=0
    while off < max_pages*lim:
        offsets=list(range(off, off+8*lim, lim))
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs={ex.submit(fetch_page,name,{**extra,'limit':lim,'offset':o}):o for o in offsets}
            pages={}
            for f in as_completed(futs):
                pages[futs[f]]=f.result()
        got_any=False
        for o in offsets:
            rows=pages[o]
            if rows:
                got_any=True
                out.extend(rows)
        print(f'{name} {extra}: fetched through offset {off+7*lim}, total {len(out)}', flush=True)
        if len(pages[offsets[-1]]) < lim:
            # last page empty/partial means end
            if not got_any or all(len(pages[o])==0 for o in offsets[-2:]):
                break
        off += 8*lim
    (RAW/f'{name}.json').write_text(json.dumps(out))
    print(f'{name}: total {len(out)} saved')
    return out

if __name__=='__main__':
    which=sys.argv[1:] or ['claims','bounties','transactions','leaderboard']
    for w in which:
        if w=='transactions':
            fetch_all('transactions')
        elif w=='leaderboard':
            # leaderboard may need per chain; fetch unfiltered all pages
            fetch_all('leaderboard')
        else:
            fetch_all(w)
