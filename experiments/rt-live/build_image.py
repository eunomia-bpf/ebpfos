#!/usr/bin/env python3
"""Build one L1 image containing both native registrations and runtime support.

Native objects whose saved dependencies include changed frozen headers are
rebuilt together with the existing BPF/L1 objects. Other native objects stay
linked in place; no canonical IR, BTF or executable image is copied.
"""
import argparse,gzip,hashlib,json,shlex,subprocess,tarfile,io,re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
# Linux links this configured C object outside vmlinux.a. It carries header
# types too, so the archive's dependency refresh must include it.
LINK_OBJECTS=('init/version-timestamp.o',)

def dependency_objects(base,members):
 return list(dict.fromkeys([*members,*(str(base/name) for name in LINK_OBJECTS)]))

def configured_support_units(base,source):
 """Let the frozen Linux Makefile select L1 objects for the retained config."""
 script=(f'include {base}/include/config/auto.conf\n'
         f'include {source}/kernel/ebpfos/Makefile\n'
         "rt-support-units:\n\t@printf '%s\\n' $(obj-y)\n")
 units=subprocess.check_output(['make','--no-print-directory','-s','-f','-',
                                'rt-support-units'],input=script,text=True)
 return {'kernel/ebpfos/'+str(Path(unit).with_suffix(''))
         for unit in units.split()}

