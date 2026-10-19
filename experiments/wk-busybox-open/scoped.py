#!/usr/bin/env python3
"""Measure original BusyBox roots on a registered image, retaining each root.

Only orchestration/metadata lives here. Existing LLVM passes compile and mark
native calls; the existing loader and L1 verifier supply all verdicts.
"""
import argparse
import ast
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import gzip
import importlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import threading
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from hub_sources import snapshot, build_all
from publication import submit


def read(path):
    path=Path(path)
    try:
        data=path.read_bytes()
    except FileNotFoundError:
        # Completed supporting runs may have been compacted in place.
        # Read their exact small metadata member, not a different boundary.
        archive=Path(str(path.parent)+'.tar.gz')
        if not archive.is_file():raise
        with tarfile.open(archive,'r:gz') as saved:
            for member in [path.parent.name+'/'+path.name,path.name]:
                try:data=saved.extractfile(member).read();break
                except KeyError:continue
            else:raise FileNotFoundError(path)
    return json.loads(gzip.decompress(data))


def packed(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    data=value if isinstance(value,bytes) else json.dumps(value,sort_keys=True).encode()
    path.write_bytes(gzip.compress(data,mtime=0))


def compiled_checkpoint(raw):
    """Keep the actual stopped compilation, before preparation rewrites tables."""
    names=['identity.json.gz','per-function.jsonl.gz','source-functions.tsv.gz']
    data={name:(raw/name).read_bytes() for name in names}
    # A lost host can leave real compiler outputs without reaching Cache.close.
    # Accounting is optional; identities, rows, edges and actual bodies are not.
    metrics=raw/'cache-metrics.json.gz'
    if metrics.is_file():data[metrics.name]=metrics.read_bytes()
    saved=raw/'preparation-recovery'/'compiled-checkpoint';saved.mkdir(parents=True,exist_ok=True)
    for name,value in data.items():
        target=saved/name
        if not target.exists():target.write_bytes(value)
    packed(saved/'accounting-status.json.gz',dict(
        prior_cache_accounting_available='cache-metrics.json.gz' in data,
        scope='Previous accounting restored' if 'cache-metrics.json.gz' in data
              else 'Resumed controller only; interrupted-attempt cache counts unavailable'))
    return data


def restore_compiled_checkpoint(data, identity, inventory, roots, raw):
    previous=json.loads(gzip.decompress(data['identity.json.gz']))
    expected=dict(identity['input'])
    expected.update({'image.bzImage':expected['image'],'vmlinux.btf':expected['btf']})
    if previous['git']!=identity['git'] or previous['input']!=expected:
        raise ValueError('preparation resume requires the same compiler and canonical/native inputs')
    rows={r['id']:r for r in map(json.loads,gzip.decompress(data['per-function.jsonl.gz']).decode().splitlines())}
    graph=list(csv.DictReader(io.StringIO(gzip.decompress(data['source-functions.tsv.gz']).decode()),delimiter='\t'))
    ids={r['function']:int(r['id']) for r in inventory}
    if not roots<={r['function'] for r in rows.values()} or any(
            ids.get(r['function'])!=int(r['id']) for r in graph):
        raise ValueError('preparation resume has incomplete or changed function IDs')
    for row in rows.values():
        if row['compiled']:
            for kind,suffix in [('objects','.o.gz'),('units','.bc.gz')]:
                if not (raw/kind/(str(row['id'])+suffix)).is_file():
                    raise ValueError('preparation resume lacks real compiled '+kind+': '+row['function'])
    return rows,graph


def resume_preparation_runner(runner, path=None):
    """Refresh host scratch handling only; retain every frozen compiler tool."""
    path=Path(path) if path else ROOT/'experiments/wk-whole-kernel/run.py'
    source=path.read_bytes();tree=ast.parse(source,filename=str(path))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='assemble_all')
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),runner.__dict__)
    return dict(path=str(path),sha256=runner.digest(path),scope='host load preparation only; frozen compiler tools unchanged')


def resume_guest_runner(runner, path):
    """Replace only archive transport; compiler, loader and load protocol stay frozen."""
    path=Path(path)
    tree=ast.parse(path.read_bytes(),filename=str(path))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='guest')
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),runner.__dict__)
    return dict(path=str(path),sha256=runner.digest(path),scope='guest archive transport only; exact loader inputs unchanged')


def definition_line(row):
    def token(value):
        return value if all(c.isalnum() or c in '_| ' for c in value) else json.dumps(value)
    args=[token(a) for a in row['arguments']]
    if row['macro'] in {'NATIVE_ARG','NATIVE_POINTEE_TAG'}:args[2]=json.dumps(row['arguments'][2])
    return row['macro']+'('+', '.join(args)+')'


def native_callback_dependencies(target):
    """A fixed native callback must not hide an original required as eBPF."""
    prefix='__ebpfos_native_callback_'
    if not target.startswith(prefix):
        return set()
    import re
    match=re.fullmatch(r'(0|[1-9][0-9]*)_([1-9][0-9]*)_([A-Za-z0-9_]+)',target[len(prefix):])
    if not match or int(match[1])>=16:
        raise ValueError('invalid fixed native callback boundary: '+target)
    length=int(match[2]);tail=match[3]
    if len(tail)<=length+1 or tail[length]!='_':
        raise ValueError('invalid fixed native callback names: '+target)
    return {tail[:length],tail[length+1:]}


