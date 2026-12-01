"""Season-specific player position overrides, keyed by ESPN player ID."""
from pathlib import Path
import pandas as pd

POSITIONS = {'PG', 'SG', 'SF', 'PF', 'C'}
CSV = Path(__file__).with_name('player_positions.csv')

def apply_player_positions(players, season):
    """Return a copy with CSV positions applied; do not alter other seasons."""
    frame = players.copy()
    frame['secondary_position'] = ''
    frame['secondary_depth_rank'] = float('inf')
    if frame.empty or not CSV.exists():
        return frame, {'matched_players': 0, 'total_players': 0, 'unmatched_players': 0, 'conflicts': 0}
    lookup = pd.read_csv(CSV, dtype=str, encoding='utf-8-sig').fillna('')
    required = {'espn_player_id','season','position'}
    if not required.issubset(lookup.columns):
        raise ValueError('player_positions.csv is missing columns: '+', '.join(sorted(required-set(lookup.columns))))
    label = f'{int(season)-1}–{str(int(season))[-2:]}'
    lookup = lookup[lookup['season'].str.strip().eq(label)].copy()
    lookup['espn_player_id'] = lookup['espn_player_id'].str.strip()
    lookup['position'] = lookup['position'].str.upper().str.strip()
    lookup = lookup[lookup['position'].isin(POSITIONS) & lookup['espn_player_id'].ne('')]
    # Conflicting duplicate IDs are deliberately not applied.
    conflicts = lookup.groupby('espn_player_id')['position'].nunique()
    conflicting = set(conflicts[conflicts > 1].index)
    lookup = lookup[~lookup['espn_player_id'].isin(conflicting)]
    mapping = lookup.drop_duplicates('espn_player_id').set_index('espn_player_id')['position']
    ids = frame['player_id'].astype(str).str.strip()
    replacement = ids.map(mapping)
    frame['position_source'] = 'ESPN'
    frame.loc[replacement.notna(), 'position'] = replacement[replacement.notna()]
    frame.loc[replacement.notna(), 'position_source'] = 'CSV depth chart'
    if 'secondary_position' in lookup.columns:
        lookup['secondary_position'] = lookup['secondary_position'].str.strip().str.upper()
        valid = lookup.secondary_position.isin(POSITIONS) & lookup.secondary_position.ne(lookup.position)
        secondary = lookup.loc[valid].drop_duplicates('espn_player_id').set_index('espn_player_id')['secondary_position']
        frame['secondary_position'] = ids.map(secondary).fillna('')
        if 'secondary_depth_rank' in lookup:
            ranks = lookup.loc[valid].drop_duplicates('espn_player_id').set_index('espn_player_id')['secondary_depth_rank']
            frame['secondary_depth_rank'] = pd.to_numeric(ids.map(ranks), errors='coerce').fillna(float('inf'))
    unique = frame[['player_id','position_source']].drop_duplicates('player_id')
    return frame, {'matched_players': int((unique.position_source=='CSV depth chart').sum()),
                   'total_players': len(unique),
                   'unmatched_players': int((unique.position_source!='CSV depth chart').sum()),
                   'conflicts': len(conflicting)}


def resolve_game_positions(players):
    """Infer five starter slots jointly; never duplicate box-score records."""
    from itertools import permutations
    frame = players.copy().reset_index(drop=True)
    slots = ('PG','SG','SF','PF','C')
    if frame.empty: return frame
    if 'position_source' not in frame: frame['position_source']='ESPN'
    frame['position_confidence']='mapped'
    def cost(row, target):
        primary = str(row.get('position','')).upper()
        secondary = str(row.get('secondary_position','')).upper()
        raw = str(row.get('espn_position','')).upper()
        if target == primary: return 0
        if target == secondary:
            rank = row.get('secondary_depth_rank',float('inf'))
            return 1 + (min(float(rank),10)*.02 if pd.notna(rank) and float(rank)!=float('inf') else .2)
        if raw == target: return 2
        if raw == 'G' and target in ('PG','SG') or raw == 'F' and target in ('SF','PF'): return 3
        if primary in slots and abs(slots.index(primary)-slots.index(target))==1: return 5
        return 12
    for _, group in frame.groupby(['game_id','team_id'],sort=False):
        active=group[pd.to_numeric(group['min'],errors='coerce').fillna(0)>0].copy()
        active['min']=pd.to_numeric(active['min'])
        starters=active[active['starter'].eq(True)] if 'starter' in active else active.iloc[:0]
        locked=set()
        if len(starters)==5 and starters.player_id.nunique()==5:
            rows=list(starters.iterrows())
            choices=sorted((sum(cost(row,pos) for (_,row),pos in zip(rows,perm)),perm) for perm in permutations(slots))
            best, assignment=choices[0]
            ambiguous=abs(choices[1][0]-best)<1e-9
            for (i,row),pos in zip(rows,assignment):
                c=cost(row,pos)
                if c>=12: continue # unsupported assignment remains unresolved
                frame.at[i,'position']=pos
                frame.at[i,'position_source']='ESPN starter inference'
                frame.at[i,'position_confidence']='low' if ambiguous or c>=5 else 'inferred'
                locked.add(i)
        counts=frame.loc[active.index,'position'].value_counts().to_dict()
        for target in slots:
            if counts.get(target,0): continue
            candidates=[]
            for i,row in active.iterrows():
                if i in locked or str(row.get('secondary_position',''))!=target: continue
                old=frame.at[i,'position']
                if old in slots and counts.get(old,0)<=1: continue
                candidates.append((-row['min'],row.get('secondary_depth_rank',float('inf')),i))
            if candidates:
                _,_,i=min(candidates); old=frame.at[i,'position']
                frame.at[i,'position']=target
                frame.at[i,'position_source']='Secondary position inference'
                frame.at[i,'position_confidence']='inferred'
                counts[old]=counts.get(old,0)-1; counts[target]=1; locked.add(i)
    return frame
