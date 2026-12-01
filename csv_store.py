"""Season-specific CSV snapshots; only the updater writes historical data."""
import datetime as dt
import json
from pathlib import Path
import pandas as pd
import requests
import espn

ROOT = Path(__file__).parent / 'data'
IDS = {'game_id': str, 'team_id': str, 'opponent_id': str, 'player_id': str}

def folder(season, kind):
    return ROOT / f'{season}_{kind}'

def read(path):
    if not path.exists(): return pd.DataFrame()
    return pd.read_csv(path, dtype=IDS, keep_default_na=False)

def snapshot(season, kind):
    d = folder(season, kind)
    return tuple(read(d / name) for name in ('games.csv','player_stats.csv','team_stats.csv'))

def cache_status(season, kind):
    g,p,t = snapshot(season,kind)
    meta = folder(season,kind)/'scan.json'
    saved = set(t.game_id) & set(p.game_id) if not t.empty and not p.empty else set()
    return dict(games_found=len(g),boxscores_saved=len(saved),scanned_through=json.loads(meta.read_text()).get('through') if meta.exists() else None)

def load(season, kind, **kwargs):
    g,p,t = snapshot(season,kind)
    saved = set(t.game_id) & set(p.game_id) if not t.empty and not p.empty else set()
    return p,t,len(g),sorted(set(g.game_id)-saved) if not g.empty else []

def write(frame,path):
    tmp=path.with_suffix('.tmp'); frame.to_csv(tmp,index=False); tmp.replace(path)

def update(season,kind=2,full=False,migrate=False):
    d=folder(season,kind); d.mkdir(parents=True,exist_ok=True)
    g,p,t=snapshot(season,kind)
    games={str(r['game_id']):r for r in g.to_dict('records')}
    saved=set(p.game_id)&set(t.game_id) if not p.empty and not t.empty else set()
    meta=d/'scan.json'; through=json.loads(meta.read_text()).get('through') if meta.exists() else None
    def ingest(gid,data):
        nonlocal p,t
        if espn.espn_season_type(data) not in (None,kind): raise ValueError('Wrong season type')
        comp=(data.get('header',{}).get('competitions') or [{}])[0]
        if not comp.get('status',{}).get('type',{}).get('completed'): raise ValueError('Game not final')
        pp,tt=espn.parse_game(data,gid)
        pp=espn.nba_only_records(pd.DataFrame(pp)); tt=espn.nba_only_records(pd.DataFrame(tt))
        if len(tt)!=2 or pp.empty or set(pp.team_id)!=set(tt.team_id): raise ValueError('Incomplete or non-NBA box score')
        pp['position']=pp.position.map(espn.normalize_position)
        p=pd.concat([p[p.game_id!=gid] if not p.empty else p,pp],ignore_index=True)
        t=pd.concat([t[t.game_id!=gid] if not t.empty else t,tt],ignore_index=True)
        home=tt.loc[tt.home].iloc[0]; away=tt.loc[~tt.home].iloc[0]
        games[gid]={'game_id':gid,'date':home['date'],'home_team':home['team'],'away_team':away['team'],'home_score':home['points'],'away_score':away['points']}; saved.add(gid)
    if migrate and espn.DB.exists():
        with espn.connect() as c:
            for gid,raw in c.execute('SELECT sg.game_id,g.payload FROM season_games sg JOIN games g ON g.id=sg.game_id WHERE season=? AND season_type=?',(season,kind)):
                if gid not in saved:
                    try: ingest(gid,json.loads(raw))
                    except ValueError as e: print('Migration skipped',gid,e)
            scan=c.execute('SELECT scanned_through FROM season_scans WHERE season=? AND season_type=?',(season,kind)).fetchone()
            # Rescan dates if migration is incomplete, so missing IDs are discovered.
            if scan and not through:
                for (gid,) in c.execute('SELECT game_id FROM season_games WHERE season=? AND season_type=?',(season,kind)):
                    games.setdefault(gid,{'game_id':gid,'date':''})
                through=scan[0]
    start,end=espn.season_bounds(season,kind)
    first=start if full or not through else max(start,min(dt.date.fromisoformat(through)+dt.timedelta(days=1),end-dt.timedelta(days=3)))
    day=first; failures=[]
    while day<=end:
        try:
            payload=espn.fetch('/scoreboard',{'dates':day.strftime('%Y%m%d'),'limit':200})
            if 'events' not in payload: raise ValueError('Missing events')
            for e in payload['events']:
                if not e.get('status',{}).get('type',{}).get('completed') or espn.espn_season_type(e)!=kind: continue
                teams=(e.get('competitions') or [{}])[0].get('competitors',[])
                if len(teams)!=2 or any(str(x.get('team',{}).get('id')) not in espn.NBA_TEAM_IDS for x in teams): continue
                gid=str(e['id']); games.setdefault(gid,{'game_id':gid,'date':day.isoformat()})
            through=day.isoformat(); day+=dt.timedelta(days=1)
        except Exception as exc:
            failures.append(str(exc)); break
    targets=sorted(set(games) if full else set(games)-saved)
    for i,gid in enumerate(targets,1):
        try: ingest(gid,espn.fetch('/summary',{'event':gid}))
        except Exception as exc: failures.append(f'{gid}: {exc}')
        print(f'{i}/{len(targets)} {gid}',flush=True)
    if games:
        write(pd.DataFrame(games.values()),d/'games.csv')
        if not p.empty: write(p,d/'player_stats.csv')
        if not t.empty: write(t,d/'team_stats.csv')
        meta.write_text(json.dumps({'through':through}))
    print(f'{len(saved)} saved; {len(set(games)-saved)} pending; {len(failures)} errors')
    for error in failures: print(error)
    return failures

if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser(); a.add_argument('--season',type=int,required=True); a.add_argument('--kind',type=int,choices=[2,3],default=2); a.add_argument('--migrate',action='store_true'); a.add_argument('--full',action='store_true'); args=a.parse_args()
    update(args.season,args.kind,args.full,args.migrate)
