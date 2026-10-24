#!/usr/bin/env python3
"""Prepare closure-complete file and directory entries with current ABI tools with the complete compiler-unit linker."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
manifest=[]
for i,n,cohort in [(12763, 'stream_open', 'p-required-entry-spans-20261021'), (12764, 'nonseekable_open', 'p-required-entry-spans-20261021'), (12767, 'generic_file_open', 'p-required-entry-spans-20261021'), (12829, 'noop_llseek', 'p-required-entry-spans-20261021'), (12991, 'inode_set_bytes', 'p-required-entry-spans-20261021'), (13879, 'simple_get_link', 'p-required-entry-spans-20261021'), (13904, 'generic_read_dir', 'p-required-entry-spans-20261021'), (13937, 'simple_offset_init', 'p-required-entry-spans-20261021')]:
 raw=Path(f'results/{cohort}/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/rt-scheduler-state-batches-20261021-01/types.so').resolve()),('--work',w/'wave-final'),('--out',r/'wave-final')]:argv[argv.index(flag)+1]=str(v)
argv+=['--component-linker',str(Path('.build/p-required-entry-spans-20261021/after-compiler/linker').resolve())]
tools=w/'query-tools';tools.mkdir(exist_ok=True)
original_tools=Path(argv[argv.index('--tools')+1])
for source in original_tools.iterdir():
 target=tools/source.name
 if source.name not in ('entry-abi','register-entry','register-entry-tested')and not target.exists():target.symlink_to(source.resolve())
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','support','bitwriter','passes','ipo','linker'],text=True).split()
for source,name in [('entry_abi','entry-abi'),('register_entry','register-entry')]:
 build=['clang++-18',f'tools/componentizer/component_link/{source}.cpp','-Ikernel/include/uapi','-Ikernel/tools/lib','-Ikernel/tools/include',*flags,'-std=c++17','-fexceptions','-O2','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',str(tools/name)]
 q=subprocess.run(build,capture_output=True,text=True);(r/(name+'-build-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=build,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
if not(tools/'register-entry-tested').exists():(tools/'register-entry-tested').symlink_to(tools/'register-entry')
argv[argv.index('--tools')+1]=str(tools)
if '--register-entry'in argv:argv[argv.index('--register-entry')+1]=str(tools/'register-entry')
else:argv+=['--register-entry',str(tools/'register-entry')]
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()

# Compiler diagnostics select retries; the checked C++ import linker owns IR and ABI work.
records={v['function']:v for v in json.loads(gzip.decompress((r/'wave-final/functions.json.gz').read_bytes()))}
# A component member needs a compiled body, without a separate native entry.
internal=[v for v in manifest if records[v['function']].get('reason')=='native-entry: no_entry_trace_site']
if internal:
 member_manifest=w/'member-manifest.json.gz';member_manifest.write_bytes(gzip.compress(json.dumps(internal).encode()))
 member_argv=list(argv)
 for flag,value in [('--manifest',member_manifest),('--work',w/'member-bodies'),('--out',r/'member-bodies')]:member_argv[member_argv.index(flag)+1]=str(value)
 member_argv+=['--body-only']
 q=subprocess.run(member_argv,capture_output=True,text=True);(r/'member-bodies-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=member_argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
 records.update({v['function']:v for v in json.loads(gzip.decompress((r/'member-bodies/functions.json.gz').read_bytes()))})
for wave in range(1,len(manifest)+1):
 providers=[v for v in records.values()if v['status']in ('emitted','compiled')]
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
 if sum(v['status']in ('emitted','compiled')for v in records.values())==before:break
(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(list(records.values())).encode()))
print(json.dumps(dict(final_requested=len(records),final_emitted=sum(v['status']=='emitted'for v in records.values()))))
