import copy,json,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import lesson,server, providers


def choice(prompt='Which is 2?',correct=0):
 return dict(type='choice',prompt=prompt,options=['2','3'],correct=correct,feedback=['Yes','No'],hint='one plus one',explanation='1 + 1 = 2')
def numeric(prompt='2+2?'):
 return dict(type='numeric',prompt=prompt,answer=4,tolerance=0,hint='add',explanation='2 + 2 = 4')
def course():
 return dict(title='Arithmetic',steps=[dict(title=f'Step {i}',concept='addition',explanation='Add the numbers.',widget=None,quiz=choice(),retry=numeric()) for i in range(3)])

class LessonTest(unittest.TestCase):
 def test_valid(self):
  x=course();x['steps'][0]['widget']={'type':'distribution_pdf','params':{'family':1,'df1':5,'df2':8}}
  out=lesson.validate_course(x,server.validate_widget)
  self.assertEqual(out['status'],'ai_unverified');self.assertEqual(out['steps'][0]['widget']['params']['df1'],5)
  self.assertEqual([s['id'] for s in out['steps']],['1','2','3']);self.assertEqual(out['steps'][0]['retry']['answer'],4)
 def test_invalid_quizzes(self):
  for field,val in [('correct',True),('correct',3),('options',['2','2']),('feedback',['one']),('type','script'),('prompt','')]:
   x=course();x['steps'][0]['quiz'][field]=val
   with self.subTest(field=field,val=val),self.assertRaises(ValueError):lesson.validate_course(x,server.validate_widget)
 def test_invalid_numeric(self):
  for field,val in [('answer',float('nan')),('answer',True),('tolerance',-1),('tolerance',2),('answer','4')]:
   x=course();x['steps'][0]['retry'][field]=val
   with self.subTest(field=field,val=val),self.assertRaises(ValueError):lesson.validate_course(x,server.validate_widget)
 def test_retry_not_duplicate(self):
  x=course();x['steps'][0]['retry']['prompt']=x['steps'][0]['quiz']['prompt']
  with self.assertRaises(ValueError):lesson.validate_course(x,server.validate_widget)
 def test_unknown_widget(self):
  for w in [{'type':['bad'],'params':{}},{'type':'javascript','params':{}},{'type':'distribution_pdf','params':{'family':1,'df1':-5,'df2':8}},{'type':'titration','params':{'acid_ml':20,'acid_m':.1,'base_m':.1}}]:
   x=course();x['steps'][0]['widget']=w
   self.assertIsNone(lesson.validate_course(x,server.validate_widget)['steps'][0]['widget'])
 def test_size_limits(self):
  x=course();x['steps']=x['steps'][:2]
  with self.assertRaises(ValueError):lesson.validate_course(x,server.validate_widget)
 def test_endpoint_mock(self):
  def fake(messages,**kwargs):
   self.assertEqual(providers.config()['provider'],'deepseek');self.assertTrue(kwargs['json_mode']);self.assertIn('Arithmetic',messages[-1]['content']);providers.mark_attempt();providers.record_usage({'prompt_tokens':120,'completion_tokens':400});return json.dumps(course())
  with patch.object(server,'call_model',side_effect=fake):
   r=TestClient(server.app).post('/api/lesson',json={'topic':'Arithmetic','provider':'deepseek','api_key':'test-key'})
  self.assertEqual(r.status_code,200);self.assertEqual(r.json()['usage']['requests'],1);self.assertEqual(r.json()['course']['status'],'ai_unverified');self.assertNotIn('test-key',r.text)
 def test_offline_error(self):
  r=TestClient(server.app).post('/api/lesson',json={'topic':'Arithmetic','provider':'offline'})
  self.assertEqual(r.status_code,400)
 def test_invalid_model_json(self):
  with patch.object(server,'call_model',return_value='not json'):
   r=TestClient(server.app).post('/api/lesson',json={'topic':'Arithmetic','provider':'deepseek','api_key':'test-key'})
  self.assertEqual(r.status_code,400)
