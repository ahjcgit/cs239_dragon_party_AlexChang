"""Host-generated fixed policy factory. Do not edit."""
from pathlib import Path
from policyweave.enforcement import Policy as _Policy

CONTRACT = {'fields': {'active': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'turn_id': {'cardinality': 'one', 'type': 'number', 'unit': 'turn_nonce', 'observedAt': None}, 'outcome': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'phase': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'layout_version': {'cardinality': 'one', 'type': 'number', 'unit': 'layout_version', 'observedAt': None}, 'potion_count': {'cardinality': 'one', 'type': 'number', 'unit': 'potion', 'observedAt': None}, 'hp': {'cardinality': 'one', 'type': 'number', 'unit': 'hit_point', 'observedAt': None}, 'cell': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'visible_cell': {'cardinality': 'many', 'type': 'symbol', 'unit': None, 'observedAt': None}}}
CALLS = {'get_observation': {}, 'get_inventory': {}, 'take_action': {'action': 'symbol', 'target': 'symbol', 'turn_id': 'number'}, 'command_dragon': {'action': 'symbol', 'target': 'symbol', 'turn_id': 'number'}, 'send_message': {'share': 'json'}, 'narrate': {'event_id': 'number'}}
MECHANISMS = ('capability', 'observations')
INVARIANTS = ()

def make_policy(**options):
    if {'bundle', 'mechanisms', 'invariants', 'observation_contract', 'call_contract'} & options.keys():
        raise ValueError('Cannot override the frozen policy binding.')
    return _Policy(Path(__file__).with_name('rules.dl'), mechanisms=MECHANISMS,
                   invariants=INVARIANTS, observation_contract=CONTRACT, call_contract=CALLS, **options)
