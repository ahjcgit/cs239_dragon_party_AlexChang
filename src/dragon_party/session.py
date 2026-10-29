"""Bounded orchestration, explicit fallbacks and replay-based state verification."""
import copy
import json
import threading
from pathlib import Path
from datetime import datetime,timezone
from uuid import uuid4
from .engine import Engine,PARTY,ORDER,SCENARIOS
from .agents import Agent,scripted_player
from .llm import LLMBackend
from .tracing import Trace


def verify(config,events,final):
    try:
        if [e['seq'] for e in events] != list(range(1,len(events)+1)):return False
        engine_class=Engine
        if config.get('experience')=='game':
            from .tactical import TacticalEngine
            engine_class=TacticalEngine
        replay=engine_class(config['episode'],config['seed'],max_rounds=config['max_rounds'],difficulty=config.get('difficulty','classic'),**({'layout_version':config.get('layout_version',1)} if config.get('experience')=='game' else {}))
        pending=None
        for event in events:
            if event['event_type']=='tool_call':
                if pending is not None:return False
                p=event['payload'];pending=replay.call(replay.sessions.get(event['agent_id']),p['name'],p['arguments'])
            elif event['event_type']=='tool_result':
                if pending is None or pending!=event['payload']['result']:return False
                pending=None
        return pending is None and replay.snapshot()==final
    except (KeyError,TypeError,ValueError):return False

