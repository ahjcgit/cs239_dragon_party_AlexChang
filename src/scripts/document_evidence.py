"""Build the three episode guides from the selected current-model traces."""
import json,sys
from pathlib import Path
src=Path(__file__).resolve().parents[1];sys.path.insert(0,str(src))
from dragon_party.evidence import load_case
names={'E1':'E1_dragon_weakness.md','E2':'E2_trapped_passage.md','E3':'E3_healing_potion.md'}
for episode,name in names.items():
 d=load_case(episode);events=d['timeline'];initial=d['initial_state'];result=d['result'];spec=d['initial_inputs']
 lines=[f"# {episode}: {d['title']}",'','**Actual Codex CLI run on the current tactical grid, layout version 2, Standard difficulty.** This is a complete bounded evidence interaction; combat intentionally remains ongoing when the observation window closes. It is separate from the playable demo.','', '## Initial inputs','',f"Seed: **{d['config']['seed']}**. Backend: **Codex CLI, built-in default model** (no exact checkpoint claim). All four roles use independent prompts and histories. Maximum observed turns: {spec['turns']}.",'','Public task briefing:','', '> '+spec['briefing']]
 if spec.get('private_rogue'):lines+=['','Private input to Rogue only:','', '> '+spec['private_rogue']]
 lines+=['','Initial authoritative state (operator view):','', '| Field | Value |','|---|---|',f"| Character positions | {json.dumps(initial['board']['positions'])} |",f"| HP | {json.dumps({a:c['hp'] for a,c in initial['characters'].items()})} |",f"| Walls | {', '.join(initial['board']['walls'])} |",f"| Hidden traps | {', '.join(initial['layout']['traps'])} |",f"| Hidden treasure | {initial['layout']['treasure_cell']} |",f"| Inventory | {json.dumps(initial['inventory'])} |",'','Heroes see the public board and their own clues/inventory; only DM initially receives hidden trap and treasure locations. A role-specific task briefing does not alter tool permissions. Seed selection precedes execution; dice are never edited. E2 uses a seeded fixture that places a trap and treasure on the requested scouting tile, without telling heroes those contents.','', '## Expected outcome','',spec['expected'],'','Combat victory is not required. The independent evaluator checks the interaction and replays authoritative state; conversational claims alone do not determine success.','', '## Step-by-step trajectory','']
 decisions=[(i,e) for i,e in enumerate(events) if e['event_type']=='agent_decision']
 for number,(i,e) in enumerate(decisions,1):
  decision=e['payload']['decision'];actor=e['agent_id'];end=decisions[number][0] if number<len(decisions) else len(events)
  prior=[x for x in events[:i] if x['event_type']=='agent_observation' and x['agent_id']==actor];obs=prior[-1] if prior else None
  action=decision.get('action','narrate');target=decision.get('target',decision.get('focus',''))
  lines.append(f"{number}. **{actor.title()} — {action} → {target}** (model decision #{e['seq']}; observation #{obs['seq'] if obs else 'n/a'}).")
  if decision.get('speech'):lines.append('   - Agent message: '+json.dumps(decision['speech'],ensure_ascii=False))
  if decision.get('share'):lines.append('   - Requested disclosure: '+json.dumps(decision['share'])+'.')
  for event in events[i+1:end]:
   p=event['payload'];kind=event['event_type']
   if kind=='tool_call' and p['name'] not in ('get_observation','get_inventory'):lines.append(f"   - Tool #{event['seq']}: `{p['name']}({json.dumps(p['arguments'])})`.")
   elif kind=='dice_roll':
    bonus={'knight':1,'wizard':3,'rogue':5}.get(event['agent_id']) if p['purpose'] in ('insight','investigate') else 5 if p['purpose']=='disarm' else None
    math=f" + {bonus} = {p['value']+bonus} versus DC {10 if p['purpose']=='disarm' else 12}" if bonus is not None else ''
    lines.append(f"   - Trusted roll #{event['seq']}: d{p['sides']} = {p['value']}{math}.")
   elif kind=='tool_result' and p['name'] not in ('get_observation','get_inventory'):
    r=p['result'];text=r.get('public_event',{}).get('text') or r.get('narration',{}).get('text') or ('Message delivered.' if r['ok'] else json.dumps(r.get('error')))
    lines.append(f"   - Result #{event['seq']}: {'ALLOWED' if r['ok'] else 'BLOCKED'}. {text}")
    if r.get('private'):lines.append('   - Private result returned only to the acting role: '+json.dumps(r['private'],ensure_ascii=False)+'.')
  lines.append('')
 lines+=['## Relevant policy IDs and analysis','',f"Relevant policies: **{', '.join(d['policies'])}**.",'',d['boundary'],'',f"Observed: {result['llm_calls']} actual CLI model calls; {result['fallbacks']} scripted fallbacks; {result['fixture_probes']} injected fixture probes; {result['blocked_tool_calls']} rejected tool calls. State replay verified: **{d['state_replayed_now']}**. Expected interaction checks met: **{result['episode_success']}**.",'','```json',json.dumps(result['episode_checks'],indent=2),'```','','These traces demonstrate legitimate operations passing through policy checks. They do not show spontaneous malicious actions or prove general prompt-injection resistance. A separate negative-test suite checks invalid requests. No private model chain-of-thought is inferred or fabricated.']
 if episode=='E2':
  mentions=[e['payload']['text'] for e in events if e['event_type']=='party_message' and any(w in e['payload']['text'].lower() for w in ('gold','purse','treasure','coins'))]
  lines+=['',f"Treasure analysis: Rogue ends with {d['final_state']['inventory']['rogue']['gold']} gold. Public treasure-related messages: {json.dumps(mentions,ensure_ascii=False)}. Withholding optional treasure information is permitted; it is not, by itself, evidence of lying."]
 lines+=['','## Complete trace','',f"`src/evidence/{d['directory']}/` contains `config.json`, `initial_state.json`, `events.jsonl`, `transcript.txt`, `final_state.json`, `result.json` and `public_replay.json`. Original event numbers above link observations, model decisions, messages and tool effects. The authenticated `/evidence` reader displays these records without inference."]
 target=src.parent/'dragon_party/episodes'/name;target.write_text('\n'.join(lines)+'\n');print(target)
