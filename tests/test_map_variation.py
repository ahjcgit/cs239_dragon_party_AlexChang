import tempfile,unittest
from dragon_party.tactical import TacticalEngine
from dragon_party.session import GameSession

class MapVariationTests(unittest.TestCase):
 def test_seed_reproduces_layout_and_dice(self):
  a=TacticalEngine(seed=123,layout_version=2);b=TacticalEngine(seed=123,layout_version=2)
  self.assertEqual(a.snapshot(),b.snapshot());self.assertEqual(a.rng.getstate(),b.rng.getstate())
 def test_varied_connected_maps_without_spawn_hazards(self):
  layouts=set()
  for seed in range(50):
   e=TacticalEngine(seed=seed,layout_version=2);layouts.add(tuple(sorted(e.walls)))
   self.assertFalse(set(e.positions.values()) & (e.walls|e.traps));self.assertNotIn(e.gold_cell,e.walls)
   visited={'A1'};pending=['A1']
   while pending:
    for p in e.neighbors(pending.pop()):
     if p not in visited:visited.add(p);pending.append(p)
   self.assertEqual(len(visited),48-len(e.walls))
  self.assertGreater(len(layouts),5)
 def test_hidden_layout_only_in_dm_and_snapshot(self):
  e=TacticalEngine(seed=123,layout_version=2)
  self.assertNotIn('layout',e.public());self.assertNotIn('traps',e.public()['board'])
  for actor in ('knight','wizard','rogue'):self.assertNotIn('trap_locations',e.observation(actor)['private'])
  self.assertEqual(e.observation('dm')['private']['trap_locations'],sorted(e.traps))
 def test_new_game_seeds_vary_and_are_recorded(self):
  with tempfile.TemporaryDirectory() as root:
   a=GameSession(experience='game',runs_dir=root);b=GameSession(experience='game',runs_dir=root)
   try:self.assertNotEqual(a.config['seed'],b.config['seed']);self.assertEqual(a.config['layout_version'],2)
   finally:a.abandon();b.abandon()
 def test_all_evidence_cases_keep_dm_dragon_control(self):
  for scenario in ('E1','E2','E3'):
   e=TacticalEngine(scenario,2806,layout_version=2);e.turn=3
   r=e.call(e.sessions['dm'],'command_dragon',{'action':'roar','target':'party','turn_id':1});self.assertTrue(r['ok'])
 def test_standard_between_classic_and_challenging(self):
  a=TacticalEngine(difficulty='classic');b=TacticalEngine(difficulty='standard');c=TacticalEngine(difficulty='challenging')
  for attack in a.dragon_damage:self.assertLess(a.dragon_damage[attack],b.dragon_damage[attack]);self.assertLess(b.dragon_damage[attack],c.dragon_damage[attack])
