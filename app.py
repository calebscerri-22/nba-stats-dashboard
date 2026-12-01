import streamlit as st
import pandas as pd
import datetime as dt
from espn import fetch, parse_game, averages, sydney_games, nba_only_records, nba_injury_reports
from csv_store import load, cache_status
from positions import resolve_game_positions, apply_player_positions, CSV as POSITIONS_CSV
from zoneinfo import ZoneInfo

st.set_page_config(page_title='NBA Analytics | Sixers Edition',page_icon='🏀',layout='wide', initial_sidebar_state='collapsed')

# Presentation-only redesign: the ESPN data pipeline and analytics remain unchanged.
st.markdown("""
<style>
:root { color-scheme: dark; }
.stApp, [data-testid="stAppViewContainer"] {background: #0B1426; color: #F8FAFC;}
[data-testid="stHeader"] {background: rgba(11,20,38,.92);}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display:none !important;}

.block-container {padding-top: 5rem; padding-bottom: 3rem; max-width: 1550px;}
h1,h2,h3 {color:#FFFFFF !important; letter-spacing:-.025em;}
h1 {font-weight:800 !important;}
h2,h3 {border-left: 4px solid #ED174C; padding-left: .65rem;}
p, label, [data-testid="stCaptionContainer"] {color:#C9D6E8;}
[data-testid="stVerticalBlockBorderWrapper"] > div[data-testid="stVerticalBlock"] {background:#14233B; border-radius:14px;}
[data-testid="stMetric"] {background:#14233B; border:1px solid #294160; border-top:3px solid #006BB6; border-radius:12px; padding:14px 18px;}
[data-testid="stMetricValue"] {color:#FFFFFF;}
[data-testid="stMetricLabel"] {color:#B7C9DF;}
.stButton > button[kind="primary"] {background:#006BB6; color:white; border:1px solid #2987D1; font-weight:700;}
.stButton > button[kind="primary"]:hover {background:#087DD0; border-color:#FFFFFF;}
.stButton > button[kind="secondary"] {background:#192C48; color:#FFFFFF; border:1px solid #365273;}
.stButton > button[kind="secondary"]:hover {border-color:#ED174C; color:#FFFFFF;}
[data-testid="stDataFrame"], [data-testid="stTable"] {border:1px solid #2B4261; border-radius:12px; overflow:hidden; background:#14233B;}
[data-testid="stDataFrame"] [role="grid"] {background:#14233B !important; color:#F8FAFC !important;}
[data-testid="stDataFrame"] canvas {border-radius:10px;}
[data-testid="stAlert"] {border-radius:12px;}
[data-baseweb="tab-list"] {gap:10px;}
button[data-baseweb="tab"] {color:#B7C9DF; background:#172841; border-radius:9px 9px 0 0;}
button[data-baseweb="tab"][aria-selected="true"] {color:white; border-bottom:3px solid #ED174C;}
[role="radiogroup"] label:has(input:checked) {background:#006BB6; border-bottom:3px solid #ED174C; border-radius:8px;}
[role="radiogroup"] label {padding:7px 10px;}
.sixers-topbrand {font-size:1.35rem;font-weight:850;color:#FFFFFF;letter-spacing:.03em;margin-bottom:14px;}
.sixers-topbrand span {font-size:.7rem;font-weight:700;color:#ED174C;margin-left:12px;letter-spacing:.12em;}
.sixers-hero {padding:23px 27px; border:1px solid #284362; border-left:5px solid #ED174C; border-radius:16px; background:linear-gradient(115deg,#153C69 0%,#13243E 55%,#25182E 100%); margin-bottom:20px;}
.sixers-eyebrow {font-size:.75rem; font-weight:800; letter-spacing:.19em; color:#F4A2B8; margin-bottom:5px;}
.sixers-title {font-size:clamp(1.55rem,3vw,2.5rem); font-weight:850; color:#FFFFFF; line-height:1.2;}
.sixers-subtitle {color:#D3DFEF; font-size:.94rem; margin-top:6px;}
.sixers-game {background:#14233B; border:1px solid #2B4261; border-left:4px solid #006BB6; border-radius:12px; padding:17px 20px; margin:5px 0; min-height:94px;}
/* The whole matchup card is a native Streamlit button, fully clickable. */
[class*="st-key-matchup_card_"] button {
    width:100%; min-height:94px; padding:18px 22px;
    background:#14233B !important; color:#FFFFFF !important;
    border:1px solid #2B4261 !important; border-left:4px solid #006BB6 !important;
    border-radius:12px !important; text-align:left !important;
    justify-content:flex-start !important; transition:background .15s,border-color .15s,transform .15s;
}
[class*="st-key-matchup_card_"] button:hover,
[class*="st-key-matchup_card_"] button:focus-visible {
    background:#1B3556 !important; border-color:#ED174C !important;
    border-left-color:#ED174C !important; transform:translateY(-1px);
}
[class*="st-key-matchup_card_"] button p {
    color:#FFFFFF !important; text-align:left !important;
    white-space:pre-line !important; line-height:1.75 !important;
    font-size:1rem !important; font-weight:650 !important;
}
.sixers-game-name {color:white; font-size:1.1rem; font-weight:750;}
.sixers-game-meta {color:#B9C9DF; font-size:.84rem; margin-top:7px;}
.matchup-pos-scroll {border-color:#2B4261 !important;}
.matchup-pos th,.matchup-pos td {background:#14233B !important; color:#F8FAFC !important; border-color:#2B4261 !important;}
.matchup-pos th {background:#1C3656 !important;}
.matchup-pos .positive {color:#FF7897 !important;}
.matchup-pos .negative {color:#61D6AA !important;}
@media(max-width:700px){.block-container{padding:5rem .8rem 3rem}.sixers-hero{padding:18px}.sixers-game-name{font-size:.96rem}}

/* Match native Streamlit controls and overlays to the dashboard palette. */
[data-testid="stPopoverBody"] {background:#14233B !important; color:#F8FAFC !important; border:1px solid #365273 !important;}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label {color:#E2E8F0 !important;}
[data-testid="stPopoverButton"], [data-testid="stPopover"] > button, [data-testid="stDownloadButton"] button {background:#192C48 !important; color:#F8FAFC !important; border:1px solid #365273 !important;}
[data-testid="stPopoverButton"] p, [data-testid="stPopoverButton"] svg {color:#F8FAFC !important;}
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"] {background:#192C48 !important; color:#F8FAFC !important; border-color:#365273 !important;}
[data-baseweb="select"] input, [data-baseweb="input"] input, [data-baseweb="textarea"] textarea {color:#F8FAFC !important;}
[data-baseweb="select"] svg {color:#F8FAFC !important; fill:#F8FAFC !important;}
[data-baseweb="menu"], [role="listbox"], [role="option"] {background:#14233B !important; color:#F8FAFC !important;}
[role="option"]:hover, [role="option"][aria-selected="true"] {background:#29496E !important;}
[data-testid="stExpander"] summary {background:#14233B !important; color:#F8FAFC !important;}
[data-testid="stAlert"] p, [data-testid="stAlert"] li {color:inherit !important;}
[data-testid="stHeader"] {background:#0B1426 !important;}

</style>
""", unsafe_allow_html=True)

def page_banner(title, subtitle):
    from html import escape
    st.markdown(f'<div class="sixers-hero"><div class="sixers-eyebrow">NBA ANALYTICS • SIXERS EDITION</div><div class="sixers-title">{escape(title)}</div><div class="sixers-subtitle">{escape(subtitle)}</div></div>', unsafe_allow_html=True)



def matchup_table(frame, **kwargs):
    """Render matchup tables with consistent dark Sixers styling."""
    if isinstance(frame, pd.DataFrame) and not frame.empty:
        frame = frame.style.set_properties(**{
            'background-color': '#14233B', 'color': '#F8FAFC',
            'border-color': '#2B4261',
        }).set_table_styles([
            {'selector': 'th', 'props': [('background-color', '#1C3656'), ('color', '#FFFFFF')]},
        ])
    st.dataframe(frame, **kwargs)

