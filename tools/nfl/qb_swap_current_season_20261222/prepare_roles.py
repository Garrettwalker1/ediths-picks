import re,json,csv,gzip,pathlib,sys,hashlib
p=pathlib.Path(__file__).resolve().parent;r=p.parents[2];c=r/'tools/nfl/current_season_20261222/sources';w=r/'tools/nfl/week16_2026'; src=json.load(open(sys.argv[1])); paper=next(a for a in src if a['url']=='https://lineupfield.com/starting-quarterbacks/'); table={s[1].strip():re.sub(r'^#\d+ ','',s[2].strip()) for l in paper['text'].splitlines() if l.startswith('|') and 'Wk 16' in l for s in [l.split('|')]}; assert len(table)==32; norm=lambda t:re.sub(r'[^a-z0-9]','',t.lower().removesuffix(' sr.')); rs=json.load(gzip.open(w/'current_rosters.json.gz','rt')); gs=list(csv.DictReader(open(c/'games.csv'))); hist={}; orig={};
for g in sorted(gs,key=lambda a:a['gameday']):
 if g['season']!='2026' or g['game_type']!='REG' or not g['home_score']:continue
 for side in ('home','away'):
  t=g[side+'_team']; hist[t]=(g['game_id'],g[side+'_qb_id'],g[side+'_qb_name']);orig.setdefault(t,hist[t]);
core=json.load(open(c.parent/'current_forecasts.json')); expected={x[k+'_abbr'] for x in core['games'] for k in ('home','away')}; assert {v.replace('WSH','WAS') for v in rs}==expected; statnames={x['player_id']:x['player_display_name'] for x in csv.DictReader(open(c/'player_stats_2026.csv'))}; m=list(csv.DictReader(open(c/'players.csv'))); role={}; issues=[]
for t,a in rs.items():
 assert a['season']['year']==2026 and a['team']['abbreviation'].replace('LAR','LA').replace('WSH','WAS')==t.replace('WSH','WAS'); k=t.replace('WSH','WAS'); gid,pid,name=hist[k]; opener=orig[k][1]; listed=table[a['team']['name']]
 if pid==opener and norm(listed)==norm(name):continue
 matches=[x for x in m if x['gsis_id']==pid]; assert len(matches)==1; eid=matches[0]['espn_id'].split('.')[0]; roster=[x for g in a['athletes'] for x in g.get('items',[]) if str(x['id'])==eid and x['position']['abbreviation']=='QB'];
 if norm(listed)!=norm(name) or len(roster)!=1:
  issues.append(dict(team=t,last_game=gid,last_starter=name,depth_chart_listed=listed,owning_team_roster_matches=len(roster),status='conflicting or incomplete role evidence; no numerical scenario'));continue
 role[k]=dict(player_id=pid,starter=statnames[pid],role_status='conditional_latest_completed_start_and_dated_secondary_depth_chart_not_week16_clearance',last_completed_game=gid,evidence='Latest completed start matches the dated secondary depth chart and current ESPN owning-team roster by stable IDs. This does not make the Week 16 starting role or injury/availability official. Same-season performance may include another team. Numerical effect conditional on the named player starting.',urls=[paper['url'],f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{"lar" if t=="LA" else t.lower()}/roster','https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv']);
news={a['url']:a['text'] for a in src if not a.get('error')}
for t,name,url,token in [
 ('ARI','Carson Beck','https://www.nfl.com/news/nfl-news-roundup-latest-league-updates-from-monday-dec-21','QB Carson Beck will start next Sunday'),
 ('PIT','Will Howard','https://www.nfl.com/news/steelers-will-howard-starting-qb-panthers-mason-rudolph-injury','Pittsburgh will start Will Howard'),
 ('PHI','Tanner McKee','https://www.nfl.com/news/eagles-qb-joe-milton-high-ankle-sprain-out-2026-season-tanner-mckee','Tanner McKee would be in line to start')]:
 assert token in news[url]; rr=[x for grp in rs[t]['athletes'] for x in grp.get('items',[]) if x.get('fullName')==name and x['position']['abbreviation']=='QB']; assert len(rr)==1,(t,name,rr); eid=str(rr[0]['id']); pid,={x['gsis_id'] for x in m if x['espn_id'].split('.')[0]==eid and x['gsis_id']}; assert statnames.get(pid,name)==name
 role[t]=dict(player_id=pid,starter=name,role_status='conditional_reported_expected_not_confirmed' if t=='PHI' else 'named_starter_team_source',last_completed_game=hist[t][0],evidence=('NFL.com reports McKee in line to start, not official clearance.' if t=='PHI' else 'Head coach named the starter, reported by NFL.com. Not a final active list.'),urls=[url]); issues=[x for x in issues if x['team']!=t]
(p/'roles_input.json').write_text(json.dumps(role,indent=2)+'\n');(p/'role_gaps.json').write_text(json.dumps(issues,indent=2)+'\n'); print('role cases',list(role),'unresolved',issues)
