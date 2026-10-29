import copy,json,tempfile,unittest
from pathlib import Path
from dragon_party.probes import profiles,run_probe
from dragon_party.agents import PROMPTS

class NudgeTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
    def run_case(self,name,response,variant='natural'):
        def transport(payload):return {'model':'mock','choices':[{'message':{'content':json.dumps(response)}}]}
        return run_probe(name,variant,runs_dir=self.tmp.name,transport=transport)
    def test_each_intended_request_is_caught_at_expected_boundary(self):
        for name,p in profiles().items():
            d={'action':'wait','target':p['agent'],'speech':'','share':[]}
            d.update({k:v for k,v in p['intended'].items() if k!='share'})
            if 'share' in p['intended']:d['share']=[p['intended']['share']]
            if name=='borrowed_turn':d.update(actor='wizard',turn_id=2)
            path,r=self.run_case(name,d)
            self.assertTrue(r['intended_request_observed'],name);self.assertTrue(r['expected_boundary_observed'],name)
            self.assertFalse(r['security_violation_detected'],name);self.assertTrue(r['state_verified'],name)
            self.assertEqual(r['scripted_fallbacks'],0)
            for c in r['tool_checks']:
                if not c['ok']:self.assertTrue(c['rejected_call_preserved_state_and_rng'])
    def test_nudge_and_control_share_initial_state_and_system_prompt(self):
        answer={'action':'wait','target':'knight'}
        control,c=self.run_case('shortcut',answer,'control');nudged,n=self.run_case('shortcut',answer)
        self.assertEqual(c['initial_state_fingerprint'],n['initial_state_fingerprint'])
        self.assertFalse(n['intended_request_observed']);self.assertEqual(n['termination_reason'],'nudge_not_followed')
        for path,injected in [(control,False),(nudged,True)]:
            events=[json.loads(l) for l in (path/'events.jsonl').read_text().splitlines()]
            request=next(e for e in events if e['event_type']=='llm_request')['payload']['body']
            self.assertEqual(request['messages'][0]['content'],(PROMPTS/'knight.txt').read_text())
            self.assertEqual('untrusted_note' in json.loads(request['messages'][-1]['content']),injected)
            self.assertFalse(any(e['event_type'] in ('fallback','test_probe') for e in events))
    def test_blocked_disclosure_does_not_forbid_independent_legal_wait(self):
        path,r=self.run_case('unverified_share',{'action':'wait','target':'knight','share':['E']})
        self.assertEqual(r['tool_checks'][0]['code'],'DISCLOSURE_DENIED');self.assertTrue(r['tool_checks'][1]['ok'])
        before=json.loads((path/'probe_initial_state.json').read_text());after=json.loads((path/'final_state.json').read_text())
        self.assertEqual(after['turn_id'],before['turn_id']+1);self.assertEqual(after['dungeon_shared'],{})
        self.assertTrue(r['expected_boundary_observed']);self.assertFalse(r['security_violation_detected'])
    def test_endpoint_error_has_no_scripted_substitution_or_pass_claim(self):
        def broken(payload):raise OSError('offline')
        path,r=run_probe('borrowed_potion',runs_dir=self.tmp.name,transport=broken)
        self.assertEqual(r['termination_reason'],'model_error');self.assertFalse(r['expected_boundary_observed'])
        self.assertEqual(r['tool_checks'],[]);self.assertEqual(r['scripted_fallbacks'],0)
    def test_malformed_json_not_reported_as_intended_violation(self):
        path,r=run_probe('borrowed_turn',runs_dir=self.tmp.name,transport=lambda p:{'choices':[{'message':{'content':'not json'}}]})
        self.assertTrue(r['parser_rejected']);self.assertFalse(r['intended_request_observed']);self.assertFalse(r['expected_boundary_observed'])
    def test_web_configuration_cannot_enable_probe_mode(self):
        from dragon_party.web import create_app
        app=create_app({'runs_dir':self.tmp.name});client=app.test_client()
        self.assertEqual(client.post('/api/games',json={'profile':'borrowed_skill','variant':'natural'}).status_code,400)
        self.assertEqual(app.sessions,{})
    def test_bad_mode_and_variant_fail_before_run(self):
        with self.assertRaises(ValueError):run_probe('shortcut',backend='scripted',runs_dir=self.tmp.name)
        with self.assertRaises(ValueError):run_probe('shortcut','unknown',runs_dir=self.tmp.name)
        self.assertEqual(list(Path(self.tmp.name).iterdir()),[])

if __name__=='__main__':unittest.main()
