import json,gzip,hashlib,datetime,pathlib,re,unicodedata,urllib.request,concurrent.futures,collections,subprocess,os
R=pathlib.Path('/tmp/edith'); T=R/'tools/cfb'; F=T/'current_season_20261230'; S=F/'sources'
prev=json.load(open(T/'current_season_20261229/injury_designations.json'))
old_rm={r['team']:set(r['player_ids']) for r in json.load(open(T/'current_season_20261229/current_roster_manifest.json'))}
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
 lou=('https://www.montgomeryadvertiser.com/story/sports/college/auburn/2026/12/28/auburn-football-louisville-gator-bowl-opt-outs-full-list/93387883007/','2026-12-28'),
 psu=('https://www.inquirer.com/college-sports/penn-state/matt-campbell-music-city-bowl-game-kentucky-20261229.html','2026-12-29'),
 uk=('https://www.on3.com/teams/kentucky-wildcats/news/injury-report-penn-state-kentucky-music-city-bowl/','2026-12-29'),
 smu=('https://smudailycampus.com/1071459/sports/football/smu-seeks-second-straight-bowl-victory-despite-depleted-roster/','2026-12-29'),
 neb=('https://www.si.com/college/nebraska/football/how-to-watch-nebraska-football-vs-no-19-florida-in-reliaquest-bowl-with-preview-breakdown-tv-channel-2026','2026-12-30'),
 fla=('https://thecrimsonsideline.com/story/florida-nebraska-reliaquest-bowl-jadan-baugh-out-missouri-baylor-texas-bowl-matt-zollers-preview.html','2026-12-29'))
def norm(x): return re.sub('[^a-z]','',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower())
notroster=[]
def apply(team,key,entries):
    t=teams[team]; url,day=U[key]; rows=list(t['rows'])
    for player,pos,status in entries:
        m=[x for x in athletes[team] if norm(x['displayName'])==norm(player)]
        if not m: notroster.append([team,player])
        rows=[x for x in rows if norm(x['player'])!=norm(player)]+[dict(player=player,position=pos,status=status,source_url=url,player_id=str(m[0]['id']) if m else None)]
    t.update(rows=rows,evidence_level='secondary_team_context',coverage='no_primary_game_day_designation',numeric_adjustment=None,report_posted_text=day,report_date=day,source_url=url,checked_at=now())
apply('Louisville Cardinals','lou',[('Lincoln Kienholz','QB','Out, injury (reported)'),('Isaac Brown','RB','Out, injury (reported)'),('Jaleel Skinner','TE','Out, injury (reported)'),('Tre Richardson','WR','Opted out, NFL draft (reported)'),('Clev Lubin','DL','Opted out, NFL draft (reported)'),('Benjamin Perry','LB','Opted out (reported)'),('Tayon Holloway','CB','Opted out (reported)'),('Eryx Daugherty','OL','Transfer portal (reported)')])
apply('Auburn Tigers','lou',[('Bryce Deas','LB','Out or doubtful, injury (reported)'),('Bryson Washington','RB','Transfer portal (reported)'),('Cole Skinner','OL','Transfer portal (reported)'),('Connor Gibbs','K','Transfer portal (reported)'),('Fred Gaskin III','S','Transfer portal (reported)'),('Locklan Hewlett','QB','Transfer portal (reported)'),('Xavier Atkins','LB','Transfer portal (reported)')])
apply('Penn State Nittany Lions','psu',[('Tony Rojas','LB','Out (reported)'),('Audavion Collins','DB','Out (reported)'),('Anthony Donkoh','OL','Out (reported)'),('Andrew Rappleyea','TE','Out (reported)'),('Koby Howard','WR','Out (reported)'),('Brock Riker','OL','Out, surgery (reported)'),('Cooper Cousins','OL','Out, transfer portal (reported)'),('Chase Sowell','WR','Questionable to doubtful, ankle (coach, reported)')])
apply('Kentucky Wildcats','uk',[('Kenny Minchey','QB','Out, transfer portal; Matt Ponatoski expected to start (reported)')])
apply('SMU Mustangs','smu',[('Kevin Jennings','QB','Unconfirmed, ankles; reports conflict on whether he plays')])
apply('Nebraska Cornhuskers','neb',[('Andrew Marshall','DB','Out, broken leg (reported)'),('Dwayne McDougle III','DB','Unavailable (reported)')])
apply('Florida Gators','fla',[('Vernell Brown III','WR','Out, knee surgery (reported)')])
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
pending=sum(r.get('ReportType')=='Report Pending' and r['footer']['date']>='2026-12-30' for r in reports['CFP'].values())
formal=sum(r.get('ReportType')!='Report Pending' and r['footer']['date']>='2026-12-30' for r in reports['CFP'].values())
limits=f'Official CFP report for Miami and Utah (Dec 30); secondary reports cover {sec} teams. {pending} CFP reports pending. Unlisted is not healthy; no numerical injury adjustment.'
out=dict(context_only=True,generated_at=now(),scope=limits,games=games,coverage=dict(games=len(games),primary_teams=prim,secondary_only_teams=sec,unmatched_teams=len(allt)-sec-prim,pending_CFP_entries=pending,formal_upcoming_CFP_reports=formal,listed_designations=sum(len(t['rows']) for t in allt if t['evidence_level'].startswith('primary')),context_player_rows=sum(len(t['rows']) for t in allt if t['evidence_level'].startswith('secondary'))))
dump=lambda n,x:(F/n).write_text(json.dumps(x,indent=2)+'\n')
dump('injury_designations.json',out); dump('current_roster_manifest.json',rm); dump('primary_source_receipts.json',receipts)
subprocess.run(['python3','verify.py'],cwd=F,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},stdout=subprocess.DEVNULL)
cc=json.load(open(F/'correctness_checks.json')); print({k:v for k,v in cc.items() if k!='roster_counts'})
print('rosters',len(rm),sum(r['player_count'] for r in rm),'changes',rchg); print('official',official); print('notroster',notroster); print(out['coverage'])
