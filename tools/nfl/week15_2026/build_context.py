import pathlib,json,gzip,csv,sys,re,hashlib,datetime as dt
p=pathlib.Path(__file__).resolve().parent; r=p.parents[2]; c=r/'tools/nfl/current_season_20261215/sources'; now=dt.datetime.now(dt.timezone.utc).isoformat(); srcs=json.load(open(sys.argv[1])); both,second=srcs[:2]; assert 'Dec 14, 2026' in both['text'] and 'the report is an estimation' in both['text'] and all(s in second['text'] for s in ['San Francisco 49ers','Los Angeles Chargers','UNSPECIFIED']); ts=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00'))
rs=json.load(gzip.open(p/'current_rosters.json.gz','rt')); master=list(csv.DictReader(open(c/'players.csv'))); xw={}
for v in master:
 if v['espn_id'] and v['gsis_id']: xw.setdefault(v['espn_id'].split('.')[0],set()).add(v['gsis_id'])
normalize=lambda s:re.sub('[^a-z0-9]','',s.casefold()); notes=[]; state=None; raw=[]
for l in both['text'].splitlines():
 if 'LOS ANGELES CHARGERS' in l:state='LAC'
 if 'SAN FRANCISCO 49ERS' in l:state='SF'
 if not l.startswith('|') or state is None:continue
 a=[x.strip() for x in l.split('|')[1:-1]]
 if len(a)!=6 or a[2] not in ('Limited','DNP','Full'):continue
 pref,nom=a[0].split(' ',1); raw.append(dict(team=state,player=nom,position=pref,injury=a[1],practice_status=a[2],practice_date='2026-12-14',estimated=(state=='LAC'),game_designation=None));
 if pref not in ('QB','RB','WR','TE'):continue
 candidates=[x for group in rs[state]['athletes'] for x in group.get('items',[]) if normalize(x['fullName'])==normalize(nom)]; assert len(candidates)==1,(state,nom,candidates); espn=str(candidates[0]['id']); found=xw[espn]; assert len(found)==1; pid,=found; actual='estimated Monday' if state=='LAC' else 'listed Monday'; note=f"Official Dec 14 practice report: {actual} {a[2].lower()} ({a[1]}). No Week 15 game designation on this report."; notes.append(dict(team=state,player=candidates[0]['fullName'],player_id=pid,espn_id=espn,event_id='401873124',designation=None,practice_status=a[2],ir_tag=False,note=note,formal_status_url=both['url'],checked_at=now))
assert len(raw)==16 and len(notes)==6,(len(raw),len(notes)); assert all(n['designation'] is None for n in notes); w=json.load(open(p/'weather_context.json'));
for z in w['games']:
 if z['venue']=='SoFi Stadium':z.update(venue_note='Fixed roof canopy with open-air design; values are exterior city context, not field conditions.',roof_canopy=True,source_urls=[z['source_url'],'https://www.hksinc.com/what-we-do/projects/sofi-stadium/']);
 elif z.get('source_url'):z.update(source_urls=[z['source_url']]);
(p/'weather_context.json').write_text(json.dumps(w,indent=2)+'\n'); td=p/'td_week15_primary.json'; m=json.load(open(td)); mh=hashlib.sha256(td.read_bytes()).hexdigest(); sc=json.load(open(c/'week15.json')); expected={e['id'] for e in sc['events']}; manifest={}
for a in srcs:manifest[a['url']]=dict(sha256_extracted_text=hashlib.sha256(a['text'].encode()).hexdigest(),receipt='verified readable source at collection, not signed source time')
inj=dict(updated_at=now,season=2026,week=15,kind='Official dated practice context and ESPN roster tags, not full game status',frozen_model_sha256=mh,policy='Practice is not game status. No injury, teammate workload, or QB model redistribution. Current ESPN IR/Out roster tags can withhold players from ranks; they do not establish a final game-day designation.',rows=notes,team_impacts=[],formal_reports=[dict(event_id='401873124',date='2026-12-14',source_url=both['url'],crosscheck_url=second['url'],type='official practice report, no game designation confirmed',rows=raw)],role_updates=[],unmapped_report_identities=[],reports_unverified_for_event_ids=sorted(expected-{'401873124'}),source_manifest=manifest,note=f"One official Week 15 matchup practice report checked, no game designations confirmed. Other 15 games not verified. {len(m['excluded'])} roster IR/Out-tagged players withheld from primary rankings, not classified as formal week-specific OUT.");
ctx=dict(updated_at=now,kind='Week 15 factual overlay, no numerical refit',model_source='../td_week15_primary.json',frozen_model_sha256=mh,stats_through='2026 Week 14 finals only (208 games).',withheld=[],availability=[],weather={'note':'Dec 15 city-level forecast context for 12 venues/game slots, including exterior conditions for the two SoFi games; four venue records list indoor. No weather correction.'},judgment={'note':'No Week 15 judgment picks issued at this release.'},receipt_prices=[],role_updates=[], limitations=['Roster and practice context are not game clearance.','No numerical adjustment, price capture, or odds input.']);
for f,o in [('injury_update.json',inj),('current_context_20261215/context.json',ctx)]: (p/f).write_text(json.dumps(o,indent=2)+'\n')
print('practice',len(raw),'ranked positions with practice evidence',len(notes),'other games unverified',len(inj['reports_unverified_for_event_ids']))
