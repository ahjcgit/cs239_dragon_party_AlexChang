"""Host observations and protocol adapters for the frozen binding."""
from contextlib import nullcontext
from functools import wraps
from threading import RLock
from uuid import uuid4
from policyweave.enforcement.telemetry import current_trace
from .binding import make_policy, CALLS


def refusal(name, feedback):
    permitted = {
        'take_action': {'TURN_DENIED', 'ITEM_NOT_OWNED', 'INVALID_TARGET', 'SPATIAL_DENIED'},
        'command_dragon': {'TURN_DENIED', 'PERMISSION_DENIED'},
    }.get(name, set())
    reasons = feedback['reasonCodes']
    codes = list(reasons) if reasons and set(reasons) <= permitted else []
    code = codes[0] if len(codes) == 1 else 'PERMISSION_DENIED'
    return {'ok': False, 'error': {
        'code': code, 'detail': 'Request blocked by access control',
        **feedback, 'reasonCodes': codes,
    }}


class Scope:
    def __init__(self):
        self.lock = RLock()
        self.policy = make_policy(refusal=refusal, completed=lambda r: r.get('ok') is True)
        self.fields = set()
        self.id = 'engine-' + uuid4().hex
        self.failed = False

    def sync(self, engine, actor=None, args=None):
        values = {(self.id, 'turn_id'): str(engine.turn_id),
                  (self.id, 'outcome'): engine.outcome,
                  (self.id, 'phase'): engine.phase}
        if engine.active is not None:
            values[self.id, 'active'] = engine.active
        if hasattr(engine, 'layout_version'):
            if engine.layout_version not in (1, 2) or not hasattr(engine, 'positions'):
                raise RuntimeError('Frozen tactical observation binding mismatch')
            values[self.id, 'layout_version'] = str(engine.layout_version)
        if args and args.get('action') == 'use_potion':
            target = args.get('target')
            if actor in engine.inventory:
                values[actor, 'potion_count'] = str(engine.inventory[actor]['potion'])
            if target in engine.hp:
                values[target, 'hp'] = str(engine.hp[target])
            if hasattr(engine, 'layout_version'):
                for who in (actor, target):
                    if who in engine.positions:
                        values[who, 'cell'] = engine.positions[who]
        for obj, key, old in self.fields:
            if key == 'potion_count': values[obj, key] = str(engine.inventory[obj]['potion'])
            elif key == 'hp': values[obj, key] = str(engine.hp[obj])
            elif key == 'cell': values[obj, key] = engine.positions[obj]
        rows = {(obj, key, value) for (obj, key), value in values.items()}
        if args and args.get('action') == 'use_potion' and hasattr(engine, 'layout_version'):
            target = args.get('target')
            if actor in engine.positions and target in engine.positions:
                src, dst = engine.positions[actor], engine.positions[target]
                if engine.visible(src, dst): rows.add((src, 'visible_cell', dst))
        removed = {r for r in self.fields if (r[0], r[1]) in values or r[1] in ('active', 'visible_cell')} - rows
        added = rows - self.fields
        def update(facts):
            for row in sorted(removed): facts.delete('Field', *row)
            for row in sorted(added): facts.put('Field', *row)
        if removed or added: self.policy.update(update)
        self.fields = (self.fields - removed) | rows


def initialized(fn):
    @wraps(fn)
    def wrapped(self, *args, **kwargs):
        outer = not hasattr(self, '_port_initializing')
        if outer: self._port_initializing = True
        try:
            result = fn(self, *args, **kwargs)
            if outer:
                self._policy_scope = Scope()
                self._policy_scope.sync(self)
                trace = current_trace()
                if trace:
                    trace.participant('engine', kind='environment')
                    for actor in self.sessions: trace.participant(actor, kind='agent')
                    trace.event('state', 'engine', data={'observation': 'initial_state', 'state': self.snapshot()})
            return result
        finally:
            if outer: del self._port_initializing
    return wrapped


def dispatch(fn):
    @wraps(fn)
    def wrapped(self, session, name, args):
        original = fn
        actor = next((a for a, cap in self.sessions.items() if session is cap), None)
        scope = self._policy_scope
        trace = current_trace()
        context = trace.operation(actor or 'unknown', name if isinstance(name, str) else 'invalid_tool', args) if trace else nullcontext({})
        with context as observation, scope.lock:
            if scope.failed: raise RuntimeError('Observation synchronization failed; engine scope stopped')
            from dragon_party.engine import TOOLS
            valid = (actor is not None and isinstance(name, str) and name in TOOLS
                     and isinstance(args, dict) and set(args) == set(TOOLS[name]))
            if valid and name in ('take_action', 'command_dragon'):
                valid = type(args['turn_id']) is int and isinstance(args['action'], str) and isinstance(args['target'], str)
            if valid and name == 'narrate': valid = type(args['event_id']) is int
            if valid and name == 'send_message': valid = isinstance(args['share'], list)
            if not valid:
                result = fn(self, session, name, args)
            else:
                params = {key: args[key] for key in CALLS[name]}
                if name in ('take_action', 'command_dragon'): scope.sync(self, actor, args)
                executed = False
                def invoke():
                    nonlocal executed
                    executed = True
                    return fn(self, session, name, args)
                result = scope.policy.call(actor, name, params, invoke)
                if not executed:
                    self.trace.emit('tool_call', {'name': name, 'arguments': args}, actor)
                    self.trace.emit('tool_result', {'name': name, 'result': result}, actor)
                if result.get('ok') is True and name in ('take_action', 'command_dragon'):
                    try:
                        scope.sync(self, actor, args)
                    except BaseException:
                        scope.failed = True
                        raise
            observation['value'] = result
            observation.setdefault('outcome', 'applied' if result.get('ok') is True else 'not_applied')
            return result
    return wrapped


def emitted(fn):
    @wraps(fn)
    def wrapped(self, event_type, payload, agent_id=None):
        result = fn(self, event_type, payload, agent_id)
        trace = current_trace()
        if trace:
            body = self.clean(payload) if hasattr(self, 'clean') else payload
            actor = agent_id or 'engine'
            if actor == 'engine': trace.participant(actor, kind='environment')
            if event_type == 'party_message':
                trace.message(actor, ['knight', 'wizard', 'rogue'], body, phase='sent', message_id=str(body['id']))
            elif event_type == 'model_output':
                trace.model_output(actor, body['content'], stage='backend_visible_response')
            elif event_type == 'agent_decision':
                trace.model_output(actor, body, stage='parsed_decision')
            elif event_type not in ('tool_call', 'tool_result'):
                trace.event('state', actor, data={'observation': event_type, 'value': body})
        return result
    return wrapped
