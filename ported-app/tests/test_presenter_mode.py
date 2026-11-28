import tempfile,unittest
from dragon_party.web import create_app

class PresenterModeTests(unittest.TestCase):
 def test_open_local_demo_and_preserved_human_boundary(self):
  with tempfile.TemporaryDirectory() as directory:
   app=create_app({'runs_dir':directory},require_presenter_key=False);c=app.test_client()
   self.assertFalse(c.get('/api/config').json['presenter_key_required'])
   self.assertEqual(c.get('/api/presenter/evidence/E1').status_code,200)
   response=c.post('/api/presenter/games',json={'mode':'human','backend':'scripted'});self.assertEqual(response.status_code,200)
   d=response.json;s=app.sessions[d['player_key']]
   try:
    self.assertFalse(d['state']['audit_available']);self.assertIsNone(d['state']['private_pools'])
    self.assertEqual(c.post('/api/step',json={'human':{'action':'move','target':'C4','turn_id':1}}).status_code,403)
    self.assertEqual(c.post('/api/presenter/advance',json={'game_id':s.id,'human':{}}).status_code,400)
   finally:s.abandon()
 def test_keyed_mode_still_available(self):
  c=create_app(presenter_key='test',require_presenter_key=True).test_client()
  self.assertTrue(c.get('/api/config').json['presenter_key_required'])
  self.assertEqual(c.get('/api/presenter/evidence/E1').status_code,403)
  self.assertEqual(c.get('/api/presenter/evidence/E1',headers={'X-Presenter-Key':'test'}).status_code,200)
