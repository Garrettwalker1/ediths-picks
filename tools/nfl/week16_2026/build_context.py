import pathlib,json,gzip,csv,sys,re,hashlib,datetime as dt
p=pathlib.Path(__file__).resolve().parent;r=p.parents[2];c=r/'tools/nfl/current_season_20261222/sources';q=r/'tools/nfl/qb_swap_current_season_20261222'; now=dt.datetime.now(dt.timezone.utc).isoformat(); srcs={a['url']:a['text'] for f in sys.argv[1:] for a in json.load(open(f)) if a.get('text')}; url='https://www.houstontexans.com/news/week-16-injury-report-texans-at-eagles'; txt=srcs[url]; assert 'Dec 21, 2026' in txt
rs=json.load(gzip.open(p/'current_rosters.json.gz','rt')); xw={}
for v in csv.DictReader(open(c/'players.csv')):
 if v['espn_id'] and v['gsis_id']: xw.setdefault(v['espn_id'].split('.')[0],set()).add(v['gsis_id'])
normal=lambda s:re.sub('[^a-z0-9]','',s.casefold()).removesuffix('iii'); state=None; raw=[]; notes=[]; unresolved=[]; es=json.load(open(c/'week16.json'))['events']; event_map={}
for e in es:
 sides={z['team']['abbreviation'].replace('LAR','LA').replace('WSH','WAS') for z in e['competitions'][0]['competitors']};event_map.update({s:e['id'] for s in sides})
assert event_map['HOU']==event_map['PHI'];eid=event_map['HOU']
for line in txt.splitlines():
 if line=='## Houston Texans':state='HOU'
 elif line=='## Philadelphia Eagles':state='PHI'
 elif line.startswith('## '):state=None
 if state is None or not line.startswith('|'):continue
 a=[x.strip() for x in line.split('|')[1:-1]]
 if len(a)!=7 or a[3] not in ('DNP','LP','FP'):continue
 pos,nom,inj,pr,_,_,des=a
 assert not des,(nom,des); raw.append(dict(team=state,player=nom,position=pos,injury=inj,practice_status=pr,practice_date='2026-12-21',game_designation=None));
 if pos not in ('QB','RB','WR','TE'):continue
 z=[x for grp in rs[state]['athletes'] for x in grp.get('items',[]) if normal(x['fullName'])==normal(nom) and x['position']['abbreviation']==pos]; m=[(str(x['id']),pid) for x in z for pid in xw.get(str(x['id']),[])];
 if len(m)!=1:unresolved.append(dict(team=state,player=nom,practice_status=pr));continue
 (espn,pid),=m; notes.append(dict(team=state,player=z[0]['fullName'],player_id=pid,espn_id=espn,event_id=eid,designation=None,practice_status=pr,ir_tag=False,note=f'Official Dec 21 practice report: {pr} ({inj}); no game designation.',formal_status_url=url,checked_at=now))
assert len(raw)>=35 and len(notes)>=8; w=json.load(open(p/'weather_context.json'))
for z in w['games']:
 if z.get('source_url'):z['source_urls']=[z['source_url']]
 if z['venue'] in ('AT&T Stadium','Lucas Oil Stadium','Mercedes-Benz Stadium','Allegiant Stadium'):
  z.update(status='roof_status_unverified',venue_note='Indoor venue record; actual retractable-roof decision is unverified.' if z['venue']!='Allegiant Stadium' else 'Indoor venue record. No outdoor correction assumed.') if z['venue']!='Allegiant Stadium' else None
w['coverage']['roof_unverified']=sum(z['status']=='roof_status_unverified' for z in w['games']); (p/'weather_context.json').write_text(json.dumps(w,indent=2)+'\n')
roles=json.load(open(q/'roles_input.json')); updates=[dict(team=t,player=roles[t]['starter'],event_id=event_map[t],role_status=roles[t]['role_status'],note=roles[t]['evidence'],source_urls=roles[t]['urls']) for t in ('ARI','PIT','PHI','BAL','MIN')]; td=p/'td_week16_primary.json'; ma=json.load(open(td)); mh=hashlib.sha256(td.read_bytes()).hexdigest(); inj=dict(updated_at=now,season=2026,week=16,kind='Dated practice and role context; not game clearance',frozen_model_sha256=mh,policy='No TD injury or workload redistribution. Current roster IR/Out tags are not game-day designations.',rows=notes,team_impacts=[],formal_reports=[dict(event_id=eid,date='2026-12-21',source_url=url,type='official Monday practice, no game designation',rows=raw)],role_updates=updates,unmapped_report_identities=unresolved,reports_unverified_for_event_ids=sorted(e['id'] for e in es if e['id']!=eid),source_manifest={u:dict(sha256_extracted_text=hashlib.sha256(v.encode()).hexdigest(),checked_at=now) for u,v in sorted(srcs.items())},note=f'Texans–Eagles official Monday practice report, no game designations. Other 15 matchups not verified for formal designations. {len(ma["excluded"])} ranked candidates withheld for current ESPN roster IR/Out tags, not an inactive list.')
ctx=dict(updated_at=now,kind='Week 16 factual context, no numerical refit',model_source='../td_week16_primary.json',frozen_model_sha256=mh,stats_through='2026 Week 15 finals only (224 games).',withheld=[],availability=[],weather={'note':'Nine outdoor games have city-level kickoff forecasts. Seven venue records are indoor; three retractable roof decisions are not verified. No weather correction.'},judgment={'note':'No Week 16 judgment picks issued at this release.'},receipt_prices=[],role_updates=updates,limitations=['Roster and practice context are not game clearance.','No numerical adjustment, price capture, or odds input.']);
for f,v in [('injury_update.json',inj),('current_context_20261222/context.json',ctx)]: (p/f).write_text(json.dumps(v,indent=2)+'\n')
print('practice',len(raw),'joined skill rows',len(notes),'unmatched',unresolved)
