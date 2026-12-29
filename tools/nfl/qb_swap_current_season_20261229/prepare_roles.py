import re,json,csv,gzip,pathlib,sys
p=pathlib.Path(__file__).resolve().parent;r=p.parents[2];c=r/'tools/nfl/current_season_20261229/sources';w=r/'tools/nfl/week17_2026'; src=json.load(open(sys.argv[1])); paper=next(a for a in src if a['url']=='https://lineupfield.com/starting-quarterbacks/'); table={s[1].strip():re.sub(r'^#\d+ ','',s[2].strip()) for l in paper['text'].splitlines() if l.startswith('|') and 'Wk 17' in l for s in [l.split('|')]}; assert len(table)==32; norm=lambda t:re.sub(r'[^a-z0-9]','',t.lower().removesuffix(' sr.')); rs=json.load(gzip.open(w/'current_rosters.json.gz','rt')); gs=list(csv.DictReader(open(c/'games.csv'))); hist={}; orig={}
for g in sorted(gs,key=lambda a:a['gameday']):
 if g['season']!='2026' or g['game_type']!='REG' or not g['home_score']:continue
 for side in ('home','away'):
  t=g[side+'_team']; hist[t]=(g['game_id'],g[side+'_qb_id'],g[side+'_qb_name']);orig.setdefault(t,hist[t])
core=json.load(open(c.parent/'current_forecasts.json')); expected={x[k+'_abbr'] for x in core['games'] for k in ('home','away')}; assert {v.replace('WSH','WAS') for v in rs}==expected; statnames={x['player_id']:x['player_display_name'] for x in csv.DictReader(open(c/'player_stats_2026.csv'))}; m=list(csv.DictReader(open(c/'players.csv'))); role={}; issues=[]
url=lambda t:f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{"lar" if t=="LA" else t.lower()}/roster'
for t,a in rs.items():
 assert a['season']['year']==2026; k=t.replace('WSH','WAS'); gid,pid,name=hist[k]; listed=table[a['team']['name']]
 if pid==orig[k][1] and norm(listed)==norm(name):continue
 x,=[x for x in m if x['gsis_id']==pid]; eid=x['espn_id'].split('.')[0]; roster=[y for g in a['athletes'] for y in g.get('items',[]) if str(y['id'])==eid and y['position']['abbreviation']=='QB']
 if norm(listed)!=norm(name) or len(roster)!=1:
  issues.append(dict(team=t,last_game=gid,last_starter=name,depth_chart_listed=listed,owning_team_roster_matches=len(roster),status='conflicting or incomplete role evidence; no numerical scenario'));continue
 role[k]=dict(player_id=pid,starter=statnames[pid],role_status='conditional_latest_completed_start_and_dated_secondary_depth_chart_not_week17_clearance',last_completed_game=gid,evidence='Latest completed start matches the dated secondary depth chart and current ESPN owning-team roster by stable IDs. This does not make the Week 17 starting role or availability official. Same-season performance may include another team.',urls=[paper['url'],url(t),'https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv'])
news={a['url']:a['text'] for a in src if not a.get('error')}
NB='https://www.nbcsports.com/'
NAMED='named_starter_team_source'; EXP='conditional_reported_expected_not_confirmed'
for t,name,u,token,status,ev in [
 ('ARI','Carson Beck',NB+'nfl/profootballtalk/rumor-mill/news/carson-beck-will-start-at-qb-for-cardinals-in-week-17','get another start',NAMED,'Head coach named Beck for Week 17 (NBC Sports, Dec 28).'),
 ('PIT','Drew Allar','https://www.espn.com/nfl/story/_/id/50896428/steelers-stick-drew-allar-qb1-week-17','stick with',NAMED,'Head coach said Allar starts Week 17 (ESPN, Dec 27).'),
 ('PHI','Tanner McKee',NB+'fantasy/football/player-news/2026-12-28/sirianni-confirms-mckee-as-starter-for-week-17','will start in Week 17',NAMED,'Head coach said McKee starts Week 17 (NBC Sports, Dec 28).'),
 ('IND','Anthony Richardson','https://www.indystar.com/story/sports/nfl/colts/2026/12/28/anthony-richardson-will-remaining-colts-starting-quarterback-vs-browns/93366755007/','remain the starting quarterback',NAMED,'Head coach confirmed Richardson remains the starter (IndyStar, Dec 28).'),
 ('ATL','Daniel Jones','https://www.atlantafalcons.com/news/daniel-jones-to-start-final-two-games-2026-season','Daniel Jones',NAMED,'Team site: head coach confirmed Jones starts (Dec 27). Practice-squad elevation still applies.'),
 ('NO','Spencer Rattler',NB+'nfl/profootballtalk/rumor-mill/news/tyler-shough-will-not-return-in-week-17-not-ruled-out-for-season-finale','will not return in Week 17',EXP,'Coach ruled Shough out of Week 17; Rattler has been filling in (NBC Sports, Dec 28).'),
 ('NE','Tommy DeVito','https://www.nfl.com/news/mike-vrabel-drake-maye-wont-practice-week-17-patriots','practicing this week',EXP,'Coach says Maye will not practice this week. DeVito expected, not named; he was pulled from the last game.'),
 ('MIA','Kyle McCord','https://apnews.com/article/dolphins-malik-willis-nfl-5d0fd5fda77804f6dd8c61da46f62420','shutting down',EXP,'AP source says Willis is shut down for the season (Dec 28); McCord expected, not named by the team.'),
]:
 assert token in news[u],(t,token); k=t; rr=[y for g in rs[t]['athletes'] for y in g.get('items',[]) if norm(y.get('fullName',''))==norm(name) and y['position']['abbreviation']=='QB']; assert len(rr)==1,(t,name,len(rr)); eid=str(rr[0]['id']); pid,={x['gsis_id'] for x in m if x['espn_id'].split('.')[0]==eid and x['gsis_id']}
 issues=[x for x in issues if x['team']!=t]
 if pid==orig[k][1] and pid==hist[k][1]: role.pop(k,None); continue
 if pid not in statnames: issues.append(dict(team=t,starter=name,status='no current-season passing data; no numerical scenario'));role.pop(k,None);continue
 role[k]=dict(player_id=pid,starter=statnames[pid],role_status=status,last_completed_game=hist[k][0],evidence=ev,urls=[u,url(t)])
if 'BAL' in role: role['BAL']['evidence']+=' Ravens confirm Lamar Jackson will not play again this season.'; role['BAL']['urls'].append('https://www.baltimoreravens.com/news/lamar-jackson-done-for-2026-derrick-henry-still-confident-bilhal-kone-joins-53-week-17')
if 'NYG' in role: role['NYG']['evidence']+=' McCarthy hurt his throwing thumb late on Dec 28; testing was pending, so his Week 17 start is in doubt.'; role['NYG']['urls'].append('https://www.espn.com/nfl/story/_/id/50907648/giants-qb-jj-mccarthy-injures-right-thumb-loss-lions')
(p/'roles_input.json').write_text(json.dumps(role,indent=2)+'\n');(p/'role_gaps.json').write_text(json.dumps(issues,indent=2)+'\n'); print('role cases',{t:v['starter'] for t,v in role.items()},'unresolved',issues,'openers',{t:orig[t][2] for t in ('NYJ','NYG','MIN','CIN','BAL','MIA','NE')})
