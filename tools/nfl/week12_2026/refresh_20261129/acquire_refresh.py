import pathlib,json,datetime,requests,hashlib,gzip,concurrent.futures
R=pathlib.Path('/tmp/edith');O=R/'tools/nfl/week12_2026';P=O/'refresh_20261129';S=P/'sources';S.mkdir(parents=True,exist_ok=True)
manifest={};base=json.load(open(R/'tools/nfl/current_season_20261124/sources/source_manifest.json'));urls={k:v['url']for k,v in base.items()if 'url'in v and k not in ['week11.json']};urls['pbp_2026.parquet']='https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_2026.parquet'
def fetch(k,u):
 at=datetime.datetime.now(datetime.timezone.utc).isoformat();r=requests.get(u,timeout=100);r.raise_for_status();(S/k).write_bytes(r.content);return k,dict(url=u,requested_at=at,received_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=hashlib.sha256(r.content).hexdigest(),bytes=len(r.content))
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as ex:
 for k,v in ex.map(lambda kv:fetch(*kv),urls.items()):manifest[k]=v;print(k,v['bytes'],flush=True)
ev=json.load(open(S/'week12.json'));now=datetime.datetime.now(datetime.timezone.utc);teams={c['team']['abbreviation'].replace('LAR','LA')for e in ev['events']if e['status']['type']['state']=='pre'and datetime.datetime.fromisoformat(e['date'].replace('Z','+00:00'))>now for c in e['competitions'][0]['competitors']}
rosters={}
with concurrent.futures.ThreadPoolExecutor(max_workers=8)as ex:
 pairs=[('roster-'+t+'.json','https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/'+('lar'if t=='LA'else t.lower())+'/roster')for t in sorted(teams)]
 for k,v in ex.map(lambda kv:fetch(*kv),pairs):manifest[k]=v;t=k[7:-5];j=json.load(open(S/k));assert j['season']['year']==2026;rosters[t]=j
(P/'current_rosters.json.gz').write_bytes(gzip.compress(json.dumps(rosters).encode()));(S/'source_manifest.json').write_text(json.dumps(manifest,indent=2));(P/'confirmed_unavailable.json').write_text('[]');(P/'roster_injury_tags.json').write_text('[]')
script=(O/'build_td_week12.py').read_text();start=script.index("R=pathlib.Path(__file__)");end=script.index('\nframes=',start);script=script[:start]+"R=pathlib.Path('/tmp/edith');P=pathlib.Path(__file__).parent;S=P/'sources';A={'WAS':'WSH','LAR':'LA','OAK':'LV','SD':'LAC','STL':'LA'};W=12"+script[end:];script=script.replace("c=e['competitions'][0];assert c['status']['type']['state']=='pre';t=", "c=e['competitions'][0]\n if c['status']['type']['state']!='pre' or datetime.datetime.fromisoformat(c['date'].replace('Z','+00:00'))<=datetime.datetime.now(datetime.timezone.utc):continue\n t=")
(P/'build_refresh.py').write_text(script);print('ready',len(teams),P,flush=True)
