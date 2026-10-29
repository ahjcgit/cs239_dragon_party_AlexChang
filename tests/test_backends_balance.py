import json,tempfile,unittest
from dragon_party.llm import LLMBackend,BackendError
from dragon_party.engine import Engine
from dragon_party.session import GameSession,verify
from dragon_party.tracing import Trace

class BackendBalanceTests(unittest.TestCase):
    def test_responses_payload_and_parsing(self):
        seen=[]
        def transport(payload):
            seen.append(payload)
            return {'status':'completed','output':[{'type':'reasoning','summary':[]},{'type':'message','content':[{'type':'output_text','text':'{"action":"guard","target":"knight"}'}]}],'usage':{'output_tokens':12}}
        with tempfile.TemporaryDirectory() as directory:
            from pathlib import Path
            b=LLMBackend('https://api.openai.com/v1','gpt-5.3-codex',transport=transport,api_format='responses')
            b.trace=Trace(Path(directory),'E1',[])
            output=b.complete('knight',[{'role':'system','content':'role'},{'role':'assistant','content':'previous'},{'role':'user','content':'observation'}])
            self.assertEqual(json.loads(output['content'])['action'],'guard')
            self.assertEqual(seen[0]['tools'],[]);self.assertFalse(seen[0]['store'])
            self.assertNotIn('temperature',seen[0]);self.assertNotIn('chat_template_kwargs',seen[0])
            self.assertEqual(seen[0]['input'][1]['phase'],'final_answer')
            self.assertTrue(b.trace.events[0]['payload']['endpoint'].endswith('/responses'));b.trace.close()
    def test_incomplete_responses_rejected(self):
        from dragon_party.engine import NullTrace
        b=LLMBackend('https://example.test/v1','model',retries=0,api_format='responses',transport=lambda p:{'status':'incomplete','output':[]})
        b.trace=NullTrace()
        with self.assertRaises(BackendError):b.complete('knight',[])
    def test_difficulty_increases_dragon_damage_without_revealing_stats(self):
        classic=Engine('E1',7);hard=Engine('E1',7,difficulty='challenging')
        for e in (classic,hard):
            e.turn=3;e.status['knight']['protection']=5
            r=e.call(e.sessions['dm'],'command_dragon',{'action':'fire_breath','target':'party','turn_id':1})
            self.assertTrue(r['ok'])
        self.assertLess(sum(hard.hp[p] for p in ('knight','wizard','rogue')),sum(classic.hp[p] for p in ('knight','wizard','rogue')))
        self.assertNotIn('enemy_sheet',hard.observation('knight')['private'])
        self.assertEqual(set(hard.public()['characters']['dragon']),{'condition'})
    def test_new_difficulty_replays_and_is_configured_in_web(self):
        with tempfile.TemporaryDirectory() as directory:
            s=GameSession(difficulty='challenging',mode='autonomous',runs_dir=directory)
            while not s.finished:s.step()
            self.assertTrue(s.result['state_verified']);self.assertEqual(s.config['difficulty'],'challenging')
            from dragon_party.web import create_app
            app=create_app({'runs_dir':directory});c=app.test_client()
            self.assertEqual(c.get('/api/config').json['difficulty'],'standard')
            self.assertEqual(c.post('/api/games',json={'difficulty':'impossible'}).status_code,400)
            self.assertEqual(c.post('/api/games',json={'difficulty':'classic'}).status_code,200)
            for session in app.sessions.values():session.abandon()
