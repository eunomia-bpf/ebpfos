#!/usr/bin/env python3
"""Prepare signal-info functions as a scoped batch."""
import argparse,csv,gzip,hashlib,io,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-bank',type=Path,default=Path('results/wk-open-image-20261019T194106Z/units'));p.add_argument('--source-btf',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/vmlinux'))
a=p.parse_args();w=a.work.resolve();r=a.out.resolve()
w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
u=w/'units';u.mkdir(exist_ok=True);manifest=[]
table=csv.DictReader(io.StringIO(gzip.decompress((a.source_bank.parent/'functions.tsv.gz').read_bytes()).decode()),delimiter='\t');source_ids={v['function']:v['id']for v in table}
for ident,name in [(3203,'calculate_sigpending'),(3209,'unhandled_signal'),(3249,'copy_siginfo_to_user'),(3250,'copy_siginfo_from_user'),(3251,'post_copy_siginfo_from_user'),(3264,'sigaction_compat_abi')]:
 source_id=source_ids[name];source=a.source_bank/f'{source_id}.bc.gz'
 if not source.is_file():
  manifest.append(dict(id=ident,function=name,module='kernel',status='missing',source=str(source),source_id=source_id,stage='source',reason='source: missing_unit'));continue
 raw=source.read_bytes()
 ir=gzip.decompress(raw);(u/f'{ident}.bc').write_bytes(ir);(r/f'{ident}-input.bc.gz').write_bytes(raw)
 manifest.append(dict(id=ident,function=name,module='kernel',status='retained',source=str(a.source_bank/f'{source_id}.bc.gz'),source_id=source_id,source_btf=str(a.source_btf.resolve()),ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
frozen_tools=Path('.build/rt-tty-ioctl-batches-20261021-01/query-tools').resolve()
tools=w/'query-tools';tools.mkdir(exist_ok=True)
field_tool=w/'field-tool-published'
build=['bash','tools/componentizer/idioms/build-field-write-table.sh',str(field_tool),str(Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve())]
q=subprocess.run(build,capture_output=True,text=True)
(r/'field-tool-build-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=build,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
for tool in frozen_tools.iterdir():
 if tool.name!='field-tool-published':(tools/tool.name).symlink_to(tool.resolve())
(tools/'field-tool-published').symlink_to(field_tool)
for flag,value in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/rt-scheduler-state-batches-20261021-01/types.so').resolve()),('--tools',tools),('--work',w/'wave-final'),('--out',r/'wave-final')]:
 argv[argv.index(flag)+1]=str(value)
argv+=['--component-linker',str(Path('.build/p-required-entry-spans-20261021/after-compiler/linker').resolve())]
if '--register-entry'in argv:argv[argv.index('--register-entry')+1]=str(tools/'register-entry')
else:argv+=['--register-entry',str(tools/'register-entry')]
q=subprocess.run(argv,capture_output=True,text=True)
(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
records=json.loads(gzip.decompress((r/'wave-final/functions.json.gz').read_bytes()))+[v for v in manifest if v['status']=='missing']
(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
print(json.dumps([dict(function=v['function'],status=v['status'],reason=v.get('reason'))for v in records]))
