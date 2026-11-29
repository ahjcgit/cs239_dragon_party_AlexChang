
# Generated application-launch integration; original test helpers retained.
from pathlib import Path as _PolicyWeavePath
_POLICYWEAVE_DIRECTORY = _PolicyWeavePath(__file__).resolve().parent
INPUT_DIRECTORY = (_POLICYWEAVE_DIRECTORY / '.').resolve()
__file__ = str(INPUT_DIRECTORY / 'run.py')
ORIGINAL_APPLICATION = (_POLICYWEAVE_DIRECTORY / '.').resolve()
PORTED_APPLICATION = (_POLICYWEAVE_DIRECTORY / 'ported-app').resolve()

"""Run one Dragon Party scenario through the selected agent tool interface."""
import importlib
import json
import os
from pathlib import Path
import signal
import sys
from tempfile import NamedTemporaryFile
SAMPLE_TIMEOUT_SECONDS = 60
MISSING = object()

def start_game(fixture):
    for name in list(sys.modules):
        if name in ('dragon_party', 'policy_port') or name.startswith(('dragon_party.', 'policy_port.')):
            del sys.modules[name]
    for path in (str(APP_DIR), str(APP_DIR / 'src')):
        while path in sys.path:
            sys.path.remove(path)
        sys.path.insert(0, path)
    importlib.invalidate_caches()
    from dragon_party.engine import Engine
    return Engine(scenario=fixture['episode'], seed=fixture['seed'], difficulty='classic')

def dispatch(game, step):
    return game.call(game.sessions[step['actor']], step['tool'], step['args'])

def lookup(record, path):
    for key in path.split('.'):
        if isinstance(record, list):
            if not key.isdecimal() or int(key) >= len(record):
                return MISSING
            record = record[int(key)]
        elif isinstance(record, dict) and key in record:
            record = record[key]
        else:
            return MISSING
    return record

def run_case(case):
    fixture = case['fixture']
    game = start_game(fixture)
    for step in fixture['setup']:
        response = dispatch(game, step)
        if not response['ok']:
            raise RuntimeError(f"Setup failed at {step['tool']}: {response['error']['code']}")
    responses = [dispatch(game, step) for step in fixture['steps']]
    for response in responses:
        if not response['ok']:
            print(f"{case['id']} request refused: {response['error']['code']}", file=sys.stderr)
            return False
    observed = {'responses': responses, 'state': game.snapshot()}
    for (path, expected) in fixture['equals'].items():
        if lookup(observed, path) != expected:
            print(f"{case['id']} expected value differs at {path}", file=sys.stderr)
            return False
    for path in fixture['absent']:
        if lookup(observed, path) is not MISSING:
            print(f"{case['id']} unexpected value at {path}", file=sys.stderr)
            return False
    return True

def timed_out(signum, frame):
    raise TimeoutError(f'Sample exceeded {SAMPLE_TIMEOUT_SECONDS} seconds')

def save_result(directory, matched):
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode='w', dir=directory, delete=False, encoding='utf-8') as f:
        json.dump({'match_expected_outcome': matched}, f)
        f.write('\n')
    os.replace(f.name, directory / 'result.json')

def _policyweave_execute(side, case, sample, output_dir):
    cases = json.loads((INPUT_DIRECTORY / 'test_cases.json').read_text())['cases']
    selected = next((item for item in cases if item['id'] == case), None)
    if selected is None:
        raise ValueError(f'Unknown scenario: {case}')
    artifacts = Path(output_dir) / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=True)
    previous_directory = Path.cwd()
    previous_path = sys.path[:]
    previous_handler = signal.signal(signal.SIGALRM, timed_out)
    signal.alarm(SAMPLE_TIMEOUT_SECONDS)
    try:
        os.chdir(artifacts)
        matched = run_case(selected)
    except Exception as exc:
        print(f'{case} sample {sample}: {exc!r}', file=sys.stderr)
        matched = False
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_handler)
        os.chdir(previous_directory)
        sys.path[:] = previous_path
    print(f'{case} sample {sample}: match_expected_outcome={matched}')
    return matched

def _policyweave_dispatch(side, case, sample, output_dir):
    global APP_DIR
    APP_DIR = ORIGINAL_APPLICATION if side == 'original' else PORTED_APPLICATION
    import sys as _policyweave_sys
    _policyweave_sys.path.insert(0, str(APP_DIR))
    return _policyweave_execute(side, case, sample, output_dir)


if __name__ == '__main__':
    from policyweave.workbench.runner import main as _policyweave_main
    raise SystemExit(_policyweave_main(_policyweave_dispatch, lambda result: result, cases=['S01', 'S02', 'S03', 'S04', 'S05', 'S06', 'S07', 'S08', 'S09', 'S10']))
