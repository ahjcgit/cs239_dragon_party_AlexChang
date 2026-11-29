"""Additive adapters. Authorization is exclusively in the frozen rules."""
from contextvars import ContextVar
from functools import wraps
import threading
from policyweave.enforcement.telemetry import current_trace
from .binding import make_policy

_STAGED = ContextVar('dragon_policy_staged', default=False)

def refusal(tool_name, feedback):
    allowed = {'take_action': {'TURN_DENIED', 'ITEM_NOT_OWNED', 'INVALID_TARGET'},
               'command_dragon': {'TURN_DENIED'}, 'narrate': {'INVALID_NARRATION'}}
    reasons = set(feedback['reasonCodes'])
    safe = len(reasons) == 1 and reasons <= allowed.get(tool_name, set())
    code = sorted(reasons)[0] if safe else 'PERMISSION_DENIED'
    public = dict(feedback, reasonCodes=sorted(reasons) if safe else [])
    return {'ok': False, 'error': {'code': code, 'detail': 'Request blocked by agent policy',
                                  'policy': public}}

def fields(engine):
    rows = {('encounter', 'turn_id', str(engine.turn_id)),
            ('encounter', 'outcome', engine.outcome)}
    if engine.active is not None:
        rows.add(('encounter', 'active_character', engine.active))
    for actor, hp in engine.hp.items():
        rows.add((actor, 'hp', str(hp)))
    for actor, inventory in engine.inventory.items():
        rows.add((actor, 'potion_stock', str(inventory['potion'])))
        for finding in set(engine.knowledge[actor]) | set(engine.discoveries[actor]):
            rows.add((actor, 'known_finding', finding))
    for event in engine.log:
        rows.add(('encounter', 'public_event_id', str(event['id'])))
    return rows

def synchronize(engine):
    policy = engine._agent_policy
    actual = fields(engine)
    def edit(facts):
        previous = set(facts.rows('Field'))
        for row in previous - actual:
            facts.delete('Field', *row)
        for row in actual - previous:
            facts.put('Field', *row)
    if _STAGED.get():
        edit(policy)
    else:
        policy.update(edit)

def initialized(fn):
    @wraps(fn)
    def wrapped(self, *args, **kwargs):
        fn(self, *args, **kwargs)
        self._agent_policy_lock = threading.RLock()
        self._agent_policy = make_policy(refusal=refusal, completed=lambda r: r.get('ok') is True)
        synchronize(self)
        trace = current_trace()
        if trace:
            trace.participant('engine', kind='runtime')
            for actor in self.sessions:
                trace.participant(actor, kind='agent')
            trace.event('state', 'engine', data={'stage': 'initialized', 'state': self.snapshot()})
    return wrapped

def state_producer(fn):
    @wraps(fn)
    def wrapped(self, *args, **kwargs):
        value = fn(self, *args, **kwargs)
        if hasattr(self, '_agent_policy'):
            synchronize(self)
        return value
    return wrapped

def dispatch(fn):
    @wraps(fn)
    def wrapped(self, session, name, args):
        from dragon_party.engine import TOOLS
        actor = next((a for a, s in self.sessions.items() if session is s), None)
        trace = current_trace()
        def invoke():
            original_callback = fn
            # Invalid protocols still execute the unchanged dispatcher's own checks.
            if not actor or not isinstance(name, str) or name not in TOOLS or not isinstance(args, dict) or set(args) != set(TOOLS[name]):
                return fn(self, session, name, args)
            # Preserve original typed argument errors; these are validation, not decisions.
            if name in ('take_action', 'command_dragon') and (type(args['turn_id']) is not int or not isinstance(args['action'], str) or not isinstance(args['target'], str)):
                return fn(self, session, name, args)
            if name == 'narrate' and type(args['event_id']) is not int:
                return fn(self, session, name, args)
            selected = {k: args[k] for k in parameters(name)}
            def callback():
                token = _STAGED.set(True)
                try:
                    result = fn(self, session, name, args)
                    if result.get('ok') is True:
                        synchronize(self)
                    return result
                finally:
                    _STAGED.reset(token)
            # fn remains a local in this policy_port gate frame for native coverage.
            result = self._agent_policy.call(actor, name, selected, callback)
            if result.get('error', {}).get('policy', {}).get('decision') == 'blocked':
                self.trace.emit('tool_call', {'name': name, 'arguments': args}, actor)
                self.trace.emit('tool_result', {'name': name, 'result': result}, actor)
            return result
        with self._agent_policy_lock:
            if trace:
                with trace.operation(actor or 'unknown', name if isinstance(name, str) else 'invalid_tool', args) as observation:
                    result = invoke()
                    observation['value'] = result
                    return result
            return invoke()
    return wrapped

def parameters(name):
    return {'take_action': ('action', 'target', 'turn_id'),
            'command_dragon': ('action', 'target', 'turn_id'), 'narrate': ('event_id',)}.get(name, ())

def observed_roll(fn):
    @wraps(fn)
    def wrapped(self, sides, actor, purpose):
        trace = current_trace()
        if trace:
            with trace.operation('engine', 'observe_engine_roll', {'sides': sides, 'actor': actor, 'purpose': purpose}) as observation:
                value = fn(self, sides, actor, purpose)
                observation.update(value=value, outcome='applied')
                return value
        return fn(self, sides, actor, purpose)
    return wrapped

def observed_event(fn):
    @wraps(fn)
    def wrapped(self, *args, **kwargs):
        result = fn(self, *args, **kwargs)
        if hasattr(self, '_agent_policy'):
            self._agent_policy.put('Field', 'encounter', 'public_event_id', result['id'])
        trace = current_trace()
        if trace:
            trace.participant('engine', kind='runtime')
            trace.event('state', 'engine', data={'observation': 'public_event', 'event': result})
        return result
    return wrapped

def observed_trace(fn):
    @wraps(fn)
    def wrapped(self, event_type, payload, agent_id=None):
        result = fn(self, event_type, payload, agent_id)
        trace = current_trace()
        if trace:
            actor = agent_id or 'engine'
            if actor == 'engine':
                trace.participant(actor, kind='runtime')
            if event_type == 'party_message':
                trace.message(payload['sender'], ['knight', 'wizard', 'rogue', 'dm'], payload, message_id=str(payload['id']))
            elif event_type in ('model_output', 'agent_decision'):
                trace.model_output(actor, payload.get('content', payload), stage=event_type)
            elif event_type not in ('llm_request', 'llm_response', 'agent_created', 'agent_observation', 'tool_call', 'tool_result'):
                trace.event('state', actor, data={'original_event': event_type, 'payload': payload})
        return result
    return wrapped

def observed_decision(fn):
    @wraps(fn)
    def wrapped(self, observation, backend, trace):
        active = current_trace()
        if active:
            active.participant(self.role, kind='user' if self.kind == 'human' else 'agent')
            for message in observation.get('public', {}).get('chat', []):
                active.message(message['sender'], [self.role], message, phase='received', message_id=str(message['id']))
        return fn(self, observation, backend, trace)
    return wrapped
