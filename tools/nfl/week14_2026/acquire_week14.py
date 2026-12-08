"""Week14 acquisition: current ESPN rosters for playing teams, IR/Out tags, defense TD ranks. No model inputs beyond the locked Oct29 build."""
import pathlib,json,datetime,requests,hashlib,gzip,concurrent.futures
import pandas as pd
R=pathlib.Path(__file__).resolve().parents[3];P=pathlib.Path(__file__).parent;S=P/'sources';CS=R/'tools/nfl/current_season_20261208/sources'
ev=json.load(open(CS/'week14.json'));teams=sorted({c['team']['abbreviation'].replace('LAR','LA') for e in ev['events'] for c in e['competitions'][0]['competitors']})
manifest={};rosters={}
def fetch(t):
 u='https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/'+('lar' if t=='LA' else t.lower())+'/roster';at=datetime.datetime.now(datetime.timezone.utc).isoformat();r=requests.get(u,timeout=100);r.raise_for_status();(S/f'roster-{t}.json').write_bytes(r.content);return t,u,at,r.content
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for t,u,at,b in ex.map(fetch,teams):
  manifest[f'roster-{t}.json']=dict(url=u,requested_at=at,received_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b));j=json.loads(b);assert j['season']['year']==2026;rosters[t]=j
(S/'source_manifest.json').write_text(json.dumps(manifest,indent=2))
(P/'current_rosters.json.gz').write_bytes(gzip.compress(json.dumps(rosters).encode()))
tags=[]
for t,j in rosters.items():
 for gr in j['athletes']:
  for a in gr.get('items',[]):
   pos=a.get('position',{}).get('abbreviation');inj=a.get('injuries') or []
   if pos in ['QB','RB','WR','TE'] and any(i.get('status') in ('Injured Reserve','Out') for i in inj):tags.append(dict(team=t,player=a['fullName'],espn_id=str(a['id']),status=a.get('status'),injuries=[dict(status=i.get('status'),date=i.get('date')) for i in inj],evidence='dated ESPN current roster; not formal Week14 gameday clearance',source_url=manifest[f'roster-{t}.json']['url']))
(P/'roster_injury_tags.json').write_text(json.dumps(tags,indent=1)+'\n');(P/'confirmed_unavailable.json').write_text('[]')
# defense TD ranks weeks 1-13, all-position rushing/passing TDs allowed per game
p=pd.read_parquet(CS/'pbp_2026.parquet',columns=['game_id','season_type','week','defteam','rush_touchdown','pass_touchdown','two_point_attempt','play_type']);p=p[(p.season_type=='REG')&(p.week<14)&(p.two_point_attempt!=1)&p.play_type.isin(['run','pass'])];p['defteam']=p.defteam.replace({'WAS':'WSH','LAR':'LA'})
out={'scope':'All-position rushing or passing TDs allowed/game, REG weeks1-13; rank1fewest/32most, average ties. Passing TD allowed is not receiving-TD defense specific to WR/TE/RB.','source_url':'https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_2026.parquet','metrics':{}}
for k,c in [('rush','rush_touchdown'),('pass','pass_touchdown')]:
 g=p.groupby('defteam').agg(games=('game_id','nunique'),tds=(c,'sum'));g['per_game']=g.tds/g.games;g['rank']=g.per_game.rank(method='average');
 mn=g.per_game.rank(method='min');mx=g.per_game.rank(method='max')
 out['metrics'][k]={t:dict(games=int(r.games),tds=int(r.tds),per_game=float(r.per_game),rank=float(r['rank']),rank_low=int(mn[t]),rank_high=int(mx[t])) for t,r in g.iterrows()}
(P/'defense_td_rank_details.json').write_text(json.dumps(out,indent=1)+'\n')
print(len(teams),len(tags),len(out['metrics']['pass']))
