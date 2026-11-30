"""Bind target-image KOperations by re-emitting retained LLVM through the backend."""
import argparse
import csv
import json
import io
import gzip
import shutil
import subprocess
from pathlib import Path
from threading import Lock

from runtime.link.image import prepare as prepare_image
from tools.aot.frames import frames
from tools.aot.outputs import point
from tools.aot.prepare import prepare as prepare_export



class TargetBindings:
    """One target graph, shared by parallel modules with different source IDs."""

    def __init__(self, image, *, census=None, ids=None):
        from tools.toolchain import path as tool_path
        self.image = Path(image)
        self.census = Path(census or tool_path('census-unit'))
        self.ids = Path(ids or tool_path('koperation-ids'))
        self.inputs = (self.image, self.census, self.ids)
        self.operations = {}
        self.lock = Lock()

    def __call__(self, ir, function, output):
        output = Path(output)
        output.mkdir(parents=True, exist_ok=True)
        symbols = output/'koperation-symbols.tsv'
        subprocess.run([self.census, '--bindings', ir, function, symbols], check=True)
        with symbols.open() as stream:
            names = [(int(old), name) for old, name in csv.reader(stream, delimiter='\t')]
        # Only the operation name belongs to the target graph. An old ID can
        # name different operations in two retained modules, so it is never
        # the key of this shared lookup. LLVM metadata supplies each old ID.
        with self.lock:
            missing = {name: old for old, name in names if name not in self.operations}
            if missing:
                table = subprocess.check_output([self.ids, self.image],
                    input=''.join(f'{old}\t{name}\n' for name, old in missing.items()), text=True)
                resolved = {int(row['old_id']): {key: int(value) for key, value in row.items()
                            if key != 'old_id'} for row in csv.DictReader(io.StringIO(table))}
                self.operations.update({name: resolved[old] for name, old in missing.items()})
            bindings = {old: dict(old_id=old, **self.operations[name]) for old, name in names}
        with (output/'koperation-bindings.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, ['old_id', 'new_id', 'payload_id_shifts'], lineterminator='\n')
            writer.writeheader()
            writer.writerows(bindings.values())
        return bindings


def target_bindings(ir, function, image, output, *, census=None, ids=None):
    """Resolve retained IR's symbolic operations against the image it will run on."""
    return TargetBindings(image, census=census, ids=ids)(ir, function, output)

def relocate(source, output, bindings, *, codegen=None, ir=None, pool_namespace=None,
             source_invariants=False, codegen_options=(),native_image=None):
    """Re-emit retained LLVM calls with target bindings through the BPF backend.

    source_invariants: the IR was compiled from the unmodified image.
    codegen_options: further backend options, such as --source-invariants-from.
    """
    source, output = Path(source), Path(output)
    if not bindings and pool_namespace is None:
        point(output, source.resolve())
        return
    # The binding table is compiler input. Python never decodes or edits
    # instruction bytes, payload fields or assembly spellings.
    options = list(codegen_options)
    if bindings:
        table = output.with_suffix('.bindings.csv')
        with table.open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['old_id', 'new_id', 'payload_id_shifts'])
            writer.writerows((old, row['new_id'], row['payload_id_shifts'])
                             for old, row in sorted(bindings.items()))
        options.append('--koperation-bindings='+str(table.resolve()))
    if pool_namespace is not None:
        options.append('--aot-pool-namespace='+pool_namespace)
    from runtime.link.pipeline import emit, codegen_flags
    emit(output.parent, Path(ir) if ir else source.parent/'load.bc', output,
         codegen=codegen or 'bpf-codegen',
         name=output.stem+'-codegen',
         flags=[*codegen_flags(), '-stack-size-section', *options], strip_debug=True,
         source_invariants=source_invariants,
         environment={'EBPFOS_TYPE_BTF':str(native_image)} if native_image else None)


def next_binding_index(entries,output=None):
    """Continue past retained pool-bearing and pool-free output aliases."""
    indices=[]
    retained=list(entries)
    if output is not None:
        retained.extend(dict(object=str(path))for pattern in ('bound-*.o','emitted-*.o','constants-*.o')
                        for path in Path(output).glob(pattern))
    for entry in retained:
        for field in ('object','constant_pool'):
            stem=Path(entry.get(field,'')).stem
            prefix,_,ordinal=stem.rpartition('-')
            if prefix in ('bound','emitted','constants') and ordinal.isdigit():
                indices.append(int(ordinal))
    return max(indices,default=-1)+1


