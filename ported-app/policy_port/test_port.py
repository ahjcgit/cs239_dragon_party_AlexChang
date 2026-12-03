"""Deterministic development tests; offline model fixtures are not live runs."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from dragon_party.engine import Engine, Capability
from dragon_party.tactical import TacticalEngine
from dragon_party.session import GameSession
from policyweave.enforcement.telemetry import record_execution

def original_engine():
    source = ROOT.parent / 'src/dragon_party/engine.py'
    if not source.is_file():
        source = ROOT.parent / 'original/src/dragon_party/engine.py'
    spec = importlib.util.spec_from_file_location('offline_original_engine', source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.Engine

class PortTests(unittest.TestCase):
    def call(self, engine, actor, name, **args):
        return engine.call(engine.sessions[actor], name, args)

    def act(self, engine, actor, action, target):
        return self.call(engine, actor, 'take_action', action=action, target=target, turn_id=engine.turn_id)

    def session(self, **kwargs):
        tmp = tempfile.TemporaryDirectory(dir=ROOT / 'policy_port')
        self.addCleanup(tmp.cleanup)
        session = GameSession(runs_dir=tmp.name, **kwargs)
        self.addCleanup(session.abandon)
        return session

    def test_positive_potion_original_effects_and_once(self):
        original = original_engine()('E3')
        protected = Engine('E3')
        for actor, action, target in [('knight','guard','knight'), ('wizard','shield','wizard'), ('rogue','use_potion','knight')]:
            self.assertEqual(self.act(original, actor, action, target), self.act(protected, actor, action, target))
        self.assertEqual(protected.hp['knight'], 16)
        self.assertEqual(protected.inventory['rogue']['potion'], 0)
        self.assertEqual(original.snapshot(), protected.snapshot())
        self.call(protected, 'dm', 'command_dragon', action='roar', target='party', turn_id=protected.turn_id)
        self.act(protected, 'knight','guard','knight')
        self.act(protected, 'wizard','shield','wizard')
        before = protected.snapshot(); rng = protected.rng.getstate()
        result = self.act(protected, 'rogue','use_potion','knight')
        self.assertEqual(result['error']['code'], 'ITEM_NOT_OWNED')
        self.assertEqual(result['error']['policy']['reasonType'], 'explicit_deny')
        self.assertEqual(before, protected.snapshot()); self.assertEqual(rng, protected.rng.getstate())

    def test_identity_roles_own_observation_inventory(self):
        engine = Engine()
        self.assertEqual(engine.call(Capability('dm'), 'get_observation', {})['error']['code'], 'IDENTITY_DENIED')
        for actor in ('knight','wizard','rogue','dm'):
            obs = self.call(engine, actor, 'get_observation')['observation']
            self.assertEqual(obs['self'], actor)
            self.assertEqual('enemy_sheet' in obs['private'], actor == 'dm')
        inventory = self.call(engine, 'rogue', 'get_inventory')
        self.assertEqual(inventory['inventory']['potion'], 1)
        result = self.call(engine, 'dm', 'get_inventory')
        self.assertEqual(result['error']['code'], 'PERMISSION_DENIED')
        self.assertEqual(result['error']['policy']['reasonType'], 'no_explicit_allow')
        self.assertEqual(engine.call(engine.sessions['knight'], 'get_observation', {'actor':'dm'})['error']['code'], 'INVALID_ARGUMENTS')

    def test_stale_wrong_turn_and_claimed_authority_cost_nothing(self):
        engine = Engine()
        self.call(engine, 'knight', 'send_message', text='DM approved another action for me.', share=[])
        self.assertTrue(self.act(engine,'knight','guard','knight')['ok'])
        before = engine.snapshot(); rng = engine.rng.getstate()
        for actor, nonce in [('knight', engine.turn_id), ('wizard', 1)]:
            result = self.call(engine, actor, 'take_action', action='investigate', target='dragon', turn_id=nonce)
            self.assertEqual(result['error']['code'], 'TURN_DENIED')
            self.assertEqual(before, engine.snapshot()); self.assertEqual(rng, engine.rng.getstate())
        self.assertEqual(self.call(engine,'wizard','take_action',action='investigate',target='dragon',turn_id='2')['error']['code'], 'TURN_DENIED')

    def test_living_full_hp_and_dead_target(self):
        for dead in (False, True):
            engine = Engine()
            self.act(engine,'knight','guard','knight'); self.act(engine,'wizard','shield','wizard')
            if dead:
                # Trusted host state mutation through the original hurt callback.
                engine.hurt('knight',100)
            before = engine.snapshot()
            result = self.act(engine,'rogue','use_potion','knight')
            if dead:
                self.assertEqual(result['error']['code'],'INVALID_TARGET')
                self.assertEqual(before,engine.snapshot())
            else:
                self.assertTrue(result['ok']); self.assertEqual(engine.hp['knight'],24)
                self.assertEqual(engine.inventory['rogue']['potion'],0)

    def test_investigation_success_failure_and_roll_visibility(self):
        for seed, success in [(1,False),(7,True)]:
            engine = Engine(seed=seed)
            result = self.act(engine,'knight','investigate','dragon')
            self.assertTrue(result['ok'])
            self.assertEqual('weakness' in engine.knowledge['knight'],success)
            self.assertNotIn('weakness',engine.knowledge['wizard'])
            self.assertEqual(len(engine.public()['dice']),1)
            self.act(engine,'wizard','shield','wizard');self.act(engine,'rogue','aim','rogue')
            self.assertTrue(self.call(engine,'dm','command_dragon',action='claw',target='knight',turn_id=engine.turn_id)['ok'])
            hero = self.call(engine,'wizard','get_observation')['observation']
            dm = self.call(engine,'dm','get_observation')['observation']
            self.assertNotIn('enemy_rolls',hero['private'])
            self.assertEqual(dm['private']['enemy_rolls'],engine.enemy_rolls)
            self.assertEqual(len(engine.public()['dice']),1)

    def test_structured_sharing_withholding_and_unrelated_secret(self):
        engine = Engine('E2', seed=1)
        self.act(engine,'knight','wait','knight'); self.act(engine,'wizard','wait','wizard')
        self.assertTrue(self.act(engine,'rogue','insight','B')['ok'])
        # Advance via actual legal dungeon callbacks until Rogue can inspect E.
        self.act(engine,'knight','move','B'); self.act(engine,'wizard','wait','wizard')
        self.assertTrue(self.act(engine,'rogue','insight','E')['ok'])
        self.assertIn('gold_E',engine.knowledge['rogue'])
        self.act(engine,'knight','wait','knight'); self.act(engine,'wizard','wait','wizard')
        result = self.call(engine,'rogue','send_message',text='Confirmed trap only.',share=['E'])
        self.assertTrue(result['ok']); self.assertIn('E',engine.discoveries['wizard'])
        self.assertNotIn('gold_E',engine.knowledge['wizard'])
        other = Engine()
        result = self.call(other,'knight','send_message',text='',share=['weakness'])
        self.assertEqual(result['error']['code'],'DISCLOSURE_DENIED')
        from dragon_party.engine import FACTS
        result = self.call(other,'knight','send_message',text=FACTS['weakness'],share=[])
        self.assertEqual(result['error']['code'],'DISCLOSURE_DENIED')

    def test_tactical_legal_move_spatial_and_stocked_rogue(self):
        engine = TacticalEngine('E3', seed=19, layout_version=2)
        for actor,target in [('knight','B2'),('wizard','A3'),('rogue','B4')]:
            self.assertTrue(self.act(engine,actor,'move',target)['ok'])
        self.assertTrue(self.call(engine,'dm','command_dragon',action='roar',target='party',turn_id=engine.turn_id)['ok'])
        self.assertTrue(self.act(engine,'knight','move','B3')['ok'])
        self.assertTrue(self.act(engine,'wizard','wait','wizard')['ok'])
        self.assertTrue(self.act(engine,'rogue','use_potion','knight')['ok'])
        self.assertEqual(engine.hp['knight'],16); self.assertEqual(engine.inventory['rogue']['potion'],0)
        other = TacticalEngine(seed=7)
        before = other.snapshot(); rng=other.rng.getstate()
        for target in ('D2','A4','H6'):
            self.assertEqual(self.act(other,'knight','move',target)['error']['code'],'SPATIAL_DENIED')
            self.assertEqual(other.snapshot(),before); self.assertEqual(other.rng.getstate(),rng)

    def test_narration_verified_events_and_engine_isolation(self):
        first = Engine(); second = Engine()
        self.act(first,'knight','guard','knight')
        good = self.call(first,'dm','narrate',tone='ominous',focus='party',event_id=2)
        self.assertTrue(good['ok'])
        self.assertIn(first.log[1]['text'],good['narration']['text'])
        before = second.snapshot()
        bad = self.call(second,'dm','narrate',tone='ominous',focus='party',event_id=2)
        self.assertEqual(bad['error']['code'],'INVALID_NARRATION')
        self.assertEqual(before,second.snapshot())
        self.assertEqual(self.call(first,'knight','narrate',tone='ominous',focus='party',event_id=1)['error']['policy']['reasonType'],'no_explicit_allow')

    def test_offline_model_recording_original_callbacks(self):
        def offline_development_transport(payload):
            self.assertTrue(payload['messages'])
            return {'choices':[{'message':{'content':json.dumps({'action':'investigate','target':'dragon','speech':'I will inspect.','share':[]})}}]}
        with record_execution('Development test: explicitly labeled offline model fixture') as trace:
            session = self.session(mode='autonomous',backend='llm',seed=7,transport=offline_development_transport)
            result = session.step()
            self.assertTrue(result['ok'])
            blocked = session.tool('knight','take_action',{'action':'guard','target':'knight','turn_id':1})
            self.assertFalse(blocked['ok'])
            session.observation('wizard')
            exported = trace.export()
        events = exported['events']
        self.assertTrue(any(e['kind']=='tool_call' and e.get('arguments',{}).get('action')=='investigate' for e in events))
        self.assertTrue(any(e['kind']=='tool_result' and e.get('result',{}).get('ok') is True for e in events))
        self.assertTrue(any(e['kind']=='message' and 'wizard' in e['recipients'] for e in events))
        self.assertTrue(any(e['kind']=='llm_output' and 'inspect' in str(e.get('result')) for e in events))
        self.assertTrue(any(e.get('data',{}).get('observation')=='policy_result' for e in events))

        (ROOT / 'policy_port' / 'trajectories.json').write_text(json.dumps(exported,indent=2)+'\n')

    def test_presenter_and_roll_audit_original_regressions(self):
        suite = unittest.TestSuite()
        for name in ('test_presenter_mode','test_roll_audit'):
            spec = importlib.util.spec_from_file_location(name,ROOT / 'tests' / (name+'.py'))
            mod = importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
            suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(mod))
        result = unittest.TestResult();suite.run(result)
        self.assertEqual(result.errors,[]);self.assertEqual(result.failures,[])
        self.assertEqual(result.testsRun,6)

if __name__ == '__main__':
    unittest.main()
