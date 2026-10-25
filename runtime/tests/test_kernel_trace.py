import csv,gzip,io,tempfile,unittest
from pathlib import Path
from runtime.link.kernel_trace import graph_spans,report_switch_trace
SYMBOLS='1000 t stop_machine\n2000 t multi_cpu_stop\n3000 t smp_text_poke_batch_finish\n4000 t unrelated\n'
def event(t,kind='entry',pid=10,cpu=0,ip=4096,depth=0):return dict(event_ns=str(t),event=kind,pid=str(pid),cpu=str(cpu),function_ip=str(ip),depth=str(depth))
class GraphEvents(unittest.TestCase):
 def test_paired_task_can_return_on_a_different_cpu(self):
  a=graph_spans([event(10),event(60,'return',cpu=2)],SYMBOLS)
  self.assertEqual((a[0]['start_cpu'],a[0]['end_cpu'],a[0]['elapsed_ns']),(0,2,50))
 def test_local_duration_fields_cannot_set_the_price(self):
  a=event(10);b=event(60,'return');a['calltime']='1';b['rettime']='999999999'
  self.assertEqual(graph_spans([a,b],SYMBOLS)[0]['elapsed_ns'],50)
 def test_truncated_or_mismatched_events_refuse(self):
  for events in [[event(10)],[event(10,'return')],[event(10),event(20,'return',ip=8192)]]:
   with self.assertRaises(ValueError):graph_spans(events,SYMBOLS)
 def test_unselected_hot_function_is_not_silently_timed(self):
  with self.assertRaisesRegex(ValueError,'unexpected'):graph_spans([event(10,ip=16384)],SYMBOLS)
 def make(self,directory,clock='[mono]',overrun=0):
  def save(n,s): (directory/(n+'.gz')).write_bytes(gzip.compress(s.encode()))
  save('trace-clock',clock);save('trace-tracer','function_graph');save('trace-kallsyms',SYMBOLS)
  for cpu in range(4):save(f'trace-stats-cpu{cpu}',f'overrun: {overrun}\ncommit overrun: 0\ndropped events: 0\n')
  save('command-times.csv','command,operation,begin_ns,end_ns,errno,partial,recovery_pending,clock\n0,link,1,1000,0,0,0,CLOCK_MONOTONIC\n')
  events=[event(10),event(900,'return')]
  for cpu in range(4):events += [event(100+cpu*20,pid=20+cpu,cpu=cpu,ip=8192),event(700+cpu*20,'return',pid=20+cpu,cpu=cpu,ip=8192)]
  return events
 def test_all_cpu_overlap_uses_actual_mono_endpoints(self):
  with tempfile.TemporaryDirectory() as temp:
   directory=Path(temp);a,g,c=report_switch_trace(directory,self.make(directory))
   self.assertEqual((len(g),g[0]['stop_machine_ns'],g[0]['common_stopper_residence_ns']),(1,890,540))
 def test_clock_loss_or_missing_stopper_refuse(self):
  with tempfile.TemporaryDirectory() as temp:
   directory=Path(temp)
   for clock,overrun in [('[mono_raw]',0),('[mono]',1)]:
    with self.assertRaises(ValueError):report_switch_trace(directory,self.make(directory,clock,overrun))
   events=self.make(directory)
   with self.assertRaisesRegex(ValueError,'complete stopper'):report_switch_trace(directory,[x for x in events if x['cpu']!='3'])
if __name__=='__main__':unittest.main()
