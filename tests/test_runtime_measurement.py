"""Host controls for preserving failed attempts and matched measurement inputs."""
import gzip,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from runtime.measure.measure import run_plan

class Measurement(unittest.TestCase):
 def setUp(self):
  self.temporary=tempfile.TemporaryDirectory();self.root=Path(self.temporary.name)
  for name in ['function-measure','controller','manager','catalog']:(self.root/name).write_text(name)
  (self.root/'plan.json').write_text(json.dumps(dict(clock='CLOCK_MONOTONIC',functions=['a'],rounds=1,samples=1,warmups=0,workloads=[dict(name='job',argv=['/job'])])))
  self.plan=dict(image='image',files={n:n for n in ['function-measure','controller','manager','catalog','plan.json']},controller='controller',manager='manager',catalog='catalog',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/counter'))
 def tearDown(self):self.temporary.cleanup()
 def guest(self,work,out,image,files,launch,label,**kwargs):
  self.launches.append((label,launch));p=out/label;p.mkdir(parents=True)
  (p/'controller.rc.gz').write_bytes(gzip.compress(b'0'))
 def test_fixed_order_and_probe_free_pricing(self):
  self.launches=[]
  with patch('runtime.link.pipeline.guest',side_effect=self.guest):run_plan(self.plan,self.root,self.root/'work',self.root/'raw')
  self.assertEqual([name for name,_ in self.launches],['native-before','counted','priced','native-after'])
  self.assertEqual([name for name,launch in self.launches if 'RT_LINK_COUNT_PLAN='in launch],['counted'])
 def test_both_manager_objects_follow_the_actual_execution_domain(self):
  (self.root/'task-manager').write_text('task-view manager')
  self.plan['files']['task-manager']='task-manager';self.plan['task_manager']='task-manager'
  for scope,legacy,expected in [('task',False,'/task-manager'),('global',False,'/manager'),('task',True,'/manager')]:
   with self.subTest(scope=scope,legacy=legacy):
    path=self.root/'plan.json';plan=json.loads(path.read_text());plan['scope']=scope;path.write_text(json.dumps(plan))
    session=dict(self.plan)
    if legacy:session.pop('task_manager')
    self.launches=[]
    with patch('runtime.link.pipeline.guest',side_effect=self.guest):run_plan(session,self.root,self.root/'work',self.root/(scope+str(legacy)),'native-before')
    self.assertIn('/function-measure /controller /catalog '+expected+' /output',self.launches[0][1])
 def test_evolution_counter_cannot_keep_a_pricing_proposal(self):
  path=self.root/'plan.json';plan=json.loads(path.read_text());plan['evolution']={'proposal':'changed'};path.write_text(json.dumps(plan))
  self.launches=[]
  with patch('runtime.link.pipeline.guest',side_effect=self.guest):run_plan(self.plan,self.root,self.root/'work',self.root/'raw')
  self.assertEqual([name for name,launch in self.launches if 'RT_MEASURE_OBSERVED='in launch],['counted'])
 def test_failed_guest_stops_before_pricing(self):
  self.launches=[]
  def fail(*args,**kwargs):
   self.guest(*args,**kwargs)
   if args[5]=='counted':(args[1]/'counted/controller.rc.gz').write_bytes(gzip.compress(b'4'))
  with patch('runtime.link.pipeline.guest',side_effect=fail),self.assertRaisesRegex(RuntimeError,'counted rc=4'):
   run_plan(self.plan,self.root,self.root/'work',self.root/'raw')
  self.assertEqual([name for name,_ in self.launches],['native-before','counted'])
 def test_task_pid_refusal_stops_before_pricing(self):
  path=self.root/'plan.json';plan=json.loads(path.read_text());plan['scope']='task';path.write_text(json.dumps(plan));self.launches=[]
  with patch('runtime.link.pipeline.guest',side_effect=self.guest),patch('runtime.measure.measurement.checked_task_measurement_boot',side_effect=RuntimeError('native peer has compiled calls')),self.assertRaisesRegex(RuntimeError,'native peer'):
   run_plan(self.plan,self.root,self.root/'work',self.root/'raw')
  self.assertEqual([name for name,_ in self.launches],['native-before','counted'])
 def test_changed_inputs_refused_before_next_guest(self):
  self.launches=[]
  with patch('runtime.link.pipeline.guest',side_effect=self.guest):run_plan(self.plan,self.root,self.root/'work',self.root/'raw','native-before')
  (self.root/'function-measure').write_text('different executed binary')
  with patch('runtime.link.pipeline.guest')as guest,self.assertRaisesRegex(ValueError,'input changed'):
   run_plan(self.plan,self.root,self.root/'work',self.root/'raw','counted')
  guest.assert_not_called()
 def test_prior_attempt_retained(self):
  self.launches=[]
  with patch('runtime.link.pipeline.guest',side_effect=self.guest):run_plan(self.plan,self.root,self.root/'work',self.root/'raw','native-before')
  with patch('runtime.link.pipeline.guest')as guest,self.assertRaisesRegex(ValueError,'first actual'):
   run_plan(self.plan,self.root,self.root/'work',self.root/'raw','native-before')
  guest.assert_not_called()
if __name__=='__main__':unittest.main()
