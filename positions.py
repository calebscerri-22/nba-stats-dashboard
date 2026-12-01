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
    """Estimated assignments: fill uncovered positions using listed backups only.
    Never duplicate a player's box score or leave their primary position empty.
    """
    frame = players.copy().reset_index(drop=True)
    if 'nba_start_position' in frame:
        confirmed=frame.nba_start_position.isin(POSITIONS)
        frame.loc[confirmed,'position']=frame.loc[confirmed,'nba_start_position']
        frame.loc[confirmed,'position_source']='NBA starting lineup'
    if 'secondary_position' not in frame or frame.empty:
        return frame
    for _, group in frame.groupby(['game_id', 'team_id'], sort=False):
        active = group[pd.to_numeric(group['min'], errors='coerce').fillna(0) > 0].copy()
        active['min'] = pd.to_numeric(active['min'])
        if 'secondary_depth_rank' not in active:
            active['secondary_depth_rank'] = float('inf')
        counts = active.position.value_counts().to_dict()
        for target in ('PG','SG','SF','PF','C'):
            if counts.get(target, 0):
                continue
            candidates = active.loc[active.secondary_position.eq(target)].sort_values(['min','secondary_depth_rank'], ascending=[False,True], kind='stable')
            for i in candidates.index:
                if frame.at[i, 'position_source']=='NBA starting lineup':
                    continue
                primary = frame.at[i, 'position']
                if primary == target:
                    continue
                if primary in POSITIONS and counts.get(primary, 0) <= 1:
                    continue
                frame.at[i, 'position'] = target
                counts[primary] = counts.get(primary, 0) - 1
                counts[target] = 1
                break
    return frame
