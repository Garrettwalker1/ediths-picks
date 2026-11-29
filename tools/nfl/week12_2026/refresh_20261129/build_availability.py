import json,pathlib,urllib.request,datetime,hashlib,re,gzip
from bs4 import BeautifulSoup
P=pathlib.Path(__file__).resolve().parent;R=pathlib.Path('/tmp/edith');S=P/'sources';S.mkdir(parents=True,exist_ok=True)
now=datetime.datetime.now(datetime.timezone.utc);stamp=now.isoformat();model=json.load(open(P/'td_week12_primary.json'));base=json.load(open(P/'td_projection_snapshot.json'));allrows=model['ranked']+model['excluded']+model['unranked'];future=[r for r in allrows if datetime.datetime.fromisoformat(r['kick'].replace('Z','+00:00'))>now];teams=sorted({r['team'] for r in future});manifest=[]
def fetch(u,name):
 fresh=S/('league-injury.html.gz' if name=='nfl-week12.html' else name)
 orig=pathlib.Path('/tmp/edith/tools/nfl/week12_2026/injury_update_20261128/sources')/(name+'.gz')
 f=fresh if fresh.exists() else orig
 d=gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_bytes()
 manifest.append(dict(url=u,path=str(f.relative_to(R)),observed_at=datetime.datetime.fromtimestamp(f.stat().st_mtime,datetime.timezone.utc).isoformat(),sha256=hashlib.sha256(d).hexdigest()));return d
def norm(s):return re.sub('[^a-z0-9]','',s.lower()).removesuffix('jr').removesuffix('iii').removesuffix('ii')
u='https://www.nfl.com/news/nfl-week-12-injury-report-2026-season';html=fetch(u,'nfl-week12.html');soup=BeautifulSoup(html,'html.parser');mapping=dict(zip(['SAINTS','BENGALS','RAVENS','TEXANS','GIANTS','COLTS','JETS','DOLPHINS','FALCONS','VIKINGS','TITANS','JAGUARS','PATRIOTS','CHARGERS','COMMANDERS','CARDINALS','SEAHAWKS','49ERS','RAIDERS','BROWNS','PANTHERS','BUCCANEERS'],['NO','CIN','BAL','HOU','NYG','IND','NYJ','MIA','ATL','MIN','TEN','JAX','NE','LAC','WSH','ARI','SEA','SF','LV','CLE','CAR','TB']))
reports=[]
for h in soup.select('h3'):
 t=mapping.get(h.get_text(strip=True));ul=h.find_next_sibling('ul')
 if t not in teams or ul is None:continue
 for li in ul.select('li'):
  strong=li.find('strong');status=strong.get_text(strip=True).strip(':') if strong else None
  if status not in ['OUT','DOUBTFUL','QUESTIONABLE']:raise ValueError('Unexpected status')
  for a in li.select('a[href*="/players/"]'):reports.append(dict(team=t,player=a.get_text(' ',strip=True),designation=status,url=u))
assert {r['team'] for r in reports}==set(teams),teams
rosters={};unmatched=[]
for t in teams:
 code='lar' if t=='LA' else t.lower();url=f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{code}/roster';j=json.loads(fetch(url,f'roster-{t}.json'));assert j['season']['year']==2026
 roster=[a for g in j['athletes'] for a in g.get('items',[])];rosters[t]=roster
 for r in [r for r in reports if r['team']==t]:
  matches=[a for a in roster if norm(a['fullName'])==norm(r['player'])]
  if len(matches)!=1:unmatched.append(dict(r,reason='No unique current roster identity'));continue
  a=matches[0];r.update(espn_id=str(a['id']),position=a['position']['abbreviation'],roster_url=url)
  bs=[x for x in base['rows']+base['coverage']['unranked_no_history'] if x['team']==t and str(x.get('espn_id'))==r['espn_id']]
  if len(bs)==1:r['player_id']=bs[0].get('player_id')
