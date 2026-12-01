"""NBA starting positions, matched to ESPN games by Sydney date and team pair."""
import re, unicodedata, json, time
import pandas as pd
import requests
from espn import connect
CDN='https://cdn.nba.com/static/json/'
VALID={'PG','SG','SF','PF','C'}
ALIASES={'NY':'NYK','GS':'GSW','NO':'NOP','SA':'SAS','UTAH':'UTA','WSH':'WAS','BKN':'BKN','BRK':'BKN','PHO':'PHX'}
def name_key(s):
    return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower())
def team_key(s):
    s=str(s).upper().strip(); return ALIASES.get(s,s)
def get(url,params=None):
    r=requests.get(url,params=params,timeout=12,headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.nba.com/','Origin':'https://www.nba.com'}); r.raise_for_status(); return r.json()
def stamp(value):
    return pd.to_datetime(value,utc=True).tz_convert('Australia/Sydney').date().isoformat()
def schedule_index(payload):
    out={}
    for day in payload.get('leagueSchedule',{}).get('gameDates',[]):
        for g in day.get('games',[]):
            if not g.get('gameDateTimeUTC'): continue
            key=(stamp(g['gameDateTimeUTC']),team_key(g['awayTeam']['teamTricode']),team_key(g['homeTeam']['teamTricode']))
            out.setdefault(key,[]).append(g)
    return out
def extract(box):
    rows=[]
    for side in ('awayTeam','homeTeam'):
        team=box.get(side,{})
        for p in team.get('players',[]):
            pos=str(p.get('position') or '').upper().strip()
            starter=str(p.get('starter','')).lower() in ('1','true')
            rows.append(dict(team=team_key(team.get('teamTricode')),name=p.get('name') or (str(p.get('firstName',''))+' '+str(p.get('familyName',''))).strip(),nba_player_id=str(p.get('personId','')),starter=starter,position=pos if starter and pos in VALID else '',oreb=p.get('statistics',{}).get('reboundsOffensive')))
    return rows
def table(c):
    c.execute('CREATE TABLE IF NOT EXISTS nba_lineup_cache (espn_id TEXT PRIMARY KEY, nba_id TEXT, payload TEXT NOT NULL)')
def cached_rows():
    with connect() as c:
        table(c); return {k:json.loads(v) for k,v in c.execute('SELECT espn_id,payload FROM nba_lineup_cache')}
def sync(progress=None,limit=100):
    """Only completed ESPN games; cache successful final NBA box scores."""
    with connect() as c:
        table(c); done={r[0] for r in c.execute('SELECT espn_id FROM nba_lineup_cache')}; games=list(c.execute('SELECT id,payload FROM games'))
    idx=schedule_index(get(CDN+'staticData/scheduleLeagueV2.json'))
    count=0; missed=0; attempted=0
    for gid,raw in games:
        if gid in done: continue
        h=json.loads(raw).get('header',{}); comp=(h.get('competitions') or [{}])[0]
        if not comp.get('status',{}).get('type',{}).get('completed'): continue
        sides={x.get('homeAway'):team_key(x.get('team',{}).get('abbreviation')) for x in comp.get('competitors',[])}
        date=comp.get('date') or h.get('date')
        if not date or len(sides)!=2: continue
        matches=idx.get((stamp(date),sides.get('away'),sides.get('home')),[])
        if len(matches)!=1: missed+=1; continue
        if attempted>=limit: break
        attempted+=1; nba_id=str(matches[0]['gameId'])
        try:
            box=get(CDN+f'liveData/boxscore/boxscore_{nba_id}.json')['game']
            if str(box.get('gameStatus'))!='3': continue
            rows=extract(box)
            if not rows: continue
            with connect() as c:
                table(c); c.execute('INSERT OR REPLACE INTO nba_lineup_cache VALUES (?,?,?)',(gid,nba_id,json.dumps(rows)))
            count+=1
        except (requests.RequestException,ValueError,KeyError): missed+=1
        if progress: progress(attempted/limit,f'NBA box scores: {count} saved, {missed} unmatched or unavailable')
        time.sleep(.15)
    return count,missed

def enrich(frame):
    f=frame.copy(); f['nba_start_position']=''; f['nba_starter']=False; f['nba_player_id']=''; f['nba_oreb']=float('nan')
    cache=cached_rows()
    for gid,group in f.groupby('game_id'):
        rows=cache.get(str(gid),[])
        # Match within each historical team using exact normalized full name; reject ambiguity.
        for i,r in group.iterrows():
            candidates=[x for x in rows if name_key(x['name'])==name_key(r.player)]
            if len(candidates)!=1 or sum(group.player.map(name_key)==name_key(r.player))!=1: continue
            x=candidates[0]; f.at[i,'nba_start_position']=x['position']; f.at[i,'nba_starter']=x['starter']; f.at[i,'nba_player_id']=x['nba_player_id']
            if x['oreb'] is not None: f.at[i,'nba_oreb']=x['oreb']
    return f
if __name__=='__main__':
    print(sync(limit=10000))