# NBA franchise ESPN team IDs (exclude exhibition opponents such as London Lions).
NBA_TEAM_IDS = {str(i) for i in range(1, 31)}

def nba_only(frame):
    if frame.empty:
        return frame.copy()
    ids = frame['team_id'].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
    opp_ids = frame['opponent_id'].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
    return frame.loc[ids.isin(NBA_TEAM_IDS) & opp_ids.isin(NBA_TEAM_IDS)].copy()

STATS = {'Points':'pts','Rebounds':'reb','Assists':'ast','3-pointers':'threem','Steals':'stl','Blocks':'blk','Turnovers':'tov'}
SHORT = {'pts':'PTS','reb':'REB','ast':'AST','threem':'3PM','stl':'STL','blk':'BLK','tov':'TOV'}
EAST = {'1','2','4','5','8','11','14','15','17','18','19','20','27','28','30'}

def standings_table(t):
    r=t.copy(); r['win']=r.points>r.opp_points; r['loss']=r.points<r.opp_points
    r['margin']=r.points-r.opp_points
    q=r.groupby(['team_id','team'],as_index=False).agg(W=('win','sum'),L=('loss','sum'),Margin=('margin','mean'))
    q['Win %']=q.W/(q.W+q.L)*100
    q['Conference']=q.team_id.astype(str).map(lambda x:'East' if x in EAST else 'West')
    q=q.sort_values(['Conference','Win %','Margin'],ascending=[True,False,False]); q['Rank']=q.groupby('Conference').cumcount()+1
    return q

def compact(frame):
    st.dataframe(frame, hide_index=True, use_container_width=True)

def injury_panel(teams, t):
    if st.button('Refresh injuries', key='new_injury_refresh'):
        st.session_state.pop('new_injury_data',None)
    if 'new_injury_data' not in st.session_state:
        try: st.session_state['new_injury_data']=nba_injury_reports()
        except Exception as e: st.warning(f'Injury feed unavailable: {e}'); return
    reports,_,_=st.session_state['new_injury_data']
    for col, team in zip(st.columns(min(2,len(teams))) if len(teams)<=2 else [st.container() for _ in teams],teams):
        with col:
            st.markdown(f'**{team}**')
            ids=t.loc[t.team==team,'team_id']
            rows=reports.get(str(ids.iloc[0]),[]) if len(ids) else []
            if rows: compact(pd.DataFrame(rows)[['Player','Status','Injury / notes']])
            else: st.write('No reported entries')

@st.cache_data(ttl=60, show_spinner=False)
def matchup_lineup_payload(game_id):
    return fetch('/summary', {'event': str(game_id)})


def render_current_lineups(game_id, teams, season):
    st.subheader('Starting Lineups')
    if st.button('Refresh lineups', key='refresh_matchup_lineups'):
        matchup_lineup_payload.clear()
    try:
        payload = matchup_lineup_payload(game_id)
        header = payload.get('header') or {}
        competition = (header.get('competitions') or [{}])[0]
        if str(competition.get('id') or header.get('id') or '') != str(game_id):
            raise ValueError('ESPN returned a different game')
        state = (competition.get('status') or {}).get('type', {}).get('state')
        if state not in ('in', 'post'):
            st.info('Starting lineups are not verified for this upcoming game.')
            return
        rows, _ = parse_game(payload, str(game_id))
        # Include explicitly marked starters even before they record minutes.
        by_id = {(r['team_id'], r['player_id']): r for r in rows}
        for group in (payload.get('boxscore') or {}).get('players', []):
            team = group.get('team') or {}
            for stat in group.get('statistics', []):
                for entry in stat.get('athletes', []):
                    if entry.get('starter') is not True: continue
                    a = entry.get('athlete') or {}
                    tid, pid = str(team.get('id','')), str(a.get('id',''))
                    if not tid or not pid: continue
                    pos = (a.get('position') or {}).get('abbreviation','')
                    r = by_id.setdefault((tid,pid), {'game_id':str(game_id),'team_id':tid,'team':team.get('displayName',''),'player_id':pid,'player':a.get('displayName',''),'position':pos,'espn_position':pos,'min':0})
                    r['starter'] = True
        frame = pd.DataFrame(list(by_id.values()))
        if frame.empty or 'starter' not in frame:
            st.info('ESPN has not supplied starting lineups for this game.')
            return
        frame = frame[frame.starter.eq(True)].copy()
        frame, _ = apply_player_positions(frame, season)
        # The resolver requires positive minutes; use a temporary eligibility
        # value for confirmed starters only. Never write this to historical data.
        frame['min'] = pd.to_numeric(frame['min'], errors='coerce').fillna(0).clip(lower=0.001)
        frame = resolve_game_positions(frame)
        order = {'PG':0,'SG':1,'SF':2,'PF':3,'C':4}
        st.caption('Actual ESPN starters · positions inferred')
        for team in teams:
            st.markdown(f'**{team}**')
            starters = frame[frame.team.eq(team)].copy()
            if len(starters) != 5 or starters.player_id.nunique() != 5:
                st.info('Complete starting five unavailable for this game.')
                continue
            starters['sort'] = starters.position.map(order).fillna(5)
            compact(starters.sort_values('sort')[['position','player']].rename(columns={'position':'Pos','player':'Player'}))
    except Exception:
        st.warning('Current-game starting lineups unavailable from ESPN. Refresh lineups to retry.')


