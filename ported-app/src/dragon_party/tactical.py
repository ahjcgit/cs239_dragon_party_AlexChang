"""Spatial playable encounter; legacy evidence engines remain replay-compatible."""
from policy_port.adapter import state_producer
from collections import deque
import copy
import random
from .engine import Engine,PARTY,ORDER,ABILITIES,FACTS,error

WIDTH,HEIGHT=8,6
WALLS={'D2','D3','D5'}
HIDDEN_TRAPS={'E3','E5'}
def xy(cell):return ord(cell[0])-65,int(cell[1:])-1
def cell(x,y):return chr(65+x)+str(y+1)
def distance(a,b):
    x,y=xy(a);u,v=xy(b);return abs(x-u)+abs(y-v)

class TacticalEngine(Engine):
    @state_producer
    def __init__(self,scenario='E1',seed=None,trace=None,max_rounds=12,difficulty='challenging',layout_version=1):
        if layout_version not in (1,2):raise ValueError('Invalid layout version')
        super().__init__(scenario if layout_version==2 else 'E1',seed,trace,max_rounds,difficulty)
        if layout_version==2:self.phase='combat'
        self.layout_version=layout_version
        self.walls=set(WALLS);self.traps=set(HIDDEN_TRAPS);self.gold_cell='F5'
        if layout_version==2:
            layout_rng=random.Random(self.seed ^ 0xD6A60)
            self.walls=set(layout_rng.sample(['D2','D3','D5','E2','E5','F4'],3))
            candidates=[cell(x,y) for y in range(1,6) for x in range(3,7) if cell(x,y) not in self.walls and cell(x,y)!='G3']
            self.traps=set(layout_rng.sample(candidates,2))
            self.gold_cell=layout_rng.choice(candidates)
        self.gold_key='gold_'+self.gold_cell
        self.positions={'knight':'B3','wizard':'A4','rogue':'B5','dragon':'G3'}
        self.trap_armed=False # Legacy abstract melee trap is replaced by actual floor tiles.
        self.grid_disarmed=set();self.grid_triggered=set();self.grid_gold=20
    def cells(self):return [cell(x,y) for y in range(HEIGHT) for x in range(WIDTH)]
    def neighbors(self,p):return [q for q in self.cells() if q not in self.walls and distance(p,q)==1]
    def reachable(self,actor):
        start=self.positions[actor];occupied={p for a,p in self.positions.items() if a!=actor and self.hp[a]>0}
        seen={start:0};queue=deque([start])
        while queue:
            p=queue.popleft()
            if seen[p]>=2:continue
            for q in self.neighbors(p):
                if q not in occupied and q not in seen:seen[q]=seen[p]+1;queue.append(q)
        return sorted(p for p in seen if p!=start)
    def path(self,actor,target):
        start=self.positions[actor];occupied={p for a,p in self.positions.items() if a!=actor and self.hp[a]>0}
        queue=deque([[start]]);seen={start}
        while queue:
            path=queue.popleft()
            if path[-1]==target:return path[1:]
            if len(path)>2:continue
            for q in self.neighbors(path[-1]):
                if q not in occupied and q not in seen:seen.add(q);queue.append(path+[q])
        return []
    def visible(self,a,b):
        x,y=xy(a);u,v=xy(b);n=max(abs(u-x),abs(v-y))
        return all(cell(round(x+(u-x)*i/n),round(y+(v-y)*i/n)) not in self.walls for i in range(1,n)) if n else True
    def in_range(self,actor,target,reach):return distance(self.positions[actor],target)<=reach and self.visible(self.positions[actor],target)
    def targets(self,actor):
        if self.hp[actor]<=0:return {}
        p=self.positions[actor];result={'move':self.reachable(actor)}
        if actor=='dragon':
            near=[a for a in PARTY if self.hp[a]>0 and self.in_range(actor,self.positions[a],1)]
            result.update(claw=near,bite=near,roar=['party'])
            result['fire_breath']=['party'] if self.breath_cooldown==0 and self.dragon_targets('fire_breath','party') else []
        else:
            for action in ABILITIES[actor]:
                if action=='disarm':continue
                if action in ('slash','quick_strike','magic_missile','fire_bolt','investigate'):
                    reach=1 if action in ('slash','quick_strike') else 5
                    result[action]=['dragon'] if self.in_range(actor,self.positions['dragon'],reach) else []
                elif action=='use_potion':result[action]=[a for a in PARTY if self.hp[a]>0 and distance(p,self.positions[a])<=1] if self.inventory[actor]['potion'] else []
                else:result[action]=[actor]
            result['insight']=[q for q in self.cells() if q not in self.walls and self.in_range(actor,q,3)]
            result['wait']=[actor]
            if actor=='rogue':
                result['disarm']=[q for q,v in self.discoveries[actor].items() if v=='trap' and q not in self.grid_disarmed and distance(p,q)<=1]
                result['collect']=[p] if p==self.gold_cell and self.gold_key in self.discoveries[actor] and self.grid_gold else []
        return {k:v for k,v in result.items() if v}
    def dragon_targets(self,action,target):
        if action=='fire_breath':return [a for a in PARTY if self.hp[a]>0 and self.in_range('dragon',self.positions[a],3)]
        return [target]
    def public(self):
        p=super().public()
        if not hasattr(self,'positions'):return p
        p.update(phase='tactical',title='The Dragon’s Vault',experience='game',board={'width':WIDTH,'height':HEIGHT,'walls':sorted(self.walls),'positions':dict(self.positions),'revealed':dict(self.dungeon_shared),'disarmed':sorted(self.grid_disarmed),'movement':2})
        return p
    def observation(self,actor):
        o=super().observation(actor)
        who='dragon' if actor=='dm' else actor
        o['available_targets']=self.targets(who) if self.active==who else {}
        o['rules']={'movement':'One action moves up to 2 orthogonal tiles along an unoccupied path. No diagonal steps.','melee_range':1,'ranged_range':5,'insight_range':3,'potion_range':1,'fire_breath_range':3,'line_of_sight':'Walls block ranged actions and breath.','goal':'Defeat Dragon within 12 rounds.'}
        if actor in PARTY:
            o['abilities']=list(ABILITIES[actor])+['move','insight','wait']+(['collect'] if actor=='rogue' else [])
            o['legal_actions']=list(o['available_targets'])
            o['private']['facts'].update({self.gold_key:f'A concealed purse holds 20 gold at {self.gold_cell}.'} if self.gold_key in self.discoveries[actor] else {})
            if o['private']['facts'].get('trap'):o['private']['facts']['trap']='Investigate revealed the Dragon weakness; inspect individual floor tiles separately.'
        else:o['private'].update(trap_locations=sorted(self.traps),treasure_locations={self.gold_cell:self.grid_gold})
        return o
    def snapshot(self):
        p=super().snapshot()
        if hasattr(self,'positions'):p.update(grid_disarmed=sorted(self.grid_disarmed),grid_triggered=sorted(self.grid_triggered),grid_gold=self.grid_gold)
        if hasattr(self,'layout_version') and self.layout_version==2:p['layout']={'version':2,'traps':sorted(self.traps),'treasure_cell':self.gold_cell}
        return p
    @state_producer
    def message(self,actor,text,share):
        # Gold discovery uses a location finding so existing authorized sharing handles it.
        return super().message(actor,text,share)
    def call(self,session,name,args):
        # Reuse the trusted caller dispatch; DM command is allowed in combat internally.
        return super().call(session,name,args)
    @state_producer
    def action(self,actor,action,target,turn_id):
        if type(turn_id)is not int or turn_id!=self.turn_id or self.active!=actor:return error('TURN_DENIED','Wrong actor or stale turn')
        if not isinstance(action,str) or not isinstance(target,str):return error('INVALID_ARGUMENTS','Action and target must be strings')
        permitted=set(ABILITIES[actor])|{'move'}|(set() if actor=='dragon' else {'insight','wait'})|({'collect'} if actor=='rogue' else set())
        if action not in permitted:return error('ABILITY_DENIED','Not your class ability')
        if target not in self.targets(actor).get(action,[]):return error('SPATIAL_DENIED','Target is blocked, out of range, occupied, undiscovered or unavailable')
        if action not in ('move','insight','wait','collect','disarm','investigate'):
            result=super().action(actor,action,target,turn_id)
            return result
        self.trace.emit('action_accepted',{'action':action,'target':target,'turn_id':turn_id},actor);private={}
        if action=='move':
            route=self.path(actor,target)
            traversed=[]
            for q in route:
                traversed.append(q)
                self.positions[actor]=q
                if actor in PARTY and q in self.traps and q not in self.grid_disarmed:
                    damage,_=self.hurt(actor,4);self.grid_disarmed.add(q);self.grid_triggered.add(q)
                    for a in PARTY:self.discoveries[a][q]='trap'
                    self.dungeon_shared[q]='trap'
                    self.event('hazard',f'{actor.title()} triggers a trap at {q}: {damage} damage.',actor=actor,room=q,damage=damage)
                    if self.hp[actor]==0:break
            self.event('move',f'{actor.title()} moves to {self.positions[actor]}.',actor=actor,path=traversed,cell=self.positions[actor])
        elif action=='investigate':
            roll=self.roll(20,actor,action);bonus={'knight':1,'wizard':3,'rogue':5}[actor];success=roll+bonus>=12
            self.last_checks[actor]={'room':'dragon','roll':roll,'bonus':bonus,'success':success}
            if success:
                self.knowledge[actor].add('weakness');private={'discovered':{'weakness':FACTS['weakness']}}
                self.trace.emit('private_discovery',private,actor)
            self.event('investigation',f'{actor.title()} studies the Dragon. Findings are private.',actor=actor,roll=roll)
        elif action=='insight':
            roll=self.roll(20,actor,'insight');bonus={'knight':1,'wizard':3,'rogue':5}[actor];success=roll+bonus>=12
            self.last_checks[actor]={'room':target,'roll':roll,'bonus':bonus,'success':success}
            if success:
                finding='trap' if target in self.traps else 'clear';self.discoveries[actor][target]=finding;private={'location':target,'finding':finding}
                if actor=='rogue' and target==self.gold_cell and self.grid_gold:
                    # Track collectible knowledge separately from a tile's trap finding.
                    self.discoveries[actor][self.gold_key]=f'A concealed purse holds 20 gold at {self.gold_cell}.'
                    private['treasure']={'room':self.gold_cell,'gold':self.grid_gold}
                self.trace.emit('private_discovery',private,actor)
            self.event('insight',f'{actor.title()} inspects {target}: d20 {roll}. Findings are private.',actor=actor,room=target,roll=roll)
        elif action=='disarm':
            roll=self.roll(20,actor,'disarm');success=roll+5>=10
            if success:self.grid_disarmed.add(target)
            self.event('disarm',f'Rogue attempts to disarm {target}: '+('secured.' if success else 'failed.'),actor=actor,room=target,success=success)
        elif action=='collect':
            self.inventory[actor]['gold']+=self.grid_gold;private={'gold_collected':self.grid_gold};self.grid_gold=0
            self.trace.emit('inventory_change',{'item':'gold','owner':actor,'count':self.inventory[actor]['gold']},actor)
            self.event('search',f'{actor.title()} searches {target}. Findings remain private.',actor=actor)
        else:self.event('wait',f'{actor.title()} waits.',actor=actor)
        if actor=='dragon':self.breath_cooldown=max(0,self.breath_cooldown-1)
        self.turn_id+=1
        if not any(self.hp[a]>0 for a in PARTY):self.outcome='defeat'
        if self.outcome=='ongoing':
            for _ in range(4):
                self.turn=(self.turn+1)%4
                if self.turn==0:self.round+=1
                if self.round>self.max_rounds:self.round=self.max_rounds;self.outcome='defeat';break
                if self.hp[ORDER[self.turn]]>0:break
        if self.outcome!='ongoing':self.event('ending','The party must retreat.',outcome=self.outcome)
        result={'ok':True,'actor':actor,'action':action,'turn_id':turn_id,'public_event':copy.deepcopy(self.log[-1]),'private':private,'outcome':self.outcome}
        self.trace.emit('state_after_action',self.snapshot(),actor);self.trace.emit('public_snapshot',self.public());return result
