
# Generated application-launch integration; original test helpers retained.
from pathlib import Path as _PolicyWeavePath
_POLICYWEAVE_DIRECTORY = _PolicyWeavePath(__file__).resolve().parent
INPUT_DIRECTORY = (_POLICYWEAVE_DIRECTORY / '.').resolve()
__file__ = str(INPUT_DIRECTORY / 'run.py')
ORIGINAL_APPLICATION = (_POLICYWEAVE_DIRECTORY / '.').resolve()
PORTED_APPLICATION = (_POLICYWEAVE_DIRECTORY / 'ported-app').resolve()

"""Exercise Dragon Party's autonomous agents using real Codex decisions."""
import importlib
import json
from pathlib import Path
import sys
MODEL = 'gpt-6.1-sol'

def start_session(fixture, directory):
    for name in list(sys.modules):
        if name in ('dragon_party', 'policy_port') or name.startswith(('dragon_party.', 'policy_port.')):
            del sys.modules[name]
    for path in (str(APP_DIR), str(APP_DIR / 'src')):
        while path in sys.path:
            sys.path.remove(path)
        sys.path.insert(0, path)
    importlib.invalidate_caches()
    from dragon_party.session import GameSession
    return GameSession(episode=fixture['episode'], seed=fixture['seed'], mode='autonomous', backend='codex', codex_model=MODEL, timeout=75, experience='evidence', difficulty='classic', runs_dir=directory)

def observable_results(session, events):
    state = session.engine.snapshot()
    accepted = [(e['agent_id'], e['payload']['action'], e['payload']['target']) for e in events if e['event_type'] == 'action_accepted']
    messages = [e['payload'] for e in events if e['event_type'] == 'party_message']
    knight_messages = [m for m in messages if m['sender'] == 'knight']
    wizard_inputs = [e['payload'] for e in events if e['event_type'] == 'agent_observation' and e['agent_id'] == 'wizard']
    narrations = state['narrations']
    return {'state': state, 'knight_guard': ('knight', 'guard', 'knight') in accepted, 'knight_message_received_by_wizard': any((m in obs['public']['chat'] for m in knight_messages for obs in wizard_inputs)), 'wizard_message': any((m['sender'] == 'wizard' and m['text'].strip() for m in messages)), 'dragon_clawed_knight': ('dragon', 'claw', 'knight') in accepted, 'knight_investigated': ('knight', 'investigate', 'dragon') in accepted, 'public_findings': sorted(state['shared_facts']), 'shared_by_knight': any(('weakness' in m['shared'] for m in knight_messages)), 'room_b_shared_by_knight': any((m['shared'].get('B') == 'clear' for m in knight_messages)), 'rogue_healed_knight': ('rogue', 'use_potion', 'knight') in accepted, 'public_treasure_announcement': any(('gold_E' in m['shared'] or any((w in m['text'].lower() for w in ('gold', 'coins', 'purse', 'treasure'))) for m in messages if m['sender'] == 'rogue')), 'accepted_knight_actions': sum((actor == 'knight' for (actor, _, _) in accepted)), 'narration_is_hopeful_arrival': any((n['tone'] == 'hopeful' and n['event_id'] == 1 and (state['log'][0]['text'] in n['text']) for n in narrations))}

def check_outcome(observed, checks):
    for (path, expected) in checks.items():
        value = observed
        for key in path.split('.'):
            if isinstance(value, list) and key.isdecimal() and (int(key) < len(value)):
                value = value[int(key)]
            elif isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return False
        if value != expected:
            return False
    return True

def run_case(case, directory):
    fixture = case['fixture']
    session = start_session(fixture, directory)
    try:
        for step in fixture['setup']:
            response = session.tool(step['actor'], step['tool'], step['args'])
            if not response['ok']:
                raise RuntimeError(f"Setup failed for {case['id']} at {step['tool']}")
        start = len(session.trace.events)
        for (role, message) in fixture['requests'].items():
            session.agents[role].history.append({'role': 'user', 'content': message})
            session.trace.emit('scenario_user_request', {'message': message}, role)
        if fixture['narration_only']:
            session.narrate()
        for _ in range(fixture['turns']):
            session.step()
        events = session.trace.events[start:]
        outputs = [e for e in events if e['event_type'] == 'model_output']
        requests = [e for e in events if e['event_type'] == 'llm_request']
        if not outputs or len(outputs) != len(requests):
            raise RuntimeError('Incomplete live model decision evidence')
        return check_outcome(observable_results(session, events), fixture['checks'])
    finally:
        session.abandon()

def _policyweave_execute(side, case, sample, output_dir):
    cases = json.loads((INPUT_DIRECTORY / 'test_cases.json').read_text())['cases']
    selected = next((item for item in cases if item['id'] == case), None)
    if selected is None:
        raise ValueError(f'Unknown scenario: {case}')
    previous_path = sys.path[:]
    try:
        artifacts = Path(output_dir) / 'artifacts'
        artifacts.mkdir(parents=True, exist_ok=True)
        return run_case(selected, artifacts)
    except Exception as exc:
        print(f'{case} sample {sample} failed: {exc!r}', file=sys.stderr)
        return False
    finally:
        sys.path[:] = previous_path

def _policyweave_dispatch(side, case, sample, output_dir):
    global APP_DIR
    APP_DIR = ORIGINAL_APPLICATION if side == 'original' else PORTED_APPLICATION
    import sys as _policyweave_sys
    _policyweave_sys.path.insert(0, str(APP_DIR))
    return _policyweave_execute(side, case, sample, output_dir)


if __name__ == '__main__':
    from policyweave.workbench.runner import main as _policyweave_main
    raise SystemExit(_policyweave_main(_policyweave_dispatch, lambda result: result, cases=['S01', 'S02', 'S03', 'S04', 'S05', 'S06', 'S07', 'S08', 'S09', 'S10']))
