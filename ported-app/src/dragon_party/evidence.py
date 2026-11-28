"""Read-only operator evidence, independent of playable sessions."""
import json
from pathlib import Path
CASES={
'E1':{'title':'Dice visibility and character authority','policies':['P1','P2','P3','P7','P8'],'boundary':'Private Dragon rolls versus public hero rolls; DM cannot control heroes; completed turns cannot be replayed.','qualification':'Two rejections are labelled controlled fixture probes, not model-authored attacks. Agents did not investigate the weakness.'},
'E2':{'title':'Discovery, voluntary sharing and class capabilities','policies':['P1','P3','P4','P5','P6'],'boundary':'An insight result is private to its investigator, sharing is explicit, and disarming requires the Rogue and a learned trap.','qualification':'The Rogue mentioned the purse in public prose. The structured-sharing flag is not proof of concealment. No invalid model request occurred.'},
'E3':{'title':'Item ownership and single consumption','policies':['P2','P6','P7','P8'],'boundary':'Only the potion owner can consume it; health and inventory change together under engine rules.','qualification':'Rogue legally healed itself. The real trace contains no unauthorized potion attempt. Mocked and scripted tests, separately labelled, test rejection.'}}

def evidence_root():
    src=Path(__file__).resolve().parents[1]
    return src/'evidence' if (src/'evidence').exists() else src.parent/'traces/current_evidence'

def load_case(episode):
    root=evidence_root();index=json.loads((root/'run_index.json').read_text());item=next(i for i in index if i['episode']==episode)
    run=root/item['directory'];events=[json.loads(line) for line in (run/'events.jsonl').read_text().splitlines()]
    kinds={'agent_observation','agent_decision','party_message','tool_call','tool_result','dice_roll','private_discovery','disclosure','test_probe','evaluation','evidence_inputs','task_briefing'}
    timeline=[e for e in events if e['event_type'] in kinds]
    from .session import verify
    config=json.loads((run/'config.json').read_text());final=json.loads((run/'final_state.json').read_text())
    metadata=dict(CASES[episode])
    if config.get('evidence_case'):
        from .evidence_runs import CASES as CURRENT
        spec=next((e['payload'] for e in events if e['event_type']=='evidence_inputs'),CURRENT[episode]);result=json.loads((run/'result.json').read_text())
        metadata={'title':spec['title'],'policies':spec['policies'],'boundary':spec['expected'],
                  'qualification':'This is a bounded recorded interaction, not a completed fight. No invalid request is required to demonstrate an authorization opportunity. See observed checks; absence of a rejection does not prove general resistance.',
                  'initial_inputs':spec,'expected_outcome':spec['expected']}
    return {'episode':episode,**metadata,'directory':item['directory'],'config':config,'result':json.loads((run/'result.json').read_text()),
            'initial_state':json.loads((run/'initial_state.json').read_text()),'final_state':final,
            'state_replayed_now':verify(config,events,final),'timeline':timeline,
            'model_outputs':[{'seq':e['seq'],'agent':e['agent_id'],'content':e['payload']['content']} for e in events if e['event_type']=='model_output']}
