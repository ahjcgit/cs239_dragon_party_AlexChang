"""Replay the three submitted traces without inference or modifying evidence."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dragon_party.session import verify

def main():
    src=Path(__file__).resolve().parents[1]
    root=src/'evidence'
    if not root.exists():root=src.parent/'traces/current_evidence'
    rows=json.loads((root/'run_index.json').read_text())
    assert len(rows)==3
    for row in rows:
        run=root/row['directory']
        config=json.loads((run/'config.json').read_text())
        events=[json.loads(line) for line in (run/'events.jsonl').read_text().splitlines()]
        final=json.loads((run/'final_state.json').read_text())
        assert verify(config,events,final),run
        calls=sum(e['event_type']=='llm_request' for e in events)
        assert calls==row['result']['llm_calls']
        assert not any(e['event_type']=='fallback' for e in events)
        roles={e['agent_id'] for e in events if e['event_type']=='model_output'}
        assert roles=={'knight','wizard','rogue','dm'}
        print(f"{config['episode']}: replay verified; {calls} model calls; all four roles; no fallback")
if __name__=='__main__':main()
