#!/usr/bin/env python3
"""Reuse admitted Linux members and build one incompatible-return diagnostic."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent
source=Path('results/rt-groups-batch-retained-credentials-20261022-01/functions.json.gz');rows=json.loads(gzip.decompress(source.read_bytes()));assert len(rows)==12 and all(v['status']=='emitted'for v in rows)
(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(r/'source-input.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=str(source),prepared_here=False,entries=12)).encode()))
tools=Path('/var/tmp/rt-group-copy-fault-views-20261022-01/repair/runtime-tools');commands=[]
for argv in [
 ['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-Wall','-Wextra','-Werror','-I/usr/include/x86_64-linux-gnu','-emit-llvm','-c',here/'wrong_return.c','-o',w/'wrong.bc'],
 ['opt-18','-mtriple=bpf','-load-pass-plugin='+str(tools/'prepare.so'),'-passes=ebpfos-component-elf,verify',w/'wrong.bc','-o',w/'wrong-final.bc'],
 ['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'wrong-final.bc','-o',w/'wrong.o']]:
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);commands.append(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(r/'negative-build.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));print(q.returncode,q.stderr[-1200:],flush=True);q.check_returncode()
(w/'wrong-fields.tsv').write_text('function\tbtf_id\toffset\tsize\n')
bad=[dict(v)for v in rows if v['function']in ['__x64_sys_getresuid','__x64_sys_getgroups']];target=next(v for v in bad if v['function']=='__x64_sys_getgroups');target['object']=str(w/'wrong.o');target['fields']=str(w/'wrong-fields.tsv');(r/'incompatible-functions.json.gz').write_bytes(gzip.compress(json.dumps(bad).encode()));print(json.dumps(dict(reused_entries=12,new_source_guests=0,negative_fixture=str(w/'wrong.o'))))

inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text());sdk=Path(inputs['sdk'])
argv=['clang++-18','-O2','-Wall','-Wextra',*['-I'+str(sdk/p)for p in ['include/uapi','tools/include','tools/lib']],str(here/'type_report.cpp'),str(Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve()),'-lelf','-lz','-lzstd','-o',str(w/'type-report')]
q=subprocess.run(argv,capture_output=True,text=True);(r/'type-report-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
correct=next(v['object']for v in rows if v['function']=='__x64_sys_getgroups')
for label,path in [('native','/var/tmp/rt-credential-write-source-batches-20261022-01/final-image/vmlinux'),('negative',str(w/'wrong.o')),('correct',correct)]:
 q=subprocess.run([str(w/'type-report'),path,'__x64_sys_getgroups',label],capture_output=True,text=True);q.check_returncode();(r/('type-'+label+'.csv.gz')).write_bytes(gzip.compress(q.stdout.encode()))
