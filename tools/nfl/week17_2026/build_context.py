import pathlib,json,gzip,csv,sys,re,hashlib,datetime as dt
p=pathlib.Path(__file__).resolve().parent; r=p.parents[2]; c=r/'tools/nfl/current_season_20261229/sources'; q=r/'tools/nfl/qb_swap_current_season_20261229'; now=dt.datetime.now(dt.timezone.utc).isoformat(); src=json.load(open(sys.argv[1]))[0]; url=src['url']; txt=src['text']; assert 'Dec. 28, 2026' in txt
rs=json.load(gzip.open(p/'current_rosters.json.gz','rt')); xw={}
for v in csv.DictReader(open(c/'players.csv')):
 if v['espn_id'] and v['gsis_id']: xw.setdefault(v['espn_id'].split('.')[0],set()).add(v['gsis_id'])
norm=lambda s:re.sub('[^a-z0-9]','',s.casefold()); es=json.load(open(c/'week17.json'))['events']; event_map={}
for e in es:
 for z in e['competitions'][0]['competitors']: event_map[z['team']['abbreviation'].replace('LAR','LA')]=e['id']
assert event_map['BAL']==event_map['CIN']; eid=event_map['BAL']; state=None; raw=[]; notes=[]; unresolved=[]
for line in txt.splitlines():
 if line=='### Cincinnati Bengals':state='CIN'
 elif line=='### Baltimore Ravens':state='BAL'
 elif line.startswith('#'):state=None
 if state is None or not line.startswith('|'):continue
 a=[x.strip() for x in line.split('|')[1:-1]]
 if len(a)!=6 or not a[2].endswith('Participation') and a[2]!='Did Not Participate':continue
 pos,nom=a[0].split(' ',1); pr={'Did Not Participate':'DNP','Limited Participation':'LP','Full Participation':'FP'}[a[2]]; assert not a[5]; raw.append(dict(team=state,player=nom,position=pos,injury=a[1],practice_status=pr,practice_date='2026-12-28',game_designation=None,estimated=True))
 pos={'HB':'RB'}.get(pos,pos)
 if pos not in ('QB','RB','WR','TE'):continue
 z=[x for g in rs[state]['athletes'] for x in g.get('items',[]) if norm(x['fullName'])==norm(nom) and x['position']['abbreviation']==pos]; m=[(str(x['id']),pid) for x in z for pid in xw.get(str(x['id']),[])]
 if len(m)!=1:unresolved.append(dict(team=state,player=nom,practice_status=pr));continue
 (espn,pid),=m; notes.append(dict(team=state,player=z[0]['fullName'],player_id=pid,espn_id=espn,event_id=eid,designation=None,practice_status=pr,ir_tag=False,note=f'Official Dec 28 estimated walkthrough report: {pr} ({a[1]}); no game designation.',formal_status_url=url,checked_at=now))
assert len(raw)==25 and len(notes)>=4
w=json.load(open(p/'weather_context.json'))
for z in w['games']:
 if z.get('source_url'):z['source_urls']=[z['source_url']]
 if z['venue'] in ('AT&T Stadium','Mercedes-Benz Stadium','State Farm Stadium'): z.update(status='roof_status_unverified',venue_note='Indoor venue record; actual retractable-roof decision is unverified.')
w['coverage']['roof_unverified']=sum(z['status']=='roof_status_unverified' for z in w['games']); (p/'weather_context.json').write_text(json.dumps(w,indent=2)+'\n')
roles=json.load(open(q/'roles_input.json')); updates=[dict(team=t,player=roles[t]['starter'],event_id=event_map[t],role_status=roles[t]['role_status'],note=roles[t]['evidence'],source_urls=roles[t]['urls']) for t in ('ARI','PIT','PHI','IND','ATL','NO','NE','MIA','BAL','NYG','MIN')]
td=p/'td_week17_primary.json'; ma=json.load(open(td)); mh=hashlib.sha256(td.read_bytes()).hexdigest()
inj=dict(updated_at=now,season=2026,week=17,kind='Dated practice and role context; not game clearance',frozen_model_sha256=mh,policy='No TD injury or workload redistribution. Current roster IR/Out tags are not game-day designations.',rows=notes,team_impacts=[],formal_reports=[dict(event_id=eid,date='2026-12-28',source_url=url,type='official estimated Monday report (walkthrough), no game designations',rows=raw)],role_updates=updates,unmapped_report_identities=unresolved,reports_unverified_for_event_ids=sorted(e['id'] for e in es if e['id']!=eid),source_manifest={url:dict(sha256_extracted_text=hashlib.sha256(txt.encode()).hexdigest(),checked_at=now)},note=f'Ravens at Bengals official Monday report is estimated (walkthrough only), no game designations. The other 15 matchups were not verified for practice reports. {len(ma["excluded"])} ranked candidates withheld for current ESPN roster IR/Out tags, not an inactive list.')
ctx=dict(updated_at=now,kind='Week 17 factual context, no numerical refit',model_source='../td_week17_primary.json',frozen_model_sha256=mh,stats_through='2026 Week 16 finals only (240 games).',withheld=[],availability=[],weather={'note':'Thirteen games have city-level kickoff forecasts. Three venues are retractable-roof or indoor records with roof decisions not verified. No weather correction.'},judgment={'note':'No Week 17 judgment picks issued at this release.'},receipt_prices=[],role_updates=updates,limitations=['Roster and practice context are not game clearance.','No numerical adjustment, price capture, or odds input.'])
(p/'current_context_20261229').mkdir(exist_ok=True)
for f,v in [('injury_update.json',inj),('current_context_20261229/context.json',ctx)]: (p/f).write_text(json.dumps(v,indent=2)+'\n')
print('practice',len(raw),'skill',[(n['player'],n['practice_status']) for n in notes],'unmatched',unresolved)
