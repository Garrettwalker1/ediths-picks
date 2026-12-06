#!/usr/bin/env python3
"""Adapt the Dec 6 11:19 CT eight-league source snapshot into the site's fantasy.json schema (no values invented)."""
import json,copy,sys
old=json.load(open('fantasy.json'));new=json.load(open(sys.argv[1]));src=json.load(open(sys.argv[2]))
OBS='2026-12-06T11:19:10-06:00'
oldl={l['league_id']:l for l in old['leagues']}
espn_pro={}
for lid,v in src['espn'].items():
    for e in v['entries']:espn_pro[(lid,str(e['pid']))]=e['proTeam']
BYE={'BAL','IND','LV','NYJ'}  # 32 teams minus the 28 playing in the 14 ESPN scoreboard events (verified live 11:4x CT)
out=copy.deepcopy(old);leagues=[]
for nl in new['leagues']:
    lid=nl['league_id'];ol=oldl[lid];espn=nl['platform']=='espn';prov='ESPN' if espn else 'Sleeper'
    surl=ol['source_url'];ps=[]
    rows=nl['starters']+nl['bench']+(nl.get('ir') or [])
    for r in rows:
        pos=r['position'];slot=r['slot']
        if espn and pos=='D/ST':pos='D/ST';slot='DST'
        tag=r.get('injury_status')
        name=r['name'] if r['name'] else r['team']
        ps.append({'id':r['player_id'],'name':name,'position':pos,'slot':slot,'nfl_team':r['team'],
          'provider_team_id':espn_pro.get((lid,str(r['player_id']))) if espn else None,'points':None,'projected':None,'source':prov,'source_url':surl,'observed_at':OBS,'provider_updated_at':None,
          'injury_status':tag,'injury_checked':True,
          'injury_source':f'{prov} advisory roster tag at Sunday 11:19 AM CT, not official game clearance; see known_official_corrections',
          'injury_observed_at':OBS,'bye_this_week':(r['team'] in BYE)})
    ol2=copy.deepcopy(ol);ol2.update(observed_at=OBS,players=ps,
      roster_note='Current source snapshot (fresh pull Sunday 11:19 AM CT); no lineup writes by this publication. Provider tags are advisory and can lag official inactives; see known_official_corrections. Scores and projections unavailable. Doubs (NE) official check pending until about 2:05 PM CT.')
    if espn:ol2['matchup']=ol.get('matchup')
    leagues.append(ol2)
out['leagues']=leagues
out['updated_at']=OBS
out['refresh_note']='Eight-league Week13 own-roster snapshot Sunday Dec 6 11:19AM CT, fresh pulls of all eight rosters (Sleeper public API; ESPN via signed-in browser). Provider tags are advisory. Official inactives verified before noon kickoffs for Watson (GB), Golden (GB) and Burrow (CIN): all ACTIVE. Romeo Doubs (NE, starting FLEX in Choochers) official status is PENDING until the BUF@NE inactives post, about 2:05 PM CT. Bye teams this week: BAL, IND, LV, NYJ. Scores/projections unavailable. No lineup writes.'
out['providers']=[{'name':'Sleeper','status':'rosters_provider_tags','observed_at':OBS},{'name':'ESPN','status':'rosters_and_provider_tags_only','observed_at':OBS}]
out['injury_check']={'status':'partial','checked_at':OBS,'source':'Advisory provider roster tags plus official team inactive reports for the named players','source_url':'https://www.packers.com/news/packers-saints-inactives-dec-6-2026','source_urls':['https://www.packers.com/news/packers-saints-inactives-dec-6-2026','https://www.bengals.com/news/bengals-browns-inactives-week-13-2026','https://www.patriots.com/news/injury-report-analysis-patriots-rule-out-three-christian-elliss-romeo-doubs-among-six-questionable-for-week-13-vs-bills'],'coverage':'Provider tags for all rostered players. Official inactive checks done for Watson, Golden, Burrow (active) and Tuten (out, bench only). Romeo Doubs (NE) official status pending until about 2:05 PM CT. Other players carry provider tags only.'}
out['bye_verification']={'verified_at':'2026-12-06T11:45:00-06:00','note':'Week-13 byes verified from the live ESPN NFL scoreboard (14 games, 28 teams playing): BAL, IND, LV, NYJ are off this week.','source_url':'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?dates=2026&week=13&seasontype=2&limit=100','absent_teams':sorted(BYE),'prior_week':old['bye_verification'].get('prior_week')}
cor=[]
for c in new['known_official_corrections']:
    st=c['official_status'];note=c.get('note')
    cor.append({'player':c['player'],'provider_tag':c['provider_tag'].upper()+' (provider)','official':st+(' - '+note if note else '')+(' (verified '+c['verified_at']+')' if c.get('verified_at') else ''),'official_source':c.get('source')})
out['known_official_corrections']=cor
json.dump(out,open('fantasy.json','w'),indent=2,ensure_ascii=False);open('fantasy.json','a').write('\n')
