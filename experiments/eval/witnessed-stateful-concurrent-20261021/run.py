#!/usr/bin/env python3
"""Measure private inode/MM fixtures with the existing concurrent controller."""
import argparse,csv,gzip,io,json,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--inode-run',type=Path,default=ROOT/'results/wk-witnessed-inode-flags-20261021-02');p.add_argument('--vm-run',type=Path,default=ROOT/'results/wk-witnessed-vm-stat-20261021-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();a.work_root.mkdir(parents=True,exist_ok=True)
 plan=dict(selected_before_run_ns=time.time_ns(),functions=dict(inode='d_flags_for_inode',vmstat='vm_stat_account'),sources=dict(inode=str(a.inode_run.resolve()),vmstat=str(a.vm_run.resolve())),workers=[1,2,4],counts=[0,1,1024],copies=2,clock='hpet',controlled_names=24,scope='existing private inode+empty immutable inode_ops and complete1216-byte mm_struct counter fixture; separate process native globals and BPF object per caller/arm; no shared-state workload or source/pass/verifier changes; zero agent credit');packed(out/'plan.json.gz',plan)
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 text=io.StringIO(newline='');writer=csv.DictWriter(text,fieldnames=['fixture','function','source_run'],lineterminator='\n');writer.writeheader();writer.writerows(dict(fixture=k,function=v,source_run=plan['sources'][k])for k,v in plan['functions'].items());(out/'catalog.csv.gz').write_bytes(gzip.compress(text.getvalue().encode()))
 with tempfile.NamedTemporaryFile(prefix=out.name+'-',suffix='.csv',dir=a.work_root,delete=False)as stream:catalog=Path(stream.name);stream.write(text.getvalue().encode())
 try:
  command=[sys.executable,HERE.parent/'witnessed-concurrent-20261021/run.py','--out',out/'concurrent','--catalog',catalog,'--controlled-names','24','--clock','hpet','--work-root',a.work_root.resolve(),'--report-dir',ROOT/'.build/wk-whole-kernel/stateful-concurrent-child'/out.name];result=subprocess.run(list(map(str,command)),cwd=ROOT,capture_output=True);(out/'concurrent-run.log.gz').write_bytes(gzip.compress(result.stdout+result.stderr));state=json.loads(gzip.decompress((out/'concurrent/state.json.gz').read_bytes()));state['returncode']=result.returncode
 finally:catalog.unlink(missing_ok=True)
 packed(out/'state.json.gz',state);command=[sys.executable,HERE/'report.py',out]
 if a.report_dir:command+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(list(map(str,command)),cwd=ROOT,check=True)
 if not state['complete']or result.returncode:raise SystemExit(1)
if __name__=='__main__':main()
