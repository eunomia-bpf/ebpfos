#!/usr/bin/env python3
"""Extract signed CPU differences from retained KVM results; starts no guests."""
import argparse,gzip,json,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE)
 for name,default in [('git','wk-git-crc-matched-cpu-20261022-01'),('openssl','wk-openssl-cpu-scale-20261022-03'),('witnessed','wk-witnessed-cpu-contrasts-20261022-01')]:p.add_argument('--'+name+'-run',type=Path,default=ROOT/'results'/default)
 a=p.parse_args();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);backing=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root));out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(backing,target_is_directory=True);sources=[]
 for name,source in [('git',a.git_run),('openssl',a.openssl_run),('witnessed',a.witnessed_run)]:
  source=source.absolute();dest=out/name;dest.mkdir();paths=['plan.json.gz','independent-controls.json.gz']
  if name=='witnessed':paths+=['signed-blocks.csv.gz','source/plan.json.gz','source/state.json.gz'];paths += [str(p.relative_to(source))for p in sorted((source/'source').glob('copy-*/*-cases.csv.gz'))]
  else:
   assert record(source/'state.json.gz')['complete'];paths+=['state.json.gz'];paths += [str(p.relative_to(source))for p in sorted(source.glob(('mixed-*'if name=='git'else'scale-*')+'/*.csv.gz'))if p.name in ['batches.csv.gz','jobs.csv.gz']]
  for name_in in paths:
   target=dest/name_in;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((source/name_in).read_bytes())
  sources.append(dict(name=name,source_run=str(source),files=paths))
 plan=dict(raw_backing=str(backing),sources=sources,selected_before_derivation_ns=time.time_ns(),new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0,scope='Signed paired whole-job CPU differences and high-interval recipe differences; separate denominators; no isolated body/binding attribution; retained native-matched candidates only.')
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()));(out/'executed-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True);subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