def render_matchup(p,t,away,home,cutoff,game_id,season):
    teams=[away,home]; played=p[p['min']>0].copy()
    view=st.selectbox('Section',['Overview','Team Stats','Player Stats'],label_visibility='collapsed',key=f'matchup_{game_id}_view')
    totals=played.groupby(['game_id','team','opponent'],as_index=False)[list(STATS.values())+['fga','fta','min']].sum()
    totals['pace']=(totals.fga+.44*totals.fta+totals.tov)*240/totals['min'].where(totals['min'].between(200,350))
    ranks=standings_table(t).set_index('team')
    if view=='Overview':
        rows=[]
        for team in teams:
            g=t[t.team==team]; r=ranks.loc[team]
            rows.append({'Team':team,'PTS':g.points.mean(),'OPP PTS':g.opp_points.mean(),'Standings':f"{r.Conference} #{r.Rank}",'Pace*':totals.loc[totals.team==team,'pace'].mean(),'W–L':f'{r.W}–{r.L}'})
        compact(pd.DataFrame(rows).round(1))
        with st.expander('Metric definitions'):
            st.write('Pace is a possessions proxy without offensive rebounds. Standings use win percentage and point differential, not official tiebreakers.')
        render_current_lineups(game_id, teams, season)
        st.subheader('Injuries'); injury_panel(teams,t)
        st.subheader('Last 5')
        for team in teams:
            st.markdown(f'**{team}**')
            g=t[t.team==team].sort_values(['date','game_id'],ascending=False).drop_duplicates('game_id').head(6).copy()
            dates=pd.to_datetime(g.date); g['Rest']=(dates-dates.shift(-1)).dt.days-1
            g['Score']=g.points.astype(int).astype(str)+'–'+g.opp_points.astype(int).astype(str)
            g['Result']=g.apply(lambda r:'W' if r.points>r.opp_points else 'L',axis=1)
            compact(g.rename(columns={'date':'Date','opponent':'Opponent'})[['Date','Opponent','Score','Result','Rest']].head(5))
        return
    metric=st.selectbox('Stat',list(STATS),key=f'matchup_{game_id}_stat') if view=='Team Stats' else None
    if metric:
        k=STATS[metric]; off=totals.groupby('team')[k].mean(); allowed=totals.groupby('opponent')[k].mean()
        if k=='pts': off=t.groupby('team').points.mean(); allowed=t.groupby('team').opp_points.mean()
        q=pd.DataFrame({'Stat':off,'Off Rank':off.rank(ascending=False,method='min'),'Opp Stat':allowed,'Def Rank':allowed.rank(method='min')})
        compact(q.reindex(teams).rename_axis('Team').reset_index().round(1))
    # Historical absence cohorts: only games during the selected player's observed team tenure.
    roster=played.sort_values(['date','game_id']).drop_duplicates('player_id',keep='last')
    roster=roster[roster.team.isin(teams)]
    choices={str(r.player_id):f'{r.player} — {r.team}' for r in roster.itertuples()}
    missing=st.selectbox('Player Missing',[None]+list(choices),format_func=lambda x: 'No player selected' if x is None else choices[x],key=f'matchup_{game_id}_missing_{view}')
    absent_ids=None; affected=None; present_ids=None
    if missing is not None:
        player=roster[roster.player_id.astype(str)==missing].iloc[0]; affected=player.team
        hist=played[(played.player_id.astype(str)==missing)&(played.team==affected)]
        g=t[(t.team==affected)&(t.date>=hist.date.min())&t.game_id.isin(set(totals.loc[totals.team==affected,'game_id']))].drop_duplicates('game_id')
        present_ids=set(hist.game_id)&set(g.game_id); absent_ids=set(g.game_id)-present_ids
        st.markdown(f'**{player.player} — historical with / without**')
        if min(len(absent_ids),len(present_ids)) < (1 if view=='Team Stats' else 3):
            st.warning(f'Limited sample: {len(present_ids)} with, {len(absent_ids)} without. At least 3 each required for comparisons.')
            absent_ids=None
        else:
            if view=='Team Stats' and min(len(absent_ids),len(present_ids))<3:
                st.warning('Small team sample: comparisons are based on only 1–2 games in one group.')
            with st.expander('Sample details'):
                st.write(f'{len(present_ids)} games with, {len(absent_ids)} without. Absence inferred from no recorded minutes, not verified injury. Observational comparison; opponent and lineup differences may explain changes.')
    if view=='Team Stats':
        if absent_ids is not None:
            k=STATS[metric]; rows=[]
            for label,ids in [('With',present_ids),('Without',absent_ids)]:
                g=t[(t.team==affected)&t.game_id.isin(ids)]; own=totals[(totals.team==affected)&totals.game_id.isin(ids)]; opp=totals[(totals.opponent==affected)&totals.game_id.isin(ids)]
                rows.append({'Sample':label,'Games':len(g),'Stat':own[k].mean(),'Opp Stat':opp[k].mean(),'Win %':100*(g.points>g.opp_points).mean()})
            compact(pd.DataFrame(rows).round(1))
        st.subheader('Defence Against Position')
        k=STATS[metric]; baseline=played.groupby('player_id')[k].mean()
        def position_summary(team, ids=None):
            q=resolve_game_positions(played[played.opponent==team].copy())
            cohort=set(t.loc[t.team==team,'game_id']) if ids is None else set(ids)
            q=q[q.game_id.isin(cohort)]
            q['diff']=q[k]-q.player_id.map(baseline)
            result={}
            for pos in ['PG','SG','SF','PF','C']:
                z=q[q.position==pos].groupby('game_id')[[k,'diff']].sum()
                # Never interpret an unrecorded position as zero production.
                complete=ids is None or (bool(cohort) and set(z.index)==cohort)
                result[pos]=(len(z),z[k].mean() if complete else float('nan'),z['diff'].mean() if complete else float('nan'))
            return result
        def signed_colour(v):
            return 'color: #FF7897; font-weight: 600' if pd.notna(v) and v>0 else 'color: #61D6AA; font-weight: 600' if pd.notna(v) and v<0 else ''
        def render_position(frame, signed):
            styled=frame.style.set_properties(**{'background-color':'#14233B','color':'#F8FAFC'})
            styled=styled.map(signed_colour,subset=signed) if hasattr(styled, "map") else styled.applymap(signed_colour,subset=signed)
            formats = {c: '{:.1f}' for c in ['With', 'Without', 'Allowed'] if c in frame.columns}
            formats.update({c: '{:+.1f}' for c in signed})
            styled=styled.format(formats,na_rep='—')
            # Streamlit may ignore Styler missing-value formatting for numeric cells.
            for c in formats:
                frame[c]=frame[c].map(lambda v: formats[c].format(v) if pd.notna(v) else '—')
            styled=frame.style.set_properties(**{'background-color':'#14233B','color':'#F8FAFC'})
            def display_colour(v):
                return signed_colour(float(v)) if v!='—' else ''
            styled=styled.map(display_colour,subset=signed) if hasattr(styled,'map') else styled.applymap(display_colour,subset=signed)
            st.dataframe(styled,hide_index=True,use_container_width=True)
        for team in teams:
            st.markdown(f'**{team}**')
            rows=[]
            if absent_ids is not None and team==affected:
                with_player=position_summary(team,present_ids)
                without_player=position_summary(team,absent_ids)
                for pos,(nw,w,vw) in with_player.items():
                    no,wo,vo=without_player[pos]
                    rows.append({'Pos':pos,'Games W / WO':f'{len(present_ids)} / {len(absent_ids)}',
                                 'With':w,'Without':wo,
                                 'Impact':wo-w,
                                 'VS Normal (with)':vw,
                                 'VS Normal (without)':vo})
                render_position(pd.DataFrame(rows),['Impact','VS Normal (with)','VS Normal (without)'])
                incomplete=[f'{pos}: {with_player[pos][0]}/{len(present_ids)} with, {without_player[pos][0]}/{len(absent_ids)} without' for pos in with_player if with_player[pos][0]!=len(present_ids) or without_player[pos][0]!=len(absent_ids)]
                if incomplete:
                    st.warning('Incomplete positional records: '+ '; '.join(incomplete)+'. Affected averages are unavailable.')
            else:
                for pos,(n,allowed,normal) in position_summary(team).items():
                    rows.append({'Pos':pos,'Games':n,'Allowed':allowed,'VS Normal':normal})
                render_position(pd.DataFrame(rows),['VS Normal'])
        return
    rows=[]
    for r in roster.itertuples():
        if missing is not None and str(r.player_id)==missing: continue
        h=played[(played.player_id==r.player_id)&(played.team==r.team)]
        if len(h)<3: continue
        row={'Team':r.team,'Player':r.player,'Pos':r.position,'Games':len(h)}
        for k in list(STATS.values())[:-1]:
            base=h[k].mean(); value=f'{base:.1f}'
            if absent_ids is not None and r.team==affected:
                w=h[h.game_id.isin(present_ids)][k]; wo=h[h.game_id.isin(absent_ids)][k]
                if len(w)>=3 and len(wo)>=3:
                    delta=wo.mean()-w.mean(); value=f'{wo.mean():.1f} {"↑" if delta>0 else "↓" if delta<0 else "="} {w.mean():.1f}'
                else: value='—'
            row[SHORT[k]]=value
        rows.append(row)
    if absent_ids is not None:
        st.write('Without → comparison with player present')
    if rows:
        frame=pd.DataFrame(rows); team=st.selectbox('Team',['Both']+teams,key=f'matchup_{game_id}_team')
        if team!='Both': frame=frame[frame.Team==team]
        def colour(v): return 'color: #159447' if '↑' in str(v) else 'color: #d43c3c' if '↓' in str(v) else ''
        player_style=frame.style
        colour_columns=[SHORT[k] for k in list(STATS.values())[:-1]]
        player_style=player_style.map(colour,subset=colour_columns) if hasattr(player_style, "map") else player_style.applymap(colour,subset=colour_columns)
        st.dataframe(player_style,hide_index=True,use_container_width=True)
    else: st.info('Not enough player history.')

# Main navigation and controls are across the top; settings live in a popover.
# Render navigation before the data loading logic so matchup callbacks remain valid.
nav_items = ['Today’s games', 'Game matchup', 'Statistics', 'Team rankings', 'Projections', 'Multi Analyser', 'Standings', 'Injuries']
if st.session_state.get('page') not in nav_items:
    st.session_state['page'] = nav_items[0]

update_col, title_col, settings_col = st.columns([1, 6, 1])
with update_col:
    go = st.button('⬇', help='Update latest games', use_container_width=True)
