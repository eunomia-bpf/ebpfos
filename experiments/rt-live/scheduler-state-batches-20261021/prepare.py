#!/usr/bin/env python3
"""Prepare scheduler state initializers and accounting."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
build=json.loads(Path('results/p-empty-source-members-20261021/build-types-command.json').read_text())
build[build.index('-o')+1]=str(w/'types.so')
build[build.index('/workspaces/repository/.build/p-empty-source-members-20261021/source/tools/componentizer/btf_type_pass.cpp')]=str(Path('tools/componentizer/btf_type_pass.cpp').resolve())
q=subprocess.run(build,capture_output=True,text=True);(r/'types-build-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=build,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
manifest=[]
for i,n,cohort in [(4457,'init_entity_runnable_average','p-empty-source-members-20261021'),(4530,'init_cfs_rq','p-empty-source-members-20261021'),(4692,'init_dl_rq','p-empty-source-members-20261021'),(4569,'init_dl_rq_bw_ratio','p-empty-source-members-20261021'),(4383,'update_rq_avg_idle','p-empty-source-members-20261021')]:
 raw=Path(f'results/{cohort}/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',w/'types.so'),('--work',w/'prepare'),('--out',r/'prepare')]:argv[argv.index(flag)+1]=str(v)
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
