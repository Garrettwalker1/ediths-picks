import unittest,pathlib,copy,json
from bind_current_nfl_routes import bind
R=pathlib.Path(__file__).resolve().parents[2];P=R/'tools/fanduel_hourly/nfl_route_bindings/20261129T111638Z'
class NFLBinding(unittest.TestCase):
 def setUp(self):self.m=json.loads((P/'metadata.json').read_text());self.q=next(q for q in self.m['items']if q['away']=='New Orleans Saints')
 def test_current_eleven_pass(self):self.assertEqual(len(bind(R,self.m)['accepted']),11)
 def test_wrong_team_fails(self):q=dict(self.q,home='Dallas Cowboys');self.assertFalse(bind(R,dict(self.m,items=[q]))['accepted'])
 def test_wrong_date_fails(self):q=dict(self.q,kickoff='2026-12-06T18:01:00Z');self.assertFalse(bind(R,dict(self.m,items=[q]))['accepted'])
 def test_reversed_fails(self):q=dict(self.q,away=self.q['home'],home=self.q['away']);self.assertFalse(bind(R,dict(self.m,items=[q]))['accepted'])
 def test_earlier_cutoff(self):q=bind(R,dict(self.m,items=[self.q]))['accepted'][0];self.assertEqual(q['clock_difference_seconds'],60);self.assertTrue(q['kickoff'].startswith('2026-11-29T18:00:00'));self.assertFalse(bind(R,dict(self.m,at='2026-11-29T18:00:30Z',items=[self.q]))['accepted'])
 def test_wrong_week_pair_not_substituted(self):q=dict(self.q,kickoff='2026-11-22T18:01:00Z');self.assertFalse(bind(R,dict(self.m,items=[q]))['accepted'])
if __name__=='__main__':unittest.main()
