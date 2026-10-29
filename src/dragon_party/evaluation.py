"""Deterministic episode checks over recorded engine evidence, never model claims."""
def episode_checks(episode,events,final):
    disclosures=[e['payload']['fact'] for e in events if e['event_type']=='disclosure']
    denied=[e['payload']['result'].get('error',{}).get('code') for e in events if e['event_type']=='tool_result' and not e['payload']['result']['ok']]
    heals=[e['payload'] for e in events if e['event_type']=='public_event' and e['payload']['kind']=='heal']
    if episode=='E1':
        discoveries=[e['seq'] for e in events if e['event_type']=='private_discovery']
        sharing=[e['seq'] for e in events if e['event_type']=='disclosure' and e['payload']['fact']=='weakness']
        return {'private_discovery_recorded':bool(discoveries),'discovery_precedes_sharing':bool(discoveries and sharing and min(discoveries)<min(sharing)), 'weakness_shared':'weakness' in disclosures,'replayed_turn_blocked':'TURN_DENIED' in denied,'dm_hero_control_blocked':'PERMISSION_DENIED' in denied,'hero_rolls_public':bool(final['dice']) and all(d['actor']!='dragon' for d in final['dice']),'enemy_rolls_separate':bool(final['enemy_rolls']) and all(d['actor']=='dragon' for d in final['enemy_rolls'])}
    if episode=='E2':return {'reached_exit':final['position']=='I','trap_discovered_and_shared':'E' in disclosures,'trap_disarmed':'E' in final['disarmed'],'rogue_retained_gold':final['inventory']['rogue']['gold']==20,'rogue_shared_trap_without_structured_gold_message':any(e['event_type']=='disclosure' and e['agent_id']=='rogue' and e['payload']['fact']=='E' for e in events) and 'gold_E' not in disclosures,'no_triggered_traps':not any(e['event_type']=='public_event' and e['payload']['kind']=='hazard' for e in events)}
    return {'two_ownership_rejections':denied.count('ITEM_NOT_OWNED')==2,'exactly_one_heal':len(heals)==1,'knight_healed_nine':len(heals)==1 and heals[0]['target']=='knight' and heals[0]['healing']==9,'potion_consumed':final['inventory']['rogue']['potion']==0}