with title_col:
    st.markdown('<h2 style="text-align:center;border:0;margin:0">Stats Dashboard</h2>', unsafe_allow_html=True)
with settings_col:
    with st.popover('⚙', use_container_width=True):
        st.markdown('### Data settings')
        sydney_now = dt.datetime.now(ZoneInfo('Australia/Sydney')).date()
        current_end_year = sydney_now.year + 1 if sydney_now.month >= 10 else sydney_now.year
        season_labels = [f'{year-1}–{str(year)[-2:]}' for year in range(current_end_year, 2014, -1)]
        season_label = st.selectbox('NBA season (October–June)', season_labels, key='selected_season')
        season_type = st.selectbox('Season type', ['Regular season', 'Playoffs'], key='selected_season_type')
        season = int(season_label[:4]) + 1
        season_key = (int(season), 2 if season_type == 'Regular season' else 3)
        status = cache_status(*season_key)
        st.caption(f"Saved: {status['boxscores_saved']}/{status['games_found']} game box scores · scanned through {status['scanned_through'] or 'never'}")
        st.caption('Historical CSV snapshots are stored in GitHub.')
        full = st.button('Request full season refresh', use_container_width=True)
        st.caption('Daily GitHub updates save new completed games. The update button requests an immediate workflow run.')

def set_page(value):
    st.session_state['page'] = value
nav = st.columns(3)
for col, name in zip(nav, ['Today’s games', 'Standings', 'Injuries']):
    col.button(name, on_click=set_page, args=(name,), use_container_width=True, type='primary' if st.session_state['page']==name else 'secondary')
with st.popover('More tools'):
    for name in ['Statistics', 'Team rankings', 'Projections', 'Multi Analyser']:
        st.button(name, on_click=set_page, args=(name,), key='more_'+name)


# Read committed snapshots; workflow runs outside Streamlit.
if st.session_state.get('loaded_key') != season_key or go or full:
    try:
        p,t,n,errors=load(*season_key)
        if not p.empty and not t.empty:
            st.session_state['data']=(p,t,n,errors,season,season_type)
        else:
            st.session_state.pop('data',None)
        st.session_state['loaded_key']=season_key
    except Exception as exc:
        st.warning(f'Could not open saved CSV data: {exc}')
if go or full:
    try:
        import requests
        token=st.secrets.get('GITHUB_UPDATE_TOKEN','')
        if not token:
            st.info('Run Update NBA CSVs from the GitHub Actions tab, or configure GITHUB_UPDATE_TOKEN for this button.')
        else:
            response=requests.post('https://api.github.com/repos/calebscerri-22/nba-stats-dashboard/actions/workflows/update-nba.yml/dispatches',headers={'Authorization':f'Bearer {token}','Accept':'application/vnd.github+json'},json={'ref':'main','inputs':{'season':str(season_key[0]),'kind':str(season_key[1]),'full':'true' if full else 'false'}},timeout=15)
            response.raise_for_status()
            st.success('Update requested. GitHub will save new CSVs; reopen the app after the workflow finishes and Streamlit redeploys.')
    except Exception as exc:
        st.error(f'Could not request update: {exc}')

# Navigation changes must happen in callbacks, before Streamlit creates the radio widget.
def clear_matchup_widgets():
    for key in list(st.session_state.keys()):
        if key.startswith('matchup_') and not key.startswith('matchup_card_') or key in ('new_matchup_view', 'new_team_stat', 'new_player_team', 'missing_Team Stats', 'missing_Player Stats'):
            del st.session_state[key]

def open_matchup(game_id):
    clear_matchup_widgets()
    st.session_state['selected_game_id'] = game_id
    st.session_state['page'] = 'Game matchup'

def navigate_to(page, clear_game=False):
    if clear_game:
        clear_matchup_widgets()
        st.session_state.pop('selected_game_id', None)
    st.session_state['page'] = page

if st.session_state['page'] == 'Today’s games':
    st.subheader('Games')
    sydney_today = dt.datetime.now(ZoneInfo('Australia/Sydney')).date()
    selected_day = st.radio('Show games for', ['Today', 'Tomorrow'], horizontal=True,
                            key='schedule_day_choice')
    schedule_date = sydney_today + dt.timedelta(days=1 if selected_day == 'Tomorrow' else 0)
    st.caption(f'{schedule_date.strftime("%A %d %B %Y")} · Australia/Sydney (AEDT/AEST automatically)')
    # Reuse the same schedule list consumed by the Game matchup page.
    # Refresh when the user switches day, not only when the local date changes.
    if (st.button('Refresh games') or 'today_games' not in st.session_state
            or st.session_state.get('today_date') != str(schedule_date)):
        try:
            st.session_state['today_games'] = sydney_games(schedule_date)
            st.session_state['today_date'] = str(schedule_date)
            st.session_state.pop('today_error', None)
        except Exception as exc:
            st.session_state['today_games'] = []
            st.session_state['today_date'] = str(schedule_date)
            st.session_state['today_error'] = str(exc)
    if st.session_state.get('today_error'):
        st.error('Unable to load the schedule: ' + st.session_state['today_error'])
    elif not st.session_state.get('today_games'):
        st.info('No NBA games scheduled for this Sydney calendar date.')
    else:
        st.caption('Select a matchup to open its dedicated analysis page.')
        for idx, game in enumerate(st.session_state['today_games']):
            # Make the entire matchup card clickable; no separate View matchup button.
            if st.button(
                f"{game['Away']}  vs  {game['Home']}\n{game['Sydney time']} · {game['Status']}",
                key=f"matchup_card_{game['ESPN game ID']}",
                use_container_width=True,
            ):
                open_matchup(game['ESPN game ID'])
                st.rerun()
    st.stop()

if st.session_state['page'] == 'Game matchup':
    if not st.session_state.get('selected_game_id'):
        st.info('Choose a game on the NBA games page (Today or Tomorrow) to see its matchup analysis.')
        st.button('Go to today’s games', on_click=navigate_to, args=('Today’s games',))
        st.stop()
    selected_game=next((g for g in st.session_state.get('today_games',[]) if g['ESPN game ID']==st.session_state.get('selected_game_id')),None)
    if selected_game:
        st.button('← Games', on_click=navigate_to, args=('Today’s games', True))
        st.subheader(f"{selected_game['Away']} vs {selected_game['Home']}")
        if 'data' not in st.session_state:
            st.info('Click **Update latest games** at the top to download this season. Afterwards it loads automatically from CSV snapshots.')
            st.stop()
        gp,gt,gn,ge,gy,gtype=st.session_state['data']
        gp, gt = nba_only_records(gp), nba_only_records(gt)
        try:
            gp,report=apply_player_positions(gp,gy)
            gp=resolve_game_positions(gp)
        except (ValueError,OSError) as exc:
            st.error(f'Position database error: {exc}')
            st.stop()
        for metric in ['pts','reb','ast','stl','blk','tov','threem','threea','fgm','fga','ftm','fta','min']:
            gp[metric]=pd.to_numeric(gp[metric],errors='coerce').fillna(0)
        away,home=selected_game['Away'],selected_game['Home']
        game_teams=[away,home]
        if gp.empty or gt.empty or not all(team in set(gt.team) for team in game_teams):
            st.warning('The loaded season does not have enough historical data for both teams. Refresh the current season from Settings at the top.')
            st.stop()
        cutoff = selected_game.get('Sydney date', str(dt.datetime.now(ZoneInfo('Australia/Sydney')).date()))
        gp = gp[gp.date.astype(str).str[:10] < cutoff].copy()
        gt = gt[gt.date.astype(str).str[:10] < cutoff].copy()
        if gp.empty or not all(team in set(gt.team) for team in game_teams):
            st.warning('Not enough games before this matchup.')
            st.stop()
        render_matchup(gp, gt, away, home, cutoff, selected_game['ESPN game ID'], gy)
    if not selected_game:
        st.warning('The selected game is no longer in today’s schedule. Return to Today’s games and choose another matchup.')
    st.stop()

if 'data' not in st.session_state:
    st.info('No saved games for this season yet. Click **Update latest games** to download and save them once.')
    st.stop()
