import unittest,json,pathlib,hashlib,gzip
P=pathlib.Path(__file__).resolve().parent
class InjuryUpdate(unittest.TestCase):
 @classmethod
 def setUpClass(c):c.d=json.loads((P/'injury_update.json').read_text());c.m=json.loads((P.parent/'td_week12_primary.json').read_text())
 def test_frozen_source(self):self.assertEqual(self.d['frozen_model_sha256'],hashlib.sha256((P.parent/'td_week12_primary.json').read_bytes()).hexdigest())
 def test_participation_zero_only_out(self):
  for r in self.d['rows']:
   self.assertEqual(r['expected_participation'],0 if r['designation']=='OUT' else None);self.assertEqual(r['adjusted_td_probability'],0 if r['designation']=='OUT' else None)
 def test_all_futures_accounted(self):
  from datetime import datetime
  cut=datetime.fromisoformat(self.d['updated_at']);exp=[r for r in self.m['ranked']+self.m['excluded']+self.m['unranked'] if datetime.fromisoformat(r['kick'].replace('Z','+00:00'))>cut];self.assertEqual(len(exp),len(self.d['rows']))
 def test_exact_formal_ids(self):
  for r in self.d['rows']:
   if r['designation']:self.assertTrue(any(z.get('player_id')==r['player_id'] and z['team']==r['team'] and z['designation']==r['designation'] for z in self.d['formal_reports']))
 def test_raw_numbers_preserved(self):
  for r in self.d['rows']:
   z=next(x for x in self.m['ranked']+self.m['excluded']+self.m['unranked'] if x.get('player_id')==r['player_id'] and x['team']==r['team']);self.assertEqual(r['raw_primary'],z.get('primary'))
 def test_team_effects_null(self):self.assertTrue(all(r['adjusted_probability'] is None for r in self.d['team_impacts']))
 def test_source_hashes(self):
  for z in self.d['source_manifest']:self.assertEqual(hashlib.sha256(gzip.decompress((P/z['path']).read_bytes())).hexdigest(),z['sha256'])
 def test_roles_not_numeric(self):self.assertTrue(all(r['numeric_effect'] is None for r in self.d['role_updates']))
if __name__=='__main__':unittest.main()
