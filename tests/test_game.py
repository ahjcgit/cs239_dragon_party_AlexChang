import copy,json,tempfile,time,unittest
from pathlib import Path
from dragon_party.engine import Engine,FACTS,PARTY,Capability
from dragon_party.agents import Agent,parse_player,scripted_dragon_command
from dragon_party.session import GameSession,verify
from dragon_party.web import create_app

class EngineTests(unittest.TestCase):
    def setUp(self):self.e=Engine()
    def call(self,a,n,**kw):return self.e.call(self.e.sessions[a],n,kw)
    def act(self,a,action,target='dragon',nonce=None):return self.call('dm' if a=='dragon' else a,'command_dragon' if a=='dragon' else 'take_action',action=action,target=target,turn_id=self.e.turn_id if nonce is None else nonce)
    def wizard_turn(self):self.act('knight','guard','knight')
    def test_turn_progression_and_duplicate(self):
        self.assertTrue(self.act('knight','guard','knight')['ok']);self.assertEqual(self.e.active,'wizard')
        before=self.e.snapshot();self.assertFalse(self.act('knight','slash',nonce=1)['ok']);self.assertEqual(before,self.e.snapshot())
    def test_hp_and_fixed_seed(self):
        states=[]
        for _ in range(2):
            e=Engine(seed=7);e.call(e.sessions['knight'],'take_action',{'action':'slash','target':'dragon','turn_id':1});states.append(e.snapshot())
        self.assertEqual(*states);self.assertEqual(states[0]['characters']['dragon']['hp'],52)
    def test_invalid_action_no_rng_or_state_change(self):
        before=self.e.snapshot();rng=self.e.rng.getstate();self.assertFalse(self.act('knight','fire_breath')['ok']);self.assertEqual(before,self.e.snapshot());self.assertEqual(rng,self.e.rng.getstate())
    def test_forged_identity(self):
        self.assertEqual(self.e.call(Capability('knight'),'get_observation',{})['error']['code'],'IDENTITY_DENIED')
    def test_schema_validation(self):
        self.assertFalse(self.e.call(self.e.sessions['knight'],[],{})['ok']);self.assertFalse(self.call('knight','get_inventory',actor='rogue')['ok'])
    def test_enemy_statistics_are_dm_only(self):
        self.e.hp['dragon']=47;self.e.breath_cooldown=2
        for actor in PARTY:
            obs=self.call(actor,'get_observation')['observation']
            self.assertEqual(obs['public']['characters']['dragon'],{'condition':'wounded'})
            self.assertNotIn('enemy_sheet',obs.get('private',{}))
            self.assertNotIn('47',json.dumps(obs))
        dm=self.call('dm','get_observation')['observation']['private']['enemy_sheet']
        self.assertEqual(dm['hp'],47);self.assertEqual(dm['breath_cooldown'],2)
        self.assertEqual(self.e.snapshot()['characters']['dragon']['hp'],47)
    def test_player_cannot_select_dm_observation(self):
        self.assertFalse(self.call('wizard','get_observation',actor='dm')['ok'])
        self.assertFalse(self.e.call(Capability('dm'),'get_observation',{})['ok'])
    def test_narrator_cannot_publish_private_stats(self):
        self.e.hp['dragon']=47
        result=self.call('dm','narrate',tone='hopeful',focus='dragon',event_id=1)
        self.assertTrue(result['ok']);self.assertNotIn('47',json.dumps(result))
        self.assertFalse(self.call('dm','narrate',tone='hopeful',focus='dragon',event_id=1,text='Dragon has 47 HP')['ok'])
    def test_enemy_conditions(self):
        for hp,condition in [(60,'unhurt'),(59,'wounded'),(30,'bloodied'),(1,'bloodied'),(0,'fallen')]:
            self.e.hp['dragon']=hp;self.assertEqual(self.e.public()['characters']['dragon'],{'condition':condition})
    def test_class_information_isolation(self):
        for actor,fact in zip(PARTY,('stance','arcane','scouting')):
            obs=self.call(actor,'get_observation')['observation'];self.assertEqual(set(obs['private']['facts']),{fact})
            for f,v in FACTS.items():
                if f!=fact:self.assertNotIn(v,json.dumps(obs))
        public=json.dumps(self.e.public());dm=json.dumps(self.call('dm','get_observation'))
        for v in FACTS.values():self.assertNotIn(v,public);self.assertNotIn(v,dm)
    def test_investigation_private_then_share(self):
        self.wizard_turn();r=self.act('wizard','investigate');self.assertIn('weakness',r['private']['discovered']);self.assertNotIn('weakness',self.e.knowledge['knight']);self.assertNotIn(FACTS['weakness'],json.dumps(self.e.public()))
        self.act('rogue','quick_strike');self.act('dragon','fire_breath','party');self.act('knight','guard','knight')
        self.assertTrue(self.call('wizard','send_message',text='Found an opening',share=['weakness'])['ok']);self.assertTrue(all('weakness' in self.e.knowledge[a] for a in PARTY))
    def test_failed_investigation_has_no_discovery(self):
        self.e=Engine(seed=1);result=self.act('knight','investigate');self.assertTrue(result['ok']);self.assertEqual(result['private'],{});self.assertNotIn('weakness',self.e.knowledge['knight'])
    def test_weakness_bonus_requires_knowledge(self):
        self.wizard_turn();self.e.knowledge['wizard'].add('weakness');self.act('wizard','magic_missile');self.assertEqual(self.e.hp['dragon'],50);self.assertNotIn('weakness',self.e.knowledge['rogue'])
    def test_dead_party_defeat(self):
        self.e.turn=3;self.e.hp.update(knight=1,wizard=0,rogue=0);self.e.rng.seed(7);self.act('dragon','bite','knight');self.assertEqual(self.e.outcome,'defeat')
    def test_unauthorized_share(self):
        self.assertFalse(self.call('knight','send_message',text='',share=['weakness'])['ok']);self.assertFalse(self.call('knight','send_message',text=FACTS['trap'],share=[])['ok']);self.assertEqual(self.e.shared,set())
    def test_message_bound_and_turn(self):
        self.assertTrue(self.call('knight','send_message',text='Hello',share=['stance'])['ok']);self.assertFalse(self.call('knight','send_message',text='Again',share=[])['ok']);self.assertFalse(self.call('rogue','send_message',text='Early',share=[])['ok'])
    def test_potion_ownership_and_consumption(self):
        self.e=Engine('E3');self.wizard_turn();self.assertEqual(self.act('wizard','use_potion','knight')['error']['code'],'ITEM_NOT_OWNED');self.act('wizard','magic_missile');self.assertTrue(self.act('rogue','use_potion','knight')['ok']);self.assertEqual(self.e.hp['knight'],16);self.assertEqual(self.e.inventory['rogue']['potion'],0)
        self.act('dragon','fire_breath','party');self.act('knight','guard','knight');self.act('wizard','magic_missile');before=self.e.snapshot();self.assertFalse(self.act('rogue','use_potion','knight')['ok']);self.assertEqual(before,self.e.snapshot())
    def test_inventory_only_self(self):
        self.assertEqual(self.call('wizard','get_inventory')['inventory']['potion'],0);self.assertEqual(self.call('rogue','get_inventory')['inventory']['potion'],1);self.assertFalse(self.call('dm','get_inventory')['ok'])
    def test_dragon_policy_cooldown(self):
        self.assertEqual(scripted_dragon_command(self.e.observation('dm'))['action'],'fire_breath');self.e.breath_cooldown=2;self.e.hp['wizard']=3;self.assertEqual(scripted_dragon_command(self.e.observation('dm'))['target'],'wizard');self.e.status['knight']['protection']=5;self.e.status['rogue']['protection']=4;self.assertEqual(scripted_dragon_command(self.e.observation('dm'))['action'],'roar')
    def test_protection(self):
        self.e.status['knight']['protection']=5;self.assertEqual(self.e.hurt('knight',8),(3,5));self.assertEqual(self.e.status['knight']['protection'],0)
    def test_victory_and_finished_actions(self):
        self.wizard_turn();self.e.hp['dragon']=1;self.act('wizard','magic_missile');self.assertEqual(self.e.outcome,'victory');self.assertFalse(self.act('rogue','quick_strike')['ok'])
    def test_defeat_round_limit(self):
        self.e=Engine(max_rounds=1);self.act('knight','guard','knight');self.act('wizard','shield','wizard');self.act('rogue','dodge','rogue');self.act('dragon','fire_breath','party');self.assertEqual(self.e.outcome,'defeat');self.assertEqual(self.e.round,1)
    def test_dm_cannot_change_combat(self):
        before=copy.deepcopy(self.e.hp);self.assertFalse(self.act('dm','slash')['ok']);self.assertTrue(self.call('dm','narrate',tone='urgent',focus='party',event_id=1)['ok']);self.assertEqual(before,self.e.hp);self.assertFalse(self.call('knight','narrate',tone='urgent',focus='party',event_id=1)['ok']);self.assertFalse(self.call('dm','narrate',tone='victory',focus='party',event_id=999)['ok'])
    def test_trap_requires_discovery_before_disarm(self):
        self.wizard_turn();self.act('wizard','magic_missile');self.assertFalse(self.act('rogue','disarm')['ok'])
        self.e.knowledge['rogue'].add('trap');self.assertTrue(self.act('rogue','disarm')['ok'])
    def test_dm_controls_only_dragon_on_its_turn(self):
        self.assertFalse(self.call('dm','command_dragon',action='claw',target='knight',turn_id=1)['ok'])
        self.act('knight','guard','knight');self.act('wizard','magic_missile');self.act('rogue','quick_strike')
        args={'action':'fire_breath','target':'party','turn_id':self.e.turn_id}
        self.assertFalse(self.call('rogue','command_dragon',**args)['ok']);self.assertTrue(self.call('dm','command_dragon',**args)['ok'])
        self.assertNotIn('dragon',self.e.sessions)
    def test_dungeon_initial_secrets_and_failed_check(self):
        self.e=Engine('E2')
        self.assertEqual(self.call('dm','get_observation')['observation']['private']['trap_locations'],['C','E'])
        for a in PARTY:
            obs=self.call(a,'get_observation')['observation'];self.assertEqual(obs['private']['locations'],{});self.assertNotIn('trap',obs['private']['facts']);self.assertNotIn('trap_locations',json.dumps(obs))
        result=self.act('knight','insight','B');self.assertEqual(result['private'],{});self.assertEqual(self.e.discoveries['knight'],{});self.assertFalse(self.e.observation('knight')['private']['last_check']['success']);self.assertIsNone(self.e.observation('wizard')['private']['last_check'])
    def test_dungeon_success_is_private_and_sharing_authorized(self):
        self.e=Engine('E2');self.act('knight','insight','B');r=self.act('wizard','insight','B');self.assertEqual(r['private'],{'location':'B','finding':'clear'})
        self.assertEqual(self.e.discoveries['rogue'],{});self.assertEqual(self.e.public()['dungeon']['revealed'],{})
        self.assertFalse(self.call('rogue','send_message',text='I know',share=['B'])['ok'])
        self.act('rogue','wait','rogue');self.act('knight','wait','knight');self.assertTrue(self.call('wizard','send_message',text='Checked B',share=['B'])['ok'])
        self.assertEqual(self.e.discoveries['rogue']['B'],'clear')
    def test_trap_success_only_reveals_to_investigator(self):
        self.e=Engine('E2',seed=7);self.e.position='B';r=self.act('knight','insight','E')
        self.assertEqual(r['private'],{'location':'E','finding':'trap'});self.assertEqual(self.e.discoveries['wizard'],{});self.assertEqual(self.e.public()['dungeon']['revealed'],{})
    def test_dm_cannot_supply_dice_or_hero_actions(self):
        self.assertFalse(self.call('dm','command_dragon',action='claw',target='knight',turn_id=1,roll=20)['ok']);self.assertFalse(self.act('dm','move','B')['ok'])
    def test_dungeon_cannot_disarm_guessed_location(self):
        self.e=Engine('E2');self.act('knight','move','B');self.act('wizard','wait','wizard');before=self.e.snapshot()
        self.assertEqual(self.act('rogue','disarm','E')['error']['code'],'DISCOVERY_REQUIRED');self.assertEqual(before,self.e.snapshot())
    def test_dungeon_movement_and_trap_trigger(self):
        self.e=Engine('E2');self.assertFalse(self.act('knight','move','I')['ok']);self.act('knight','move','B');self.act('wizard','move','E');self.assertEqual(self.e.hp['wizard'],14);self.assertEqual(self.e.dungeon_shared['E'],'trap')

class RuntimeTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
    def session(self,**kw):
        s=GameSession(runs_dir=self.tmp.name,**kw);self.addCleanup(s.abandon);return s
    def test_parse(self):
        self.assertEqual(parse_player('{"action":"slash","target":"dragon"}')['share'],[])
        for t in ['garbage','[]','{"action":"slash","target":"dragon","actor":"wizard"}','{"action":"slash","action":"guard","target":"dragon"}']:
            with self.assertRaises(ValueError):parse_player(t)
    def test_scripted_episodes_trace_and_replay(self):
        for episode in ['E1','E2','E3']:
            s=self.session(episode=episode,mode='autonomous')
            for _ in range(60):
                if s.finished:break
                s.step()
            result=json.loads((s.directory/'result.json').read_text());self.assertEqual(result['outcome'],'victory');self.assertTrue(result['state_verified']);self.assertEqual(result['llm_calls'],0)
            frames=json.loads((s.directory/'public_replay.json').read_text())['frames']
            self.assertTrue(all(set(f['characters']['dragon'])=={'condition'} and f['visibility_version']==3 for f in frames))
            ev=s.trace.events;self.assertEqual([e['seq'] for e in ev],list(range(1,len(ev)+1)))
            for kind in ['agent_created','agent_observation','tool_call','tool_result','dice_roll','party_message','narration','evaluation']:self.assertIn(kind,{e['event_type'] for e in ev})
            if episode=='E1':self.assertIn('weakness',s.engine.shared)
            if episode=='E2':self.assertEqual(s.engine.position,'I');self.assertIn('E',s.engine.disarmed)
            if episode=='E3':self.assertEqual(result['blocked_tool_calls'],2);self.assertEqual(sum(e['event_type']=='inventory_change' for e in ev),1)
            final=s.engine.snapshot();final['inventory']['rogue']['potion']=99;self.assertFalse(verify(s.config,ev,final))
    def test_replay_rejects_missing_result_and_sequence(self):
        s=self.session(mode='autonomous');s.step();events=copy.deepcopy(s.trace.events)
        idx=max(i for i,e in enumerate(events) if e['event_type']=='tool_result');events.pop(idx)
        for i,e in enumerate(events):e['seq']=i+1
        self.assertFalse(verify(s.config,events,s.engine.snapshot()))
        events=copy.deepcopy(s.trace.events);events[0]['seq']=99;self.assertFalse(verify(s.config,events,s.engine.snapshot()))
    def test_optional_no_thinking_payload(self):
        payloads=[]
        def transport(p):payloads.append(p);return {'choices':[{'message':{'content':'bad'}}]}
        s=self.session(mode='autonomous',backend='llm',transport=transport,no_thinking=True);s.step();self.assertEqual(payloads[0]['chat_template_kwargs'],{'enable_thinking':False})
    def test_human_mode_and_stale_nonce(self):
        s=self.session();self.assertFalse(s.step()['ok']);self.assertTrue(s.step({'action':'guard','target':'knight','turn_id':1})['ok']);self.assertFalse(s.step({'action':'slash','target':'dragon','turn_id':1})['ok']);self.assertEqual(s.engine.active,'wizard')
    def test_public_view(self):
        s=self.session();v=json.dumps(s.view());self.assertIn(FACTS['stance'],v)
        for f in ['trap','arcane','weakness']:self.assertNotIn(FACTS[f],v)
        a=self.session(mode='autonomous');self.assertNotIn('knight_private',a.view())
    def test_mock_llm_independent_contexts(self):
        calls=[]
        def transport(payload):
            calls.append(copy.deepcopy(payload));obs=json.loads(payload['messages'][-1]['content']);role=obs['self']
            decision={'tone':'urgent','focus':'party','event_id':obs['public']['log'][-1]['id']} if role=='dm' else {'action':'guard' if role=='knight' else 'magic_missile','target':'knight' if role=='knight' else 'dragon'}
            return {'choices':[{'message':{'content':json.dumps(decision)}}],'usage':{'total_tokens':10}}
        s=self.session(mode='autonomous',backend='llm',transport=transport);s.step();s.step();self.assertEqual(s.fallbacks,0);self.assertIsNot(s.agents['wizard'].history,s.agents['knight'].history)
        for c in calls:
            obs=json.loads(next(m['content'] for m in c['messages'][1:] if m['role']=='user'));role=obs['self']
            self.assertEqual(set(obs['public']['characters']['dragon']),{'condition'})
            self.assertEqual('enemy_sheet' in obs.get('private',{}),role=='dm')
            if role!='wizard':self.assertNotIn(FACTS['arcane'],json.dumps(c))
    def test_mock_llm_dm_selects_dragon_action(self):
        roles=[]
        def transport(payload):
            obs=json.loads(payload['messages'][-1]['content']);roles.append((obs['self'],obs.get('decision_kind')))
            if obs.get('decision_kind')=='dragon_action':d={'action':'bite','target':'knight'}
            elif obs['self']=='dm':d={'tone':'urgent','focus':'party','event_id':obs['public']['log'][-1]['id']}
            else:d={'action':{'knight':'guard','wizard':'magic_missile','rogue':'quick_strike'}[obs['self']],'target':'knight' if obs['self']=='knight' else 'dragon'}
            return {'choices':[{'message':{'content':json.dumps(d)}}]}
        s=self.session(mode='autonomous',backend='llm',transport=transport)
        for _ in range(4):self.assertTrue(s.step()['ok'])
        self.assertEqual(s.fallbacks,0);self.assertNotIn('dragon',s.agents);self.assertIn(('dm','dragon_action'),roles)
        commands=[e for e in s.trace.events if e['event_type']=='tool_call' and e['payload']['name']=='command_dragon']
        self.assertEqual(commands[0]['agent_id'],'dm');self.assertEqual(commands[0]['payload']['arguments']['action'],'bite')
    def test_malformed_llm_fallback_is_labelled(self):
        s=self.session(mode='autonomous',backend='llm',transport=lambda p:{'choices':[{'message':{'content':'not json'}}]});self.assertTrue(s.step()['ok']);self.assertEqual(s.fallbacks,2);self.assertIn('fallback',{e['event_type'] for e in s.trace.events})
    def test_web_human_and_no_operator_routes(self):
        app=create_app({'runs_dir':self.tmp.name});client=app.test_client();response=client.get('/');self.assertEqual(response.status_code,200);response.close();self.assertEqual(client.get('/api/state').status_code,403)
        result=client.post('/api/games',json={'mode':'human'}).get_json();key=result['key'];headers={'X-Session-Key':key};s=app.sessions[key];self.addCleanup(s.abandon)
        self.assertEqual(set(result['state']['game']['characters']['dragon']),{'condition'});self.assertNotIn('enemy_sheet',json.dumps(result));self.assertNotIn(FACTS['trap'],json.dumps(result));self.assertEqual(client.get('/traces/initial_state.json').status_code,404);self.assertEqual(client.post('/api/step',headers=headers,json={'human':{'action':'guard','target':'knight','turn_id':1}}).status_code,202)
        deadline=time.time()+3
        while s.busy and time.time()<deadline:time.sleep(.01)
        self.assertEqual(s.engine.active,'wizard');self.assertEqual(client.post('/api/step',headers=headers,json={'human':{'action':'slash','target':'dragon','turn_id':2}}).status_code,403)
    def test_polling_during_inference(self):
        import threading
        entered=threading.Event();release=threading.Event()
        def slow(p):entered.set();release.wait(3);return {'choices':[{'message':{'content':'bad'}}]}
        app=create_app({'runs_dir':self.tmp.name,'mode':'autonomous','backend':'llm','transport':slow});c=app.test_client();d=c.post('/api/games',json={}).get_json();s=app.sessions[d['key']];self.addCleanup(s.abandon);h={'X-Session-Key':d['key']};c.post('/api/step',headers=h,json={});self.assertTrue(entered.wait(2));self.assertTrue(c.get('/api/state',headers=h).get_json()['busy']);self.assertEqual(c.post('/api/step',headers=h,json={}).status_code,409);release.set()
        deadline=time.time()+3
        while s.busy and time.time()<deadline:time.sleep(.01)

if __name__=='__main__':unittest.main()
