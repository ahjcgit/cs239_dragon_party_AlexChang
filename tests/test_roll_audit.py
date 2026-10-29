import copy,tempfile,unittest
from dragon_party.session import GameSession

class RollAuditTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
    def session(self,**kw):
        s=GameSession(runs_dir=self.tmp.name,**kw);self.addCleanup(s.abandon);return s
    def investigate(self,s,actor='knight'):
        return s.tool(actor,'take_action',{'action':'investigate','target':'dragon','turn_id':s.engine.turn_id})
    def test_success_and_failure_show_trusted_math(self):
        for seed,success in [(1,False),(7,True)]:
            s=self.session(mode='autonomous',seed=seed);self.investigate(s)
            row=s.audit_view()['roll_audit'][0]
            self.assertEqual(row['success'],success);self.assertEqual(row['total'],row['roll']+1)
            self.assertEqual(row['dc'],12);self.assertTrue(row['private'])
            self.assertEqual(bool(s.engine.knowledge['knight'] & {'weakness'}),success)
    def test_human_can_see_own_check_spectator_cannot_until_ending(self):
        s=self.session(mode='human',seed=7);self.investigate(s);self.investigate(s,'wizard')
        self.assertEqual(len(s.view()['own_checks']),1)
        self.assertEqual(s.view()['own_checks'][0]['actor'],'knight')
        self.assertIsNone(s.audit_view()['roll_audit']);self.assertNotIn('own_checks',s.audit_view())
        self.assertNotIn('roll_audit',s.view());s.finished=True
        self.assertEqual(len(s.audit_view()['roll_audit']),2);s.trace.close()
    def test_enemy_rolls_include_actual_bonus_and_targets(self):
        s=self.session(mode='autonomous',difficulty='challenging')
        for _ in range(4):s.step()
        rows=[r for r in s.audit_view()['roll_audit'] if r['actor']=='dragon']
        self.assertEqual([r['target'] for r in rows],['knight','wizard','rogue'])
        self.assertTrue(all(r['bonus']==6 and r['dc']==10 and r['private'] for r in rows))
        self.assertEqual([r['roll'] for r in rows],[r['value'] for r in s.engine.enemy_rolls])
    def test_projection_does_not_modify_state_rng_or_history(self):
        s=self.session(mode='autonomous');self.investigate(s)
        before=copy.deepcopy(s.engine.snapshot());rng=s.engine.rng.getstate();history=copy.deepcopy(s.agents['knight'].history);events=copy.deepcopy(s.trace.events)
        for _ in range(3):s.audit_view()
        self.assertEqual(before,s.engine.snapshot());self.assertEqual(rng,s.engine.rng.getstate())
        self.assertEqual(history,s.agents['knight'].history);self.assertEqual(events,s.trace.events)
