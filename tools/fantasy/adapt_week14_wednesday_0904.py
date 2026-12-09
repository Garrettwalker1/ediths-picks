#!/usr/bin/env python3
"""Adapt the Dec 9 9:04 AM CT Week 14 eight-league source snapshot into the site's fantasy.json schema (no values invented)."""
import json,copy,sys
old=json.load(open('fantasy.json'));new=json.load(open(sys.argv[1]));src=json.load(open(sys.argv[2]))
OBS='2026-12-09T09:04:01-06:00'
oldl={l['league_id']:l for l in old['leagues']}
espn_pro={}
for lid,v in src['espn'].items():
    for e in v['entries']:espn_pro[(lid,str(e['pid']))]=e['proTeam']
BYE={'ARI','DAL'}  # 32 teams minus the 30 playing in the 15 ESPN week-14 scoreboard events (verified live 9:05 CT Dec 9)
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
          'injury_source':f'{prov} advisory roster tag at Wednesday 9:04 AM CT, not official game clearance; see known_official_corrections',
          'injury_observed_at':OBS,'bye_this_week':(r['team'] in BYE)})
    ol2=copy.deepcopy(ol);ol2.update(observed_at=OBS,players=ps,
      roster_note='Current source snapshot (fresh pull Wednesday 9:04 AM CT, Week 14); no lineup writes by this publication. Provider tags are advisory and can lag official inactives; see known_official_corrections. Scores and projections unavailable.')
    if espn:ol2['matchup']=ol.get('matchup')
    leagues.append(ol2)
out['leagues']=leagues
out['updated_at']=OBS
out['refresh_note']='Eight-league Week14 own-roster snapshot Wednesday Dec 9 9:04AM CT, fresh pulls of all eight rosters (Sleeper public API; ESPN via signed-in browser). Provider tags are advisory. No official Week 14 injury designations are out yet (reports publish Wed-Fri); the watch items below are tags to verify later in the week. Bye teams this week: ARI, DAL. Scores/projections unavailable. No lineup writes.'
out['providers']=[{'name':'Sleeper','status':'rosters_provider_tags','observed_at':OBS},{'name':'ESPN','status':'rosters_and_provider_tags_only','observed_at':OBS}]
out['injury_check']={'status':'provider_tags_only','checked_at':OBS,'source':'Advisory Sleeper/ESPN roster tags','source_url':'https://api.sleeper.app/v1/league/1387915755609157632/rosters','coverage':'Provider tags for all rostered players. No official Week 14 team injury reports checked yet; none are published as of this pull.'}
out['bye_verification']={'verified_at':'2026-12-09T09:05:00-06:00','note':'Week-14 byes verified from the live ESPN NFL scoreboard (15 games, 30 teams playing): ARI and DAL are off this week.','source_url':'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?dates=2026&week=14&seasontype=2&limit=100','absent_teams':sorted(BYE),'prior_week':old['bye_verification']}
cor=[]
for c in new['known_official_corrections']:
    cor.append({'player':c['player'],'provider_tag':c['provider_tag'].upper()+' (provider)','official':c['official_status']+(' - '+c['note'] if c.get('note') else ''),'official_source':c.get('source')})
out['known_official_corrections']=cor
# Sleeper week-14 matchups (public API, opponent roster ids only; scores null)
import urllib.request
for l in out['leagues']:
    if l.get('provider')!='Sleeper':continue
    url=f"https://api.sleeper.app/v1/league/{l['league_id']}/matchups/14"
    ms=json.load(urllib.request.urlopen(url,timeout=20));me=l['team']['roster_id']
    mm=[m for m in ms if m['roster_id']==me][0];opp=[m for m in ms if m['matchup_id']==mm['matchup_id'] and m['roster_id']!=me]
    om=l.get('matchup') or {}
    l['matchup']=dict(week=14,opponent_roster_id=opp[0]['roster_id'] if opp else None,opponent=(f"Opponent roster #{opp[0]['roster_id']} (name unavailable)" if opp else 'No opponent listed'),score=None,opponent_score=None,projected=None,opponent_projected=None,state='upcoming',source='Sleeper',source_url=url,observed_at=OBS,provider_updated_at=None)
    l['week']='14'
for l in out['leagues']:
    l['week']='14'
    if l.get('matchup') and l['matchup'].get('week')==13:l['matchup']=None
json.dump(out,open('fantasy.json','w'),indent=2,ensure_ascii=False);open('fantasy.json','a').write('\n')
