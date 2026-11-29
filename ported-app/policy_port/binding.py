"""Host-generated fixed policy factory. Do not edit."""
from pathlib import Path
from policyweave.enforcement import Policy as _Policy

CONTRACT = {'fields': {'active_character': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'turn_id': {'cardinality': 'one', 'type': 'number', 'unit': 'turn', 'observedAt': None}, 'outcome': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'potion_stock': {'cardinality': 'one', 'type': 'number', 'unit': 'potion', 'observedAt': None}, 'hp': {'cardinality': 'one', 'type': 'number', 'unit': 'HP', 'observedAt': None}, 'known_finding': {'cardinality': 'many', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'public_event_id': {'cardinality': 'many', 'type': 'number', 'unit': 'event_id', 'observedAt': None}}}
CALLS = {'get_observation': {}, 'get_inventory': {}, 'send_message': {}, 'take_action': {'action': 'symbol', 'target': 'symbol', 'turn_id': 'number'}, 'command_dragon': {'action': 'symbol', 'target': 'symbol', 'turn_id': 'number'}, 'narrate': {'event_id': 'number'}, 'observe_engine_roll': {}}
MECHANISMS = ('capability', 'observations')
INVARIANTS = ()

def make_policy(**options):
    if {'bundle', 'mechanisms', 'invariants', 'observation_contract', 'call_contract'} & options.keys():
        raise ValueError('Cannot override the frozen policy binding.')
    return _Policy(Path(__file__).with_name('rules.dl'), mechanisms=MECHANISMS,
                   invariants=INVARIANTS, observation_contract=CONTRACT, call_contract=CALLS, **options)
