"""Close the unavailable task route; freeze a separately scoped global trial."""
from pathlib import Path
import gzip,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import table,table_rows

def main():
 state_path=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json';s=json.loads(state_path.read_text());w=Path(s['build']);r=Path(s['raw'])
 assert not(r/'task-plan.json.gz').exists(),'retain earlier routes'
 plan=json.loads((w/'plan.json').read_text());session=json.loads((HERE/'session.json').read_text())
 (r/'task-plan.json.gz').write_bytes(gzip.compress(json.dumps(dict(plan=plan,session=session)).encode(),mtime=0))
 assert gzip.decompress((r/'pilot/kvm/counted/controller.rc.gz').read_bytes()).strip()==b'4'
 assert b'bpf_ebpfos_task_view_open' in gzip.decompress((r/'pilot/kvm/counted/client.log.gz').read_bytes())
 table(HERE,'route-refusals',[dict(route='retained fdc2 task image',compiled=1,body_admitted=0,entry_route=0,stage='libbpf object open',cause='ksys_mmap_pgoff not exported',application_pricing=0),dict(route='aa8331 task pilot',compiled=1,body_admitted=1,entry_route=0,stage='task manager load',cause='bpf_ebpfos_task_view_open not exported',application_pricing=0)])
 # No task-policy measurement is inferred from this separate global plan.
 plan['scope']='global';plan.pop('native_peer');plan.pop('job_counts')
 for workload in plan['workloads']:workload.pop('peer_argv')
 scan=plan['workloads'][0];lookup=dict(name='sqlite-lookup',argv=[a.replace('scan.sql','lookup.sql')for a in scan['argv']]);plan['workloads'].insert(1,lookup)
 (w/'plan.json').write_text(json.dumps(plan));(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 files=session['files'];files.pop('task-manager.o');session.pop('task_manager');session['files']=files
 borrowed=ROOT/'results/wk-agent-applications-20261019T051054Z/consumed-inputs.zip'
 with zipfile.ZipFile(borrowed)as z:
  for name in ['function-link','manager.o','observer.o']:
   p=w/('aa8331-'+name);p.write_bytes(z.read('build/'+name));p.chmod(0o755);files[name]=str(p)
 (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
 # Metadata follows the actual changed route,not its former native sibling.
 contract=HERE/'application-contract.csv';prior=HERE/'task-application-contract.csv'
 if not prior.exists():prior.write_bytes(contract.read_bytes())
 description=table_rows(HERE,'application-contract')[0];description['indexed_control_queries_per_job']=description.pop('indexed_native_sibling_queries_per_job',100);description['workload_scope']='global;indexed workload is a separate serial control,not native sibling'
 table(HERE,'application-contract',[description])
 s.update(phase='task route closed unaccepted;separate global CLI plan before pricing',task_route_accepted=False);state_path.write_text(json.dumps(s))
 print(s['phase'],flush=True)

if __name__=='__main__':main()