def definition(data, path, excluded=(), allowed=None):
    """Keep original entries/contracts; exempt definitions tested as eBPF."""
    excluded=set(excluded)
    if allowed is not None:
        # Checked call/reference entries are L1 substrate, not original
        # bodies exempted from the eBPF cut. Keep the actual registrations
        # when the historical ordinary-native boundary predates dispatch.
        allowed=set(allowed)
        for row in data['entries']:
            source,native=row['arguments'][:2]
            if source==native and source.startswith((
                    '__ebpfos_checked_p', '__ebpfos_checked_status_p',
                    '__ebpfos_function_ref_')):
                allowed.add(native)
    entries=[r for r in data['entries'] if not excluded.intersection(
                 set(r['arguments'][:2])|native_callback_dependencies(r['arguments'][1]))
             and (allowed is None or r['arguments'][1] in allowed)]
    selected={r['arguments'][1] for r in entries}
    primary={r['arguments'][0] for r in entries}
    rows=list(entries)
    omitted_sources=primary|excluded
    rows.extend(dict(macro='NATIVE_ALIAS',arguments=[r['source'],r['native']])
        for r in data['sources'] if r['native'] in selected and r['source'] not in omitted_sources)
    rows.extend(r for r in data['contracts'] if r['arguments'][0] in selected)
    text=['/* Generated subset of matching-image registrations; no changed contracts. */']
    for row in rows:
        text.append(definition_line(row))
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text('\n'.join(text)+'\n')
    return selected


def previous_boundary_exclusions(previous, allowed, roots):
    """Carry actual native exclusions when legacy auxiliary names retired."""
    previous=Path(previous)
    entries=read(previous/'candidate-definition.json.gz')['entries']
    if not set(allowed)<={row['arguments'][1] for row in entries}:
        raise ValueError('previous registered definition does not cover the allowed boundary')
    actual=set(gzip.decompress((previous/'preparation-native.def.gz').read_bytes()).decode().splitlines())
    # The producer selects these exact serialized rows by allowed native name
    # and root/admitted exclusion only. An absent row cannot become native in
    # the successor merely because its old auxiliary sidecar was retired.
    return {row['arguments'][0] for row in entries if row['arguments'][1] in allowed
            and definition_line(row) not in actual
            and not set(row['arguments'][:2])&set(roots)}


def preparation_boundary(data, path, roots, admitted, baseline_symbols, *, module_mode=False):
    # A module cut uses its complete registered outside boundary from the first
    # source pass. Applying the historical BusyBox subset here lets outside
    # bodies specialize before per-unit imports can recognize their originals.
    return definition(data, path, excluded=set(roots) | set(admitted),
                      allowed=None if module_mode else baseline_symbols)


def initial_support(parent, previous, allowed, roots):
    from audit import previous_value
    parent=Path(parent)
    original=previous_value(parent,'per-function.jsonl.gz',table=True)
    original_names={row['function'] for row in original}
    admitted={row['function'] for row in original if row['admitted']}
    auxiliary=parent/'busybox-worklist-readback/auxiliary-records.json.gz'
    if auxiliary.is_file():
        admitted.update(read(auxiliary)['admitted'])
        return admitted,dict(legacy_auxiliary_names_available=True,
                            initial_support_names=len(admitted),boundary_exclusions_carried=0)
    if previous is None:
        raise FileNotFoundError(auxiliary)
    exclusions=previous_boundary_exclusions(previous,allowed,roots)
    # Retired legacy auxiliary names must not turn an already observed real
    # BPF callee into a native import. Only successful native-marking graphs
    # have input_ir_hash; metadata-only/unvisited graphs prove no such edge.
    from native_dependencies import ebpf_callees
    previous=Path(previous)
    provided=read(previous/'candidate-definition.json.gz')
    candidates={name for entry in provided['entries'] for name in entry['arguments'][:2]}
    candidates.update(row['source'] for row in provided.get('sources',[]))
    with gzip.open(previous/'per-function.jsonl.gz','rt') as stream:
        observed={row['function'] for row in map(json.loads,stream) if row.get('input_ir_hash')}
    with gzip.open(previous/'functions.tsv.gz','rt') as stream:
        callees={callee for row in csv.DictReader(stream,delimiter='\t')
                 if row['function'] in observed for callee in ebpf_callees(row)}
    real_callees=(callees&candidates)-original_names
    exclusions.update(real_callees)
    return admitted|exclusions,dict(legacy_auxiliary_names_available=False,
        historical_original_admissions=len(admitted),boundary_exclusions_carried=len(exclusions),
        observed_ebpf_callee_targets_retained=len(real_callees),
        initial_support_names=len(admitted|exclusions),
        source='compact original verdicts and exact preceding native preparation definition',
        recovered_all_legacy_auxiliary_names=False,compiler_calls=0,kvm_calls=0)


def table(path, records):
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(records[0]),delimiter='\t',lineterminator='\n')
    writer.writeheader();writer.writerows(records);packed(path,stream.getvalue().encode())


def admitted_support(previous):
    """Keep newly measured eBPF bodies above the following native boundary."""
    previous=Path(previous)
    read(previous/'audit.json.gz')
    return {row['function'] for row in map(json.loads,gzip.open(previous/'per-function.jsonl.gz','rt'))
            if row.get('admitted') and row.get('own_body_verdict')=='admitted'
            and not row.get('native_entry') and row.get('compilation_attempted',True)}


