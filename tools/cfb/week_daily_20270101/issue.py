import json,gzip,hashlib,datetime,pathlib,urllib.request,shutil,subprocess,os,re,collections
R=pathlib.Path('/tmp/edith'); T=R/'tools/cfb'
prevW=T/'week_daily_20261231'; prevF=T/'current_season_20261231'; W=T/'week_daily_20270101'; F=T/'current_season_20270101'
assert not W.exists() and not F.exists()
for p in [W/'sources',W/'boxscores',F/'sources/rosters']: p.mkdir(parents=True)
now=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat(); sha=lambda b:hashlib.sha256(b).hexdigest()
base='https://site.api.espn.com/apis/site/v2/sports/football/college-football/'
man=[m for m in json.load(open(prevW/'source_manifest.json'))]
drop=lambda u:any(k in u for k in ['seasontype=2&week=15','seasontype=3&week=1','standings','/rankings'])
man=[m for m in man if not drop(m['url'])]
def get(u,path):
    a=now(); b=urllib.request.urlopen(u,timeout=30).read(); z=now(); g=gzip.compress(b,mtime=0); gp=path.with_name(path.name+'.gz'); gp.write_bytes(g)
    man.append(dict(url=u,requested_at=a,received_at=z,sha256=sha(b),file=str(path.relative_to(R)),storage_path=str(gp.relative_to(R)),stored_sha256=sha(g))); return json.loads(b)
w15=get(base+'scoreboard?year=2026&seasontype=2&week=15&groups=80&limit=400',W/'sources/week15.json')
post=get(base+'scoreboard?year=2026&seasontype=3&week=1&groups=80&limit=400',W/'sources/postseason-week1.json')
stand='https://site.api.espn.com/apis/v2/sports/football/college-football/standings?season=2026&type=0&level=3'
get(stand,W/'sources/standings.json'); get(base+'rankings',W/'sources/ap_rankings.json')
known=set(json.load(open(prevW/'power_ratings.json'))['source_game_ids'])
new=sorted(e['id'] for d in (w15,post) for e in d['events'] if e['competitions'][0]['status']['type']['completed'] and e['id'] not in known)
assert new==['401874396','401874429','401874430','401874431'],new
for i in new:
    d=get(base+f'summary?event={i}',W/f'boxscores/boxscore-{i}.json')
    c=d['header']['competitions'][0]; assert str(d['header']['id'])==i and c['status']['type']['completed']
    ev=next(e for e in post['events'] if e['id']==i)
    assert {(x['team']['id'],x['score']) for x in c['competitors']}=={(x['team']['id'],x['score']) for x in ev['competitions'][0]['competitors']}
cut=now()
(W/'source_manifest.json').write_text(json.dumps(man,indent=1)+'\n')
for n in ['fbs_members.json','fixed_reference_ratings.json']: shutil.copy(prevW/n,W/n)
audit=dict(collected_at=now(),feature_cutoff_at=cut,finals=len(known)+len(new),ids=len(known)+len(new),new_fetched=len(new),new_finals=new,failures=[],standings_url=stand)
(W/'fetch_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
# model
shutil.copy(prevF/'canonical_used.json.gz',F/'canonical_input.json.gz')
shutil.copy(W/'sources/postseason-week1.json.gz',F/'sources/slate.json.gz')
b=(prevF/'build.py').read_text(); assert b.count("2026-12-31T13:06:06.113419+00:00")==1
(F/'build.py').write_text(b.replace("2026-12-31T13:06:06.113419+00:00",cut))
shutil.copy(prevF/'verify.py',F/'verify.py')
subprocess.run(['python3','build.py'],cwd=F,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
r=(prevW/'performance_top25.py').read_text()
r=r.replace("SOURCE_CUTOFF_UTC = '2026-12-31T13:06:06.113419+00:00'",f"SOURCE_CUTOFF_UTC = '{cut}'").replace("AS_OF = '2026-12-31'","AS_OF = '2027-01-01'")
assert cut in r and "'2027-01-01'" in r
(W/'performance_top25.py').write_text(r)
subprocess.run(['python3',str(W/'performance_top25.py'),str(W)],cwd=R,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
rank=json.load(open(W/'power_ratings.json')); assert set(rank['source_game_ids'])==known|set(new) and len(rank['source_game_ids'])==939
old=json.load(gzip.open(prevF/'training_features.json.gz')); nt={x['event_id']:x for x in json.load(gzip.open(F/'training_features.json.gz'))}
print('prior rows unchanged',sum(nt.get(x['event_id'])==x for x in old),'of',len(old),'new',len(nt)-len(old))
o=json.load(open(prevW/'power_ratings.json')); om={t['team']:t['rank'] for t in o['teams']}
print([(t['rank'],t['team'],om[t['team']]) for t in rank['teams'][:25]])
fc=json.load(open(F/'current_forecasts.json')); of={g['event_id']:g['display_margin_home'] for g in json.load(open(prevF/'current_forecasts.json'))['games']}
for g in fc['games']: print(g['date'],g['away'],'@',g['home'],g.get('display_margin_home'),'was',of.get(g['event_id']))
print('CUT',cut)
