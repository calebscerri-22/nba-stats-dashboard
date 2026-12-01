"""Refresh depth-chart eligibility from ESPN core API; preserve CSV on failures."""
import argparse
from pathlib import Path
import re
import requests
import pandas as pd

CSV = Path(__file__).with_name('player_positions.csv')
SLOTS = {'1':'PG','2':'SG','5':'SF','6':'PF','9':'C'}

def parse(payload):
    rows = {}
    for chart in payload.get('items', []):
        positions = chart.get('positions', {})
        slots = positions.values() if isinstance(positions, dict) else positions
        for slot in slots:
            if not isinstance(slot, dict):
                continue
            pos = slot.get('position', {})
            ref = pos.get('$ref','')
            match = re.search(r'/positions/(\d+)',ref)
            key = str(slot.get('positionCode') or pos.get('abbreviation') or slot.get('name') or '').upper()
            if key not in SLOTS.values():
                key = SLOTS.get(str(pos.get('id') or (match.group(1) if match else '')),'')
            if not key: continue
            for i, entry in enumerate(slot.get('athletes', []),1):
                athlete = entry.get('athlete', {})
                m = re.search(r'/athletes/(\d+)',athlete.get('$ref',''))
                aid = str(athlete.get('id') or (m.group(1) if m else ''))
                if not aid: continue
                rank = int(entry.get('rank') or i)
                ranks = rows.setdefault(aid,{})
                ranks[key] = min(rank,ranks.get(key,rank))
    return rows

def main(season):
    df = pd.read_csv(CSV,dtype=str).fillna('')
    for col in ('secondary_position','secondary_depth_rank'):
        if col not in df: df[col]=''
    label=f'{season-1}–{str(season)[-2:]}'
    found={}; failures=[]
    with requests.Session() as s:
        for team in range(1, 31):
            try:
                url=f'https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/seasons/{season}/teams/{team}/depthcharts'
                r=s.get(url,params={'lang':'en','region':'us'},timeout=20); r.raise_for_status()
                data=parse(r.json())
                if not data: raise ValueError('No recognised depth chart entries')
                for aid,ranks in data.items():
                    if aid in found: found[aid]=None # ambiguous team membership
                    else: found[aid]=ranks
            except (requests.RequestException,ValueError,TypeError,KeyError,AttributeError) as exc:
                failures.append(team); print(f'Team {team}: {exc}')
    updated=0
    for i,row in df[df.season.eq(label)].iterrows():
        ranks=found.get(row.espn_player_id)
        if not ranks: continue
        alternatives=sorted((rank,pos) for pos,rank in ranks.items() if pos!=row.position)
        if not alternatives: continue
        rank,pos=alternatives[0]
        df.loc[i,['secondary_position','secondary_depth_rank']]=[pos,str(rank)]
        updated+=1
    if updated:
        backup=CSV.with_suffix('.csv.bak')
        if not backup.exists():
            backup.write_bytes(CSV.read_bytes())
        tmp=CSV.with_suffix('.tmp'); df.to_csv(tmp,index=False); tmp.replace(CSV)
    print(f'Updated {updated} players. Failed teams: {failures}. Other existing mappings preserved.')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--season',type=int,default=2027); main(p.parse_args().season)