def module_scope(manifest, module, original_inventory):
    """Select complete original module bodies; never import an outside BPF body."""
    with Path(manifest).open() as stream:
        reader=csv.DictReader(stream)
        if not {'function','module','unit'}<=set(reader.fieldnames or []):
            raise ValueError('module manifest requires function, module and unit columns')
        selected=[row for row in reader if row['module']==module]
        if any(not row['unit'] for row in selected):
            raise ValueError('module manifest requires each original source unit')
        members={row['function'] for row in selected}
    with Path(original_inventory).open() as stream:
        originals={row['function'] for row in csv.DictReader(stream,delimiter='\t')}
    if not members or not members<=originals:
        raise ValueError('module manifest has no complete original-function selection')
    return members, originals


def outside_bpf_dependencies(record, members, originals):
    from native_dependencies import ebpf_callees
    return sorted(set(ebpf_callees(record)) & (originals-members))


def outside_bpf_unit(records, members, originals):
    """Check the emitted unit, including helpers introduced by lowering.

    Native storage owns its existing initializers. Before that storage binds,
    a source initializer can still name callbacks that the BPF unit never
    emits. Conversely an outlined helper can retain a real outside edge.
    """
    outside=set()
    for record in records:
        if record.get('native_entry'):continue
        if record['function'] in originals-members:outside.add(record['function'])
        outside.update(outside_bpf_dependencies(record,members,originals))
    return sorted(outside)


def prepare(runner, build, raw, *, module_mode=False, preserve_source_bodies=False):
    """Same full-source preparation inputs as WK, without a full compile batch."""
    rc,text=runner.invoke(['python3',runner.ROOT/'experiments/p-asm-files/prepare-batch.py',
        '--out',build/'assembly-catalog.json'],raw/'assembly-catalog.gz')
    if rc:raise RuntimeError(text[-2000:])
    source=runner.prepare_native_set(build,raw,runner.CANONICAL/'linked-ir.bc',catalog=module_mode)
    sys.path.insert(0,str(runner.ROOT/'experiments/p-asm-files'))
    from image_input import read_original_elf
    image=read_original_elf(ROOT/'results/p-asm-files-20261007.tar.gz',
        'p-asm-files-20261007/image.elf',runner.CANONICAL/'image.bzImage')
    env=dict(runner.environment(),EBPFOS_ASM_FILES_CATALOG=str(build/'assembly-catalog.json'),
        EBPFOS_ASM_FILES_FEATURES=str(runner.CANONICAL/'feature-bits.tsv'),
        EBPFOS_ASM_FILES_IMAGE='-',EBPFOS_ASM_FILES_REPORT=str(build/'assembly-report.json'))
    rc,text=runner.cached_command('image/assembly',[
        'opt-18','-load-pass-plugin='+str(build/'kop-bindings.so'),
        '-load-pass-plugin='+str(build/'asm-files.so'),'-passes='+runner.assembly_passes(),
        source,'-o',build/'assembly.bc'],raw/'assembly-files.gz',
        {'image':source,'catalog':build/'assembly-catalog.json'},
        {'unit':build/'assembly.bc','report':build/'assembly-report.json'},env,timeout=1800,input_bytes=image)
    del image
    if rc:raise RuntimeError('assembly preparation: '+text[-2000:])
    packed(raw/'assembly-report.json.gz',(build/'assembly-report.json').read_bytes())
    bound=runner.prepare_call_bindings(build,raw,
        **({'catalog': True} if module_mode else {}),
        **({'preserve_source_bodies': True} if preserve_source_bodies else {}))
    output=build/'prepared/linked.bc'
    native_forwarding = runner.NATIVE_SET if (runner.NATIVE_SET and
        (runner.TOOLS/'native_set/forward_varargs.h').is_file()) else None
    rc,text=runner.cached_command('image/prepare',[
        build/'units','--input',bound,'--out',build/'prepared','--prepare',
        *(['--preserve-source-bodies'] if preserve_source_bodies else []),
        '--linker-map',runner.CANONICAL/'linker.map',
        *(['--native-set',native_forwarding] if native_forwarding else [])],raw/'prepare.gz',
        {'unit':bound,'linker_map':runner.CANONICAL/'linker.map',
         **({'native_set':native_forwarding} if native_forwarding else {})},
        {'unit':output},timeout=1800)
    if rc:raise RuntimeError('unit preparation: '+text[-2000:])
    return output


