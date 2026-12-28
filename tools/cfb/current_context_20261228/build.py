import json,gzip,hashlib,datetime,pathlib,csv,re,unicodedata,urllib.request,concurrent.futures,collections
R=pathlib.Path('/tmp/edith'); T=R/'tools/cfb'; O=T/'current_context_20261228'; S=O/'sources'; (S/'rosters').mkdir(parents=True,exist_ok=True)
F=T/'current_season_20261227'; prevctx=json.load(open(F/'injury_designations.json'))
now=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
sha=lambda b:hashlib.sha256(b).hexdigest()
def get(u,data=None):
    a=now(); req=urllib.request.Request(u,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'} if data else {})
    b=urllib.request.urlopen(req,timeout=25).read(); return b,a,now()
def store(path,body):
    z=gzip.compress(body,mtime=0); path.write_bytes(z); return dict(storage_path=str(path.relative_to(R)),stored_sha256=sha(z))
base='https://site.api.espn.com/apis/site/v2/sports/football/college-football/'
manifest=[];docs={}
for name,u in [('postseason-week1',base+'scoreboard?year=2026&seasontype=3&week=1&groups=80&limit=400'),('week15',base+'scoreboard?year=2026&seasontype=2&week=15&groups=80&limit=400'),('ap_rankings',base+'rankings')]:
    b,a,z=get(u); docs[name]=json.loads(b); manifest.append(dict(url=u,requested_at=a,received_at=z,sha256=sha(b),**store(S/(name+'.json.gz'),b)))
known=set(json.load(open(T/'week_daily_20261227/power_ratings.json'))['source_game_ids'])
new=[e['id'] for n in ('postseason-week1','week15') for e in docs[n]['events'] if e['competitions'][0]['status']['type']['completed'] and e['id'] not in known]
assert not new,new
fc=json.load(open(F/'current_forecasts.json')); ev={e['id']:e for e in docs['postseason-week1']['events']}
changes=[]
for g in fc['games']:
    e=ev[g['event_id']]; side={x['homeAway']:x['team']['displayName'] for x in e['competitions'][0]['competitors']}
    if (e['date'],side['home'],side['away'])!=(g['date'],g['home'],g['away']): changes.append(dict(event_id=g['event_id'],sealed=g['date'],now=e['date']))
    assert e['competitions'][0]['status']['type']['state']=='pre',e['name']
earliest=min(ev[g['event_id']]['date'] for g in fc['games'])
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
    st=store(S/(conf+'-official-public.json.gz'),body)
    receipts.append(dict(conference=conf,url='https://app.hdintelligence.com/api/get-publish-public',parameters=params,requested_at=a,received_at=z,original_response_sha256=sha(b),normalized_data_sha256=sha(body),stored_sha256=st['stored_sha256'],filename=conf+'-official-public.json.gz',normalization='Presentation-only image/logo/font/color/style fields omitted; all report data retained. Not a raw-byte archive.'))
kinds={c:dict(collections.Counter((r.get('ReportType'),r['footer']['date']).__repr__() for r in d.values())) for c,d in reports.items()}
# rosters
ids={}
for g in fc['games']:
    for x in ev[g['event_id']]['competitions'][0]['competitors']: ids[str(x['team']['id'])]=x['team']['displayName']
def roster(i):
    u=base+f'teams/{i}/roster?season=2026&limit=500'; b,a,z=get(u); d=json.loads(b)
    ath=[x for gr in d['athletes'] for x in gr.get('items',[gr])]
    st=store(S/'rosters'/f'{i}.json.gz',b)
    return dict(team=ids[i],team_id=i,url=u,requested_at=a,received_at=z,season=d['season'],player_count=len(ath),player_ids=[str(x['id']) for x in ath],sha256=sha(b),storage_path=f'sources/rosters/{i}.json.gz',stored_sha256=st['stored_sha256']),ath
with concurrent.futures.ThreadPoolExecutor(6) as ex: got=list(ex.map(roster,sorted(ids)))
rm=[r for r,_ in got]; athletes={r['team']:a for r,a in got}
assert len(rm)==38 and all(r['player_count']>0 and r['season']['year']==2026 for r in rm)
old={r['team']:set(r['player_ids']) for r in json.load(open(F/'current_roster_manifest.json'))}
rchg={r['team']:dict(added=sorted(set(r['player_ids'])-old[r['team']]),removed=sorted(old[r['team']]-set(r['player_ids']))) for r in rm if set(r['player_ids'])!=old[r['team']]}
gaps=[];seen=set()
for row in csv.DictReader(open(F/'current_player_games.csv')):
    t=row['team'];k=(t,row['player_id'])
    if t in athletes and k not in seen and row['player_id'] not in {str(x['id']) for x in athletes[t]}:
        gaps.append(dict(team=t,player_id=row['player_id'],player_name=row['player_name'],reason='seasonparticipantnotincurrentroster;notassumedhealthy/currentcontributor'))
    seen.add(k)
gaps.sort(key=lambda x:(x['team'],x['player_id']))
# dated secondary context
U={'army':('https://www.recordonline.com/story/sports/college/2026/12/27/army-football-has-no-major-lineup-changes-ahead-of-military-bowl/93353041007/','2026-12-27'),
 'duke':('https://www.cbssports.com/betting/news/duke-vs-arizona-holiday-bowl-odds-picks-parlay-hardwood-bluebloods-finally-clash-on-the-gridiron-monday/','2026-12-28'),
 'sc':('https://www.on3.com/teams/south-carolina-gamecocks/news/injury-report-two-south-carolina-contributors-limited-in-bowl-practice/','2026-12-27'),
 'hou':('https://www.houstonchronicle.com/sports/college/cougars/article/conner-weigman-alamo-bowl-status-22598870.php','2026-12-27'),
 'houx':('https://www.expressnews.com/sports/colleges/utsa/article/oregon-houston-bring-mostly-full-rosters-valero-22598169.php','2026-12-26'),
 'lou':('https://auburnwire.usatoday.com/story/sports/college/auburn/football/2026/12/27/auburn-football-why-auburn-could-struggle-gator-bowl-louisville/93384800007/','2026-12-27'),
 'aub':('https://sports.yahoo.com/college-football/articles/auburn-goes-gator-bowl-minimal-110116788.html','2026-12-28'),
 'psu':('https://www.statecollege.com/articles/penn-state-football/penn-state-vs-kentucky-music-city-bowl-preview-and-score-prediction/','2026-12-28'),
 'uk':('https://www.kentucky.com/sports/college/kentucky-sports/uk-football/article318750055.html','2026-12-28')}
def norm(x): return re.sub('[^a-z]','',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower())
notroster=[]
def row(team,player,pos,status,key):
    url,day=U[key]; m=[x for x in athletes[team] if norm(x['displayName'])==norm(player)]
    if not m: notroster.append([team,player])
    return dict(player=player,position=pos,status=status,source_url=url,player_id=str(m[0]['id']) if m else None),url,day
out=json.loads(json.dumps(prevctx)); teams={t['team']:t for g in out['games'] for t in g['teams']}
def apply(team,entries,replace=False):
    t=teams[team]; rows=[] if replace else list(t['rows'])
    for e in entries:
        r,url,day=row(team,*e); rows=[x for x in rows if norm(x['player'])!=norm(r['player'])]+[r]
    t.update(rows=rows,evidence_level='secondary_team_context',coverage='no_primary_game_day_designation',numeric_adjustment=None,report_posted_text=day,report_date=day,source_url=url,checked_at=now())
apply('Army Black Knights',[('Paolo Gennarelli','OL','Expected to miss; not on travel roster (reported)','army'),('Stephen Nnandozie','S','Expected to miss; listed on travel roster (reported)','army'),('Kyle Kloska','OL','Missed last three games; listed on travel roster (reported)','army')],replace=True)
apply('Duke Blue Devils',[('Walker Eget','QB','Will not play after finger surgery; Dan Mahan to start (reported)','duke')])
apply('Arizona Wildcats',[('Tre Spivey','WR','Will not play, injury (reported)','duke')])
apply('South Carolina Gamecocks',[('Caleb Herring','DL','Coach: questionable at best (reported)','sc'),('Judge Collier','CB','Coach: limited, most concerned about him (reported)','sc'),('Nyck Harbor','WR','Expected out, injury (reported Dec 26)','sc')])
apply('Houston Cougars',[('Khalil Laufau','DL','Not expected to play; transfer portal (reported Dec 26)','houx'),('Conner Weigman','QB','Ruled out by offensive coordinator; Keisean Henderson to start (reported)','hou')])
apply('Louisville Cardinals',[('Lincoln Kienholz','QB','Out, injury (reported)','lou'),('Isaac Brown','RB','Out, injury (reported)','lou'),('Jaleel Skinner','TE','Out, injury (reported)','lou'),('Tre Richardson','WR','Opted out (reported)','lou'),('Clev Lubin','DL','Opted out (reported)','lou'),('Benjamin Perry','LB','Expected out (reported)','lou'),('Tayon Holloway','CB','Expected out (reported)','lou')])
apply('Auburn Tigers',[('Bryce Deas','LB','Expected absent, injury (reported)','aub'),('Gavin Jenkins','CB','Expected absent, injury (reported)','aub')])
apply('Penn State Nittany Lions',[('Audavion Collins','CB','Opted out (reported)','psu'),('Tony Rojas','LB','Opted out (reported)','psu'),('Andrew Rappleyea','TE','Opted out (reported)','psu'),('Brock Riker','OL','Unavailable after surgery (reported)','psu'),('Cooper Cousins','OL','Unavailable after surgery; transfer portal (reported)','psu'),('Koby Howard','WR','Remains out (reported)','psu'),('Zion Tracy','S','Not expected to play, injury (reported)','psu'),('Caleb Bacon','DL','Not expected to play, injury (reported)','psu'),('Chase Sowell','WR','Likely game-time decision, ankle (Dec 15 comment, reported)','psu')])
apply('Kentucky Wildcats',[('Jacob Kauwe','K','Opted out; transfer portal (reported)','uk'),('CJ Baxter','RB','Status unknown; not dressed for Sunday practice (reported)','uk')])
formal=0
for c,d in reports.items():
    for r in d.values():
        if r.get('ReportType')!='Report Pending' and r['footer']['date']>='2026-12-28': formal+=1
pending=sum(r.get('ReportType')=='Report Pending' and r['footer']['date']>='2026-12-28' for r in reports['CFP'].values())
allt=[t for g in out['games'] for t in g['teams']]
ctx=sum(len(t['rows']) for t in allt); sec=sum(t['evidence_level'].startswith('secondary') for t in allt)
limits=f'Dec 28 context recheck, Dec 27 forecasts and ranks retained. Secondary reports cover {sec} teams in the Dec 28-30 bowls; no official game-day designations. {pending} CFP reports pending. Unlisted is not healthy; no numerical injury adjustment.'
out['generated_at']=now(); out['scope']=limits
out['coverage'].update(secondary_only_teams=sec,unmatched_teams=len(allt)-sec,pending_CFP_entries=pending,formal_upcoming_CFP_reports=formal,context_player_rows=ctx)
def dump(n,x): (O/n).write_text(json.dumps(x,indent=2)+'\n')
dump('injury_designations.json',out); dump('current_roster_manifest.json',rm); dump('roster_participation_gaps.json',gaps); dump('primary_source_receipts.json',receipts); dump('source_manifest.json',manifest)
ap=[p for p in docs['ap_rankings']['rankings'] if p.get('type')=='ap'][0]
audit=dict(checked_at=now(),retained_forecast_sha256=sha((F/'current_forecasts.json').read_bytes()),retained_rank_sha256=sha((T/'week_daily_20261227/power_ratings.json').read_bytes()),finals=len(known),new_finals=0,forecast_rows=len(fc['games']),unresolved=3,rosters=len(rm),roster_players=sum(r['player_count'] for r in rm),roster_athlete_content_changes=len(rchg),roster_changes=rchg,roster_participant_gaps=len(gaps),ap_poll_date=ap.get('date'),formal_upcoming_CFP_reports=formal,pending_CFP_entries=pending,cfp_report_rows=sum(len(t['rows']) for r in reports['CFP'].values() for t in r['games']),schedule_changes=changes,earliest_scheduled_tip=earliest,no_refit=True,context_names_not_on_roster=notroster)
dump('refresh_audit.json',audit)
rel=json.load(open(R/'cfb_current_release.json'))
rel.update(generated_at=audit['checked_at'],injury_designations_path='tools/cfb/current_context_20261228/injury_designations.json',roster_manifest_path='tools/cfb/current_context_20261228/current_roster_manifest.json',context_audit_path='tools/cfb/current_context_20261228/refresh_audit.json',limits=limits)
(R/'cfb_current_release.json').write_text(json.dumps(rel,indent=2)+'\n')
h=(R/'index.html').read_text(); a='three slots await confirmed teams. Five Dec 26 finals added.'
m=re.search(r'Postseason checked Dec 27:[^<]*?three slots await confirmed teams\.',h); assert m
h=h[:m.end()]+' Rosters and availability checked again the morning of Dec 28; no new finals, so forecasts and rankings are unchanged.'+h[m.end():]
(R/'index.html').write_text(h)
print({k:v for k,v in audit.items() if k not in('roster_changes',)}); print(kinds); print(limits, ctx)