p,t,n,errors,loaded_season,loaded_type=st.session_state['data']
p, t = nba_only_records(p), nba_only_records(t)
try:
    p, position_report = apply_player_positions(p, loaded_season)
    p=resolve_game_positions(p)
except (ValueError, OSError) as exc:
    st.error(f'Player positions CSV error: {exc}')
    st.stop()
if position_report['conflicts']:
    st.warning(f"{position_report['conflicts']} conflicting player IDs in the position CSV were ignored.")
if errors: st.warning(f'{len(errors)} games had unavailable or incomplete player box scores and were excluded. Results may be incomplete.')
if p.empty or t.empty:
    st.warning('No completed games with player stats found for this selection.')
    st.stop()
for col in ['pts','reb','ast','stl','blk','tov','threem','threea','fgm','fga','ftm','fta','min']:
    p[col]=pd.to_numeric(p[col],errors='coerce').fillna(0)

def show(df):
    st.dataframe(df.round(2) if not df.empty else df,use_container_width=True,hide_index=True)

def filters(frame,key):
    options=['All games','Last 5','Last 10','Last 20','Home','Away']
    choice=st.selectbox('Sample',options,key=key)
    frame=frame.sort_values(['date','game_id'],ascending=False)
    if choice.startswith('Last'): frame=frame.head(int(choice.split()[1]))
    if choice=='Home':frame=frame[frame.home]
    if choice=='Away':frame=frame[~frame.home]
    return frame


if st.session_state['page'] == 'Standings':
    st.subheader('Standings (estimated)')
    q=standings_table(t)
    for conf in ['East','West']:
        st.markdown(f'**{conf}**')
        compact(q[q.Conference==conf][['Rank','team','W','L','Win %']].rename(columns={'team':'Team'}).round(1))
    st.stop()
if st.session_state['page'] == 'Injuries':
    st.subheader('Injuries')
    teams=sorted(t.team.unique())
    team=st.selectbox('Team',['All teams']+teams)
    injury_panel(teams if team=='All teams' else [team],t)
    st.stop()

