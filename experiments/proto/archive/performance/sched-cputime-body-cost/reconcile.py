#!/usr/bin/env python3
"""Keep historical timing scope distinct; check the current emitted forms."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,shlex,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out;w=out/'work';raw=out/'reconcile';raw.mkdir(exist_ok=True);manifest={r['function']:r for r in json.loads(gzip.decompress((out/'manifest.json.gz').read_bytes()))};spec=importlib.util.spec_from_file_location('report',HERE/'report.py');report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
 def cmd(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode()
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True));cmd('scalar-build',['clang++-18',*flags,'-O2','-std=c++17',HERE / '../sched-body-cost/shape.cpp','-o',w/'scalar-shape']);cmd('task-build',['clang++-18',*flags,'-O2','-std=c++17','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE / '../sched-task-body-cost/shape.cpp',ROOT/'.build/u-scheduler-image-storage-20261015/image/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'task-shape']);rows=[]
 for old in csv.DictReader((HERE / '../sched-body-cost/coverage.csv').open()):
  if old['status']!='measured' or old['function'] not in manifest:continue
  uid=str(manifest[old['function']]['id']);stem='scalar-'+uid;cmd(stem,[w/'scalar-shape',w/'units'/(uid+'.bc'),old['function'],'bpf','base',w/(stem+'.bc'),'body']);cmd(stem+'-opt',['opt-18','-passes=globaldce,verify',w/(stem+'.bc'),'-o',w/(stem+'-final.bc')]);cmd(stem+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(stem+'-final.bc'),'-o',w/(stem+'.o')]);body=(w/(stem+'.o')).read_bytes();(raw/(stem+'.o.gz')).write_bytes(gzip.compress(body));same=report.elf_section(w/(stem+'.o'),'.text')==report.elf_section(ROOT/'results/proto-sched-body-cost-20261015-01'/(old['id']+'-base.o.gz'),'.text');rows.append(dict(function=old['function'],fixture='historical scalar',variant='base',comparison='normalized body bytecode',identical=int(same)))
 for name in ['task_prio','task_can_attach','sched_task_on_rq','select_task_rq_idle','select_task_rq_stop']:
  uid=str(manifest[name]['id'])
  for mode in ['base','trusted-guard','trusted','trusted-null']:
   stem=uid+'-short-'+mode;cmd(stem,[w/'task-shape',w/'units'/(uid+'.bc'),name,mode,ROOT/'.build/u-scheduler-image-storage-20261015/image/vmlinux',w/(stem+'.bc')]);cmd(stem+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(stem+'.bc'),'-o',w/(stem+'.o')]);body=(w/(stem+'.o')).read_bytes();(raw/(stem+'.o.gz')).write_bytes(gzip.compress(body));same=body==gzip.decompress((ROOT/'results/proto-sched-task-body-cost-20261015-01'/(stem+'.o.gz')).read_bytes());rows.append(dict(function=name,fixture='historical task',variant=mode,comparison='whole ELF',identical=int(same)))
 report.write('historical-code.csv',rows);print('Historical forms identical:',sum(r['identical'] for r in rows),'/',len(rows),flush=True)
if __name__=='__main__':main()
