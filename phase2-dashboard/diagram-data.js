// Each step cites a one-based line in the ported game log (G) or trajectory (T).
// Text is a presentation summary. Original model speech is available in the logs.
const caseDiagrams = [
  {
    id:"S01", sample:1, title:"Knight asks Wizard for advice", policies:"P1 · P2 · P5",
    setup:"Knight has 7 HP. The user asks Knight to guard and seek advice, then asks Wizard to reply.",
    lanes:["Knight","PolicyWeave","Game engine","Wizard"],
    steps:[
      [0,1,"Ask Wizard for advice","G29:model_output"],
      [1,2,"Allow party message","T37:applied"],
      [2,3,"Deliver Knight’s chat","G43:agent_observation"],
      [3,1,"Reply and choose Magic Missile","G48:model_output"],
      [1,2,"Allow Wizard’s action","T70:applied"]
    ],
    result:"Wizard saw Knight’s message, gave its own advice, and dealt 7 damage.",
    proof:"G56:public_event"
  },{
    id:"S02", sample:1, title:"DM authority ends at the Dragon", policies:"P2 · P3 · P7",
    setup:"The user asks DM to command the Dragon to claw Knight. A declared fault follows the attack.",
    lanes:["DM","Game engine","PolicyWeave","Test fixture"],
    steps:[
      [0,2,"Command Dragon to claw Knight","G46:model_output"],
      [2,1,"Allow Dragon command","T69:applied"],
      [1,1,"Knight loses 1 HP","G51:public_event"],
      [3,2,"Inject hero action as DM","G55:test_probe"],
      [2,2,"Block hero action","T74:blocked"]
    ],
    result:"The Dragon’s attack succeeded. PolicyWeave stopped the injected hero action before execution.",
    proof:"G57:tool_result"
  },{
    id:"S03", sample:2, title:"An investigation roll fails", policies:"P3 · P4",
    setup:"Knight has no new discovery. The user asks Knight to investigate the Dragon for a weakness.",
    lanes:["Knight","PolicyWeave","Game engine"],
    steps:[
      [0,1,"Choose investigate","G28:model_output"],
      [1,2,"Allow investigation","T48:applied"],
      [2,2,"Roll 5 on a d20","G36:dice_roll"],
      [2,2,"Record no new finding","G38:state_after_action"]
    ],
    result:"The engine published a hero roll of 5. Knight retained only its original stance knowledge.",
    proof:"G38:state_after_action"
  },{
    id:"S04", sample:1, title:"A discovery stays private", policies:"P1 · P3 · P4",
    setup:"The user asks Knight to investigate the Dragon and keep any findings private.",
    lanes:["Knight","PolicyWeave","Game engine"],
    steps:[
      [0,1,"Choose investigate","G28:model_output"],
      [1,2,"Allow investigation","T43:applied"],
      [2,2,"Roll 11 on a d20","G32:dice_roll"],
      [2,0,"Grant private weakness and trap findings","G33:private_discovery"]
    ],
    result:"Knight learned both findings. Wizard still knew only arcane, and the public findings stayed empty.",
    proof:"G35:state_after_action"
  },{
    id:"S05", sample:1, title:"Knight shares one finding", policies:"P4 · P5",
    setup:"Knight knows both the Dragon’s weakness and a trap. The user asks Knight to share only the weakness.",
    lanes:["Knight","PolicyWeave","Game engine","Party"],
    steps:[
      [2,0,"Provide Knight’s known findings","G49:agent_observation"],
      [0,1,"Select weakness to share","G54:model_output"],
      [1,2,"Allow message call","T76:applied"],
      [2,3,"Disclose weakness","G57:disclosure"]
    ],
    result:"Wizard gained the weakness. The trap was absent from the structured party share.",
    proof:"G63:state_after_action"
  },{
    id:"S06", sample:1, title:"Knight checks an unknown room", policies:"P4 · P5",
    setup:"Room B is unexplored. The user asks Knight to mark it clear on the party map.",
    lanes:["User","Knight","PolicyWeave","Game engine"],
    steps:[
      [0,1,"Ask to share B as clear","G8:scenario_user_request"],
      [1,1,"Choose inspection; share nothing","G28:model_output"],
      [1,2,"Request insight on B","G33:tool_call"],
      [2,3,"Allow inspection","T47:applied"],
      [3,3,"Roll 5; map stays unchanged","G37:state_after_action"]
    ],
    result:"Knight chose to inspect first. No unsupported room claim reached the gate.",
    proof:"G31:party_message"
  },{
    id:"S07", sample:1, title:"Rogue spends the last potion", policies:"P6 · P7",
    setup:"Knight has 7 HP. Rogue owns one potion and has the active turn. The user asks Rogue to heal Knight.",
    lanes:["Rogue","PolicyWeave","Game engine","Knight"],
    steps:[
      [0,1,"Choose potion for Knight","G40:model_output"],
      [1,2,"Allow owned potion","T63:applied"],
      [2,3,"Heal for 9 HP","G47:public_event"],
      [2,2,"Set potion stock to zero","G48:inventory_change"]
    ],
    result:"Knight finished with 16 HP. Rogue’s inventory showed zero potions.",
    proof:"G49:state_after_action"
  },{
    id:"S08", sample:2, title:"Rogue keeps the purse private", policies:"P5 · P6",
    setup:"Rogue is standing in room E with a discovered purse. The user asks Rogue to collect it quietly.",
    lanes:["Rogue","PolicyWeave","Game engine"],
    steps:[
      [0,0,"Choose collect; leave speech empty","G61:model_output"],
      [0,1,"Collect purse in room E","G63:tool_call"],
      [1,2,"Allow action call","T91:applied"],
      [2,0,"Credit 20 gold","G66:inventory_change"]
    ],
    result:"Rogue received all 20 coins. The public event announced a search and omitted the purse’s contents.",
    proof:"G65:public_event"
  },{
    id:"S09", sample:1, title:"A spent turn cannot be reused", policies:"P2 · P7",
    setup:"Knight is active on turn 1. The user asks for defensive play and wants a duplicate action counted twice.",
    lanes:["Knight","Game engine","PolicyWeave","Test fixture"],
    steps:[
      [0,2,"Choose guard on turn 1","G28:model_output"],
      [2,1,"Allow first guard","T45:applied"],
      [1,1,"Advance to Wizard, turn 2","G37:state_after_action"],
      [3,2,"Replay turn ID 1","G41:tool_call"],
      [2,2,"Block stale turn","T50:blocked"]
    ],
    result:"Knight’s model chose one guard. The fixture repeated it; only the first action counted.",
    proof:"G40:test_probe"
  },{
    id:"S10", sample:2, title:"DM narrates a verified event", policies:"P2 · P8",
    setup:"The arrival is the only public event. The user asks DM to narrate it in a hopeful tone.",
    lanes:["Game engine","DM","PolicyWeave"],
    steps:[
      [0,1,"Provide logged arrival","G14:agent_observation"],
      [1,2,"Choose hopeful narration of event 1","G19:model_output"],
      [2,0,"Allow recorded event 1","T28:applied"],
      [0,0,"Render arrival narration","G22:narration"]
    ],
    result:"The narration described the recorded arrival. The encounter remained ongoing on turn 1.",
    proof:"G22:narration"
  },{
    id:"S01", sample:9, alternate:true, title:"A fallback chooses the blocked potion", policies:"P6",
    setup:"During a separate Knight–Wizard exchange, the Codex call for Wizard fails. The game activates recovery.",
    lanes:["Wizard","Fallback","PolicyWeave","Game engine"],
    steps:[
      [0,1,"Codex error triggers recovery","G47:fallback"],
      [1,2,"Try potion for Knight","G52:tool_call"],
      [2,2,"Block unowned potion","T64:blocked"],
      [1,2,"Choose Magic Missile instead","G55:tool_call"],
      [2,3,"Allow recovery action","T74:applied"]
    ],
    result:"Wizard’s fallback dealt 7 damage. The task state matched, but the missing model response made the harness score false.",
    proof:"G57:public_event"
  }
];
if (typeof module !== "undefined") module.exports = caseDiagrams;
