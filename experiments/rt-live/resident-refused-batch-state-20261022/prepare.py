#!/usr/bin/env python3
"""Prepare two valid callbacks and two opposite entry-type refusal fixtures."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--phase',default='matched-source-pipeline');p.add_argument('--image-root',type=Path,default=Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image'));p.add_argument('--tools',type=Path,default=Path('/var/tmp/rt-group-copy-fault-views-20261022-01/repair'));a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
selected=w/'user-write.def';selected.write_bytes(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/selected-user-write.def.gz').read_bytes()))
names=['read_null','write_null'];path=w/'matched-names.txt';path.write_text(''.join(v+'\n'for v in names));image=a.image_root.resolve();tools=a.tools.resolve()
for flag,val in [('--functions-file',path),('--work',w/a.phase),('--out',r/a.phase),('--runtime-tools',tools/'runtime-tools'),('--compiler-tools',tools/'compiler-tools'),('--jobs','1'),('--native-set',selected),('--native-registry',Path('.build/rt-credential-framework-image-20261020-01/source/include/linux/ebpfos_native_set.def').resolve()),('--btf',image/'vmlinux'),('--image',image/'arch/x86/boot/bzImage')]:base[base.index(flag)+1]=str(val)
q=subprocess.run(base,capture_output=True,text=True);(r/(a.phase+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=base,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout[-2000:],q.stderr[-1500:],flush=True);q.check_returncode()
prepared=json.loads(gzip.decompress((r/a.phase/'prepared.json.gz').read_bytes()));(r/'fresh-functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()));source=Path('results/rt-refused-object-batch-state-20261022-01/functions.json.gz');old=json.loads(gzip.decompress(source.read_bytes()));assert len(old)==14 and len(prepared)==2 and all(v['status']=='emitted'for v in old+prepared);new={v['function']:v for v in prepared};merged=[new.get(v['function'],v)for v in old]+[v for v in prepared if v['function']not in {t['function']for t in old}];(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(merged).encode()));(r/'source-input.json.gz').write_bytes(gzip.compress(json.dumps(dict(borrowed=str(source),borrowed_entries=12,new_entries=2,added_exports=0,refreshed_exports=2)).encode()));print(json.dumps([dict(function=v['function'],status=v['status'],stage=v.get('stage'),reason=(v.get('reason')or'')[:200])for v in prepared]),flush=True)


here=Path(__file__).resolve().parent;tools=Path('/var/tmp/rt-group-copy-fault-views-20261022-01/repair/runtime-tools');records=[]
rows=json.loads(gzip.decompress((r/'functions.json.gz').read_bytes()))
for short,function in [('write','write_null'),('read','read_null')]:
 for argv in [
  ['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-Wall','-Wextra','-Werror','-I/usr/include/x86_64-linux-gnu','-emit-llvm','-c',here/('wrong_'+short+'.c'),'-o',w/('wrong-'+short+'.bc')],
  ['opt-18','-mtriple=bpf','-load-pass-plugin='+str(tools/'prepare.so'),'-passes=ebpfos-component-elf,verify',w/('wrong-'+short+'.bc'),'-o',w/('wrong-'+short+'-final.bc')],
  ['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/('wrong-'+short+'-final.bc'),'-o',w/('wrong-'+short+'.o')]]:
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);records.append(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(r/'negative-build.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()));q.check_returncode()
 fields=w/('wrong-'+short+'-fields.tsv');fields.write_text('function\tbtf_id\toffset\tsize\n')
 bad=[dict(v)for v in rows if v['function']in ['read_null','write_null']];target=next(v for v in bad if v['function']==function);target['object']=str(w/('wrong-'+short+'.o'));target['fields']=str(fields);(r/('incompatible-'+short+'.json.gz')).write_bytes(gzip.compress(json.dumps(bad).encode()))
inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text());sdk=Path(inputs['sdk'])
argv=['clang++-18','-O2','-Wall','-Wextra',*['-I'+str(sdk/p)for p in ['include/uapi','tools/include','tools/lib']],str(here.parent/'rejected-return-batch-process-20261022/type_report.cpp'),str(Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve()),'-lelf','-lz','-lzstd','-o',str(w/'type-report')]
q=subprocess.run(argv,capture_output=True,text=True);(r/'type-report-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
for short,function in [('write','write_null'),('read','read_null')]:
 correct=next(v['object']for v in rows if v['function']==function)
 for label,path in [('native','/var/tmp/rt-credential-write-source-batches-20261022-01/final-image/vmlinux'),('negative',str(w/('wrong-'+short+'.o'))),('correct',correct)]:
  q=subprocess.run([str(w/'type-report'),path,function,label],capture_output=True,text=True);q.check_returncode();(r/('type-'+function+'-'+label+'.csv.gz')).write_bytes(gzip.compress(q.stdout.encode()))
print('two initialized negative fixtures and actual entry BTF prepared',flush=True)