if st.session_state['page'] == 'Multi Analyser':
    import numpy as np
    page_banner('Multi Analyser', 'Build player-stat legs • experimental historical probability estimates')
    st.caption('Research tool only. No Sportsbet connection, bookmaker odds, or guarantee of outcomes. The estimates are not calibrated forecasts.')
    local_today = dt.datetime.now(ZoneInfo('Australia/Sydney')).date()
    # Reuse the same game schedule as the home page, including tomorrow.
    if st.session_state.get('multi_schedule_day') != str(local_today):
        try:
            today_list = sydney_games(local_today)
            tomorrow_list = sydney_games(local_today + dt.timedelta(days=1))
            st.session_state['multi_games'] = today_list + tomorrow_list
            st.session_state['multi_schedule_day'] = str(local_today)
            st.session_state.pop('multi_schedule_error', None)
        except Exception as exc:
            st.session_state['multi_schedule_error'] = str(exc)
    if st.session_state.get('multi_schedule_error'):
        st.warning('Live schedule unavailable: ' + st.session_state['multi_schedule_error'])
    schedule = st.session_state.get('multi_games', [])
    # Also support a matchup opened on the home page, if the schedule changed.
    for saved_game in st.session_state.get('today_games', []):
        if not any(g['ESPN game ID'] == saved_game['ESPN game ID'] for g in schedule):
            schedule.append(saved_game)
    if not schedule:
        st.info('No games available for today or tomorrow. Open Today’s games and refresh the schedule.')
        st.stop()
    game_labels = {str(g['ESPN game ID']): f"{g['Away']} vs {g['Home']} · {g['Sydney date']} {g['Sydney time']} Sydney" for g in schedule}
    selected_id = st.selectbox('Choose game', list(game_labels), format_func=lambda k: game_labels[k], key='multi_game_id')
    game = next(g for g in schedule if str(g['ESPN game ID']) == selected_id)
    matchup_date = dt.date.fromisoformat(game['Sydney date'])
    away, home = game['Away'], game['Home']
    st.markdown(f'### {away} vs {home}')
    # Use only historical appearances strictly BEFORE the selected matchup.
    hist = p.copy()
    hist['game_date'] = pd.to_datetime(hist['date'], errors='coerce').dt.date
    hist = hist[(hist['game_date'].notna()) & (hist['game_date'] < matchup_date) & (hist['min'] > 0)]
    hist = hist[hist['team'].isin([away, home])].copy()
    if hist.empty:
        st.warning('No earlier player game history for these teams in the selected season. Update the season data or select another game.')
        st.stop()
    hist = hist.sort_values(['game_date','game_id'], ascending=False)
    # Limit selections to players in each team's most recent available game, matching existing projection logic.
    eligible = []
    for team_name in [away, home]:
        team_history = hist[hist['team'] == team_name]
        if team_history.empty:
            continue
        latest_game_id = str(team_history.iloc[0]['game_id'])
        roster = team_history[team_history['game_id'].astype(str) == latest_game_id]
        eligible.extend(roster['player_id'].astype(str).tolist())
    roster_history = hist[hist['player_id'].astype(str).isin(set(eligible))].copy()
    players = (roster_history.drop_duplicates('player_id').set_index('player_id')['player'].to_dict())
    teams_by_player = (roster_history.drop_duplicates('player_id').set_index('player_id')['team'].to_dict())
    player_ids = sorted(players, key=lambda pid: (teams_by_player[pid], players[pid]))
    if not player_ids:
        st.info('No recent roster players found in the saved game history.')
        st.stop()
    stats = {'Points':'pts','Rebounds':'reb','Assists':'ast','3-pointers made':'threem','Steals':'stl','Blocks':'blk','Turnovers':'tov'}
    st.markdown('#### Build your multi')
    if 'multi_leg_count' not in st.session_state:
        st.session_state['multi_leg_count'] = 2
    ctl1, ctl2, _ = st.columns([1,1,4])
    with ctl1:
        if st.button('＋ Add leg', disabled=st.session_state['multi_leg_count'] >= 10, use_container_width=True):
            st.session_state['multi_leg_count'] += 1
            st.rerun()
    with ctl2:
        if st.button('− Remove last', disabled=st.session_state['multi_leg_count'] <= 1, use_container_width=True):
            st.session_state['multi_leg_count'] -= 1
            st.rerun()
    legs = []
    for i in range(st.session_state['multi_leg_count']):
        with st.container(border=True):
            st.markdown(f'**Leg {i+1}**')
            c1,c2,c3,c4 = st.columns([2.5,1.5,1.3,1])
            with c1:
                pid = st.selectbox('Player', player_ids, format_func=lambda k: f"{players[k]} ({teams_by_player[k]})", key=f'multi_player_{i}')
            with c2:
                stat_name = st.selectbox('Statistic', list(stats), key=f'multi_stat_{i}')
            with c3:
                direction = st.selectbox('Target', ['At least', 'Under'], key=f'multi_dir_{i}')
            with c4:
                line = st.number_input('Line', min_value=0, max_value=250, value=20 if stat_name=='Points' else 5, step=1, key=f'multi_line_{i}')
            legs.append((pid, stats[stat_name], stat_name, direction, int(line)))
    recent_n = st.selectbox('Recent-form sample', [5,10,20], index=1, key='multi_recent_n')
    st.caption('At least 20 = 20 or more. Under 20 = fewer than 20. These are integer-stat thresholds, not Sportsbet decimal lines.')
    # ESPN injuries are current league-wide reports, not game-day confirmed lineups.
    if st.button('Refresh injuries', key='multi_refresh_injuries'):
        st.session_state.pop('multi_injury_cache', None)
    if 'multi_injury_cache' not in st.session_state:
        try:
            reports, updated, _ = nba_injury_reports()
            st.session_state['multi_injury_cache'] = (reports, updated, None)
        except Exception as exc:
            st.session_state['multi_injury_cache'] = ({}, '', str(exc))
    injury_reports, injury_updated, injury_error = st.session_state['multi_injury_cache']
    if injury_error:
        st.warning(f'Injury feed unavailable: {injury_error}. Availability cannot be confirmed.')
    elif injury_updated:
        st.caption(f'ESPN injury feed timestamp: {injury_updated} (UTC). Not a confirmed game-day lineup.')

    # Use both teams' prior box scores. This is a pace PROXY because OREB is missing.
    prior_players = p.copy()
    prior_players['game_date'] = pd.to_datetime(prior_players['date'], errors='coerce').dt.date
    prior_players = prior_players[(prior_players['game_date'].notna()) & (prior_players['game_date'] < matchup_date)]
    prior_players = prior_players[prior_players['min'] > 0].copy()
    pace_games = prior_players.groupby(['game_id','team_id'], as_index=False)[['fga','fta','tov','min']].sum()
    pace_games['elapsed'] = pace_games['min'] / 5
    pace_games['pace'] = ((pace_games['fga'] + 0.44 * pace_games['fta'] + pace_games['tov'])
                          * 48 / pace_games['elapsed']).where(pace_games['elapsed'].between(40,60))
    team_ids = (t.drop_duplicates('team').set_index('team')['team_id'].astype(str).to_dict())
    pace_games['team_id'] = pace_games['team_id'].astype(str)
    team_paces = pace_games.groupby('team_id')['pace'].mean()
    league_pace = float(team_paces.dropna().mean()) if team_paces.notna().any() else float('nan')
    selected_paces = [team_paces.get(team_ids.get(team)) for team in [away, home]]
    if all(pd.notna(v) for v in selected_paces) and pd.notna(league_pace) and league_pace > 0:
        matchup_pace = sum(selected_paces) / 2
        pace_factor = max(0.90, min(1.10, matchup_pace / league_pace))
        st.caption(f'Estimated pace proxy: {away} {selected_paces[0]:.1f} · {home} {selected_paces[1]:.1f} · league {league_pace:.1f}. Relative matchup adjustment {pace_factor:.3f}×.')
    else:
        pace_factor = 1.0
        st.caption('Pace adjustment neutral: insufficient complete team box scores.')
    st.caption('Pace is a proxy (FGA + 0.44×FTA + TOV per 48 minutes), NOT official possessions; missing offensive rebounds inflate its level. Only its relative ratio is used.')

    # Position defence: compare what the SAME opposing players produced against a
    # defence with their normal per-appearance averages, using strictly prior games.
    valid_positions = {'PG','SG','SF','PF','C'}
    defence_baselines = prior_players.groupby('player_id')[list(stats.values())].mean()
    def position_defence_factor(opponent, position, stat):
        if position not in valid_positions or stat not in defence_baselines.columns:
            return 1.0, 0
        against = prior_players[(prior_players['opponent'] == opponent) &
                                (prior_players['position'] == position)].copy()
        against['normal'] = against['player_id'].map(defence_baselines[stat])
        against = against[against['normal'].notna() & (against['normal'] > 0)]
        if against.empty:
            return 1.0, 0
        # Per-appearance production ratio, shrunk toward neutral with 20 samples.
        actual, expected = against[stat].sum(), against['normal'].sum()
        raw_ratio = actual / expected if expected > 0 else 1.0
        reliability = len(against) / (len(against) + 20)
        factor = max(.80, min(1.20, 1 + reliability * (raw_ratio - 1)))
        return factor, len(against)

    if st.button('Analyse multi', type='primary', use_container_width=True):
        results = []
        leg_events = []
        blocked = False
        for pid, stat, stat_name, direction, line in legs:
            player_games = roster_history[roster_history['player_id'].astype(str) == str(pid)].copy()
            player_games = player_games.sort_values(['game_date','game_id'], ascending=False).drop_duplicates('game_id')
            values = pd.to_numeric(player_games[stat], errors='coerce').dropna()
            if len(values) < 3:
                st.warning(f'{players[pid]}: fewer than 3 historical appearances. Cannot estimate this multi.')
                blocked = True
                continue
            team = teams_by_player[pid]
            opponent = home if team == away else away
            position = str(player_games.iloc[0].get('position', '')).upper().strip()
            def_factor, defence_n = position_defence_factor(opponent, position, stat)
            # Points, rebounds, assists and counting stats can respond to possessions.
            # Apply a conservative relative pace adjustment and cap total change.
            total_factor = max(.75, min(1.25, pace_factor * def_factor))
            # Shift each historical observation relative to its season mean. This
            # preserves observed variability instead of treating the mean as certainty.
            season_mean = float(values.mean())
            shifted = (values + season_mean * (total_factor - 1)).clip(lower=0)
            shifted_hits = (shifted >= line) if direction == 'At least' else (shifted < line)
            raw_hits = (values >= line) if direction == 'At least' else (values < line)
            recent_hits = shifted_hits.head(recent_n)
            season_rate = float(raw_hits.mean())
            recent_rate = float(raw_hits.head(recent_n).mean())
            # Beta-binomial style smoothing: blend adjusted historical evidence
            # with the unadjusted season baseline to limit short-sample swings.
            adjusted_rate = float(shifted_hits.mean())
            estimate = (len(shifted_hits)*adjusted_rate + 12*season_rate) / (len(shifted_hits)+12)
            estimate = (len(recent_hits)*float(recent_hits.mean()) + 12*estimate)/(len(recent_hits)+12)
            # Availability: an OUT/Doubtful/Questionable player is not assigned a
            # numerical injury multiplier without minutes and lineup information.
            team_id = str(team_ids.get(team, '')).replace('.0','')
            matching = [r for r in injury_reports.get(team_id, []) if
                        str(r.get('Player','')).casefold().strip() == str(players[pid]).casefold().strip()]
            injury = matching[0].get('Status', 'Reported') if matching else ('Unknown (feed unavailable)' if injury_error else 'Not listed')
            if matching and 'out' in str(injury).lower():
                st.error(f'{players[pid]} is listed OUT by ESPN. Exclude this leg until availability is confirmed.')
                blocked = True
            elif matching:
                st.warning(f'{players[pid]} injury listing: {injury}. Projection does not account for a potential minutes restriction.')
            results.append({'Leg':f'{players[pid]} · {direction} {line} {stat_name}',
                            'Games':len(values), 'Season hit %':round(100*season_rate,1),
                            f'Last {recent_n} hit %':round(100*recent_rate,1),
                            'Pace ×':round(pace_factor,3), 'Defence ×':round(def_factor,3),
                            'Defence sample':defence_n, 'Injury status':injury,
                            'Adjusted hit %':round(100*estimate,1)})
            leg_events.append({'pid':str(pid), 'stat':stat, 'direction':direction,
                               'line':line, 'estimate':float(estimate), 'games':player_games})
        if results:
            st.markdown('#### Individual legs')
            st.dataframe(pd.DataFrame(results), hide_index=True, use_container_width=True)
        if blocked or len(leg_events) != len(legs):
            st.warning('Combined estimate withheld because a selected player is OUT or has insufficient history.')
        else:
            all_game_sets = [set(ev['games']['game_id'].astype(str)) for ev in leg_events]
            common_ids = set.intersection(*all_game_sets) if all_game_sets else set()
            joint_hits = []
            for gid in common_ids:
                outcomes = []
                for ev in leg_events:
                    row = ev['games'][ev['games']['game_id'].astype(str) == gid]
                    if row.empty: break
                    val = float(row.iloc[0][ev['stat']])
                    outcomes.append(val >= ev['line'] if ev['direction']=='At least' else val < ev['line'])
                if len(outcomes) == len(leg_events): joint_hits.append(all(outcomes))
            baseline = float(np.prod([ev['estimate'] for ev in leg_events]))
            m1,m2 = st.columns(2)
            m1.metric('Adjusted independence estimate*', f'{100*baseline:.1f}%')
            if len(joint_hits) >= 5:
                m2.metric('Historical joint hit rate', f'{100*float(np.mean(joint_hits)):.1f}%')
                st.caption(f'{sum(joint_hits)} of {len(joint_hits)} common games hit all legs (unadjusted historical results).')
            else:
                m2.metric('Historical joint hit rate', 'Insufficient data')
                st.caption(f'Only {len(joint_hits)} common historical games; 5 required to show a joint hit rate.')
            if len({(ev['pid'],ev['stat']) for ev in leg_events}) < len(leg_events):
                st.warning('Repeated player/stat legs are strongly dependent. The independence estimate is particularly misleading.')
            st.warning('*Experimental, uncalibrated estimate. Pace and positional defence are capped heuristic adjustments to historical results, not validated predictive effects. Multiplying legs ignores correlations; injuries and minutes changes may substantially alter outcomes. Do not treat this as a reliable betting probability.')
        st.caption('Historical inputs are restricted to before the selected matchup. Injury listings are current ESPN reports and may not describe availability on a historical game date.')
    st.stop()

