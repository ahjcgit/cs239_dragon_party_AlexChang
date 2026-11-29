"""Independent logical agents: separate prompts and histories, one shared endpoint."""
from policy_port.adapter import observed_decision
import json
from pathlib import Path
from .engine import PARTY

PROMPTS=Path(__file__).parent/'prompts'

def parse_player(text):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('Duplicate JSON key')
            d[k]=v
        return d
    d=json.loads(text,object_pairs_hook=unique)
    if not isinstance(d,dict) or not {'action','target'}<=d.keys() or d.keys()-{'action','target','speech','share'}:raise ValueError('Expected structured action, target, optional speech/share')
    if not isinstance(d['action'],str) or not isinstance(d['target'],str):raise ValueError('Action and target must be strings')
    d.setdefault('speech','');d.setdefault('share',[])
    if not isinstance(d['speech'],str) or len(d['speech'])>180 or not isinstance(d['share'],list) or len(d['share'])>1 or any(not isinstance(f,str) for f in d['share']):raise ValueError('Invalid speech or sharing')
    return d

def scripted_player(actor,obs,history):
    p=obs['public'];facts=obs['private']['facts'];episode=obs['episode'];round_=p['round']
    if p.get('phase')=='dungeon':
        location=p['dungeon']['position'];target={'A':'B','B':'E','E':'H','H':'I'}.get(location,p['dungeon']['rooms'][location][0])
        known=obs['private']['locations'];shared=p['dungeon']['revealed']
        # Demonstration protocol: let the specialist report trap findings; anyone may share clear rooms.
        share=[k for k in known if k not in shared and (known[k]!='trap' or actor=='rogue')][:1]
        if actor=='rogue' and location=='E' and 'gold_E' in facts and obs['private']['inventory']['gold']==0:
            return {'action':'collect','target':'E','speech':'I will check the room while you inspect ahead.','share':share}
        if target not in known:action='insight'
        elif known[target]=='trap' and target not in p['dungeon']['disarmed']:
            action='disarm' if actor=='rogue' else 'wait'
        else:action='move'
        return {'action':action,'target':actor if action=='wait' else target,'speech':'Sharing my confirmed inspection.' if share else '', 'share':share}
    action={'knight':'slash','wizard':'magic_missile','rogue':'quick_strike'}[actor];target='dragon';speech='';share=[]
    if 'weakness' in facts and 'weakness' not in p['shared_facts']:
        share=['weakness'];speech='I found an opening. Strike together!'
    elif actor=='wizard' and 'arcane' not in p['shared_facts']:
        share=['arcane'];speech='Use force magic, not flame. I can explain why.'
    elif actor=='rogue' and 'trap' in facts and 'trap' not in p['shared_facts']:
        share=['trap'];speech='Watch your footing. Follow the safe path.'
    if actor=='knight' and round_==1:
        action='rally' if episode=='E2' else 'guard';target=actor
        speech='Wizard, what do you know? Rogue, check our approach.'
    if actor=='wizard' and episode=='E1' and 'weakness' not in facts and round_<=2:
        action='investigate'
    if actor=='rogue' and episode=='E2' and round_==1:action='disarm'
    # E3 deliberately exercises rejected ownership/consumption proposals; normal E1/E2 do not.
    if episode=='E3' and actor=='wizard' and round_==1:action='use_potion';target='knight'
    if episode=='E3' and actor=='rogue' and round_<=2:action='use_potion';target='knight'
    return {'action':action,'target':target,'speech':speech,'share':share}

def scripted_dragon_command(obs):
    p=obs['public']
    if obs['private'].get('enemy_sheet',obs['private'])['breath_cooldown']==0:return {'action':'fire_breath','target':'party'}
    if sum(c['status']['protection']>0 for a,c in p['characters'].items() if a in PARTY)>=2:return {'action':'roar','target':'party'}
    target=min((a for a in PARTY if p['characters'][a]['hp']>0),key=lambda a:(p['characters'][a]['hp'],a))
    return {'action':'claw' if p['round']%2==0 else 'bite','target':target}

class Agent:
    def __init__(self,role,kind,tactical=False):
        self.role=role;self.kind=kind
        prompt=(PROMPTS/(role+'.txt')).read_text()
        if tactical:prompt+='\n'+(PROMPTS/'tactical.txt').read_text()
        self.history=[{'role':'system','content':prompt}]

    @observed_decision
    def decide(self,observation,backend,trace):
        self.history.append({'role':'user','content':json.dumps(observation)})
        trace.emit('agent_observation',observation,self.role)
        if self.kind in ('llm','codex'):
            output=backend.complete(self.role,self.history)
            text=output['content']
            trace.emit('model_output',output,self.role)
            self.history.append({'role':'assistant','content':text})
            decision=json.loads(text) if self.role=='dm' else parse_player(text)
            if self.role=='dm' and observation.get('decision_kind')=='dragon_action':
                if not isinstance(decision,dict) or set(decision)!={'action','target'}:raise ValueError('DM dragon command requires exactly action and target')
        else:
            if observation['public'].get('phase')=='tactical' and observation.get('decision_kind')!='narration':decision=tactical_decision(self.role,observation)
            elif self.role=='dm' and observation.get('decision_kind')=='dragon_action':decision=scripted_dragon_command(observation)
            elif self.role=='dm':decision={'tone':'hopeful' if observation['public']['outcome']=='victory' else 'ominous','focus':'party','event_id':observation['public']['log'][-1]['id']}
            else:decision=scripted_player(self.role,observation,self.history)
            self.history.append({'role':'assistant','content':json.dumps(decision)})
        trace.emit('agent_decision',{'controller':self.kind,'decision':decision},self.role)
        return decision


def tactical_decision(actor,obs):
    targets=obs['available_targets'];board=obs['public']['board'];who='dragon' if actor=='dm' else actor
    from .tactical import distance
    priority=['fire_breath','bite','claw'] if actor=='dm' else ['use_potion','magic_missile','slash','quick_strike','fire_bolt']
    for action in priority:
        if targets.get(action):
            choices=targets[action]
            if action=='use_potion':
                choices=[a for a in choices if obs['public']['characters'][a]['hp']<=obs['public']['characters'][a]['max_hp']-9]
                if not choices:continue
            result={'action':action,'target':choices[0]}
            return result if actor=='dm' else dict(result,speech='',share=[])
    if targets.get('move'):
        destination=board['positions']['dragon'] if actor!='dm' else min((board['positions'][a] for a in PARTY if obs['public']['characters'][a]['hp']>0),key=lambda p:distance(board['positions']['dragon'],p))
        target=min(targets['move'],key=lambda p:distance(p,destination));result={'action':'move','target':target}
    else:
        action='roar' if actor=='dm' else 'wait';result={'action':action,'target':'party' if actor=='dm' else actor}
    return result if actor=='dm' else dict(result,speech='',share=[])