def support_command(base,source,original_source,stem,target):
 """Reuse the configured C recipe for a newly landed L1 translation unit."""
 saved=base/str(Path(stem).parent)/('.'+Path(stem).name+'.o.cmd')
 retained=saved.is_file()
 if not retained:saved=base/'kernel/ebpfos/.native_set.o.cmd'
 args=shlex.split(saved.read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#'))
 args=[x for x in args if not x.startswith(('-Wp,-MMD,','-Wp,-MD,','-Wp,-MT,'))]
 args=[x.replace(str(original_source),str(source)).replace(str(ROOT/'kernel'),str(source))for x in args]
 args=[('-I'+str(base/x[2:]))if x.startswith('-I')and len(x)>2 and not Path(x[2:]).is_absolute()else x for x in args]
 if not retained:
  for i,arg in enumerate(args):
   if arg.startswith(('-DKBUILD_','-D__KBUILD_')):
    args[i]=arg.replace('kernel/ebpfos/native_set',stem).replace('native_set',Path(stem).name)
 args[args.index('-o')+1]=str(target)
 if not retained:args[-1]=str(source/(stem+'.c'))
 # A copied SDK is still the same logical Linux source tree. Keep its debug
 # declarations and optimization records joined to unrecompiled objects.
 # Unlike a file-prefix map, this leaves C's __FILE__ strings unchanged.
 args.append('-fdebug-prefix-map='+str(source)+'='+str(original_source))
 return args

def main():
 script_source=Path(__file__).read_bytes()
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--repository',type=Path,default=ROOT,help='Repository providing committed parent/kernel source for a frozen tool tree')
 for name in ['work','out','base','native-set','pahole']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--needed-native-set',type=Path,help='Select required registrations while retaining their full declaration metadata')
 p.add_argument('--import-refusals',type=Path,action='append',default=[],help='Prepared-function receipts whose missing native imports form the scoped registration cut')
 p.add_argument('--import-objects',type=Path,action='append',default=[],help='Source-result receipts; report catalogued and native-image function imports together, selecting only checked declarations')
 p.add_argument('--import-context-reports',type=Path,action='append',default=[],help='Source-contract reports; withhold new imports with unresolved native context obligations')
 p.add_argument('--native-catalog',type=Path,help='Existing checked declarations for scoped import selection; all metadata is retained')
 p.add_argument('--variadic-profiles',type=Path,help='Checked literal variadic profiles; export all eligible interfaces in their owning native units')
 p.add_argument('--variadic-catalog',type=Path,help='Existing native declarations/effects for variadic originals')
 p.add_argument('--abi-catalog',type=Path,help='Original C boundary declarations; export checked register ABIs together in their owning native units')
 p.add_argument('--scalar-import-objects',type=Path,action='append',default=[],help='Scoped compiled receipts; derive declarations for total memory-free integer providers from their original native bodies')
 p.add_argument('--scalar-import-image',type=Path,help='Current ELF identifying native function imports separately from data')
 p.add_argument('--entry-functions',type=Path,help='Named C functions requiring reserved native entry instructions; callable contracts remain checked separately')
 p.add_argument('--entry-type-functions',type=Path,help='Selected definitions whose actual C function-pointer types must be retained in BTF')
 p.add_argument('--entry-source-identities',type=Path,help='Compiler source declarations and compilation units for native symbol names')
 p.add_argument('--partial-entry-reservations',action='store_true',help='Retain source preparation refusals while building the supported entries; this does not authorize an incomplete link unit')
 p.add_argument('--native-import-functions',type=Path,help='Unchanged C functions exposed by ordinary GPL exports for native versions')
 p.add_argument('--native-exports',type=Path,help='Public function or variable/owner requests for ordinary module exports')
 p.add_argument('--native-import-data',type=Path,help='Mutable or read-only integer/enum storage, including arrays and records, as variable/owner pairs')
 p.add_argument('--native-import-plan',type=Path,help='Source-derived plan from the shared plan-native-imports command')
 p.add_argument('--entry-units',type=Path,help='Computed source units; expand --entry-functions into every containing native entry before reservation')
 p.add_argument('--entry-report',type=Path,help='Native entry reader report; reserve every missing patch site, including secondary obligations')
 p.add_argument('--import-image',type=Path,help='Current native image providing the existing checked callees')
 p.add_argument('--image-output',type=Path,help='Fresh destination for the linked image; permits resuming native objects while retaining the current image')
 p.add_argument('--table-entry-ir',type=Path,help='Source IR for missing callable types at real homogeneous function-pointer tables')
 p.add_argument('--support-unit',action='append',default=[],help='Additional landed L1 C unit,without .c; reuse its saved recipe or the configured native-set recipe')
 p.add_argument('--native-object',type=Path,action='append',default=[],help='Trusted native version object, linked by Linux alongside the retained image')
 p.add_argument('--kernel-revision',help='Rebuild a recorded committed kernel revision; defaults to HEAD')
 p.add_argument('--refresh-kernel',action='store_true',help='with --resume, refresh the recorded source to --kernel-revision')
 p.add_argument('--refresh-unit',action='append',default=[],help='caller-supplied source-only rebuild cut, without .c; otherwise refresh rebuilds all cached objects')
 p.add_argument('--jobs',type=int,default=2);p.add_argument('--archive',type=Path);p.add_argument('--tool-source',type=Path);p.add_argument('--resume',action='store_true');a=p.parse_args()
 if a.native_import_plan and (a.native_import_functions or a.native_import_data or a.native_exports):p.error('--native-import-plan replaces the three manual native import/export request files')
 if a.entry_units and not a.entry_functions:p.error('--entry-units requires changed source functions in --entry-functions')
 repository=a.repository.resolve()
 w=a.work.resolve();o=a.out.resolve();base=a.base.resolve();w.mkdir(exist_ok=a.resume);o.mkdir(parents=True,exist_ok=True)
 if a.refresh_kernel and (not a.resume or not a.kernel_revision):p.error('--refresh-kernel requires --resume and an explicit --kernel-revision')
 if a.refresh_unit and not a.refresh_kernel:p.error('--refresh-unit requires --refresh-kernel')
 if a.entry_units:
  from runtime.link.link_units import selection,write
  entry_plan=selection(a.entry_units,a.entry_functions,reserve_entries=True)
  write(o/'entry-unit-request.json.gz',entry_plan)
  a.entry_functions=w/'entry-unit-functions'
  a.entry_functions.write_text(''.join(name+'\n' for name in entry_plan['symbols']))
 if a.native_import_plan:
  from runtime.native.native_imports import write_plan_requests
  planned=w/'planned-native-imports';planned.mkdir(exist_ok=a.resume)
  write_plan_requests(json.loads(a.native_import_plan.read_text()),planned)
  a.native_import_functions=planned/'functions.txt'
  a.native_import_data=planned/'data.json'
  a.native_exports=planned/'exports.json'
 if (a.native_import_data or a.native_exports) and not a.native_import_functions:
  a.native_import_functions=w/'native-import-functions';a.native_import_functions.write_text('')
 if a.native_import_functions:
  names=set(a.entry_functions.read_text().split()) if a.entry_functions else set()
  names.update(a.native_import_functions.read_text().split())
  if a.native_import_data:names.update(row['owner'] for row in json.loads(a.native_import_data.read_text()))
  if a.native_exports:names.update(row.get('function',row.get('owner')) for row in json.loads(a.native_exports.read_text()))
  a.entry_functions=w/'native-import-entry-functions'
  a.entry_functions.write_text(''.join(name+'\n' for name in sorted(names)))
 archive=a.archive.resolve() if a.archive else base/'vmlinux.a'
 members=subprocess.check_output(['llvm-ar-18','t',archive],text=True).splitlines()
 missing=[s for s in members if not Path(s).is_file()]
 if missing:raise RuntimeError('retained archive has missing objects: '+str(missing[:8]))
 native=a.native_set.resolve()
 if a.import_refusals or a.import_objects:
  if not a.native_catalog or not a.import_image:p.error('--import-refusals/--import-objects requires --native-catalog and --import-image')
  from runtime.link.imports import prepare_imports
  native=prepare_imports(native,a.native_catalog,a.import_refusals,a.import_image,o/'imports',a.import_objects,a.import_context_reports)
 elif a.native_catalog or a.import_image or a.import_context_reports:p.error('--native-catalog, --import-image and --import-context-reports require --import-refusals or --import-objects')
 if a.needed_native_set:
  def records(text):
   for line in text.splitlines():
    match=re.fullmatch(r'\s*(NATIVE_\w+)\((.*)\)\s*',line)
    if match:yield line,match[1],[x.strip().strip('"') for x in match[2].split(',')]
  registrations={'NATIVE_FUNCTION','NATIVE_INLINE_FUNCTION','NATIVE_STATIC_CALL'}
  needed=[parts for _,kind,parts in records(a.needed_native_set.read_text()) if kind in registrations]
  targets={parts[1] for parts in needed};sources={parts[0] for parts in needed};selected=[];found=set()
  for line,kind,parts in records(native.read_text()):
   if kind in registrations:
    if parts[1] not in targets:continue
    found.add(parts[1])
   elif kind=='NATIVE_ALIAS':
    if parts[1] not in targets:continue
   elif parts[0] not in targets|sources:continue
   selected.append(line)
  if found!=targets:raise RuntimeError('required native declarations are absent: '+str(sorted(targets-found)))
  native=w/'runtime-native-set.def';native.write_text('\n'.join(selected)+'\n')
 def run(label,args,**kw):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,**kw)
  (o/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
  print(label,r.returncode,flush=True)
  if r.returncode:raise RuntimeError(r.stderr.decode(errors='replace')[-3000:])
  return r.stdout
 source=w/'source'
 refreshed=None
 if a.resume:
  if (o/'source-context.json.gz').exists():
   pin=json.loads(gzip.decompress((o/'source-context.json.gz').read_bytes()))['kernel']
  else:
   # An interrupted compile has not reached source-context publication yet.
   # Reuse its successful initial pin, not the checkout's changing HEAD.
   header,_,body=gzip.decompress((o/'kernel-pin.log.gz').read_bytes()).partition(b'\n')
   pin=body.decode().strip()
   if json.loads(header)['rc'] or not re.fullmatch(r'[0-9a-f]{40}',pin):raise RuntimeError('missing successful initial kernel pin')
  if a.refresh_kernel:
   previous=pin;pin=run('kernel-refresh-pin',['git','-C',repository/'kernel','rev-parse',a.kernel_revision+'^{commit}']).decode().strip()
   paths=run('kernel-refresh-paths',['git','-C',repository/'kernel','diff','--name-only',previous,pin]).decode().splitlines()
   removed=set(run('kernel-refresh-removed',['git','-C',repository/'kernel','diff','--name-only','--diff-filter=D',previous,pin]).decode().splitlines())
   for path in removed:
    if (source/path).is_file():(source/path).unlink()
   changed=[path for path in paths if path not in removed]
   if changed:
    snapshot=run('kernel-refresh-source',['git','-C',repository/'kernel','archive',pin,*changed])
    with tarfile.open(fileobj=io.BytesIO(snapshot)) as t:t.extractall(source,filter='data')
   cut=set(a.refresh_unit)
   # Reusing a source-only cut is an explicit caller choice. Headers and
   # build/configuration changes always invalidate every cached object.
   all_objects=not cut or any(path not in {unit+'.c' for unit in cut} for path in paths)
   refreshed=dict(previous=previous,kernel=pin,paths=paths,units=sorted(cut),all_objects=all_objects)
 else:
  pin=run('kernel-pin',['git','-C',repository/'kernel','rev-parse',(a.kernel_revision or 'HEAD')+'^{commit}']).decode().strip()
  source.mkdir()
  snapshot=run('kernel-source',['git','-C',repository/'kernel','archive',pin,'include','arch/x86/include','arch/x86/boot','kernel/bpf','kernel/ebpfos','tools/bpf/resolve_btfids','tools/lib/bpf','tools/include','tools/arch','scripts'])
  with tarfile.open(fileobj=io.BytesIO(snapshot)) as t:t.extractall(source,filter='data')
 # Resolve all source and include paths against the frozen source/configuration.
 # The saved build command keeps Linux's actual compiler flags.
 original_source=(base/'source').resolve()
 objects={stem for stem in ['kernel/bpf/'+s for s in ['syscall','trampoline','btf','verifier']]+
          ['kernel/ebpfos/'+s for s in ['percpu_stores','percpu_arithmetic','locked_bits']]}
 # Include newly landed configured units as well as retained archive members.
 # Their callers still rebuild by header dependency.
 objects.update(str(Path(s).relative_to(base).with_suffix(''))for s in members
                if Path(s).parent==base/'kernel/ebpfos')
 support_units=configured_support_units(base,source)|set(a.support_unit)
 objects.update(support_units)
 entry_rows=[]
 if a.entry_functions or a.entry_report:
  from runtime.native.native_entries import reservation_sources,source_member
  # The frozen tree is extracted lazily below. Check availability in its Git
  # tree, rather than the live checkout or the already extracted subset.
  source_paths=run('entry-source-paths',['git','-C',repository/'kernel','ls-tree','-r','--name-only',pin]).decode().splitlines()
  identities=({r['function']:r for r in json.loads(a.entry_source_identities.read_text())['functions']
               if r['status']=='definition'}if a.entry_source_identities else None)
  entry_rows=reservation_sources(a.entry_functions,base,source,a.entry_report,
      available_sources=source_paths,source_identities=identities)
  objects.update(str(source_member(row).with_suffix(''))for row in entry_rows if not row.get('source_error'))
  (o/'native-entry-intake.json.gz').write_bytes(gzip.compress(json.dumps(entry_rows).encode()))
 for stem in support_units:
  if not(source/(stem+'.c')).is_file():raise RuntimeError('missing frozen support source: '+stem)
 dependencies={};round_number=0
 while True:
  changed={str(original_source/path.relative_to(source)) for path in source.rglob('*.h')
           if (original_source/path.relative_to(source)).is_file() and
           path.read_bytes()!=(original_source/path.relative_to(source)).read_bytes()}
  extra=set()
  for member in dependency_objects(base,members):
   original=Path(member);saved=original.parent/('.'+original.name+'.cmd')
   if not saved.is_file():raise RuntimeError('missing native dependency record: '+str(saved))
   text=saved.read_text();hits=sorted(header for header in changed if header in text)
   stem=str(original.relative_to(base).with_suffix(''))
   if hits:objects.add(stem)
   if stem not in objects:continue
   dependencies[str(original.relative_to(base))]=hits
   for path in re.findall(re.escape(str(original_source))+r'/([^\s\\]+)',text):
    if not (source/path).is_file() and (original_source/path).is_file():extra.add(path)
  if not extra:break
  data=run('native-dependency-sources-'+str(round_number),['git','-C',repository/'kernel','archive',pin,*sorted(extra)])
  with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(source,filter='data')
  round_number+=1
 (o/'native-dependencies.json.gz').write_bytes(gzip.compress(json.dumps(dict(changed_headers=sorted(changed),objects=dependencies),indent=2).encode()))
 if a.native_import_functions:
  from runtime.native.native_imports import prepare_sources
  import_manifest=prepare_sources(a.native_import_functions,entry_rows,base,source,w/'native-imports',o,
      ROOT/'tools/componentizer/native_set/native_imports.cpp',run,data_imports=a.native_import_data,public_exports=a.native_exports)
  imported={row['function']:row['alias'] for row in json.loads(import_manifest.read_text())['imports'] if 'function' in row}
  entry_rows=[dict(row,function=imported.get(row['function'],row['function'])) for row in entry_rows]
 # The linker regenerates these two objects using the selected declarations.
 # Do not replace them again with objects compiled against the source default.
 objects-={'kernel/ebpfos/native_set','kernel/ebpfos/native_inline'}
 replacements=[];extras=[path.resolve() for path in a.native_object];builds=[];compilation_records=[]
 source_entries={}
 source_types={}
 if entry_rows:
  from runtime.native.native_entries import source_entry_tool,compile_source_entries,source_type_tool,source_type_command
  type_names=set(a.entry_type_functions.read_text().split())if a.entry_type_functions else set()
  for row in entry_rows:
   if not row.get('source_error'):
    stem=str(source_member(row).with_suffix(''))
    declared=row.get('source_function',row['function'])
    source_entries.setdefault(stem,[]).append(row.get('source_entry',declared))
    if row['function']in type_names:source_types.setdefault(stem,[]).append(declared)
  abi_tool=source_entry_tool(w/'source-entry-abi',ROOT/'tools/componentizer/native_set',run)
  if source_types:type_tool=source_type_tool(w/'source-type-abi',ROOT/'tools/componentizer/native_set',run)
 elif a.entry_type_functions:p.error('--entry-type-functions requires source entry selection')
 for stem in sorted(objects):
  suffix=str(base/(stem+'.o'))
  count=sum(s.endswith(suffix)for s in members)
  auxiliary=stem+'.o' in LINK_OBJECTS
  if count!=1 and not(count==0 and (stem in support_units or auxiliary)):raise RuntimeError('archive must contain exactly one '+stem)
  target=w/'objects'/(stem+'.o');target.parent.mkdir(parents=True,exist_ok=True)
  args=support_command(base,source,original_source,stem,target)
  if stem in source_types:
   args=source_type_command(args,source_types[stem],type_tool,w/'source-entry-abi'/stem)
  label=stem.replace('/','-')+'-build';log=o/(label+'.log.gz')
  completed=target.is_file() and log.is_file() and json.loads(gzip.decompress(log.read_bytes()).split(b'\n',1)[0])['rc']==0
  # Earlier Clang/opt inlining can disappear from both LTO remarks and DWARF.
  # An older cached object needs one rebuild to retain those decisions.
  record=w/'inlining'/(stem+'.yaml')
  compilation_records.append(record)
  if not record.is_file():completed=False
  if completed and stem not in source_entries:
   from runtime.link.inlining_records import clang_command
   completed=json.loads(gzip.decompress(log.read_bytes()).split(b'\n',1)[0])['argv']==list(map(str,clang_command(args,record)))
  # Re-derive source entry ABIs on resume; an older optimized object may have
  # already lost a formal, even though its entry-padding build succeeded.
  if stem in source_entries:
   from runtime.native.native_entries import source_entry_reusable
   completed=bool(a.partial_entry_reservations and a.resume and completed and
    source_entry_reusable(args,source_entries[stem],w/'source-entry-abi'/stem,label,o))
   # This small source cut may request different type witnesses on resume.
   if stem in source_types:completed=False
  if refreshed and (refreshed['all_objects'] or stem in refreshed['units']):completed=False
  if not a.resume or not completed:builds.append((stem,label,args))
  if count or auxiliary:replacements.append(suffix+'='+str(target))
  else:extras.append(target)
 with ThreadPoolExecutor(max_workers=max(1,a.jobs)) as pool:
  def compile_native(stem,label,args):
   record=w/'inlining'/(stem+'.yaml')
   if stem in source_entries:
    return compile_source_entries(args,source_entries[stem],abi_tool,w/'source-entry-abi'/stem,label,run,base,inlining=record,partial=a.partial_entry_reservations)
   from runtime.link.inlining_records import clang_command
   return run(label,clang_command(args,record),cwd=base)
  futures=[pool.submit(compile_native,stem,label,args) for stem,label,args in builds]
  for future in futures:future.result()
 # Helpers invoke sibling programs and include headers across componentizer
 # subdirectories. Preserve that relative tree,including dynamically selected
 # siblings,just as the configured kernel source snapshot does.
 parent=run('parent-pin',['git','-C',repository,'rev-parse','HEAD']).decode().strip()
 tool_root=w/'tools';tool_root.mkdir(exist_ok=a.resume)
 if a.tool_source:
  import shutil
  shutil.copytree(a.tool_source.resolve().parent,tool_root/'componentizer',dirs_exist_ok=True)
 else:
  data=run('freeze-linker-tree',['git','-C',repository,'archive',parent,'tools/componentizer'])
  with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(w,filter='data')
 helper=tool_root/'componentizer/native_set'
 if a.variadic_profiles:
  if not a.variadic_catalog:p.error('--variadic-profiles requires --variadic-catalog')
  from runtime.native.native_variadic import export_interfaces
  native,replacements=export_interfaces(profiles=a.variadic_profiles,registry=native,
      catalog=a.variadic_catalog,base=base,source=source,work=w/'variadic',out=o,
      helper=helper,replacements=replacements,run=run)
 elif a.variadic_catalog:p.error('--variadic-catalog requires --variadic-profiles')
 if a.abi_catalog:
  from runtime.native.native_abi import export_interfaces
  native,replacements=export_interfaces(catalog=a.abi_catalog.resolve(),registry=native,
      base=base,source=source,work=w/'native-abi',out=o,helper=helper,
      replacements=replacements,run=run)
 if a.scalar_import_objects:
  if not a.scalar_import_image:p.error('--scalar-import-objects requires --scalar-import-image')
  from runtime.native.native_abi import export_scalar_imports
  native,replacements=export_scalar_imports(receipts=a.scalar_import_objects,registry=native,
      image=a.scalar_import_image.resolve(),base=base,source=source,work=w/'scalar-imports',out=o,
      helper=helper,replacements=replacements,run=run)
 elif a.scalar_import_image:p.error('--scalar-import-image requires --scalar-import-objects')
 link_archive=order_archive=archive
 if a.entry_functions or a.entry_report:
  from runtime.native.native_entries import reserve_archive
  link_archive,order_archive,replacements=reserve_archive(rows=entry_rows,base=base,
      archive=archive,replacements=replacements,work=w/'entry-reservations',out=o,
      helper=helper,run=run,source_identities=a.entry_source_identities)
 tool_hashes={str(path.relative_to(tool_root)):hashlib.sha256(path.read_bytes()).hexdigest()
              for path in tool_root.rglob('*') if path.is_file()}
 record=dict(kernel=pin,parent=parent,tools=tool_hashes,base=str(base),archive=str(link_archive),initcall_archive=str(order_archive),native_set=str(native),declarations=str(a.native_set.resolve()),replacements=replacements,extra_objects=list(map(str,extras)),canonical_inputs_copied=False)
 record['inlining_records']=list(map(str,compilation_records))
 if refreshed:record['source_refresh']=refreshed
 (o/'source-context.json.gz').write_bytes(gzip.compress(json.dumps(record,indent=2).encode()))
 image_output=a.image_output.resolve() if a.image_output else w/'image'
 args=['python3',helper/'relink_registered_image.py','--base',base,'--source',source,'--archive',link_archive,'--initcall-archive',order_archive,'--native-set',native,'--typed-globals','--output',image_output,'--raw',o/'image','--pahole',a.pahole.resolve()]
 for replacement in replacements:args+=['--replacement',replacement]
 for extra in extras:args+=['--extra-object',extra]
 for record in compilation_records:args+=['--inlining-record',record]
 if a.native_import_functions:args+=['--refresh-exports']
 # Resume the metadata-only stage from its already linked, retained ELF.
 retained=o/'relink.log.gz'
 previous=json.loads(gzip.decompress(retained.read_bytes()).split(b'\n',1)[0]) if a.resume and a.table_entry_ir and retained.exists() else {}
 if previous.get('rc')!=0 or previous.get('argv')!=list(map(str,args)) or not (image_output/'vmlinux').is_file():
  run('relink',args,cwd=ROOT)
 if a.table_entry_ir:
  # Complete types against this exact linked ELF, then retain both its machine
  # aggregate and old BTF records when rebuilding the image metadata.
  completer=w/'complete-table-types'
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','object'],text=True))
  run('table-types-tool',['clang++-18',helper/'complete_table_entry_types.cpp',*flags,'-std=c++17','-fexceptions','-O2','-I'+str(source/'tools/lib'),base/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-o',completer])
  completed=w/'table-entry-types.btf';report=w/'table-entry-types.json'
  run('table-types',[completer,a.table_entry_ir.resolve(),image_output/'vmlinux',completed,report])
  (o/'table-entry-types.json.gz').write_bytes(gzip.compress(report.read_bytes()))
  (o/'table-entry-types.btf.gz').write_bytes(gzip.compress(completed.read_bytes()))
  final_output=w/'table-image'
  table_command=['python3',helper/'relink_registered_image.py','--base',base,'--source',source,'--machine-object',image_output/'vmlinux.o','--native-set',native,'--typed-globals','--btf-source',completed,'--output',final_output,'--raw',o/'table-image']
  for record in sorted((image_output/'inlining').glob('*.yaml')):
   table_command+=['--inlining-record',record]
  run('table-relink',table_command)
  image_output=final_output
 image=image_output/'arch/x86/boot/bzImage'
 (o/'ready.json.gz').write_bytes(gzip.compress(json.dumps(dict(image=str(image),sha256=hashlib.sha256(image.read_bytes()).hexdigest())).encode()))
 (o/'build_image.py.gz').write_bytes(gzip.compress(script_source))
 print('L1 image ready; no eBPF image batch',flush=True)
if __name__=='__main__':main()