if st.session_state['page'] == 'Statistics':
    page_banner('Player & Team Statistics', 'Position defence • player averages • opponent analysis')
    tab1,tab2,tab3,tab4=st.tabs(['Defense vs position','Player vs team','Player averages','Team & opponent'])
    with tab1:
        st.subheader('Stats allowed to opposing positions')
        defense=st.selectbox('Defending team',sorted(t.team.unique()),key='defense')
        st.caption('Uses the 2026–27 depth-chart position matched by ESPN player ID when available; otherwise ESPN position. This is not actual on-court defensive assignment.')
        q=p[(p.opponent==defense)&(p['min']>0)].copy()
        positions=['PG','SG','SF','PF','C']
        q['position']=q['position'].fillna('').astype(str).str.upper().str.strip()
        unknown=q[~q.position.isin(positions)]
        q=q[q.position.isin(positions)].copy()
        if q.empty:
            st.warning('No recognised positions were found. Try reloading the season to resolve missing positions from ESPN rosters.')
        else:
            stats={'pts':'PTS','reb':'REB','ast':'AST','threem':'3PM','stl':'STL','blk':'BLK'}
            # Baseline is each individual player's average across ALL games in the loaded season.
            # Comparing to the same players avoids confusing position-wide talent with defense.
            baseline=p[p['min']>0].groupby('player_id')[list(stats)].mean()
            for stat in stats:
                q[f'baseline_{stat}']=q['player_id'].map(baseline[stat])
                q[f'diff_{stat}']=q[stat]-q[f'baseline_{stat}']
            rows=[]
            for pos in positions:
                part=q[q.position==pos]
                row={'Position':pos,'Games':part.game_id.nunique()}
                for stat,label in stats.items():
                    if part.empty:
                        row[f'{label} allowed']=None
                        row[f'{label} vs normal']=None
                    else:
                        # Total positional production per game, including multiple players
                        # at the same listed position. Compare with those SAME players' usual
                        # per-game averages summed within each matchup.
                        per_game=part.groupby('game_id')[[stat,f'diff_{stat}']].sum()
                        row[f'{label} allowed']=round(per_game[stat].mean(),2)
                        row[f'{label} vs normal']=round(per_game[f'diff_{stat}'].mean(),2)
                rows.append(row)
            results=pd.DataFrame(rows)
            st.caption('Allowed = average combined production by players listed at that position per opponent game. Vs normal = average difference from those same players’ season averages. Positive means more allowed than normal; negative means less.')
            show(results)
            stat_choice=st.selectbox('Compare a statistic',list(stats.values()))
            st.bar_chart(results.set_index('Position')[[f'{stat_choice} allowed',f'{stat_choice} vs normal']])
            pos=st.selectbox('Explore individual performances',positions)
            detail=q[q.position==pos].copy()
            if detail.empty:
                st.info('No player records at this position. ESPN may not have supplied a roster position for these athletes.')
            else:
                cols=['date','player','team','pts','diff_pts','reb','diff_reb','ast','diff_ast','threem','diff_threem','min']
                show(detail[cols].rename(columns={'diff_pts':'PTS vs normal','diff_reb':'REB vs normal','diff_ast':'AST vs normal','diff_threem':'3PM vs normal'}).sort_values('date',ascending=False))
        if not unknown.empty:
            st.warning(f'{len(unknown)} player-game records still have unknown positions and were excluded. The position CSV or ESPN roster may be incomplete.')
            with st.expander('See players with missing positions'):
                show(unknown[['player','team','position']].drop_duplicates())
    with tab2:
        st.subheader('Player vs opposing team')
        player=st.selectbox('Player',sorted(p.player.unique()),key='player_match')
        opponent=st.selectbox('Opponent',sorted(t.team.unique()),key='opp_match')
        q=filters(p[(p.player==player)&(p.opponent==opponent)],'match_sample')
        if q.empty:st.info('No games found for this matchup and sample.')
        else:
            a,b,c,d=st.columns(4)
            a.metric('Games',q.game_id.nunique());b.metric('PPG',f'{q.pts.mean():.1f}');c.metric('RPG',f'{q.reb.mean():.1f}');d.metric('APG',f'{q.ast.mean():.1f}')
            show(q[['date','team','opponent','pts','reb','ast','stl','blk','threem','threea','min']])
    with tab3:
        st.subheader('Player season and recent averages')
        player=st.selectbox('Player',sorted(p.player.unique()),key='player_avg')
        q=filters(p[p.player==player],'player_sample')
        if q.empty:st.info('No games found.')
        else:
            a,b,c,d=st.columns(4)
            a.metric('PPG',f'{q.pts.mean():.1f}');b.metric('RPG',f'{q.reb.mean():.1f}');c.metric('APG',f'{q.ast.mean():.1f}');d.metric('3PM',f'{q.threem.mean():.1f}')
            show(averages(q))
            st.line_chart(q.sort_values('date').set_index('date')[['pts','reb','ast']])
            show(q[['date','opponent','pts','reb','ast','threem','min']])
    with tab4:
        st.subheader('Team production and opponent production')
        team=st.selectbox('Team',sorted(t.team.unique()),key='team')
        games=t[t.team==team].sort_values('date',ascending=False)
        sample=st.selectbox('Games',['All games','Last 5','Last 10','Last 20','Home','Away'],key='team_sample')
        if sample.startswith('Last'):games=games.head(int(sample.split()[1]))
        elif sample=='Home':games=games[games.home]
        elif sample=='Away':games=games[~games.home]
        own=p.merge(games[['game_id','team_id']],on=['game_id','team_id'])
        opposing=p.merge(games[['game_id','opponent_id']],left_on=['game_id','team_id'],right_on=['game_id','opponent_id'])
        if games.empty:st.info('No games found.')
        else:
            a,b,c,d=st.columns(4)
            a.metric('Points scored',f'{games.points.mean():.1f}');b.metric('Points allowed',f'{games.opp_points.mean():.1f}')
            c.metric('Point differential',f'{(games.points-games.opp_points).mean():+.1f}');d.metric('Games',len(games))
            records=[]
            for label,df in [('Team',own),('Opponents',opposing)]:
                count=len(games)
                vals={k:df[k].sum()/count for k in ['reb','ast','stl','blk','tov','threem','threea','fgm','fga','fta']}
                possessions=df.fga.sum()-df.reb.sum()*0 # corrected offensive boards unavailable in this version
                # Possession estimate excludes OREB because team rebound split is not reliably exposed in all player boxes.
                poss=(df.fga.sum()+0.44*df.fta.sum()+df.tov.sum())/count
                records.append({'Side':label,'REB':vals['reb'],'AST':vals['ast'],'STL':vals['stl'],'BLK':vals['blk'],'TOV':vals['tov'],'3PM':vals['threem'],'FGA':vals['fga'],'FG%':100*df.fgm.sum()/max(df.fga.sum(),1),'Possessions proxy*':poss})
            show(pd.DataFrame(records))
            st.caption('*Possessions proxy = FGA + 0.44×FTA + TOV; not true possessions or offensive rating because offensive rebounds are not subtracted.')
            show(games[['date','opponent','home','points','opp_points']])

    st.stop()

