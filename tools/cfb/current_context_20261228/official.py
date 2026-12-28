import json,gzip,pathlib
R=pathlib.Path('/tmp/edith'); O=R/'tools/cfb/current_context_20261228'
rep=json.load(gzip.open(O/'sources/CFP-official-public.json.gz'))['10004080']
assert rep['ReportType']=='Initial' and rep['footer']['date']=='2026-12-30'
d=json.load(open(O/'injury_designations.json'))
g=next(g for g in d['games'] if g['event_id']=='401874299')
names={'Miami (FL)':'Miami Hurricanes','Utah':'Utah Utes'}
for r in rep['games']:
    t=next(t for t in g['teams'] if t['team']==names[r['teamName']])
    rows=[dict(player=x['name'],position=None,status=x['status']) for x in r['rows'] if x['status'] not in ('Available','Exempt')]
    t.clear(); t.update(team=names[r['teamName']],rows=rows,evidence_level='primary_conference_public_distributor',reporting_body='CFP',source_url='https://collegefootballplayoff.com/sports/2026/12/8/reports',distributor_url='https://app.hdintelligence.com/api/get-publish-public',report_id='10004080',report_type='Initial',report_date=rep['publishDate'],report_time=rep['postedTime'],report_timezone=rep['conferenceTimeZone'],raw_source_path='../current_context_20261228/sources/CFP-official-public.json.gz',coverage='listed_designations_only',numeric_adjustment=None,checked_at=d['generated_at'])
    print(t['team'],rows)
allt=[t for g in d['games'] for t in g['teams']]; sec=sum(t['evidence_level'].startswith('secondary') for t in allt); prim=sum(t['evidence_level'].startswith('primary') for t in allt)
limits=f'Dec 28 context recheck, Dec 27 forecasts and ranks retained. Official CFP initial report for Miami and Utah (Dec 30); secondary reports cover {sec} teams in the Dec 28-30 bowls. Three CFP reports pending. Unlisted is not healthy; no numerical injury adjustment.'
d['scope']=limits
d['coverage'].update(primary_teams=prim,secondary_only_teams=sec,unmatched_teams=len(allt)-sec-prim,listed_designations=sum(len(t['rows']) for t in allt if t['evidence_level'].startswith('primary')),context_player_rows=sum(len(t['rows']) for t in allt if t['evidence_level'].startswith('secondary')))
(O/'injury_designations.json').write_text(json.dumps(d,indent=2)+'\n')
rel=json.load(open(R/'cfb_current_release.json')); rel['limits']=limits; (R/'cfb_current_release.json').write_text(json.dumps(rel,indent=2)+'\n')
h=(R/'index.html').read_text(); old='so forecasts and rankings are unchanged.'; assert h.count(old)==1
(R/'index.html').write_text(h.replace(old,old+' The official CFP initial report for Miami and Utah is now included.'))
print(d['coverage'])
