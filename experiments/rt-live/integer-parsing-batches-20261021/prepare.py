#!/usr/bin/env python3
"""Prepare closure-complete integer parsing helpers with the complete compiler-unit linker."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
manifest=[]
for i,n,cohort in [(15390, 'kstrtoull', 'p-required-entry-spans-20261021'), (15391, '_kstrtoull', 'p-required-entry-spans-20261021'), (15392, '_parse_integer_fixup_radix', 'p-required-entry-spans-20261021'), (15393, '_parse_integer', 'p-required-entry-spans-20261021'), (15394, '_parse_integer_limit', 'p-required-entry-spans-20261021'), (15404, 'kstrtoll', 'p-required-entry-spans-20261021'), (15092, 'match_u64', 'p-required-entry-spans-20261021')]:
 raw=Path(f'results/{cohort}/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/rt-scheduler-state-batches-20261021-01/types.so').resolve()),('--work',w/'wave-final'),('--out',r/'wave-final')]:argv[argv.index(flag)+1]=str(v)
argv+=['--component-linker',str(Path('.build/p-required-entry-spans-20261021/after-compiler/linker').resolve())]
argv+=['--private-providers']
tool=w/'compiled-imports'
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','scalaropts','analysis','transformutils','linker'],text=True).split()
build=['clang++-18','tools/componentizer/component_link/compiled_imports.cpp',*flags,'-std=c++17','-O2','-Wall','-Wextra','-Wno-unused-parameter','-o',str(tool)]
q=subprocess.run(build,capture_output=True,text=True);(r/'compiled-imports-build-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=build,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
tools=w/'query-tools';tools.mkdir(exist_ok=True)
original_tools=Path(argv[argv.index('--tools')+1])
for source in original_tools.iterdir():
 target=tools/source.name
 if source.name not in ('export-abi','compiled-imports')and not target.exists():target.symlink_to(source.resolve())
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True).split()
build=['clang++-18','tools/componentizer/component_link/export_abi.cpp',*flags,'-std=c++17','-O2','-Wall','-Wextra','-Wno-unused-parameter','-o',str(tools/'export-abi')]
q=subprocess.run(build,capture_output=True,text=True);(r/'export-abi-build-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=build,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
if not(tools/'compiled-imports').exists():(tools/'compiled-imports').symlink_to(tool)
argv[argv.index('--tools')+1]=str(tools)
if '--compiled-imports'in argv:argv[argv.index('--compiled-imports')+1]=str(tool)
else:argv+=['--compiled-imports',str(tool)]
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()

# Compiler diagnostics select retries; the checked C++ import linker owns IR and ABI work.
records={v['function']:v for v in json.loads(gzip.decompress((r/'wave-final/functions.json.gz').read_bytes()))}
# Members may return pointers or have no separate native trace entry.
member_reasons={'native-entry: no_entry_trace_site','native-entry: replacement_result_not_scalar_or_void'}
for wave in range(1,len(manifest)+2):
 before={(n,v['status'],v.get('reason'))for n,v in records.items()}
 internal=[v for v in manifest if records[v['function']].get('reason')in member_reasons]
 if internal:
  member_manifest=w/f'member-manifest-{wave}.json.gz';member_manifest.write_bytes(gzip.compress(json.dumps(internal).encode()))
  member_argv=list(argv)
  for flag,value in [('--manifest',member_manifest),('--work',w/f'member-bodies-{wave}'),('--out',r/f'member-bodies-{wave}')]:member_argv[member_argv.index(flag)+1]=str(value)
  member_argv+=['--body-only']
  available=[v for v in records.values()if v['status']in ('emitted','compiled')]
  if available:
   member_providers=w/f'member-providers-{wave}.json.gz';member_providers.write_bytes(gzip.compress(json.dumps(available).encode()))
   member_argv+=['--provider-manifest',str(member_providers)]
   if '--compiled-imports'not in member_argv:member_argv+=['--compiled-imports',str(Path(member_argv[member_argv.index('--tools')+1])/'compiled-imports')]
  q=subprocess.run(member_argv,capture_output=True,text=True);(r/f'member-bodies-{wave}-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=member_argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
  records.update({v['function']:v for v in json.loads(gzip.decompress((r/f'member-bodies-{wave}/functions.json.gz').read_bytes()))})
 providers=[v for v in records.values()if v['status']in ('emitted','compiled')]
 pending=[v for v in manifest if records[v['function']].get('reason')=='emit: missing_compiled_dependency']
 if providers and pending:
  provider_path=w/f'providers-{wave}.json.gz';provider_path.write_bytes(gzip.compress(json.dumps(providers).encode()))
  selected=w/f'manifest-{wave}.json.gz';selected.write_bytes(gzip.compress(json.dumps(pending).encode()))
  next_argv=list(argv)
  for flag,value in [('--manifest',selected),('--work',w/f'wave-{wave}'),('--out',r/f'wave-{wave}')]:next_argv[next_argv.index(flag)+1]=str(value)
  next_argv+=['--provider-manifest',str(provider_path)]
  tool=Path(next_argv[next_argv.index('--tools')+1])/'compiled-imports'
  if '--compiled-imports'not in next_argv:next_argv+=['--compiled-imports',str(tool)]
  q=subprocess.run(next_argv,capture_output=True,text=True);(r/f'wave-{wave}-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=next_argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
  records.update({v['function']:v for v in json.loads(gzip.decompress((r/f'wave-{wave}/functions.json.gz').read_bytes()))})
 if {(n,v['status'],v.get('reason'))for n,v in records.items()}==before:break
(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(list(records.values())).encode()))
print(json.dumps(dict(final_requested=len(records),final_emitted=sum(v['status']=='emitted'for v in records.values()))))
