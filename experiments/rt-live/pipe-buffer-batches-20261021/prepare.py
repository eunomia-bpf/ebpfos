#!/usr/bin/env python3
"""Prepare closure-complete pipe-buffer helpers with the complete compiler-unit linker."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
manifest=[]
for i,n,cohort in [(13059,'generic_pipe_buf_try_steal','p-atomic-slot-contracts-20261021'),(13060,'generic_pipe_buf_release','p-atomic-slot-contracts-20261021'),(13061,'generic_pipe_buf_get','p-atomic-slot-contracts-20261021'),(14159,'splice_grow_spd','p-atomic-slot-contracts-20261021'),(14160,'splice_shrink_spd','p-atomic-slot-contracts-20261021'),(11391,'zero_pipe_buf_release','p-atomic-slot-contracts-20261021'),(11392,'zero_pipe_buf_try_steal','p-atomic-slot-contracts-20261021'),(11393,'zero_pipe_buf_get','p-atomic-slot-contracts-20261021'),(13087,'anon_pipe_buf_try_steal','p-atomic-slot-contracts-20261021')]:
 raw=Path(f'results/{cohort}/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/rt-scheduler-state-batches-20261021-01/types.so').resolve()),('--work',w/'wave-0'),('--out',r/'wave-0')]:argv[argv.index(flag)+1]=str(v)
argv+=['--component-linker',str(Path('.build/p-retained-address-packets-20261021/after-linker').resolve())]
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()

# Compiler diagnostics select retries; the checked C++ import linker owns IR and ABI work.
records={v['function']:v for v in json.loads(gzip.decompress((r/'wave-0/functions.json.gz').read_bytes()))}
for wave in range(1,len(manifest)+1):
 providers=[v for v in records.values()if v['status']=='emitted']
 pending=[v for v in manifest if records[v['function']].get('reason')=='emit: missing_compiled_dependency']
 if not providers or not pending:break
 before=len(providers);provider_path=w/f'providers-{wave}.json.gz';provider_path.write_bytes(gzip.compress(json.dumps(providers).encode()))
 selected=w/f'manifest-{wave}.json.gz';selected.write_bytes(gzip.compress(json.dumps(pending).encode()))
 next_argv=list(argv)
 for flag,value in [('--manifest',selected),('--work',w/f'wave-{wave}'),('--out',r/f'wave-{wave}')]:next_argv[next_argv.index(flag)+1]=str(value)
 next_argv+=['--provider-manifest',str(provider_path)]
 tool=Path(next_argv[next_argv.index('--tools')+1])/'compiled-imports'
 if '--compiled-imports'not in next_argv:next_argv+=['--compiled-imports',str(tool)]
 q=subprocess.run(next_argv,capture_output=True,text=True);(r/f'wave-{wave}-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=next_argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
 records.update({v['function']:v for v in json.loads(gzip.decompress((r/f'wave-{wave}/functions.json.gz').read_bytes()))})
 if sum(v['status']=='emitted'for v in records.values())==before:break
(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(list(records.values())).encode()))
print(json.dumps(dict(final_requested=len(records),final_emitted=sum(v['status']=='emitted'for v in records.values()))))
