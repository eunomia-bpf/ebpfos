#!/usr/bin/env python3
"""Host controls: repeated stage names retain independent external scratch."""
import argparse,gzip,json,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True);rows=[]
 with tempfile.TemporaryDirectory(prefix='wk-scratch-controls-',dir='/var/tmp')as directory:
  root=Path(directory);missing=root/'missing-inputs'
  cases=[('pure','witnessed-pure-20261020',['--compiler',str(missing)]),('paired','witnessed-tnum-paired-20261020',['--source-run',str(missing)]),('resident','git-crc-resident-20261021',['--source-run',str(missing),'--history-charge-ns','0']),('source-heldout',HERE.name,['--fixtures',str(missing)])]
  for label,folder,flags in cases:
   targets=[]
   for index in [1,2]:
    out=root/(label+str(index))/'same-stage';out.parent.mkdir();argv=[sys.executable,str(HERE.parent/folder/'run.py'),'--out',str(out),'--work-root',str(root/'shared'),*flags];r=subprocess.run(argv,cwd=ROOT,capture_output=True);log=r.stdout+r.stderr;(a.out/(label+'-'+str(index)+'.log.gz')).write_bytes(gzip.compress(log))
    # Missing inputs intentionally stop before any compiler or KVM invocation.
    assert r.returncode!=0 and b'missing-inputs'in log and b'FileExistsError'not in log,(label,index,log[-1500:])
    logical=out/('fixtures/work'if label=='source-heldout'else'work');assert logical.is_symlink();target=logical.resolve();assert target.is_relative_to(root/'shared');targets.append(target)
    if index==1:(target/'previous-run-marker').write_bytes(b'first run remains owned by its producer')
   assert targets[0]!=targets[1] and(targets[0]/'previous-run-marker').read_bytes()==b'first run remains owned by its producer'
   rows.append(dict(runner=folder,attempts=2,distinct_work_roots=True,first_scratch_unchanged=True,KVM_boots=0,scope='host filesystem/early-input-refusal control; no compiler or guest execution'))
 (a.out/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));print(json.dumps(rows))
if __name__=='__main__':main()