def measure(args):
    build=args.build.resolve();raw=args.raw.resolve();build.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True)
    resumed=compiled_checkpoint(raw) if getattr(args,'resume_preparation',False) else None
    captured=snapshot(ROOT,args.revision,store=build/'sources')
    # The generic compiler snapshot captures source files, while this exact
    # preparation also reads the small durable assembly-census CSV beside its
    # script. Retain that consumed metadata from the same commit.
    relative='experiments/p-asm-files/canonical-catalog.csv'
    catalog=captured.root/relative
    data=subprocess.check_output(['git','-C',str(ROOT),'show',captured.revision+':'+relative])
    if catalog.exists() and catalog.read_bytes()!=data:raise RuntimeError('captured catalog differs from source pin')
    catalog.parent.mkdir(parents=True,exist_ok=True);catalog.write_bytes(data)
    # Import the captured siblings in this independent process, never in WK's
    # already-running controller. All compiler source paths belong to this pin.
    sys.path.insert(0,str(captured.runner.parent));runner=importlib.import_module('run')
    resumed_host=resume_preparation_runner(runner,getattr(args,'preparation_runner',None)) if resumed is not None else None
    guest_source=getattr(args,'guest_runner',None)
    resumed_guest=resume_guest_runner(runner,guest_source) if guest_source else None
    runner.ROOT=ROOT
    source_types = getattr(args, 'source_callsite_types', None)
    if source_types and not hasattr(runner, 'SOURCE_CALLSITE_TYPES'):
        raise RuntimeError('captured runner has no source-callsite-types input; select a fresh compiler')
    runner.configure_image(argparse.Namespace(kernel_build=args.kernel_build,native_set=args.native_set,
        source_callsite_types=source_types))
    if resumed is not None and hasattr(runner,'SOURCE_CALLSITE_TYPES'):
        runner.SOURCE_CALLSITE_TYPES = runner.SourceCallsiteTypes.configure(
            args,json.loads(gzip.decompress(resumed['identity.json.gz'])))
    source_types_input = (runner.SOURCE_CALLSITE_TYPES.capture(build,raw)
                          if hasattr(runner,'SOURCE_CALLSITE_TYPES') else {})
    from cache import Cache, content, key
    from compile_results import CompileResults
    from busybox_coverage import trace_names
    from native_dependencies import ebpf_callees, native_rows
    from report import cause, owner, refresh_preparation_failures, enrich_compiler_failures, complete_functions
    from compiled_calls import retain
    from kernel_comparison import configuration_delta
    from subprograms import configure_names, collect_evidence
    if args.inventory_reader:
        # This scoped reporting reader has an explicit identity separate from
        # the frozen extraction/lowering tools. It emits dependency metadata;
        # it never creates the units supplied to compilation or verification.
        reader_build=build/'inventory-reader';reader_build.mkdir(exist_ok=True)
        reader=reader_build/'units'
        if reader.exists() or reader.is_symlink():reader.unlink()
        reader.symlink_to(args.inventory_reader.resolve())
        inventory_table=runner.inventory_table
        def repaired_inventory(build_,source,directory,log,kind):
            return inventory_table(reader_build,source,directory,log,kind)
        runner.inventory_table=repaired_inventory
    module_mode=bool(getattr(args,'module_members',None))
    whole_open=bool(getattr(args,'whole_image_open',False))
    if whole_open:
        with args.original_inventory.open() as stream:
            originals={row['function'] for row in csv.DictReader(stream,delimiter='\t')}
        if len(originals)!=20965:raise ValueError('whole-image open boundary requires all 20965 originals')
        roots=originals
    elif module_mode:
        roots,originals=module_scope(args.module_members,args.module_name,args.original_inventory)
    else:
        roots=trace_names(ROOT/'experiments/m2-busybox-set/canonical-executed.tsv');assert len(roots)==1012
    library=runner.libbpf_archive()
    if not library.is_file():
        library=runner.KERNEL_BUILD/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
        os.environ['EBPFOS_LIBBPF_ARCHIVE']=str(library)
    if not library.is_file():raise FileNotFoundError(library)
    config_delta=configuration_delta(runner.CANONICAL/'kernel.config',runner.KERNEL_BUILD/'.config')
    if config_delta:raise RuntimeError('scoped configuration differs: '+str(config_delta))
    provided=read(args.definition_json)
    base=read(ROOT/'results/wk-busybox-open-20261014/baseline-definition.json.gz')
    parent=ROOT/'results/wk-20261013T184705Z'
    admitted=set()
    baseline_symbols={r['arguments'][1] for r in base['entries']}
    if not module_mode and not whole_open:
        admitted,support_receipt=initial_support(parent,args.admitted_baseline,baseline_symbols,roots)
        packed(raw/'legacy-support-readback.json.gz',support_receipt)
    if args.admitted_baseline and not module_mode and not whole_open:
        admitted.update(admitted_support(args.admitted_baseline))
    preparation_boundary(provided,build/'inputs/native-set.def',roots,admitted,
                         baseline_symbols,module_mode=module_mode or whole_open)
    packed(raw/'preparation-native.def.gz',(build/'inputs/native-set.def').read_bytes())
    runner.CACHE=Cache(ROOT/'results/wk-cache',raw)
    if resumed is not None and 'cache-metrics.json.gz' in resumed:
        runner.CACHE.restore_accounting(json.loads(gzip.decompress(resumed['cache-metrics.json.gz'])))
    runner.CACHE.context=dict(image=runner.digest(runner.image_binary()),btf=runner.digest(runner.image_btf()),
        ir=runner.digest(runner.CANONICAL/'linked-ir.bc'),source_btf=runner.digest(runner.CANONICAL/'vmlinux.btf'),
        source_table=runner.digest(runner.CANONICAL/'p-source-table.tsv'),features=runner.digest(runner.CANONICAL/'feature-bits.tsv'),
        libbpf=runner.digest(library),llvm=runner.digest(Path(subprocess.check_output(['llvm-config-18','--libdir'],text=True).strip())/'libLLVM.so'),
        native_set=runner.digest(args.native_set),preparation_native_set=runner.digest(build/'inputs/native-set.def'))
    runner.CACHE.context.update(source_types_input)
    identity=dict(scope=('20965 independent original bodies; all outside original callees checked native' if whole_open else
        args.module_name+' module cut; outside original functions native only' if module_mode else
        '1012 original BusyBox roots and necessary real callee units'),git=captured.revision,
        kernel_build=str(runner.KERNEL_BUILD),native_set=str(args.native_set),kernel_configuration_delta=config_delta,
        bpf_cpu=runner.codegen_flags()[1].split('=',1)[1] if hasattr(runner,'codegen_flags') else 'v3',
        input=dict(runner.CACHE.context),guest_cpus=4,guest_memory_mb=runner.GUEST_MEMORY_MB,entries_executed=False)
    if source_types_input:
        identity['source_callsite_types']=str(runner.SOURCE_CALLSITE_TYPES.path)
    if resumed_host:identity['host_load_preparation']=resumed_host
    if resumed_guest:identity['host_guest_transport']=resumed_guest
    load_jobs=args.load_jobs or args.jobs
    identity['load_preparation_workers']=load_jobs
    if args.admitted_baseline:
        identity['admitted_baseline']=str(args.admitted_baseline.resolve())
        identity['retained_ebpf_support_bodies']=len(admitted)
    inline=runner.native_inline_ir(build)
    if inline:
        identity['input']['native-inline.bc']=runner.digest(inline)
        if hasattr(runner,'capture_native_inline'):
            runner.capture_native_inline(raw,inline)
        elif not inline.resolve().is_relative_to(runner.CANONICAL.parent.resolve()):
            packed(raw/'native-inline.bc.gz',inline.read_bytes())
    if args.inventory_reader:
        identity['inventory_reader']=dict(path=str(args.inventory_reader.resolve()),sha256=runner.digest(args.inventory_reader))
    packed(raw/'identity.json.gz',identity)
    rows={};state=threading.local();original_environment=runner.environment
    def environment():
        env=original_environment()
        if getattr(state,'definition',None):env['EBPFOS_NATIVE_SET']=str(state.definition)
        return env
    runner.environment=environment
    try:
        build_all(runner,captured,ROOT,build,raw,args.jobs);runner.TOOLS=captured.root/'tools/componentizer'
        runner.ROOT=captured.root
        prepared=prepare(runner,build,raw,module_mode=module_mode or whole_open,
                         preserve_source_bodies=whole_open)
        runner.ROOT=ROOT
        rc,text=runner.inventory_table(build,prepared,build/'inventory',raw/'inventory.gz','busybox/prepared-inventory')
        if rc:raise RuntimeError(text[-2000:])
        inventory=list(csv.DictReader((build/'inventory/functions-0.tsv').open(),delimiter='\t'))
        by_name={r['function']:r for r in inventory};ids={n:int(r['id']) for n,r in by_name.items()}
        if module_mode:
            with args.module_members.open() as stream:
                units={row['unit'] for row in csv.DictReader(stream) if row['module']==args.module_name}
            rc,text=runner.cached_command('module/source-ownership',[
                args.module_source_reader or build/'source-reader',prepared],raw/'module-source-ownership.log.gz',
                {'reader':args.module_source_reader or build/'source-reader','unit':prepared},{},timeout=600)
            if rc:raise RuntimeError('module source ownership: '+text[-2000:])
            described=[json.loads(line) for line in text.splitlines() if line.strip()]
            described={row['function']:row for row in described if row['kind']=='function'}
            # Prepared callback specializations may contain original Linux
            # bodies too. A generated name alone does not place one inside
            # this module. Unknown ownership also stays outside the BPF cut.
            outside_generated={name for name,row in described.items()
                if name not in roots and (row['unit'] or row['source']).split('kernel-src/')[-1] not in units}
            originals |= outside_generated
            packed(raw/'module-source-ownership.json.gz',dict(module=args.module_name,
                source_units=sorted(units),outside_or_unattributed=sorted(outside_generated)))
        if not roots<=by_name.keys():raise RuntimeError('missing original trace roots: '+str(sorted(roots-by_name.keys())))
        if any(by_name[n].get('native_entry') for n in roots):raise RuntimeError('root body removed by global native marking')
        table(raw/'functions.tsv.gz',inventory)
        rows.update(native_rows(inventory))
        if resumed is not None:
            restored,source_graph=restore_compiled_checkpoint(resumed,identity,inventory,roots,raw)
            rows.update(restored)
            by_name.update({r['function']:r for r in source_graph})
            print('resumed compiled rows',sum(r['compiled'] for r in restored.values()),'without recompilation',flush=True)
        compiled_lower=runner.lower
        def imports(source,index,folder,logs):
            name=by_name_by_id[index]['function'];native_file=build/'native-subsets'/f'{index}.def'
            definition(provided,native_file,excluded=roots if module_mode else admitted|{name});state.definition=native_file
            output=folder/'native.bc'
            env=environment()
            inputs={'unit':source,'native-set':native_file,'btf':runner.image_btf()}
            inline=runner.native_inline_ir(build)
            if inline:
                env['EBPFOS_NATIVE_INLINE_IR']=str(inline)
                inputs['native-inline']=inline
            rc,text=runner.cached_command('busybox/native-root',[
                'opt-18','-load-pass-plugin='+str(build/'types.so'),'-passes=ebpfos-native-set,verify',source,'-o',output],
                logs/'native-boundary.gz',inputs,
                {'unit':output},env,timeout=600)
            return rc,text,output
        by_name_by_id={int(r['id']):r for r in inventory}
        def compile_group(names):
            names=sorted(set(names)-{r['function'] for r in rows.values()})
            if not names:return
            work=build/'source-units';work.mkdir(exist_ok=True)
            rc,text=runner.cached_command('busybox/extraction',[
                build/'units','--input',prepared,'--out',work,'--select-function='+','.join(names)],
                raw/'extraction'/f'{len(rows)}.gz',{'unit':prepared},
                {str(ids[n]):work/f'{ids[n]}.bc' for n in names},timeout=1800)
            if rc:raise RuntimeError('scoped extraction: '+text[-2000:])
            def compile_one(name):
                index=ids[name];folder=work/str(index);folder.mkdir(exist_ok=True);logs=raw/'compile'/str(index)
                source=work/f'{index}.bc'
                try:
                    if module_mode and name in originals-roots:
                        return index,dict(id=index,function=name,compiled=False,admitted=False,
                            compilation_attempted=False,compiler_stage='native-boundary',
                            compiler_cause='native-boundary: outside module function lacks a checked native binding',
                            compiler_message='lowering-introduced outside body requires a native binding: '+name,
                            own_body_verdict='not_compiled',verification='not_compiled'),None
                    rc,text,native=imports(source,index,folder,logs)
                    if rc:return index,dict(id=index,function=name,compiled=False,admitted=False,compiler_stage='native-boundary',
                        compiler_message=runner.message(text),own_body_verdict='not_compiled',verification='not_compiled'),None
                    rc,text=runner.inventory_table(build,native,folder/'inventory',logs/'native-inventory.gz','busybox/native-inventory')
                    if rc:raise RuntimeError(text[-2000:])
                    unit={r['function']:r for r in csv.DictReader((folder/'inventory/functions-0.tsv').open(),delimiter='\t')}
                    if name not in unit or unit[name].get('native_entry'):raise RuntimeError('native pass removed measured root: '+name)
                    own_graph=dict(unit[name],id=str(index))
                    runner.CACHE.materialize(native)
                    source_bytes=native.read_bytes();input_hash=runner.CACHE.blob(source_bytes)
                    outcomes=CompileResults(runner,build);row=outcomes.restore(input_hash,index,name,raw)
                    if row is None:
                        stage,text,obj=compiled_lower(build,native,folder,logs)
                        row=dict(id=index,function=name,compiled=bool(obj),compiler_stage=stage,compiler_message=runner.message(text),
                            instructions=runner.instruction_count(obj,name) if obj else None,admitted=False,verification='pending' if obj else 'not_compiled')
                        row['input_ir_hash']=input_hash
                        object_bytes=unit_bytes=None
                        if obj:
                            object_bytes=obj.read_bytes()
                            unit_bytes=runner.final_lowered_unit(folder,runner.stages(build,None,None)).read_bytes()
                            runner.packed_compiler_output(raw/'objects'/f'{index}.o.gz',object_bytes)
                            runner.packed_compiler_output(raw/'units'/f'{index}.bc.gz',unit_bytes)
                        outcomes.save(row,object_bytes,unit_bytes,{p.name:p.read_bytes() for p in logs.glob('*.gz')})
                    if (module_mode or whole_open) and row['compiled']:
                        # Check the exact retained IR supplied to codegen, on
                        # both fresh compilation and terminal-cache restores.
                        # This is after native storage binding and outlining;
                        # never replace a still-live outside edge with a body.
                        emitted=folder/'emitted.bc'
                        with gzip.open(raw/'units'/f'{index}.bc.gz','rb') as stream:
                            emitted.write_bytes(stream.read())
                        rc,text=runner.inventory_table(build,emitted,folder/'emitted-inventory',
                            logs/'emitted-inventory.gz','module/emitted-inventory')
                        if rc:raise RuntimeError(text[-2000:])
                        with (folder/'emitted-inventory/functions-0.tsv').open() as stream:
                            records=list(csv.DictReader(stream,delimiter='\t'))
                        emitted_roots=[record for record in records if record['function']==name]
                        if len(emitted_roots)!=1 or emitted_roots[0].get('native_entry'):
                            raise RuntimeError('lowering removed measured module root: '+name)
                        outside=outside_bpf_unit(records,{name} if whole_open else roots,originals)
                        if outside:
                            row.update(compiled=False,compiler_stage='native-boundary',
                                compiler_cause='native-boundary: outside original function lacks a checked native binding',
                                compiler_message='outside original functions cannot become BPF support: '+', '.join(outside),
                                native_boundary_unavailable=outside,
                                native_boundary_scope='post-lowering unit including generated helpers',instructions=None)
                        else:own_graph=dict(emitted_roots[0],id=str(index))
                    row.update(admitted=False,own_body_verdict='not_checked' if row['compiled'] else 'not_compiled',verification='pending' if row['compiled'] else 'not_compiled')
                    return index,row,own_graph
                finally:
                    state.definition=None;source.unlink(missing_ok=True);shutil.rmtree(folder)
                    if whole_open:
                        (build/'native-subsets'/f'{index}.def').unlink(missing_ok=True)
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                futures=[pool.submit(compile_one,n) for n in names]
                try:
                    for count,future in enumerate(as_completed(futures),1):
                        index,row,own_graph=future.result();rows[index]=row
                        if own_graph:by_name[row['function']]=own_graph
                        if count%50==0:print('scoped compile',count,'/',len(names),flush=True)
                except Exception:
                    packed(raw/'compile-group-failure.json.gz',dict(traceback=traceback.format_exc()))
                    for future in futures:future.cancel()
                    raise
            runner.packed_rows(raw/'per-function.jsonl.gz',sorted(rows.values(),key=lambda r:r['id']))
        if whole_open:
            from whole_open import measure as measure_open
            return measure_open(runner,args,build,raw,prepared,inventory,rows,by_name,
                                roots,identity,compile_group,audit)
        def needed():
            pending=list(roots);seen=set()
            while pending:
                name=pending.pop()
                if name in seen or name not in by_name:continue
                seen.add(name)
                measured=rows.get(ids[name])
                # Discover one real dependency layer only after this body's
                # actual native marking/compilation has joined. A failed root
                # cannot load and does not require compiling its old closure.
                if measured and measured['compiled']:
                    pending.extend(ebpf_callees(by_name[name]))
            return seen
        compile_group(roots)
        for _ in range(len(inventory)+1):
            compile_group(needed())
            inventory=[by_name[r['function']] for r in inventory]
            table(raw/'functions.tsv.gz',inventory);table(raw/'source-functions.tsv.gz',inventory)
            inventory=retain(runner,build,raw,inventory,rows);by_name={r['function']:r for r in inventory}
            if needed()<={r['function'] for r in rows.values()}:break
        else:raise RuntimeError('scoped real-unit dependency closure did not settle')
        rc,names=runner.cached_command('image/source-names',[
            build/'driver','--input',runner.CANONICAL/'linked-ir.bc','--out','/dev/null','--source-names'],
            raw/'source-names.gz',{'unit':runner.CANONICAL/'linked-ir.bc'}, {})
        if rc:raise RuntimeError(names[-2000:])
        packed(raw/'function-debug-names.tsv.gz',names.encode());configure_names(line.split('\t') for line in names.splitlines())
        fields,scalar,sites=(build/n for n in ['field-authority.tsv','scalar-authority.tsv','write-sites.tsv'])
        rc,text=runner.cached_command('image/field-authority',[
            build/'field-tool','--input',prepared,'--btf',runner.image_btf(),'--table',scalar,'--report',sites,'--load-table',fields],
            raw/'field-authority.gz',{'unit':prepared,'btf':runner.image_btf()},{'scalar':scalar,'sites':sites,'fields':fields},timeout=1800)
        if rc:raise RuntimeError(text[-2000:])
        for path in [fields,scalar,sites]:packed(raw/(path.name+'.gz'),path.read_bytes())
        from terminal_authority import supplement as supplement_terminal_authority
        supplement_terminal_authority(runner,build,raw,rows.values(),jobs=args.jobs)
        compiler={p.name:runner.digest(p) for p in build.iterdir() if p.is_file() and (p.suffix=='.so' or p.name in {'bpf-codegen','units','driver','loader','linker','compiled-calls','field-tool'})}
        if args.inventory_reader:compiler['inventory-reader']=runner.digest(args.inventory_reader)
        identity.update(compiler=compiler,source_key=key(dict(compiler=compiler,context=runner.CACHE.context)),lowering_stages=runner.stages(build,None,None))
        identity['input'].update({'image.bzImage':runner.CACHE.context['image'],'vmlinux.btf':runner.CACHE.context['btf']})
        packed(raw/'identity.json.gz',identity)
        def lower_link(build_,source,folder,logs,planned=None,stage_complete=None):
            index=int(logs.name)
            try:
                rc,text,native=imports(source,index,folder,logs)
                if rc:return 'native-boundary',text,None
                return compiled_lower(build_,native,folder,logs,planned,stage_complete)
            finally:state.definition=None
        runner.lower=lower_link
        root_ids=[ids[n] for n in sorted(roots)]
        # Preparation traverses the complete recorded closure, including
        # descendants beyond a failed body. They have no compiled unit and
        # receive metadata-only dependency refusals, never placeholder bodies.
        from reachability import Reachability
        reach=Reachability(by_name)
        absent=set()
        for index in root_ids:
            if rows[index]['compiled']:
                members,_,_=reach(rows[index]['function'])
                absent.update(n for n in members if ids[n] not in rows)
        for name in absent:
            index=ids[name]
            rows[index]=dict(id=index,function=name,compiled=False,admitted=False,
                compilation_attempted=False,compiler_stage='not_requested',
                compiler_message='uncompiled dependency beyond a failed body; no compile attempt',
                dependency_status='dependency not compiled',own_body_verdict='not_checked',
                verification='dependency_not_compiled')
        runner.assemble_all(build,raw,prepared,inventory,rows,load_jobs,indices=root_ids)
        refresh_preparation_failures(raw,list(rows.values()))
        ready=[i for i in root_ids if rows[i]['verification']=='ready']
        print('scoped roots',len(root_ids),'compiled',sum(rows[i]['compiled'] for i in root_ids),'loads',len(ready),flush=True)
        runner.verify_all(build,raw,ready,rows,1,128)
        named=collect_evidence(rows.values());enrich_compiler_failures(raw,list(rows.values()))
        # Every graph member reached by a root was compiled or explicitly a
        # recorded native declaration; no missing member or placeholder body.
        graph={n:by_name[n] for n in {r['function'] for r in rows.values()}}
        graph={n:dict(record) for n,record in graph.items()}
        from hub_checks import global_bodies
        from subprograms import source_name
        for index in ready:
            definitions={source_name(n) for n in global_bodies(gzip.decompress((raw/'load-objects'/f'{index}.o.gz').read_bytes()))}
            checked={r['function'] for r in named if r['load_id']==index and r['verdict']=='admitted'}
            unchecked=definitions-checked
            if unchecked:
                rows[index]['loaded_global_bodies_not_admitted']=sorted(n for n in unchecked if n is not None)
                graph[rows[index]['function']]['indirect']='1'
        closed=complete_functions(list(rows.values()),graph)
        root_rows=[rows[ids[n]] for n in sorted(roots)]
        for row in root_rows:
            row['closure_complete']=row['function'] in closed
            row['normalized_cause']=None if row['admitted'] else cause(row)
            row['owner']='' if row['admitted'] else owner(row['normalized_cause'],[])
        audit(runner,build,raw,rows,ready,identity)
        runner.packed_rows(raw/'per-function.jsonl.gz',sorted(rows.values(),key=lambda r:r['id']))
        packed(raw/'result.json.gz',dict(roots=len(roots),compiled=sum(r['compiled'] for r in root_rows),
            admitted=sum(r['admitted'] for r in root_rows),closure_complete=sum(r['closure_complete'] for r in root_rows),
            ready=len(ready),real_units=sum(not r.get('native_entry') and r.get('compilation_attempted',True) for r in rows.values()),
            inventory_only_dependencies=len(absent),root_rows=root_rows,image=identity['input']['image.bzImage'],
            btf=identity['input']['vmlinux.btf'],entries_executed=False))
        print('scoped result joined',sum(r['admitted'] for r in root_rows),sum(r['closure_complete'] for r in root_rows),flush=True)
    finally:
        runner.packed_rows(raw/'per-function.jsonl.gz',sorted(rows.values(),key=lambda r:r['id']))
        runner.CACHE.close(False)