lookup={(r['team'],r.get('player_id')):r for r in reports if r.get('player_id')};rows=[]
for r in future:
 k=(r['team'],r.get('player_id'));status=lookup.get(k);roster=next((a for a in rosters[r['team']] if str(a['id'])==str(next((b.get('espn_id') for b in base['rows']+base['coverage']['unranked_no_history'] if b.get('player_id')==r.get('player_id') and b['team']==r['team']),None))),None)
 tags=(roster or {}).get('injuries',[]);ir=any(i.get('status') in ['Injured Reserve','Reserve/Physically Unable to Perform','Physically Unable to Perform'] for i in tags)
 out=status and status['designation']=='OUT';row=dict(player=r['player'],player_id=r.get('player_id'),team=r['team'],opp=r['opp'],position=r.get('pos'),kickoff=r['kick'],raw_primary=r.get('primary'),raw_baseline=r.get('baseline'),designation=status['designation'] if status else None,formal_status_url=u if status else None,current_roster_tags=tags,current_roster_url=f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{r["team"].lower()}/roster',expected_participation=0 if out else None,adjusted_td_probability=0 if out else None,adjustment_kind='formal_out_participation_zero' if out else 'unavailable',ir_tag=ir,checked_at=stamp)
 row['note']='Formal Week12 Out: zero expected participation, not a sportsbook settlement or void probability.' if out else 'Formal '+status['designation']+': no supported play probability or workload assumption.' if status else 'Not named in the checked formal report. This is not game-day clearance; no injury-adjusted percentage is available.'
 rows.append(row)
roles=[('SF','Mac Jones','Brock Purdy','https://www.49ers.com/news/brock-purdy-out-mac-jones-to-start-vs-seahawks-practice-report-seavssf'),('LAC','DJ Uiagalelei','Justin Herbert','https://www.chargers.com/news/dj-uiagalelei-justin-herbert-starter-jim-harbaugh')]
for i,(_,_,_,url) in enumerate(roles):fetch(url,f'owning-qb-{i}.html')
fetch('https://www.patriots.com/news/injury-report-analysis-patriots-rule-out-four-players-and-list-four-players-as-questionable-for-week-12-matchup-vs-the-chargers','owning-ne.html');fetch('https://www.jaguars.com/news/friday-quick-hits-tuten-out-sunday','owning-jax.html');fetch('https://www.chargers.com/team/injury-report/','owning-lac.html')
impact=[]
for t in teams:
 outs=[r for r in rows if r['team']==t and r['designation']=='OUT'];qs=[r for r in reports if r['team']==t and r.get('position') in ['QB','RB','WR','TE'] and r['designation']!='OUT']
 sums={k:0.0 for k in ['targets_share','carries_share','target_rz_share','carry_rz_share','target_gl_share','carry_gl_share']};missing=[]
 for r in outs:
  m=next((x for x in future if x['team']==t and x.get('player_id')==r['player_id']),None)
  if m and m.get('features'):
   for k in sums:sums[k]+=m['features'][k]
  else:missing.append(r['player'])
 qb=[r['player'] for r in outs if r['position']=='QB'];impact.append(dict(team=t,formal_out_players=[r['player'] for r in outs],quarterback_out=qb,uncertain_skill_players=[r['player'] for r in qs],historical_shares_of_out_rankable_players=sums,share_missing_players=missing,adjusted_probability=None,share_note='Observed season-to-date shares in frozen model inputs for rankable Out players only. Not next-game vacated volume, an allocation, or a TD-probability transfer. Prior absences already affect these inputs.',numerical_dependency='No fitted player-specific successor expectation, play probability, QB-to-TD mapping or baseline-mixture alignment. Other OL/defensive injuries are listed separately in report; no numerical effect.'))
out=dict(updated_at=stamp,season=2026,week=12,kind='Limited injury participation update; teammate and QB numerical response unfinished',frozen_model_sha256=hashlib.sha256((P/'td_week12_primary.json').read_bytes()).hexdigest(),policy='Formal Out gives zero expected participation and zero scoring chance conditional on not playing, not a bet settlement probability. All other adjusted probabilities remain null. No redistribution or refit.',rows=rows,team_impacts=impact,formal_reports=reports,unmapped_report_identities=unmatched,role_updates=[dict(team=t,starter=st,out_qb=q,url=url,numeric_effect=None) for t,st,q,url in roles],source_manifest=manifest)
(P/'injury_update.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print('teams',len(teams),'reports',len(reports),'roster misses',unmatched,'rows',len(rows),'OUT',[(r['team'],r['player'],r['raw_primary']) for r in rows if r['designation']=='OUT']);print('uncertain',[(r['team'],r['player']) for r in rows if r['designation'] in ['QUESTIONABLE','DOUBTFUL']])
