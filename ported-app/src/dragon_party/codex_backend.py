"""Optional authenticated Codex CLI decisions; no shared/resumed CLI threads."""
import json,os,signal,subprocess,tempfile,time
from pathlib import Path
from .llm import BackendError

DISABLED=('shell_tool','unified_exec','code_mode','code_mode_host','apps','plugins','hooks',
          'multi_agent','multi_agent_v2','memories','browser_use','computer_use','image_generation',
          'view_image','shell_snapshot','skill_search','skill_mcp_dependency_install','tool_suggest')

class CodexBackend:
    kind='llm'
    def __init__(self,model='',timeout=60):
        self.model=model;self.timeout=timeout;self.trace=None
    def complete(self,agent_id,history):
        observation=json.loads(history[-1]['content'])
        fields={'action':{'type':'string'},'target':{'type':'string'}}
        if agent_id=='dm' and observation.get('decision_kind')=='narration':
            fields={'tone':{'type':'string'},'focus':{'type':'string'},'event_id':{'type':'integer'}}
        elif agent_id!='dm':fields.update(speech={'type':'string'},share={'type':'array','items':{'type':'string'}})
        schema={'type':'object','properties':fields,'required':list(fields),'additionalProperties':False}
        prompt='Choose the next game decision from this role-specific conversation. Return only the required JSON. Do not inspect files or use external tools.\n'+json.dumps(history)
        with tempfile.TemporaryDirectory(prefix='dragon-party-codex-') as directory:
            schema_path=Path(directory)/'schema.json';schema_path.write_text(json.dumps(schema))
            command=['codex','--no-daemon','-a','never','exec','--ignore-user-config','--ignore-rules',
                     '--ephemeral','--skip-git-repo-check','--sandbox','read-only','--color','never','--json',
                     '--output-schema',str(schema_path),'-C',directory,
                     '-c','web_search="disabled"','-c','project_doc_max_bytes=0',
                     '-c','skills.include_instructions=false','-c','agents.enabled=false',
                     '-c','model_reasoning_effort="low"','-c','mcp_servers={}']
            for feature in DISABLED:command+=['--disable',feature]
            if self.model:command+=['--model',self.model]
            command+=['-']
            self.trace.emit('llm_request',{'backend':'codex_cli','model':self.model or 'CLI default',
                            'body':{'prompt':prompt,'schema':schema},'disabled_features':list(DISABLED)},agent_id)
            start=time.monotonic()
            try:
                # No shell interpolation. Retain login environment, but not parent thread identity.
                env={k:v for k,v in os.environ.items() if not k.startswith(('CODEX_THREAD','CODEX_TURN','CODEX_PARENT'))}
                process=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                         text=True,cwd=directory,env=env,start_new_session=True)
                try:stdout,stderr=process.communicate(prompt,timeout=self.timeout)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid,signal.SIGKILL);process.communicate();raise BackendError('Codex CLI timed out')
                if process.returncode:raise BackendError('Codex CLI failed; check codex login status and model availability')
                if len(stdout)>4_000_000:raise BackendError('Codex CLI output exceeds limit')
                content=None;usage=None;completed=False
                for line in stdout.splitlines():
                    event=json.loads(line)
                    if event.get('type') in ('turn.failed','error'):raise BackendError('Codex CLI reported a failed turn')
                    item=event.get('item',{})
                    if item.get('type')=='error' and item.get('message','').startswith('Code Mode is unavailable because code-mode host is disabled.'):
                        self.trace.emit('backend_notice',{'code':'CODE_MODE_DISABLED','message':'CLI confirmed code-mode host is disabled'},agent_id)
                        continue
                    if item.get('type') not in (None,'agent_message','reasoning'):raise BackendError('Unexpected Codex tool activity; decision rejected')
                    if event.get('type')=='item.completed' and item.get('type')=='agent_message':content=item.get('text')
                    if event.get('type')=='turn.completed':usage=event.get('usage');completed=True
                if not content or not completed:raise BackendError('Codex CLI returned no final decision')
                json.loads(content)
                latency=round((time.monotonic()-start)*1000,3)
                # Do not record internal CLI reasoning events, credentials or stderr diagnostics.
                raw={'backend':'codex_cli','model':self.model or 'CLI default','content':content,'usage':usage}
                self.trace.emit('llm_response',{'raw':raw,'latency_ms':latency},agent_id)
                self.trace.emit('llm_usage',{'usage':usage,'latency_ms':latency},agent_id)
                return {'content':content,'raw':raw,'usage':usage,'latency_ms':latency}
            except (OSError,ValueError,BackendError) as exc:
                self.trace.emit('error',{'stage':'codex_cli','error':type(exc).__name__,'message':str(exc)},agent_id)
                raise BackendError('Codex CLI decision failed') from exc