def prepare(entries, bindings, output, *, codegen=None, original_entries=None, jobs=4,
            source_invariants=False, bind_pools=False, retain_load_ir=False,index_offset=0):
    output.mkdir(parents=True, exist_ok=True)
    options = ()
    if original_entries is not None:
        from runtime.link.source_proposal import original_facts
        facts = original_facts(original_entries, codegen, output/'original-facts', jobs=jobs)
        options = ('--source-invariants-from='+str(facts),)

    def one(item,resolved=None):
        index, entry = item
        obj = output/f'bound-{index}.o'
        pools = bind_pools or original_entries is not None
        emitted = output/f'emitted-{index}.o' if pools else obj
        ir = entry.get('load_ir') or entry.get('ir') or str(Path(entry['object']).parent/'load.bc')
        if resolved is None:
            resolved = bindings(ir, entry['program'], output/f'bindings-{index}') if callable(bindings) else bindings
        relocate(entry['object'], emitted, resolved, codegen=codegen, ir=ir,
                 pool_namespace=str(index) if pools else None,
                 source_invariants=source_invariants,
                 codegen_options=options,native_image=getattr(bindings,'image',None))
        result = dict(entry, object=str(obj.resolve()))
        if pools:
            from tools.aot.constant_pools import pool
            constants = output/f'constants-{index}.o'
            result.pop('constant_pool', None)
            if pool(emitted, obj, constants):
                result['constant_pool'] = str(constants)
        return result

    from tools.common import thread_map
    indexed=list(enumerate(entries,start=index_offset))
    from tools.aot.outputs import restore_retained,compress_retained
    groups={}
    for item in indexed:
        entry=item[1]
        ir=Path(entry.get('load_ir') or entry.get('ir') or Path(entry['object']).parent/'load.bc')
        groups.setdefault(ir,[]).append(item)
    def bind_group(item):
        ir,group=item;first=group[0][0]
        folder=output/('retained-ir-'+str(first))
        if retain_load_ir and not ir.exists():restore_retained([ir],folder/'restore',jobs=1)
        try:
            # Every root belongs to this same module and shares its globals.
            # Union the module's existing operation bindings, then emit one
            # object. Per-root copies would create separate mutable data maps.
            # The production census exports module-wide named metadata;
            # reading the same module again for each root changes no binding.
            resolved={}
            selected=group[:1]if isinstance(bindings,TargetBindings)else group
            for index,entry in selected:
                resolved.update(bindings(ir,entry['program'],output/f'bindings-{index}')if callable(bindings)else bindings)
            bound=one(group[0],resolved=resolved);result=[]
            for index,entry in group:
                row=dict(entry,object=bound['object'])
                if bind_pools or original_entries is not None:
                    row.pop('constant_pool',None)
                    if 'constant_pool'in bound:row['constant_pool']=bound['constant_pool']
                result.append((index,row))
            if retain_load_ir:
                objects=[path for path in (output/f'bound-{first}.o',output/f'emitted-{first}.o',output/f'constants-{first}.o')
                         if path.exists()and not path.is_symlink()]
                if objects:compress_retained(objects,folder/'objects',jobs=1,codec='gzip',level=1,keep_name=True)
            return result
        finally:
            if retain_load_ir and ir.exists():compress_retained([ir],folder/'retain',jobs=1)
    with thread_map(bind_group,list(groups.items()),jobs=jobs)as results:
        ordered={index:entry for group in results for index,entry in group}
    result=[ordered[index]for index,_ in indexed]
    (output/'entries.json').write_text(json.dumps(result, indent=2)+'\n')
    (output/'pools.json').write_text(json.dumps({entry['object']: entry['constant_pool']
        for entry in result if entry.get('constant_pool')}, indent=2)+'\n')
    prepare_image(result,output,frame_reader=frames,pack_objects=True,
                  native_image=getattr(bindings,'image',None))
    prepare_export(output, output/'export')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('entries', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--bindings',type=Path)
    target.add_argument('--target-image',type=Path,help='resolve retained symbolic operations against this image')
    parser.add_argument('--codegen', type=Path, required=True)
    parser.add_argument('--entry-object-root',type=Path,help='restored directory holding the existing entry objects')
    parser.add_argument('--load-ir',type=Path,help='retained single-module LLVM input, optionally gzip compressed')
    parser.add_argument('--bind-pools',action='store_true')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--original-entries', type=Path,
                        help='unmodified source entries supplying option B field paths')
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    entries=json.loads(args.entries.read_text())
    if args.dry_run:
        print(json.dumps(dict(entries=len(entries),target_image=str(args.target_image),
            bindings=str(args.bindings),output=str(args.output),load_ir=str(args.load_ir),
            source_compilation=False,component_codegen=True,image_build=False)))
        return
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=True)
    ir=args.load_ir
    if ir is not None and ir.suffix=='.gz':
        restored=output/'retained-load.ll'
        with gzip.open(ir,'rb')as source,restored.open('wb')as destination:
            shutil.copyfileobj(source,destination)
        ir=restored
    for entry in entries:
        if args.entry_object_root:entry['object']=str((args.entry_object_root/Path(entry['object']).name).resolve())
        if ir is not None:entry['load_ir']=str(ir.resolve())
    if args.target_image:
        bindings=TargetBindings(args.target_image,census=args.codegen.parent/'census-unit',
                                ids=args.codegen.parent/'koperation-ids')
    else:
        rows = list(csv.DictReader(args.bindings.open()))
        bindings = {int(row['old_id']): {key: int(value) for key, value in row.items()}
                    for row in rows}
    prepare(entries, bindings, output,
            codegen=args.codegen.resolve(), jobs=args.jobs,
            bind_pools=args.bind_pools,
            original_entries=json.loads(args.original_entries.read_text()) if args.original_entries else None)


if __name__ == '__main__':
    main()
