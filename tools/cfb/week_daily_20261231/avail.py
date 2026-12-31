import json,gzip,hashlib,datetime,pathlib,re,unicodedata,urllib.request,concurrent.futures,collections,subprocess,os
R=pathlib.Path('/tmp/edith'); T=R/'tools/cfb'; F=T/'current_season_20261231'; S=F/'sources'
prev=json.load(open(T/'current_season_20261230/injury_designations.json'))
old_rm={r['team']:set(r['player_ids']) for r in json.load(open(T/'current_season_20261230/current_roster_manifest.json'))}
now=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat(); sha=lambda b:hashlib.sha256(b).hexdigest()
def get(u,data=None):
    a=now(); q=urllib.request.Request(u,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'} if data else {})
    b=urllib.request.urlopen(q,timeout=25).read(); return b,a,now()
def normalized(v):
    if isinstance(v,dict): return {k:normalized(x) for k,x in v.items() if not any(n in k.lower() for n in ['image','logo','font','color','style'])}
    if isinstance(v,list): return [normalized(x) for x in v]
    return v
receipts=[];reports={}
for conf in ['CFP','SEC','ACC']:
    get('https://app.hdintelligence.com/api/public-load',dict(conference_param=conf,sport_param='Football',type_param='report',referrer='',source=conf))
    params=dict(sport='Football',organization=conf,conference=conf)
    b,a,z=get('https://app.hdintelligence.com/api/get-publish-public',params)
    body=json.dumps(normalized(json.loads(b)),sort_keys=True,separators=(',',':')).encode(); reports[conf]=json.loads(body)
    zz=gzip.compress(body,mtime=0); (S/(conf+'-official-public.json.gz')).write_bytes(zz)
    receipts.append(dict(conference=conf,url='https://app.hdintelligence.com/api/get-publish-public',parameters=params,requested_at=a,received_at=z,original_response_sha256=sha(b),normalized_data_sha256=sha(body),stored_sha256=sha(zz),filename=conf+'-official-public.json.gz',normalization='Presentation-only image/logo/font/color/style fields omitted; all report data retained. Not a raw-byte archive.'))
fc=json.load(open(F/'current_forecasts.json')); slate={e['id']:e for e in json.load(gzip.open(S/'slate.json.gz'))['events']}
base='https://site.api.espn.com/apis/site/v2/sports/football/college-football/'
ids={}
for g in fc['games']:
    for x in slate[g['event_id']]['competitions'][0]['competitors']: ids[str(x['team']['id'])]=x['team']['displayName']
def roster(i):
    u=base+f'teams/{i}/roster?season=2026&limit=500'; b,a,z=get(u); d=json.loads(b)
    ath=[x for gr in d['athletes'] for x in gr.get('items',[gr])]; zz=gzip.compress(b,mtime=0); (S/'rosters'/f'{i}.json.gz').write_bytes(zz)
    return dict(team=ids[i],team_id=i,url=u,requested_at=a,received_at=z,season=d['season'],player_count=len(ath),player_ids=[str(x['id']) for x in ath],sha256=sha(b),storage_path=f'sources/rosters/{i}.json.gz',stored_sha256=sha(zz)),ath
with concurrent.futures.ThreadPoolExecutor(6) as ex: got=list(ex.map(roster,sorted(ids)))
rm=[r for r,_ in got]; athletes={r['team']:a for r,a in got}
rchg={r['team']:[sorted(set(r['player_ids'])-old_rm[r['team']]),sorted(old_rm[r['team']]-set(r['player_ids']))] for r in rm if r['team'] in old_rm and set(r['player_ids'])!=old_rm[r['team']]}
prevteams={t['team']:t for g in prev['games'] for t in g['teams']}
games=[]
for g in fc['games']:
    ts=[]
    for n in (g['away'],g['home']):
        t=json.loads(json.dumps(prevteams.get(n) or dict(team=n,rows=[],evidence_level='unavailable',coverage='unknown_not_healthy',numeric_adjustment=None)))
        if t['evidence_level']=='unavailable': t['checked_at']=now()
        ts.append(t)
    games.append(dict(event_id=g['event_id'],date=g['date'],home=g['home'],away=g['away'],teams=ts,numeric_adjustment=None))
teams={t['team']:t for g in games for t in g['teams']}
U=dict(
 cov=('https://www.covers.com/ncaaf/bowl-game-opt-out-tracker','2026-12-31'),
 smu=('https://www.on3.com/teams/smu-mustangs/news/rhett-lashlee-provides-update-on-smu-qb-kevin-jennings-injury-ahead-of-sun-bowl/','2026-12-30'),
 miz=('https://www.rockmnation.com/mizzou-tigers-news/169133/commute-mizzou-tight-end-brett-norfleet-ruled-out-for-texas-bowl','2026-12-31'))
def norm(x): return re.sub('[^a-z]','',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower())
notroster=[]
def apply(team,key,entries):
    t=teams[team]; url,day=U[key]; rows=list(t['rows'])
    for player,pos,status in entries:
        m=[x for x in athletes[team] if norm(x['displayName'])==norm(player)]
        if not m: notroster.append([team,player])
        rows=[x for x in rows if norm(x['player'])!=norm(player)]+[dict(player=player,position=pos,status=status,source_url=url,player_id=str(m[0]['id']) if m else None)]
    t.update(rows=rows,evidence_level='secondary_team_context',coverage='no_primary_game_day_designation',numeric_adjustment=None,report_posted_text=day,report_date=day,source_url=url,checked_at=now())
cov=next(x for x in json.load(open('/tmp/cfb31/n4.json')) if 'covers.com' in x['url'])['text']
cov=re.sub(r'!\[[^\]]*\]\([^)]*\)\s*','',cov); cov=re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',cov)
NAMES={'Florida':'Florida Gators','Nebraska':'Nebraska Cornhuskers','SMU':'SMU Mustangs','UCLA':'UCLA Bruins','USC':'USC Trojans','Ole Miss':'Ole Miss Rebels','Baylor':'Baylor Bears','Missouri':'Missouri Tigers','Oklahoma':'Oklahoma Sooners','Wisconsin':'Wisconsin Badgers','Memphis':'Memphis Tigers','Louisiana Tech':'Louisiana Tech Bulldogs','Ohio':'Ohio Bobcats','North Dakota State':'North Dakota State Bison','Iowa State':'Iowa State Cyclones','LSU':'LSU Tigers'}
found={}; cur=None; ent=collections.defaultdict(list)
for line in cov.split('\n'):
    h=re.match(r'#+\s+(.*?) opt-outs, injuries',line.strip())
    if h: cur=NAMES.get(h.group(1).strip()); continue
    if line.startswith('#'): cur=None; continue
    m=re.match(r'\|\s*([^|,]+), ([A-Z/]+)\s*\|\s*([^|]+?)\s*\|',line)
    if not (cur and m): continue
    name,pos,st=m.group(1).strip(),m.group(2),m.group(3)
    if pos in ('OC','DC','HC','QB coach') or st.startswith(('Hired','Fired','Unclear')) or name in ('Anthony Jones Jr.','Vernell Brown'): continue
    ent[cur].append((name,pos,{'Injured':'Injured, out or not recently playing'}.get(st,st)+' (tracker report)'))
for team,e in ent.items():
    if team in teams: apply(team,'cov',e); found[team]=len(e)
apply('SMU Mustangs','smu',[('Kevin Jennings','QB','Questionable, ankles; coach says not 100 percent, plays if able (reported)')])
apply('Missouri Tigers','miz',[('Brett Norfleet','TE','Out (coach, reported)')])
print('tracker',found)
# official CFP issued reports bound by exact team pair and CT date
def cname(x): return {'Miami (FL)':'Miami Hurricanes'}.get(x)
from zoneinfo import ZoneInfo
official=[]
for rid,rep in reports['CFP'].items():
    if rep.get('ReportType')=='Report Pending': continue
    for g in games:
        day=datetime.datetime.fromisoformat(g['date'].replace('Z','+00:00')).astimezone(ZoneInfo('America/Chicago')).date().isoformat()
        short={}
        for n in (g['home'],g['away']):
            c=[x for x in rep['games'] if n==cname(x['teamName']) or n.startswith(x['teamName']+' ')]
            if len(c)==1: short[n]=c[0]
        if len(short)==2 and day==rep['footer']['date']:
            for t in g['teams']:
                rows=[dict(player=x['name'],position=None,status=x['status']) for x in short[t['team']]['rows'] if x['status'] not in ('Available','Exempt')]
                t.clear(); t.update(team=next(n for n in short if short[n] is not None and n not in [o.get('team') for o in g['teams']]) if False else None)
            for t,n in zip(g['teams'],(g['away'],g['home'])):
                rows=[dict(player=x['name'],position=None,status=x['status']) for x in short[n]['rows'] if x['status'] not in ('Available','Exempt')]
                t.clear(); t.update(team=n,rows=rows,evidence_level='primary_conference_public_distributor',reporting_body='CFP',source_url='https://collegefootballplayoff.com/sports/2026/12/8/reports',distributor_url='https://app.hdintelligence.com/api/get-publish-public',report_id=rid,report_type=rep['ReportType'],report_date=rep['publishDate'],report_time=rep['postedTime'],report_timezone=rep['conferenceTimeZone'],raw_source_path='sources/CFP-official-public.json.gz',coverage='listed_designations_only',numeric_adjustment=None,checked_at=now())
            official.append((rid,rep['ReportType'],rep['publishDate'],rep['postedTime'],g['away'],g['home'],[(t['team'],[(x['player'],x['status']) for x in t['rows']]) for t in g['teams']]))
allt=[t for g in games for t in g['teams']]
sec=sum(t['evidence_level'].startswith('secondary') for t in allt); prim=sum(t['evidence_level'].startswith('primary') for t in allt)
pending=sum(r.get('ReportType')=='Report Pending' and r['footer']['date']>='2026-12-31' for r in reports['CFP'].values())
formal=sum(r.get('ReportType')!='Report Pending' and r['footer']['date']>='2026-12-31' for r in reports['CFP'].values())
limits=f'Secondary reports cover {sec} teams. {pending} CFP reports pending. Unlisted is not healthy; no numerical injury adjustment.'
out=dict(context_only=True,generated_at=now(),scope=limits,games=games,coverage=dict(games=len(games),primary_teams=prim,secondary_only_teams=sec,unmatched_teams=len(allt)-sec-prim,pending_CFP_entries=pending,formal_upcoming_CFP_reports=formal,listed_designations=sum(len(t['rows']) for t in allt if t['evidence_level'].startswith('primary')),context_player_rows=sum(len(t['rows']) for t in allt if t['evidence_level'].startswith('secondary'))))
dump=lambda n,x:(F/n).write_text(json.dumps(x,indent=2)+'\n')
dump('injury_designations.json',out); dump('current_roster_manifest.json',rm); dump('primary_source_receipts.json',receipts)
subprocess.run(['python3','verify.py'],cwd=F,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},stdout=subprocess.DEVNULL)
cc=json.load(open(F/'correctness_checks.json')); print({k:v for k,v in cc.items() if k!='roster_counts'})
print('rosters',len(rm),sum(r['player_count'] for r in rm),'changes',rchg); print('official',official); print('notroster',notroster); print(out['coverage'])