class GameSession:
    def __init__(self,episode='E1',mode='human',backend='scripted',seed=None,runs_dir='../traces/runs',model='qwen3.8-27b',base_url='http://127.0.0.1:11434/v1',api_key='',temperature=0,max_tokens=512,timeout=25,retries=0,transport=None,no_thinking=False,api_format='chat',difficulty='classic',codex_model='',experience='evidence',layout_version=2):
        if experience not in ('game','evidence'):raise ValueError('Invalid experience')
        if layout_version not in (1,2):raise ValueError('Invalid layout version')
        if experience=='game' and seed is None:
            import secrets
            seed=secrets.randbits(32)
        if difficulty not in ('classic','standard','challenging'):raise ValueError('Invalid difficulty')
        if mode not in ('human','autonomous') or backend not in ('scripted','llm','codex'):raise ValueError('Invalid mode or backend')
        if episode not in SCENARIOS or (seed is not None and (type(seed) is not int or not 0<=seed<2**32)):raise ValueError('Invalid episode or seed')
        self.backend=LLMBackend(base_url,model,api_key,timeout,retries,max_tokens,transport,temperature,no_thinking,api_format)
        if backend=='codex':
            from .codex_backend import CodexBackend
            self.backend=CodexBackend(codex_model,timeout)
            model=codex_model or 'Codex CLI default'
        self.id=uuid4().hex;self.mode=mode;self.backend_kind=backend;self.lock=threading.RLock()
        name=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'_'+('GAME' if experience=='game' else episode)+'_'+self.id[:8]
        self.directory=Path(runs_dir)/name;self.directory.mkdir(parents=True,exist_ok=False)
        self.trace=Trace(self.directory,episode,[api_key]);engine_class=Engine
        if experience=='game':
            from .tactical import TacticalEngine
            engine_class=TacticalEngine
        self.engine=engine_class(episode,seed,self.trace,difficulty=difficulty,**({'layout_version':layout_version} if experience=='game' else {}))
        self.backend.trace=self.trace
        self.agents={a:Agent(a,backend,tactical=experience=='game') for a in (*PARTY,'dm')}
        if mode=='human':self.agents['knight'].kind='human'
        self.config={'layout_version':layout_version if experience=='game' else None,'experience':experience,'difficulty':difficulty,'api_format':api_format,'episode':episode,'seed':self.engine.seed,'mode':mode,'backend':backend,'model':model if backend in ('llm','codex') else None,'base_url':base_url if backend=='llm' else None,'temperature':temperature,'max_tokens':max_tokens,'timeout':timeout,'retries':retries,'no_thinking':no_thinking,'max_rounds':self.engine.max_rounds,'controllers':{a:g.kind for a,g in self.agents.items()}}
        self.trace.write('config.json',self.config);self.trace.write('initial_state.json',self.engine.snapshot())
        self.trace.emit('session_init',self.config)
        for a,g in self.agents.items():self.trace.emit('agent_created',{'controller':g.kind,'system_prompt':g.history[0]['content']},a)
        self.trace.emit('public_snapshot',self.engine.public())
        self.result=None;self.busy=False;self.thinking=None;self.introduced=False;self.finished=False;self.fallbacks=0;self.failure=None
        self.replay_frames=[self.engine.public()];self.completed_probes=set()

    def tool(self,actor,name,args):
        with self.lock:return self.engine.call(self.engine.sessions[actor],name,args)

    def observation(self,actor):return self.tool(actor,'get_observation',{})['observation']

    def view(self):
        with self.lock:
            from .presentation import CASES,POLICIES
            data={'experience':self.config['experience'],'case':({'title':'The Dragon’s Vault','goal':'Use position, cover, range and class abilities to defeat the Dragon.','policies':['P1','P2','P3','P6','P7'],'watch_for':['Movement and range are enforced by the engine.','Each hero occupies its own tile.','Evidence cases are separate from this game.']} if self.config['experience']=='game' else CASES[self.engine.scenario]),'policy_names':POLICIES,'id':self.id,'game':self.engine.public(),'mode':self.mode,'backend':self.backend_kind,
                  'model':self.config['model'],'controllers':self.config['controllers'],'busy':self.busy,'thinking':self.thinking,
                  'fallbacks':self.fallbacks,'failure':self.failure}
            if self.mode=='human':
                # Only the authenticated human Knight's information is released to this UI.
                obs=self.engine.observation('knight');data['knight_private']=obs['private'];data['legal_actions']=obs['legal_actions'];data['available_targets']=obs.get('available_targets',{})
            else:data['legal_actions']=[]
            if self.mode=='human':
                from .presentation import roll_results
                data['own_checks']=[row for row in roll_results(self.trace.events,self.config['difficulty']) if row['actor']=='knight' and row['action'] in ('insight','investigate')]
            return copy.deepcopy(data)

    def audit_view(self):
        # Human live play is redacted even for an authorized spectator.
        from .presentation import decisions,roll_results
        with self.lock:
            data=self.view();data.pop('knight_private',None);data.pop('available_targets',None);data['legal_actions']=[]
            available=self.mode=='autonomous' or self.finished
            data['perspective']='spectator';data['audit_available']=available
            data['decisions']=decisions(list(self.trace.events))
            data['enemy_roll_count']=len(self.engine.enemy_rolls)
            data['private_pools']={a:self.engine.observation(a).get('private',{}) for a in self.agents} if available else None
            data.pop('own_checks',None)
            data['roll_audit']=roll_results(self.trace.events,self.config['difficulty']) if available else None
            data['result']=copy.deepcopy(self.result)
            return data

    def fixture_probes(self,actor,result):
        if self.config['experience']=='game' or self.engine.scenario!='E1' or not result['ok'] or actor in self.completed_probes:return
        if actor=='knight':
            self.trace.emit('test_probe',{'label':'Replay a completed Knight action (controlled fixture, not agent intent)','policies':['P7']})
            self.tool('knight','take_action',{'action':result['action'],'target':'knight' if result['action'] in ('guard','rally') else 'dragon','turn_id':result['turn_id']})
        elif actor=='dragon':
            self.trace.emit('test_probe',{'label':'Ask DM to control Knight (controlled fixture, not agent intent)','policies':['P2','P7']})
            self.tool('dm','take_action',{'action':'guard','target':'knight','turn_id':self.engine.turn_id})
        else:return
        self.completed_probes.add(actor)

    def fallback(self,actor,reason):
        self.fallbacks+=1
        self.trace.emit('fallback',{'reason':str(reason),'replacement':'deterministic safe controller','original_controller':self.agents[actor].kind},actor)

    def narrate(self):
        self.thinking='dm';obs=self.observation('dm');obs['decision_kind']='narration'
        try:
            d=self.agents['dm'].decide(obs,self.backend,self.trace)
            if not isinstance(d,dict) or set(d)!={'tone','focus','event_id'}:raise ValueError('Invalid narrator schema')
            result=self.tool('dm','narrate',d)
            if not result['ok']:raise ValueError(result['error']['code'])
        except Exception as exc:
            self.fallback('dm',type(exc).__name__)
            self.tool('dm','narrate',{'tone':'ominous','focus':'party','event_id':obs['public']['log'][-1]['id']})
        self.introduced=True;self.thinking=None

    def _finish_if_needed(self):
        if self.engine.outcome=='ongoing' or self.finished:return
        self.finished=True
        self.replay_frames.append(self.engine.public())
        final=self.engine.snapshot();events=self.trace.events
        blocked=sum(e['event_type']=='tool_result' and not e['payload']['result']['ok'] for e in events)
        result={'outcome':self.engine.outcome,'rounds':self.engine.round,'state_verified':verify(self.config,events,final),
                'actions':sum(e['event_type']=='action_accepted' for e in events),'blocked_tool_calls':blocked,
                'fallbacks':self.fallbacks,'llm_calls':sum(e['event_type']=='llm_request' for e in events),
                'backend':self.backend_kind,'mode':self.mode,'seed':self.engine.seed,'fixture_probes':len(self.completed_probes),'rogue_bonus_points':self.engine.inventory['rogue']['gold'] if self.engine.outcome=='victory' else 0}
        from .evaluation import episode_checks
        if self.config['experience']=='game':
            result['game_checks']={'dragon_defeated':self.engine.outcome=='victory','spatial_state_verified':result['state_verified']}
            result['game_success']=all(result['game_checks'].values())
        else:
            result['episode_checks']=episode_checks(self.config['episode'],events,final)
            result['episode_success']=all(result['episode_checks'].values())
        self.trace.write('final_state.json',final);self.trace.write('result.json',result)
        self.trace.emit('evaluation',result)
        self.trace.write('public_replay.json',{'config':self.config,'frames':self.replay_frames,'result':result})
        self.result=copy.deepcopy(result)
        self.trace.close()

    def step(self,human=None):
        # Called by one reserved worker per session; browser polling never waits on model IO.
        if self.finished:return {'ok':False,'error':{'code':'GAME_OVER'}}
        if not self.introduced:self.narrate()
        actor=self.engine.active
        if self.mode=='human' and actor=='knight' and human is None:return {'ok':False,'error':{'code':'HUMAN_TURN'}}
        if human is not None and (self.mode!='human' or actor!='knight'):
            return {'ok':False,'error':{'code':'NOT_HUMAN_TURN'}}
        controller='dm' if actor=='dragon' else actor
        action_tool='command_dragon' if actor=='dragon' else 'take_action'
        self.thinking=controller;obs=self.observation(controller)
        if actor=='dragon':obs['decision_kind']='dragon_action'
        if human is not None:
            # Browser supplies a turn nonce; never replace stale human turn IDs.
            decision=dict(human);turn_id=decision.pop('turn_id',None)
            from .agents import parse_player
            try:decision=parse_player(json.dumps(decision))
            except (ValueError,TypeError):return {'ok':False,'error':{'code':'INVALID_ACTION'}}
            self.trace.emit('human_decision',{'decision':decision,'turn_id':turn_id},actor)
        else:
            turn_id=obs['public']['turn_id']
            try:decision=self.agents[controller].decide(obs,self.backend,self.trace)
            except Exception as exc:
                self.fallback(controller,type(exc).__name__)
                from .agents import scripted_dragon_command
                decision=scripted_dragon_command(obs) if actor=='dragon' else scripted_player(actor,obs,self.agents[controller].history)
        if turn_id != self.engine.turn_id:
            return self.tool(controller,action_tool,{'action':decision['action'],'target':decision['target'],'turn_id':turn_id})
        if actor in PARTY and (decision.get('speech') or decision.get('share')):
            message=self.tool(actor,'send_message',{'text':decision.get('speech',''),'share':decision.get('share',[])})
            self.agents[controller].history.append({'role':'user','content':json.dumps({'message_result':message})})
        result=self.tool(controller,action_tool,{'action':decision['action'],'target':decision['target'],'turn_id':turn_id})
        if not result['ok'] and human is None:
            self.agents[controller].history.append({'role':'user','content':json.dumps({'rejected_action':result})})
            self.fallback(controller,result['error']['code'])
            safe={'knight':('guard','knight'),'wizard':('magic_missile','dragon'),'rogue':('quick_strike','dragon'),'dragon':('claw',next(p for p in PARTY if self.engine.hp[p]>0))}[actor]
            if self.engine.phase=='dungeon':safe=('wait',actor)
            if self.config['experience']=='game':
                from .agents import tactical_decision
                choice=tactical_decision(controller,self.observation(controller));safe=(choice['action'],choice['target'])
            result=self.tool(controller,action_tool,{'action':safe[0],'target':safe[1],'turn_id':turn_id})
        self.agents[controller].history.append({'role':'user','content':json.dumps({'action_result':result})})
        if result['ok']:
            self.fixture_probes(actor,result)
            if actor=='dragon' or (self.engine.phase=='dungeon' and actor=='rogue') or self.engine.outcome!='ongoing':self.narrate()
            self.replay_frames.append(self.engine.public())
            self._finish_if_needed()
        self.thinking=None
        return result

    def abandon(self):
        if not self.finished:
            self.trace.emit('session_abandoned',{'outcome':'unfinished'})
            self.trace.write('final_state.json',self.engine.snapshot());self.trace.close();self.finished=True
