#!/usr/bin/env python3
"""Read signed wall/CPU count contrasts from the retained witnessed KVM run."""
import argparse,gzip,json,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,value):p.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-cpu-scale-20261022-02');p.add_argument('--out',type=Path,required=True);p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();source=a.source_run.absolute();plan=record(source/'plan.json.gz');state=record(source/'state.json.gz')
 if not state['complete']:raise ValueError('requires completed CPU scale run')
 a.raw_root.mkdir(parents=True,exist_ok=True);out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve())),target_is_directory=True);saved=out/'source';saved.mkdir()
 for name in ['plan.json.gz','state.json.gz','report.csv.gz','independent-controls.json.gz']:(saved/name).write_bytes((source/name).read_bytes())
 for copy in [1,2]:
  folder=saved/f'copy-{copy}';folder.mkdir()
  for fixture in plan['functions']:
   name=fixture+'-cases.csv.gz';(folder/name).write_bytes((source/f'copy-{copy}'/name).read_bytes())
 packed(out/'plan.json.gz',dict(selected_before_read_ns=time.time_ns(),source_run=str(source),intervals=[[0,1],[1,1024],[1024,16384]],clocks=['task-clock','wall'],scope='retrospective signed count differences,not a new experiment or isolated function-body cost;all27 source functions retained;no negative differences clipped or blocks dropped',new_KVM_boots=0,new_agent_decisions=0,new_agent_credit_ns=0))
 for name in ['run.py','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 with tarfile.open(out/'source.tar.gz.partial','w:gz')as archive:archive.add(saved,arcname='source')
 (out/'source.tar.gz.partial').replace(out/'source.tar.gz')
 for label,args in [('report',[sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir]),('audit',[sys.executable,HERE/'audit.py',out])]:
  result=subprocess.run(list(map(str,args)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode();print(result.stdout.decode(),end='')
 packed(out/'state.json.gz',dict(complete=True,new_KVM_boots=0,new_agent_decisions=0,new_agent_credit_ns=0))
if __name__=='__main__':main()
