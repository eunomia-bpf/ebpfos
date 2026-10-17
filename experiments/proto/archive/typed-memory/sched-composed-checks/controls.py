#!/usr/bin/env python3
"""Compare the C++ composition alias with the explicit order on real units."""
import argparse,gzip,hashlib,json,shutil,subprocess,sys,tarfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
raw=a.out.resolve();root=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file());work=raw/'work/controls';work.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'experiments/wk-whole-kernel'));import run as wk
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));wk.KERNEL_BUILD=Path(identity['frozen']['kernel_build'])
env=dict(wk.environment(),EBPFOS_NATIVE_SET=str(raw/'work/native.def'),PX2_PERCPU_CHECK_MODE='payload')
names=['integer-array','global-word','operand','atomic','percpu-array','terminal-array','loaded-word','compose']
plugins=['-load-pass-plugin='+str(raw/'work'/(name+'.so')) for name in names]
pipeline='proto-array-checks,proto-global-word-checks,proto-percpu-operand-check,proto-atomic-word-check,proto-percpu-array-check,proto-terminal-array-checks,proto-loaded-word-checks,verify'
rows=[]
with zipfile.ZipFile(Path(identity['baseline'])/'module-sources.zip') as archive:
 for index,name in [(3735,'ttwu_queue_wakelist'),(3737,'set_task_cpu'),(3795,'resched_cpu'),(4039,'__accumulate_pelt_segments'),(4110,'account_system_index_time'),(4235,'housekeeping_test_cpu'),(4302,'dirty_sched_domain_sysctl')]:
  original=work/(str(index)+'.bc');original.write_bytes(gzip.decompress(archive.read('units/'+str(index)+'.bc.gz')))
  logs=[];outputs=[]
  for label,passes in [('alias','proto-scheduler-check-composition'),('explicit',pipeline)]:
   output=work/(str(index)+'-'+label+'.bc');cmd=['opt-18',*plugins,'-passes='+passes,str(original),'-o',str(output)]
   r=subprocess.run(cmd,env=env,capture_output=True);(raw/('controls-'+str(index)+'-'+label+'.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode()
   diagnostics=[json.loads(l) for l in r.stdout.splitlines() if l.startswith(b'{')];assert len(diagnostics)==7
   logs.append(diagnostics);outputs.append(output.read_bytes())
  assert outputs[0]==outputs[1] and logs[0]==logs[1],name
  rows.append(dict(function=name,id=index,alias_matches_explicit=True,sha256=hashlib.sha256(outputs[0]).hexdigest(),scope='host compiler control; ordinary KVM checks recorded separately'))
(raw/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
with tarfile.open(raw/'controls-inputs.tar.gz','w:gz') as archive:
 for file in work.iterdir():archive.add(file,arcname=file.name)
shutil.rmtree(work);print(len(rows),'composition controls pass',flush=True)
