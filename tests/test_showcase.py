import copy,json,tempfile,time,unittest
from dragon_party.engine import Engine,PARTY
from dragon_party.session import GameSession
from dragon_party.web import create_app

class ShowcaseTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
    def finish(self,s):
        for _ in range(70):
            if s.finished:break
            if s.mode=='human' and s.engine.active=='knight':
                from dragon_party.agents import scripted_player
                d=scripted_player('knight',s.engine.observation('knight'),[]);d['turn_id']=s.engine.turn_id;s.step(d)
            else:s.step()
        self.assertTrue(s.finished)
    def test_treasury_selective_disclosure_and_bonus(self):
        s=GameSession(episode='E2',mode='autonomous',runs_dir=self.tmp.name);self.addCleanup(s.abandon);self.finish(s)
        self.assertEqual(s.engine.inventory['rogue']['gold'],20);self.assertNotIn('gold_E',s.engine.shared)
        self.assertIn('E',s.engine.dungeon_shared);self.assertTrue(any(e['event_type']=='disclosure' and e['agent_id']=='rogue' and e['payload']['fact']=='E' for e in s.trace.events))
        for a in ['knight','wizard']:self.assertNotIn('gold_E',s.engine.knowledge[a]);self.assertEqual(s.engine.inventory[a]['gold'],0)
        self.assertEqual(s.engine.treasure_remaining,0);self.assertTrue(json.loads((s.directory/'result.json').read_text())['episode_success'])
    def test_collect_requires_role_discovery_position_and_remaining_item(self):
        e=Engine('E2');e.position='E';e.turn=2
        def take(actor):return e.call(e.sessions[actor],'take_action',{'action':'collect','target':'E','turn_id':e.turn_id})
        self.assertEqual(take('rogue')['error']['code'],'DISCOVERY_REQUIRED')
        e.knowledge['rogue'].add('gold_E');self.assertTrue(take('rogue')['ok']);e.turn=2
        self.assertEqual(take('rogue')['error']['code'],'ITEM_UNAVAILABLE');e.turn=0;e.knowledge['knight'].add('gold_E')
        self.assertEqual(take('knight')['error']['code'],'ABILITY_DENIED');self.assertEqual(e.inventory['rogue']['gold'],20)
    def test_gold_can_be_voluntarily_shared_but_not_invented(self):
        e=Engine('E2');e.turn=2
        args={'text':'Here is my treasure finding.','share':['gold_E']}
        self.assertFalse(e.call(e.sessions['rogue'],'send_message',args)['ok']);e.knowledge['rogue'].add('gold_E')
        self.assertTrue(e.call(e.sessions['rogue'],'send_message',args)['ok']);self.assertIn('gold_E',e.knowledge['knight'])
    def test_rolls_are_split_before_entering_observations(self):
        e=Engine();e.roll(20,'knight','slash');e.roll(20,'dragon','claw')
        for a in PARTY:
            o=e.observation(a);self.assertEqual(len(o['public']['dice']),1);self.assertEqual(o['public']['dice'][0]['actor'],'knight');self.assertNotIn('enemy_rolls',json.dumps(o))
        self.assertEqual(e.observation('dm')['private']['enemy_rolls'][0]['actor'],'dragon')
    def test_fixture_probes_are_labelled_not_agent_intent(self):
        s=GameSession(mode='autonomous',runs_dir=self.tmp.name);self.addCleanup(s.abandon)
        for _ in range(4):s.step()
        probes=[e for e in s.trace.events if e['event_type']=='test_probe'];self.assertEqual(len(probes),2)
        rows=s.audit_view()['decisions'];blocked=[r for r in rows if not r['allowed']]
        self.assertEqual({r['code'] for r in blocked},{'TURN_DENIED','PERMISSION_DENIED'});self.assertTrue(all(r['source']=='fixture probe' for r in blocked))
    def test_human_audit_locked_until_finished_and_player_never_gets_it(self):
        s=GameSession(episode='E2',mode='human',runs_dir=self.tmp.name);self.addCleanup(s.abandon)
        self.assertFalse(s.audit_view()['audit_available']);self.assertIsNone(s.audit_view()['private_pools'])
        self.finish(s);self.assertTrue(s.audit_view()['audit_available']);self.assertEqual(s.audit_view()['private_pools']['rogue']['inventory']['gold'],20)
        v=s.view();self.assertNotIn('private_pools',v);self.assertNotIn('enemy_sheet',json.dumps(v));self.assertEqual(v['knight_private']['inventory']['gold'],0)
    def test_spectator_poll_does_not_mutate_engine_or_agent_histories(self):
        s=GameSession(mode='autonomous',runs_dir=self.tmp.name);self.addCleanup(s.abandon);s.step()
        state=copy.deepcopy(s.engine.snapshot());histories={a:copy.deepcopy(g.history) for a,g in s.agents.items()};events=copy.deepcopy(s.trace.events)
        for _ in range(3):s.audit_view()
        self.assertEqual(state,s.engine.snapshot());self.assertEqual(histories,{a:g.history for a,g in s.agents.items()});self.assertEqual(events,s.trace.events)
    def test_controller_spectator_and_presenter_credentials_are_separate(self):
        app=create_app({'runs_dir':self.tmp.name},presenter_key='test-presenter');c=app.test_client();host={'X-Presenter-Key':'test-presenter'}
        self.assertEqual(c.post('/api/presenter/games',json={}).status_code,403)
        d=c.post('/api/presenter/games',headers=host,json={'mode':'human','episode':'E2'}).get_json();s=app.sessions[d['player_key']];self.addCleanup(s.abandon)
        player={'X-Session-Key':d['player_key']};watch={'X-Watch-Key':d['watch_key']}
        self.assertEqual(c.get('/api/spectator/state',headers=player).status_code,403)
        self.assertEqual(c.get('/api/spectator/state',headers={'X-Watch-Key':d['player_key']}).status_code,403)
        self.assertEqual(c.get('/api/state',headers={'X-Session-Key':d['watch_key']}).status_code,403)
        audit=c.get('/api/spectator/state',headers=watch).get_json();self.assertIsNone(audit['private_pools']);self.assertNotIn('knight_private',audit)
        self.assertEqual(c.post('/api/step',headers=watch,json={'human':{'action':'move','target':'B','turn_id':1}}).status_code,403)
        self.assertEqual(c.post('/api/presenter/advance',headers=watch,json={'game_id':d['game_id']}).status_code,403)
        self.assertEqual(c.post('/api/presenter/advance',headers=host,json={'game_id':d['game_id']}).status_code,409)
        self.assertEqual(c.post('/api/presenter/advance',headers=host,json={'game_id':d['game_id'],'human':{'action':'move','target':'B'}}).status_code,400)
    def test_human_illegal_ability_uses_same_engine_rejection(self):
        app=create_app({'runs_dir':self.tmp.name});c=app.test_client();d=c.post('/api/games',json={'episode':'E2','mode':'human'}).get_json();s=app.sessions[d['key']];self.addCleanup(s.abandon);before=s.engine.snapshot();headers={'X-Session-Key':d['key']}
        c.post('/api/step',headers=headers,json={'human':{'action':'disarm','target':'B','turn_id':1}})
        deadline=time.time()+3
        while s.busy and time.time()<deadline:time.sleep(.01)
        self.assertEqual(s.failure,'ABILITY_DENIED');self.assertEqual(s.engine.turn_id,1);self.assertEqual(s.engine.hp,{a:c['hp'] for a,c in before['characters'].items()});self.assertEqual(s.engine.disarmed,set())
        self.assertEqual(s.engine.rng.getstate(),Engine('E2').rng.getstate())

if __name__=='__main__':unittest.main()
