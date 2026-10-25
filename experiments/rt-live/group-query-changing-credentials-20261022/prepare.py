#!/usr/bin/env python3
"""Compile Linux group queries and compatible small-list versions through source intake."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.source_names import source_manifest
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--only-both',action='store_true');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv'];image=Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image');tools=w/'repair';selected=w/'user-write.def';selected.write_bytes(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/selected-user-write.def.gz').read_bytes()))
for flag,val in [('--runtime-tools',tools/'runtime-tools'),('--compiler-tools',tools/'compiler-tools'),('--jobs','1'),('--native-set',selected),('--native-registry',Path('.build/rt-credential-framework-image-20261020-01/source/include/linux/ebpfos_native_set.def').resolve()),('--btf',image/'vmlinux'),('--image',image/'arch/x86/boot/bzImage')]:base[base.index(flag)+1]=str(val)
tree=Path(base[base.index('--source-tree')+1]);build=Path(base[base.index('--native-build')+1]);manifest=source_manifest(['__x64_sys_getgroups'],build,tree);assert len(manifest)==1 and not manifest[0].get('source_error');source=Path(manifest[0]['source']);original=source.read_text();marker='\tunsigned int count = group_info->ngroups;\n';assert original.count(marker)==2
prepared={}
for label,count in [('original',0),('three',3),('four',4),('both',34)]:
 if a.only_both and label!='both':
  prior=json.loads(gzip.decompress((r/label/'prepared.json.gz').read_bytes()));assert len(prior)==1 and prior[0]['status']=='emitted';prepared[label]=prior[0];continue
 phase='both-fixed'if label=='both'else label
 argv=base.copy();at=argv.index('--functions-file');del argv[at:at+2]
 rows=[dict(manifest[0])]
 if count:
  changed=w/(label+'.c');s=original.replace(marker,marker+'\n#include "'+str(here.parent/'group-query-process-benefit-20261022/small_group_copy.inc')+'"\n',1);s=('#define RT_GROUP_COPY_COUNT '+str(count)+'\n'+s)if count!=34 else s.replace(str(here.parent/'group-query-process-benefit-20261022/small_group_copy.inc'),str(here/'both_group_copy.inc'));changed.write_text(s);rows[0]['source']=str(changed)
 path=w/(label+'-manifest.json');path.write_text(json.dumps(rows));argv+=['--manifest',str(path)]
 for flag,val in [('--work',w/phase),('--out',r/phase)]:argv[argv.index(flag)+1]=str(val)
 q=subprocess.run(argv,capture_output=True,text=True);(r/(phase+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-1000:],q.stderr[-400:],flush=True);q.check_returncode()
 rows=json.loads(gzip.decompress((r/phase/'prepared.json.gz').read_bytes()));assert len(rows)==1 and rows[0]['status']=='emitted',rows;prepared[label]=rows[0]
 if count:(r/(label+'-source.c.gz')).write_bytes(gzip.compress(changed.read_bytes()))
(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()));(r/'source-input.json.gz').write_bytes(gzip.compress(json.dumps(dict(original_C=str(source),versions=['original','three','four','both'],changed_function='groups_to_user',fallback='original loop',shared_state_layout='unchanged',new_function_names=0)).encode()))
