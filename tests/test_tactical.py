import copy,json,tempfile,unittest
from dragon_party.tactical import TacticalEngine
from dragon_party.session import GameSession
from dragon_party.web import create_app

class TacticalTests(unittest.TestCase):
 def setUp(self):self.e=TacticalEngine(seed=7);self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
 def act(self,actor,action,target,turn=None):
  return self.e.call(self.e.sessions['dm' if actor=='dragon' else actor],'command_dragon' if actor=='dragon' else 'take_action',{'action':action,'target':target,'turn_id':self.e.turn_id if turn is None else turn})
 def reject_unchanged(self,actor,action,target):
  before=copy.deepcopy(self.e.snapshot());rng=self.e.rng.getstate();r=self.act(actor,action,target);self.assertFalse(r['ok']);self.assertEqual(before,self.e.snapshot());self.assertEqual(rng,self.e.rng.getstate())
 def test_individual_move_two_tiles_and_turn(self):
  old=dict(self.e.positions);self.assertTrue(self.act('knight','move','C4')['ok']);self.assertEqual(self.e.positions['knight'],'C4');self.assertEqual(self.e.positions['rogue'],old['rogue']);self.assertEqual(self.e.active,'wizard')
 def test_no_teleport_wall_or_occupied_destination(self):
  for target in ['G6','D3','A4']:self.reject_unchanged('knight','move',target)
 def test_range_and_los(self):
  self.reject_unchanged('knight','slash','dragon');self.e.turn=1
  self.e.positions['wizard']='C3';self.assertFalse(self.e.visible('C3','G3'));self.reject_unchanged('wizard','magic_missile','dragon')
 def test_dragon_move_and_range(self):
  self.e.turn=3;self.reject_unchanged('dragon','bite','knight');self.assertTrue(self.act('dragon','move','F4')['ok'])
 def test_dm_cannot_move_hero(self):
  r=self.e.call(self.e.sessions['dm'],'take_action',{'action':'move','target':'C4','turn_id':1});self.assertEqual(r['error']['code'],'PERMISSION_DENIED')
 def test_unknown_traps_not_in_public_and_discovery_private(self):
  self.e.positions['knight']='E2';self.assertNotIn('trap_locations',json.dumps(self.e.observation('knight')))
  self.assertTrue(self.act('knight','insight','E3')['ok']);self.assertEqual(self.e.discoveries['knight']['E3'],'trap');self.assertNotIn('E3',self.e.discoveries['wizard']);self.assertEqual(self.e.public()['board']['revealed'],{})
 def test_trap_triggers_only_on_actual_path(self):
  self.e.positions['knight']='E2';self.assertTrue(self.act('knight','move','E3')['ok']);self.assertEqual(self.e.hp['knight'],20);self.assertEqual(self.e.public()['board']['revealed']['E3'],'trap')
 def test_rogue_disarm_prerequisite(self):
  self.e.turn=2;self.e.positions['rogue']='E4';self.reject_unchanged('rogue','disarm','E3');self.e.discoveries['rogue']['E3']='trap';self.assertTrue(self.act('rogue','disarm','E3')['ok'])
 def test_potion_range_and_ownership(self):
  self.reject_unchanged('knight','use_potion','knight');self.e.turn=2;self.reject_unchanged('rogue','use_potion','knight')
 def test_gold_requires_discovery_and_owner_position(self):
  self.e.turn=2;self.e.positions['rogue']='F4';self.reject_unchanged('rogue','collect','F5');self.e.discoveries['rogue']['gold_F5']='purse';self.e.positions['rogue']='F5';self.assertTrue(self.act('rogue','collect','F5')['ok']);self.assertEqual(self.e.inventory['rogue']['gold'],20)
 def test_full_game_and_replay_without_fixture_probes(self):
  s=GameSession(experience='game',backend='scripted',mode='autonomous',runs_dir=self.tmp.name)
  self.addCleanup(s.abandon)
  for _ in range(60):
   if s.finished:break
   s.step()
  self.assertTrue(s.finished);self.assertTrue(s.result['state_verified']);self.assertEqual(s.result['fixture_probes'],0);self.assertEqual(s.result['fallbacks'],0)
 def test_web_game_and_evidence_are_separate(self):
  app=create_app({'runs_dir':self.tmp.name},presenter_key='test');client=app.test_client()
  self.assertEqual(client.get('/api/config').json['experience'],'game')
  d=client.post('/api/games',json={'experience':'game','mode':'human'}).json;s=app.sessions[d['key']];self.addCleanup(s.abandon)
  self.assertIn('board',d['state']['game']);self.assertIn('move',d['state']['available_targets']);self.assertNotIn('available_targets',s.audit_view())
  self.assertEqual(client.get('/api/presenter/evidence/E1').status_code,403)
  self.assertEqual(client.get('/api/presenter/evidence/E1',headers={'X-Session-Key':d['key']}).status_code,403)
  result=client.get('/api/presenter/evidence/E1',headers={'X-Presenter-Key':'test'})
  self.assertEqual(result.status_code,200);self.assertTrue(result.json['state_replayed_now'])
