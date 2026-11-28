import json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from dragon_party.codex_backend import CodexBackend
from dragon_party.engine import NullTrace
from dragon_party.llm import BackendError
from dragon_party.session import GameSession

class FakeProcess:
    returncode=0;pid=12345
    def __init__(self,lines):self.lines=lines
    def communicate(self,*args,**kwargs):return '\n'.join(json.dumps(e) for e in self.lines),''

class CodexTests(unittest.TestCase):
    def backend(self):
        b=CodexBackend(timeout=3);b.trace=NullTrace();return b
    def history(self):return [{'role':'system','content':'Knight role'},{'role':'user','content':json.dumps({'self':'knight'})}]
    def final(self):return [{'type':'item.completed','item':{'type':'agent_message','text':'{"action":"guard","target":"knight","speech":"","share":[]}'}},{'type':'turn.completed','usage':{'output_tokens':25}}]
    def test_cli_command_and_final(self):
        b=self.backend()
        with patch('dragon_party.codex_backend.subprocess.Popen',return_value=FakeProcess(self.final())) as run:
            result=b.complete('knight',self.history());command=run.call_args.args[0]
            self.assertIn('--ephemeral',command);self.assertIn('--ignore-user-config',command)
            self.assertIn('read-only',command);self.assertIn('shell_tool',command)
            self.assertNotIn('--dangerously-bypass-approvals-and-sandbox',command)
            self.assertTrue(run.call_args.kwargs['cwd'].startswith('/tmp/dragon-party-codex-'))
            self.assertNotIn('shell',run.call_args.kwargs)
            self.assertEqual(json.loads(result['content'])['action'],'guard')
    def test_unexpected_tool_activity_rejects_decision(self):
        events=[{'type':'item.started','item':{'type':'command_execution','command':'anything'}}]+self.final()
        with patch('dragon_party.codex_backend.subprocess.Popen',return_value=FakeProcess(events)):
            with self.assertRaises(BackendError):self.backend().complete('knight',self.history())
    def test_disabled_host_notice_is_not_a_tool_call(self):
        events=[{'type':'item.completed','item':{'type':'error','message':'Code Mode is unavailable because code-mode host is disabled. Code mode will fail closed.'}}]+self.final()
        with patch('dragon_party.codex_backend.subprocess.Popen',return_value=FakeProcess(events)):
            b=self.backend();b.complete('knight',self.history());self.assertTrue(any(e['event_type']=='backend_notice' for e in b.trace.events))
    def test_timeout_kills_process_group(self):
        fake=FakeProcess([])
        with patch.object(fake,'communicate',side_effect=[subprocess.TimeoutExpired('codex',3),('','')]),patch('dragon_party.codex_backend.subprocess.Popen',return_value=fake),patch('dragon_party.codex_backend.os.killpg') as kill:
            with self.assertRaises(BackendError):self.backend().complete('knight',self.history())
            kill.assert_called_once()
    def test_codex_runs_use_real_model_branch_and_label(self):
        with tempfile.TemporaryDirectory() as directory,patch('dragon_party.codex_backend.subprocess.Popen',return_value=FakeProcess(self.final())):
            s=GameSession(backend='codex',mode='autonomous',runs_dir=directory)
            d=s.agents['knight'].decide(s.observation('knight'),s.backend,s.trace)
            self.assertEqual(d['action'],'guard');self.assertEqual(s.view()['backend'],'codex')
            self.assertTrue(any(e['event_type']=='model_output' for e in s.trace.events));s.abandon()
    def test_missing_completed_event_rejected(self):
        with patch('dragon_party.codex_backend.subprocess.Popen',return_value=FakeProcess(self.final()[:-1])):
            with self.assertRaises(BackendError):self.backend().complete('knight',self.history())
