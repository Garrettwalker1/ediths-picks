#!/usr/bin/env python3
"""Offline release-contract tests, not an accuracy test.

Checks whichever release cfb_current_release.json points to. Expected counts come from
that release's own saved sources (slate, FBS member list, training rows, audit), not
from constants in this file.
  CFB_ROOT     repository checkout to check (default: this one)
  CFB_RELEASE  release pointer, relative to CFB_ROOT (default: cfb_current_release.json)
"""
import pathlib,json,gzip,hashlib,datetime,unittest,re,os,warnings
warnings.simplefilter('ignore',ResourceWarning)
from zoneinfo import ZoneInfo
R=pathlib.Path(os.environ.get('CFB_ROOT') or pathlib.Path(__file__).resolve().parents[3]).resolve()
def load(p):
 p=pathlib.Path(p);b=p.read_bytes();return json.loads(gzip.decompress(b) if p.suffix=='.gz' else b)
def sha(b):return hashlib.sha256(b).hexdigest()
def when(s):return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
release=load(R/os.environ.get('CFB_RELEASE','cfb_current_release.json'))
P=(R/release['forecast_path']).parent;W=(R/release['rankings_path']).parent
FORECAST=load(R/release['forecast_path']);RANK=load(R/release['rankings_path']);SLATE=load(P/'sources/slate.json.gz')
FINALS=len(RANK['source_game_ids'])
# Set by the Nov 20 pick policy itself, not by any one release.
POLICY_TEAMS,POLICY_CONFERENCES=67,4
class Contracts(unittest.TestCase):
 def check_seal(self,folder):
  self.assertEqual(sha((folder/'current_forecasts.json').read_bytes()),(folder/'forecast_seal.sha256').read_text().split()[0],str(folder))
 def test_01_original_bytes(self):
  seals=sorted((R/'tools/cfb').glob('*/forecast_seal.sha256'));self.assertTrue(seals)
  for s in seals:
   for line in s.read_text().splitlines():
    if not line.strip():continue
    h,*name=line.split();f=s.parent/pathlib.Path(name[0].lstrip('*') if name else 'current_forecasts.json').name
    self.assertEqual(sha(f.read_bytes()),h,str(f))
  previous=R/release['previous_forecast_path'];self.assertNotEqual(previous.parent,P);self.check_seal(previous.parent)
  listed=W/'preserved_original_files.json'
  if listed.exists():
   for x in load(listed):self.assertEqual(sha((R/x['path']).read_bytes()),x['sha256'],x['path'])
 def test_02_source_completeness_and_digest(self):
  audit=load(W/'fetch_audit.json');self.assertEqual(FINALS,len(set(RANK['source_game_ids'])));self.assertEqual(audit['failures'],[])
  ids=audit['ids']
  if isinstance(ids,list):self.assertEqual(set(ids),set(RANK['source_game_ids']))
  else:self.assertEqual(ids,FINALS)
  self.assertEqual(audit['finals'] if isinstance(audit['finals'],int) else len(audit['finals']),FINALS)
  stated=re.search(r'(\d+) verified 2026',release['stats_cutoff'])
  if stated:self.assertEqual(int(stated[1]),FINALS)
  manifest=load(W/'source_manifest.json');self.assertTrue(manifest)
  for row in manifest:
   f=R/(row.get('storage_path') or row['file']);b=f.read_bytes();self.assertEqual(sha(gzip.decompress(b) if f.suffix=='.gz' else b),row['sha256'],str(f))
 def test_03_no_retroactive_predictions(self):
  games=FORECAST['games'];issued=when(FORECAST['metadata']['generated_at']);self.assertTrue(games)
  self.assertTrue(all(when(g['date'])>issued for g in games))
  # Every future FBS-vs-FBS matchup on the saved slate is forecast, and nothing else.
  members=set(load(W/'fbs_members.json'));expected={}
  for e in SLATE['events']:
   c=e['competitions'][0];side={x['homeAway']:x['team']['displayName'] for x in c['competitors']}
   if c['status']['type']['state']=='pre' and when(e['date'])>issued and set(side.values())<=members:expected[e['id']]=(side['home'],side['away'])
  self.assertEqual({g['event_id']:(g['home'],g['away']) for g in games},expected)
  self.assertEqual(len(games),len(expected));self.assertEqual(len(games),load(P/'correctness_checks.json')['forecast_rows'])
  self.assertTrue(all(g['injury_numeric_adjustment'] is None for g in games))
  self.assertTrue(all(g['display_margin_home']*2==round(g['display_margin_home']*2) for g in games))
  self.check_seal(P)
 def test_04_feature_boundaries(self):
  m=FORECAST['metadata']
  for k in ['preseason_talent_inputs','prior_season_stats_inputs','odds_inputs','injury_numeric_inputs']:self.assertFalse(m[k],k)
  rows=len(load(P/'training_features.json.gz'));self.assertGreater(rows,0);self.assertEqual(m['training_rows'],rows)
  self.assertEqual(load(P/'correctness_checks.json')['training_unique_rows'],rows)
  if 'training_rows_by_season' in m:self.assertEqual(sum(m['training_rows_by_season'].values()),rows)
 def test_05_current_rosters(self):
  d=load(P/'current_roster_manifest.json');ids={g['event_id'] for g in FORECAST['games']}
  playing={str(c['team']['id']) for e in SLATE['events'] if e['id'] in ids for c in e['competitions'][0]['competitors']}
  self.assertEqual({str(r['team_id']) for r in d},playing);self.assertEqual(len(d),len(playing))
  season={g['season'] for g in FORECAST['games']};self.assertEqual(len(season),1)
  for r in d:
   self.assertGreater(r['player_count'],0);self.assertIn(r['season']['year'],season);self.assertEqual(sha(gzip.decompress((P/r['storage_path']).read_bytes())),r['sha256'])
 def test_06_primary_report_binding_and_rows(self):
  d=load(R/release['injury_designations_path']);norm=lambda s:re.sub('[^a-z0-9]','',s.lower());alias={}
  self.assertLessEqual({g['event_id'] for g in d['games']},{g['event_id'] for g in FORECAST['games']})
  for e in SLATE['events']:
   for c in e['competitions'][0]['competitors']:
    t=c['team']
    for k in ['displayName','shortDisplayName','location']:
     if k in t:alias[norm(t[k])]=t['displayName']
  alias.update({norm('Miami (FL)'):'Miami Hurricanes',norm('Florida St.'):'Florida State Seminoles'})
  for g in d['games']:
   for team in g['teams']:
    self.assertIsNone(team['numeric_adjustment']);self.assertTrue(all(x['status'] not in ['Available','Exempt'] for x in team['rows']))
    if team['evidence_level']=='primary_team_notice':self.assertTrue(team.get('source_url'))
    elif team['evidence_level'].startswith('primary'):
     raw=load(P/team['raw_source_path']);r=raw[team['report_id']];self.assertEqual(r['footer']['date'],when(g['date']).astimezone(ZoneInfo('America/Chicago')).date().isoformat());self.assertEqual({alias[norm(t['teamName'])] for t in r['games']},{g['home'],g['away']});t=next(x for x in r['games'] if alias[norm(x['teamName'])]==team['team']);self.assertEqual({(x['name'],x['status']) for x in t['rows'] if x['status'] not in ['Available','Exempt']},{(x['player'],x['status']) for x in team['rows']})
 def test_07_pick_policy_only(self):
  d=load(R/'tools/cfb/team_pick_policy.json');teams=d['eligible_team_ids'];self.assertNotIn('source_user_message',d)
  self.assertEqual(len(teams),POLICY_TEAMS);self.assertEqual(len(d['conferences']),POLICY_CONFERENCES)
  self.assertTrue(all(x['conference'] in d['conferences'] for x in teams.values()));self.assertFalse(any(x['team']=='Notre Dame Fighting Irish' for x in teams.values()))
  # The pick filter must not narrow forecasts: test_03 requires the whole slate.
 def test_08_live_view_config(self):
  s=(R/'cfb-inline.js').read_text();self.assertIn('cfb_current_release.json',s);self.assertIn('Secondary republication, not primary-verified',s);self.assertIn('No numerical injury/replacement adjustment',s)
  s=(R/'index.html').read_text();self.assertNotIn('Current AP comparison unavailable',s);self.assertIn(f'{FINALS} completed',s);self.assertIn(release['rankings_path'],s)
if __name__=='__main__':unittest.main()