def audit(runner,build,raw,rows,ready,identity):
    """Replay archived object-specific receipts; never issue another guest."""
    import copy
    from retention import load_records
    from cache import key
    from subprograms import collect_evidence
    if not ready:
        if any(row.get('admitted') for row in rows.values()):
            raise RuntimeError('admission recorded without a ready load')
        packed(raw/'audit.json.gz',dict(complete_triplets=0,exact_receipts=0,
            own_body_evidence_matches=True,kvm_calls=0))
        return
    inputs=read(raw/'verdict-cache-inputs.json.gz')
    restored=copy.deepcopy(rows);seen=set();exact=0
    # Rebuild cross-load attribution from the archived checks. A copied prior
    # rejection receipt would otherwise suppress its own replay when this
    # body's individual load stopped before reaching it.
    for row in restored.values():
        row.pop('own_body_evidence',None)
        row.pop('subprogram_verdicts',None)
        if row.get('compiled'):
            row.update(admitted=False,own_body_verdict='not_checked')
    for archive in sorted((raw/'kvm').glob('*.tar.gz')):
        for index,payload in load_records(archive):
            if set(payload)!={'json','verifier','libbpf'}:continue
            if index in seen:raise RuntimeError('duplicate scoped load evidence')
            seen.add(index)
            runner.apply_verdict(restored[index],json.loads(payload['json']),payload['verifier'].decode(errors='replace'),payload['libbpf'].decode(errors='replace'))
            protocol=inputs.get('object_protocols',{}).get(str(index),inputs['protocol'])
            expected=key(dict(object=inputs['objects'][str(index)],image=inputs['image'],btf=inputs['btf'],loader=inputs['loader'],protocol=protocol))
            if rows[index]['verdict_cache_key']!=expected:raise RuntimeError('scoped receipt key differs')
            # The shared cache may now contain another valid observation for
            # this same key (runtime addresses and verifier clocks can differ).
            # Audit this run's retained triplet and recorded input binding,
            # rather than requiring equality with the cache's latest writer.
            exact+=1
    if seen!=set(ready):raise RuntimeError('missing scoped load triplets')
    collect_evidence(restored.values())
    for index,row in rows.items():
        if row['admitted']!=restored[index]['admitted'] or row['own_body_verdict']!=restored[index]['own_body_verdict']:
            raise RuntimeError(f"scoped named-body evidence differs: {index} "
                f"{row.get('function', '')}: "
                f"{(row['admitted'],row['own_body_verdict'])} != "
                f"{(restored[index]['admitted'],restored[index]['own_body_verdict'])}")
    packed(raw/'audit.json.gz',dict(complete_triplets=len(seen),exact_receipts=exact,own_body_evidence_matches=True,kvm_calls=0))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['build','raw','kernel-build','native-set','definition-json']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--revision',required=True);parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--load-jobs',type=int,
        help='host load-preparation workers; compiler workers and KVM configuration are unchanged')
    parser.add_argument('--inventory-reader',type=Path)
    parser.add_argument('--source-callsite-types',type=Path,help='captured C call types before optimization; retained as a compiler input')
    parser.add_argument('--resume-preparation',action='store_true',help='reuse the stopped same-input compiled rows and real units; refresh host load preparation only')
    parser.add_argument('--preparation-runner',type=Path,help='retained host runner source for --resume-preparation; compiler tools stay frozen')
    parser.add_argument('--guest-runner',type=Path,help='retained guest archive transport source; compiler and loader stay frozen')
    parser.add_argument('--module-members',type=Path,help='complete module/function CSV; use a strict native outside cut')
    parser.add_argument('--module-name',help='module name in --module-members')
    parser.add_argument('--module-source-reader',type=Path,help='read-only prepared-function source-unit census')
    parser.add_argument('--original-inventory',type=Path,help='borrowed canonical original-function TSV')
    parser.add_argument('--whole-image-open',action='store_true',
        help='independent original bodies with all outside original callees checked native; publish streaming batches')
    parser.add_argument('--open-batch-size',type=int,default=64)
    parser.add_argument('--admitted-baseline',type=Path,
        help='keep audited own-body admissions from the preceding scoped run as real eBPF support')
    measure(parser.parse_args())