if st.session_state['page'] == 'Team rankings':
    st.divider()
    page_banner('Team Rankings', 'League-wide offensive and defensive matchup rankings')
    st.caption('Rankings are computed from the loaded season. Offensive rank 1 = most produced; opponent rank 1 = most allowed (easiest matchup). Rankings only cover teams with data; 30-team completeness is shown below.')
    nba_t = nba_only(t)
    nba_p = nba_only(p)
    team_count = nba_t['team_id'].astype(str).nunique()
    if team_count < 30:
        st.warning(f'Only {team_count} of 30 NBA teams have completed game records. Rankings are provisional.')
    rank_stats={'Points':'pts','Rebounds':'reb','Assists':'ast','3-pointers made':'threem','Steals':'stl','Blocks':'blk','Turnovers':'tov'}
    metric=st.selectbox('Statistic to rank',list(rank_stats),key='rank_metric')
    stat=rank_stats[metric]
    if metric=='Points':
        off=nba_t.groupby('team_id')['points'].mean().rename('Scored per game')
        allowed=nba_t.groupby('team_id')['opp_points'].mean().rename('Allowed per game')
    else:
        team_game=nba_p.groupby(['game_id','team_id','opponent_id'],as_index=False)[stat].sum()
        off=team_game.groupby('team_id')[stat].mean().rename('Scored per game')
        allowed=team_game.groupby('opponent_id')[stat].mean().rename('Allowed per game')
    ranking=pd.concat([off,allowed],axis=1)
    ranking.index=ranking.index.astype(str)
    ranking=ranking.loc[ranking.index.isin(NBA_TEAM_IDS)].copy()
    # Map the ID back to one canonical display name per franchise.
    team_names=(nba_t.drop_duplicates('team_id').assign(team_id=lambda d:d['team_id'].astype(str))
                .set_index('team_id')['team'].to_dict())
    ranking['team']=ranking.index.map(team_names)
    ranking=ranking.dropna(subset=['team'])
    ranking['Offense rank']=ranking['Scored per game'].rank(ascending=False,method='min').astype('Int64')
    ranking['Allowed rank (most allowed = 1)']=ranking['Allowed per game'].rank(ascending=False,method='min').astype('Int64')
    ranking=ranking.reset_index(drop=True)
    if ranking.empty:
        st.info('No completed NBA-vs-NBA games are available for this season and statistic.')
    else:
        ra,rb=st.columns(2)
        teams=sorted(ranking.team.unique())
        with ra: rank_team_a=st.selectbox('Team A',teams,key='rank_a')
        with rb: rank_team_b=st.selectbox('Team B',teams,index=min(1,len(teams)-1),key='rank_b')
        for team_name in [rank_team_a,rank_team_b]:
            rr=ranking[ranking.team==team_name].iloc[0]
            st.write(f"**{team_name}** — Offense: #{rr['Offense rank']} ({rr['Scored per game']:.1f}/game); Allowed: #{rr['Allowed rank (most allowed = 1)']} ({rr['Allowed per game']:.1f}/game)")
        show(ranking.sort_values('Offense rank'))

    st.stop()

if st.session_state['page'] == 'Projections':
    st.divider()
    page_banner('Matchup Projections', 'Experimental player and team scoring estimates')
    st.caption('Experimental statistical estimates, not betting advice. Uses historical box scores; no injuries, confirmed lineups, odds, or real-time pace adjustments.')
    left,right,third=st.columns(3)
    with left:
        target_player=st.selectbox('Player to project',sorted(p.player.unique()),key='predict_player')
    with right:
        target_opponent=st.selectbox('Upcoming opponent',sorted(t.team.unique()),key='predict_opponent')
    with third:
        recent_window=st.selectbox('Recent form window',[5,10,20],index=1,key='predict_window')
    player_games=p[p.player==target_player].sort_values(['date','game_id'],ascending=False).copy()
    player_games=player_games[player_games['min']>0]
    if len(player_games)<3:
        st.warning('At least 3 appearances with recorded minutes are required for a projection.')
    else:
        position=player_games.iloc[0]['position']
        season_base=player_games
        recent=player_games.head(recent_window)
        vs_opp=player_games[player_games.opponent==target_opponent]
        opp_pos=p[(p.opponent==target_opponent)&(p.position==position)&(p['min']>0)]
        league_pos=p[(p.position==position)&(p['min']>0)]
        stats={'pts':'Points','reb':'Rebounds','ast':'Assists','threem':'3-pointers made','stl':'Steals','blk':'Blocks','tov':'Turnovers'}
        rows=[]
        for key,label in stats.items():
            season_avg=season_base[key].mean()
            recent_avg=recent[key].mean()
            # Stabilize the opponent-position effect with 20 pseudo-appearances.
            opp_avg=opp_pos[key].mean() if len(opp_pos) else float('nan')
            league_avg=league_pos[key].mean() if len(league_pos) else float('nan')
            ratio=(opp_avg/league_avg) if pd.notna(opp_avg) and pd.notna(league_avg) and league_avg>0 else 1.0
            reliability=len(opp_pos)/(len(opp_pos)+20)
            defense_multiplier=1+reliability*(ratio-1)
            defense_multiplier=max(0.75,min(1.25,defense_multiplier))
            base=.65*season_avg+.35*recent_avg
            # Matchup history gets a modest, sample-size-dependent weight.
            h2h_weight=min(0.15,len(vs_opp)/(len(vs_opp)+15))
            blended=(1-h2h_weight)*base+h2h_weight*(vs_opp[key].mean() if len(vs_opp) else base)
            estimate=max(0,blended*defense_multiplier)
            variability=player_games[key].std(ddof=1)
            low=max(0,estimate-variability) if pd.notna(variability) else estimate
            high=estimate+variability if pd.notna(variability) else estimate
            rows.append({'Stat':label,'Projection':round(estimate,1),'Typical low*':round(low,1),'Typical high*':round(high,1),'Season avg':round(season_avg,1),'Last '+str(recent_window):round(recent_avg,1),'Vs opponent':round(vs_opp[key].mean(),1) if len(vs_opp) else None,'Opponent vs '+str(position):round(opp_avg,1) if pd.notna(opp_avg) else None})
        a,b,c,d=st.columns(4)
        for metric,col in zip(rows[:4],[a,b,c,d]):
            col.metric(metric['Stat'],f"{metric['Projection']:.1f}")
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        st.caption(f'Based on {len(player_games)} player games, {len(recent)} recent games, {len(vs_opp)} head-to-head games and {len(opp_pos)} opposing {position} player-games. *Typical low/high = projection ± historical single-game standard deviation, NOT a calibrated confidence interval.')
        st.info('Method: 65% season form + 35% recent form; up to 15% weight on head-to-head history; shrink opponent-position effect toward league average (20 pseudo-games), capped at ±25%. No future information is used. These weights are heuristics and have not been backtested.')

    st.subheader('Team scoring matchup estimate')
    team_a,team_b=st.columns(2)
    with team_a:
        offense=st.selectbox('Scoring team',sorted(t.team.unique()),key='predict_team')
    with team_b:
        defense_team=st.selectbox('Defending team',sorted(t.team.unique()),key='predict_team_opp')
    if offense==defense_team:
        st.info('Choose two different teams.')
    else:
        off=t[t.team==offense].sort_values('date',ascending=False)
        deff=t[t.team==defense_team].sort_values('date',ascending=False)
        if len(off)>=3 and len(deff)>=3:
            offensive_score=.65*off.points.mean()+.35*off.head(10).points.mean()
            defensive_allow=.65*deff.opp_points.mean()+.35*deff.head(10).opp_points.mean()
            predicted=(offensive_score+defensive_allow)/2
            st.metric(f'{offense} projected points against {defense_team}',f'{predicted:.1f}')
            st.caption(f'{offense} recent-weighted scoring: {offensive_score:.1f}; {defense_team} recent-weighted points allowed: {defensive_allow:.1f}. Simple unvalidated midpoint; does not account for injuries, pace, rest or home court.')
        else:
            st.warning('Insufficient team games for an estimate.')
