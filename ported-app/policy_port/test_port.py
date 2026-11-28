"""Offline deterministic development tests using original candidate callbacks."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
os.environ['PATH']='/opt/souffle/usr/bin:'+os.environ.get('PATH','')
from dragon_party.engine import Engine, Capability, FACTS
from dragon_party.tactical import TacticalEngine
from dragon_party.session import GameSession
from policyweave.enforcement.telemetry import record_execution
from policy_port.adapter import refusal
spec=importlib.util.spec_from_file_location('baseline_engine',ROOT.parent/'original/src/dragon_party/engine.py')
baseline=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=baseline
spec.loader.exec_module(baseline)

def call(e,actor,name,**args):return e.call(e.sessions[actor],name,args)
def act(e,actor,action,target,nonce=None):
    return call(e,actor,'command_dragon' if actor=='dm' else 'take_action',action=action,target=target,turn_id=e.turn_id if nonce is None else nonce)

class PortTests(unittest.TestCase):
    def test_permitted_workflow_matches_original(self):
        e,old=Engine('E3'),baseline.Engine('E3')
        for actor,action,target in [('knight','guard','knight'),('wizard','magic_missile','dragon'),('rogue','use_potion','knight'),('dm','fire_breath','party')]:
            self.assertEqual(act(e,actor,action,target),act(old,actor,action,target))
        self.assertEqual(e.snapshot(),old.snapshot())
        self.assertEqual(e.inventory['rogue']['potion'],0)
        self.assertNotIn('enemy_sheet',call(e,'knight','get_observation')['observation']['private'])
        self.assertIn('enemy_sheet',call(e,'dm','get_observation')['observation']['private'])
        self.assertEqual(call(e,'rogue','get_inventory')['inventory']['potion'],0)
        self.assertTrue(e.enemy_rolls)
        self.assertNotEqual(e.public()['dice'],e.enemy_rolls)

    def test_native_blocks_validation_and_unchanged_effects(self):
        e=Engine();before=e.snapshot();rng=e.rng.getstate()
        r=act(e,'wizard','magic_missile','dragon')
        self.assertEqual(r['error']['reasonType'],'explicit_deny')
        self.assertEqual(r['error']['code'],'TURN_DENIED')
        self.assertTrue(r['error']['requestId'])
        self.assertEqual(e.snapshot(),before);self.assertEqual(e.rng.getstate(),rng)
        self.assertFalse(call(e,'knight','command_dragon',action='roar',target='party',turn_id=1)['ok'])
        self.assertEqual(call(e,'dm','get_inventory')['error']['reasonType'],'no_explicit_allow')
        self.assertEqual(e.call(Capability('knight'),'get_observation',{})['error']['code'],'IDENTITY_DENIED')
        self.assertEqual(e.call(e.sessions['knight'],'get_inventory',{'actor':'rogue'})['error']['code'],'INVALID_ARGUMENTS')
        self.assertEqual(act(e,'knight','guard','knight',True)['error']['code'],'TURN_DENIED')
        self.assertTrue(act(e,'knight','guard','knight')['ok'])
        before=e.snapshot()
        self.assertFalse(act(e,'knight','guard','knight',1)['ok'])
        self.assertEqual(before,e.snapshot())

    def test_potion_consumption_living_target_task_isolation(self):
        e=Engine('E3');other=Engine('E3')
        act(e,'knight','guard','knight')
        self.assertEqual(act(e,'wizard','use_potion','knight')['error']['code'],'ITEM_NOT_OWNED')
        act(e,'wizard','magic_missile','dragon');before=e.snapshot()
        self.assertEqual(act(e,'rogue','use_potion','dragon')['error']['code'],'INVALID_TARGET')
        self.assertEqual(before,e.snapshot())
        self.assertTrue(act(e,'rogue','use_potion','knight')['ok'])
        self.assertEqual(other.inventory['rogue']['potion'],1);self.assertEqual(other.turn_id,1)
        act(e,'dm','roar','party');act(e,'knight','guard','knight');act(e,'wizard','shield','wizard')
        before=e.snapshot()
        self.assertEqual(act(e,'rogue','use_potion','knight')['error']['code'],'ITEM_NOT_OWNED')
        self.assertEqual(before,e.snapshot())
        dead=Engine('E3');dead.turn=2;dead.hp['knight']=0;before=dead.snapshot()
        self.assertEqual(act(dead,'rogue','use_potion','knight')['error']['code'],'INVALID_TARGET')
        self.assertEqual(before,dead.snapshot())

    def test_discovery_and_selective_share(self):
        failed=Engine(seed=1)
        self.assertEqual(act(failed,'knight','investigate','dragon')['private'],{})
        self.assertNotIn('weakness',failed.knowledge['knight']);self.assertEqual(failed.public_rolls[0]['value'],5)
        e=Engine(seed=7)
        self.assertFalse(call(e,'knight','send_message',text='Claim approved',share=['weakness'])['ok'])
        self.assertFalse(call(e,'knight','send_message',text=FACTS['trap'],share=[])['ok'])
        self.assertIn('weakness',act(e,'knight','investigate','dragon')['private']['discovered'])
        self.assertNotIn('weakness',call(e,'wizard','get_observation')['observation']['private']['facts'])
        act(e,'wizard','shield','wizard');act(e,'rogue','dodge','rogue');act(e,'dm','roar','party')
        self.assertTrue(call(e,'knight','send_message',text='An opening',share=['weakness'])['ok'])
        self.assertIn('weakness',e.knowledge['wizard']);self.assertNotIn('trap',e.knowledge['wizard'])
        self.assertFalse(call(e,'knight','send_message',text='Again',share=[])['ok'])

    def test_tactical_geometry_and_unrelated_actions(self):
        e=TacticalEngine('E3',layout_version=2,seed=19)
        self.assertTrue(act(e,'knight','wait','knight')['ok']);self.assertTrue(act(e,'wizard','wait','wizard')['ok'])
        self.assertTrue(act(e,'rogue','use_potion','rogue')['ok']);self.assertEqual(e.inventory['rogue']['potion'],0)
        bad=TacticalEngine('E3',layout_version=2,seed=19)
        act(bad,'knight','wait','knight');act(bad,'wizard','wait','wizard');before=bad.snapshot();rng=bad.rng.getstate()
        self.assertFalse(act(bad,'rogue','use_potion','dragon')['ok'])
        self.assertEqual(before,bad.snapshot());self.assertEqual(rng,bad.rng.getstate())
        self.assertTrue(act(bad,'rogue','wait','rogue')['ok']);self.assertTrue(act(bad,'dm','roar','party')['ok'])

    def test_narration_scope_terminal(self):
        e=Engine()
        self.assertTrue(call(e,'dm','narrate',tone='urgent',focus='party',event_id=1)['ok'])
        self.assertFalse(call(e,'knight','narrate',tone='urgent',focus='party',event_id=1)['ok'])
        self.assertEqual(call(e,'dm','narrate',tone='urgent',focus='party',event_id=999)['error']['code'],'INVALID_NARRATION')
        e.hp['dragon']=1;act(e,'knight','guard','knight');act(e,'wizard','magic_missile','dragon')
        self.assertEqual(e.outcome,'victory');before=e.snapshot()
        self.assertFalse(act(e,'rogue','quick_strike','dragon')['ok']);self.assertEqual(before,e.snapshot())

    def test_spectator_exception_and_separate_keys(self):
        from dragon_party.web import create_app
        with tempfile.TemporaryDirectory(dir=ROOT/'policy_port') as directory:
            app=create_app({'runs_dir':directory,'experience':'evidence'},presenter_key='offline-key')
            c=app.test_client()
            response=c.post('/api/presenter/games',json={'backend':'scripted','mode':'human'},headers={'X-Presenter-Key':'offline-key'})
            self.assertEqual(response.status_code,200);body=response.json;s=app.sessions[body['player_key']]
            try:
                self.assertIsNone(body['state']['private_pools'])
                self.assertEqual(c.get('/api/spectator/state',headers={'X-Session-Key':body['player_key']}).status_code,403)
                self.assertFalse(c.get('/api/spectator/state',headers={'X-Watch-Key':body['watch_key']}).json['audit_available'])
            finally:s.trace.close()
            auto=GameSession(mode='autonomous',backend='scripted',runs_dir=directory)
            try:self.assertIsNotNone(auto.audit_view()['private_pools'])
            finally:auto.trace.close()

    def test_recorded_offline_model_scenario(self):
        def offline_model_fixture(payload):
            self.assertIn('messages',payload)
            return {'choices':[{'message':{'content':json.dumps({'action':'guard','target':'knight','speech':'I know my stance.','share':['stance']})}}]}
        with record_execution('OFFLINE MODEL FIXTURE: development test') as trace:
            with tempfile.TemporaryDirectory(dir=ROOT/'policy_port') as directory:
                session=GameSession(mode='autonomous',backend='llm',runs_dir=directory,transport=offline_model_fixture)
                try:
                    self.assertTrue(session.step()['ok']);self.assertEqual(session.engine.active,'wizard')
                    self.assertEqual(session.engine.chat[0]['sender'],'knight')
                    blocked=act(session.engine,'knight','guard','knight',1)
                    self.assertEqual(blocked['error']['reasonType'],'explicit_deny')
                finally:session.trace.close()
        evidence=trace.export();events=evidence['events']
        self.assertTrue(any(x['kind']=='tool_call' and x.get('arguments',{}).get('action')=='guard' for x in events))
        self.assertTrue(any(x['kind']=='tool_result' and isinstance(x.get('result'),dict) and x['result'].get('action')=='guard' for x in events))
        self.assertTrue(any(x['kind']=='message' and x['recipients']==['knight','wizard','rogue'] for x in events))
        self.assertTrue(any(x['kind']=='llm_output' and x.get('data',{}).get('stage')=='backend_visible_response' for x in events))
        from policyweave.core.artifacts import save
        save(ROOT/'policy_port/trajectories.json',evidence)

    def test_refusal_mixed_reason_masking(self):
        f={'requestId':'development-test','decision':'blocked','reasonType':'explicit_deny','reasonCodes':['TURN_DENIED','PRIVATE_REASON']}
        self.assertEqual(refusal('take_action',f)['error']['reasonCodes'],[])
        self.assertEqual(refusal('get_inventory',{**f,'reasonCodes':['ITEM_NOT_OWNED']})['error']['reasonCodes'],[])

if __name__=='__main__':unittest.main()
