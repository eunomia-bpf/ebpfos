"""Build resident same-source native versions with the stock Linux image link."""
import argparse
import gzip
import json
import subprocess
import shutil
from pathlib import Path

from runtime.link.pipeline import ROOT


def include_resident_entries(base, source, image, manifest, work, out, run,
                             *, inlining_records=None, body_object=None):
    """Bind provider entries too, using aliases after their reserved NOPs."""
    import shlex
    flags=shlex.split(subprocess.check_output(
        ['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True))
    tool=work/'native-entry-bodies'
    run('body-compiler',['clang++-18','-O1',*flags,'-std=c++17','-fexceptions',
        '-I'+str(source/'tools/lib'),ROOT/'tools/componentizer/native_set/native_entry_bodies.cpp',
        base/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',tool])
    contracts=work/'entry-bodies.btf';aliases=out/'body-aliases.tsv';expanded=out/'functions-ready.tsv'
    # The source manifest can itself be the usual readiness destination.
    original=work/'body-source-functions.tsv';shutil.copyfile(manifest,original)
    run('body-prepare',[tool,image/'vmlinux.o',image/'vmlinux',original,contracts,
                        aliases,expanded,out/'body-entries.json'])
    native=work/'entry-bodies.o';shutil.copyfile(body_object or image/'vmlinux.o',native)
    rows=[line.split() for line in aliases.read_text().splitlines()]
    for start in ([] if body_object else range(0,len(rows),1024)):
        command=['llvm-objcopy-18']
        for name,section,offset,provider in rows[start:start+1024]:
            command+=['--add-symbol',name+'='+section+':'+offset+',global,function']
        temporary=work/'entry-bodies-next.o'
        run('body-symbols-'+str(start//1024),[*command,native,temporary])
        temporary.replace(native)
    run('body-object-check',[tool,'--check-object',image/'vmlinux.o',native,
                             out/'body-machine-object.json'])
    final=work/'body-image'
    command=['python3',ROOT/'tools/componentizer/native_set/relink_registered_image.py',
        '--base',base,'--source',source,'--native-set',image/'native-list/linux/ebpfos_native_set.def',
        '--machine-object',native,'--btf-source',contracts,'--no-typed-globals',
        '--output',final,'--raw',out/'body-image']
    records=inlining_records if inlining_records is not None else sorted((image/'inlining').rglob('*.yaml'))
    for record in records:command+=['--inlining-record',record]
    run('body-relink',command)
    run('body-final-check',[tool,'--check',final/'vmlinux',aliases,expanded,out/'body-final.json'])
    return final


def complete_contracts(base, source, work, out, run, *, table_ir=None,
                       native_image=None, native_ir=None):
    """Carry completed source ABI prototypes onto identical native bodies."""
    import importlib.util
    import shlex
    flags=shlex.split(subprocess.check_output(
        ['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True))
    native_image=native_image or work/'image'
    native_ir=native_ir or work/'versions.bc'
    library=base/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    btf_input=native_image/'vmlinux';appended=0
    if table_ir:
        table_tool=work/'complete-table-entry-types'
        run('table-type-compiler',['clang++-18','-O1',*flags,'-std=c++17','-fexceptions',
            '-I'+str(source/'tools/lib'),ROOT/'tools/componentizer/native_set/complete_table_entry_types.cpp',
            library,'-lelf','-lz','-lzstd','-o',table_tool])
        btf_input=work/'native-table-types.btf'
        run('table-types',[table_tool,table_ir,native_image/'vmlinux',btf_input,out/'table-types.json'])
        appended=json.loads((out/'table-types.json').read_text())['added']
    tool=work/'native-version-btf'
    run('contract-compiler',['clang++-18','-O1',*flags,'-std=c++17','-fexceptions',
        '-I'+str(source/'tools/lib'),ROOT/'tools/componentizer/native_set/native_version_btf.cpp',
        library,'-lelf','-lz','-lzstd','-o',tool])
    contracts=work/'native-versions.btf'
    run('source-contracts',[tool,native_ir,btf_input,
        out/'functions.tsv',contracts,out/'contract-copy.json'])
    image=native_image
    if appended:
        # Growing an allocated BTF section requires the stock final link.
        # Reuse the unchanged native aggregate, including all its relocations.
        image=work/'contract-image'
        command=['python3',ROOT/'tools/componentizer/native_set/relink_registered_image.py',
            '--base',base,'--source',source,'--native-set',native_image/'native-list/linux/ebpfos_native_set.def',
            '--machine-object',native_image/'vmlinux.o','--btf-source',contracts,'--no-typed-globals',
            '--output',image,'--raw',out/'contract-image']
        for record in sorted((native_image/'inlining').glob('*.yaml')):command+=['--inlining-record',record]
        run('contract-relink',command)
        import hashlib
        original=(native_image/'vmlinux.o').read_bytes();linked=(image/'vmlinux.o').read_bytes()
        (out/'machine-object.json').write_text(json.dumps(dict(same_machine_object=original==linked,
            bytes=len(original),sha256=hashlib.sha256(original).hexdigest(),
            scope='unchanged native aggregate; final symbol relocations may differ'))+'\n')
    elif json.loads((out/'contract-copy.json').read_text())['updated_functions']:
        image=work/'contract-image';image.mkdir()
        # Only BTF prototype references change. Native instructions, type IDs,
        # symbol addresses and the allocated BTF extent remain unchanged.
        run('contract-embed',['llvm-objcopy-18','--update-section','.BTF='+str(contracts),
                             native_image/'vmlinux',image/'vmlinux'])
        spec=importlib.util.spec_from_file_location('native_boot',ROOT/'tools/componentizer/native_set/relink_registered_image.py')
        boot=importlib.util.module_from_spec(spec);spec.loader.exec_module(boot)
        def saved(path):
            return shlex.split((base/path).read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#'))
        def package_run(label,command,**kwargs):
            return run('contract-'+label,command,cwd=image,**kwargs)
        boot.package_boot_image(base,source,image,package_run,saved,
                                lambda command:boot.configured_dependencies(command,base,source))
        records=image/'inlining';records.mkdir()
        for record in (native_image/'inlining').glob('*.yaml'):
            (records/record.name).symlink_to(record.resolve())
    names=work/'native-version-names'
    run('name-reader-compiler',['clang++-18','-O2','-I'+str(source/'tools/lib'),
        ROOT/'tools/componentizer/native_set/native_version_names.cpp',library,
        '-lelf','-lz','-lzstd','-o',names])
    run('name-readiness',[names,image/'vmlinux',out/'functions.tsv',
                          out/'functions-ready.tsv',out/'btf-names.csv'])
    return image


def complete(arguments=None):
    """Complete types through existing declarations, keeping native code fixed."""
    parser=argparse.ArgumentParser(description=complete.__doc__)
    for name in ['base','source','native-image','manifest','work','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ['native-ir','table-ir']:
        parser.add_argument('--'+name,type=Path)
    parser.add_argument('--include-resident-entries',action='store_true')
    parser.add_argument('--inlining-record',type=Path,action='append')
    parser.add_argument('--body-object',type=Path,help='Resume from an existing aggregate with body symbols; code/data and final aliases are rechecked')
    args=parser.parse_args(arguments);work=args.work.resolve();out=args.out.resolve()
    if bool(args.native_ir)!=bool(args.table_ir):parser.error('--native-ir and --table-ir are required together')
    if not args.native_ir and not args.include_resident_entries:
        parser.error('supply the source IR inputs or --include-resident-entries')
    if args.body_object and not args.include_resident_entries:parser.error('--body-object requires --include-resident-entries')
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    manifest=args.manifest.resolve();shutil.copyfile(manifest,out/'functions.tsv')
    for name in ['versions.json','final-link-resolution.json']:
        if (manifest.parent/name).is_file():shutil.copyfile(manifest.parent/name,out/name)
    def run(label,command,**kwargs):
        command=list(map(str,command));data=kwargs.pop('data',None)
        result=subprocess.run(command,input=data,capture_output=True,cwd=kwargs.pop('cwd',ROOT),**kwargs)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
        print(label,result.returncode,flush=True)
        if result.returncode:raise RuntimeError(label+': '+result.stderr.decode(errors='replace')[-2500:])
        return result.stdout
    image=args.native_image.resolve()
    if args.native_ir:
        image=complete_contracts(args.base.resolve(),args.source.resolve(),work,out,run,
            table_ir=args.table_ir.resolve(),native_image=image,native_ir=args.native_ir.resolve())
    if args.include_resident_entries:
        image=include_resident_entries(args.base.resolve(),args.source.resolve(),image,
            out/'functions-ready.tsv' if args.native_ir else manifest,work,out,run,
            inlining_records=args.inlining_record,
            body_object=args.body_object.resolve()if args.body_object else None)
    (out/'ready.json').write_text(json.dumps(dict(image=str(image/'arch/x86/boot/bzImage'),
        versions=str(out/'functions-ready.tsv')))+'\n')


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['prepared', 'functions', 'base', 'pahole', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--resolve-weak',action='store_true',
                        help='Use stock whole-image symbol resolution for weak source bodies; check the final link again')
    parser.add_argument('--table-contracts',action='store_true',
                        help='Complete source types from actual kernel tables using the full source link retained by --resolve-weak')
    parser.add_argument('--include-resident-entries',action='store_true')
    args = parser.parse_args(arguments)
    if args.table_contracts and not args.resolve_weak:
        parser.error('--table-contracts requires the full source IR from --resolve-weak')
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    prepared = args.prepared.resolve()
    context = json.loads(gzip.decompress((prepared/'source-context.json.gz').read_bytes()))

    def run(label, command, **kwargs):
        command = list(map(str, command))
        data=kwargs.pop('data',None)
        cwd=kwargs.pop('cwd',ROOT)
        result = subprocess.run(command, capture_output=True, cwd=cwd,input=data,**kwargs)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(
            json.dumps(dict(argv=command, rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
        print(label, result.returncode, flush=True)
        if result.returncode:
            raise RuntimeError(label+': '+result.stderr.decode(errors='replace')[-2500:])
        return result.stdout

    import shlex
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    tool = work/'native-image-versions'
    run('compiler', ['clang++-18', '-O1', *flags, '-std=c++17', '-fexceptions',
                     ROOT/'tools/componentizer/native_set/native_image_versions.cpp', '-o', tool])
    members = run('archive-members', ['llvm-ar-18', 't', context['archive']]).decode().splitlines()
    reserved = [Path(member) for member in members if Path(member).name == 'reserved.bc']
    if len(reserved) != 1:
        raise ValueError('prepared image needs its one source reservation module')
    def image_command(archive,image,raw):
        command=['python3',ROOT/'tools/componentizer/native_set/relink_registered_image.py',
            '--base',args.base.resolve(),'--source',context.get('source',reserved[0].parents[1]/'source'),
            '--archive',archive,'--initcall-archive',context['initcall_archive'],
            '--native-set',context['native_set'],'--typed-globals',
            '--output',image,'--raw',raw,'--pahole',args.pahole.resolve()]
        for replacement in context['replacements']:command+=['--replacement',replacement]
        for extra in context['extra_objects']:command+=['--extra-object',extra]
        records = (map(Path, context['inlining_records']) if 'inlining_records' in context else
                   (reserved[0].parents[1]/'inlining').rglob('*.yaml'))
        for record in sorted(records):
            command+=['--inlining-record',record]
        return command
    resolution=[]
    if args.resolve_weak:
        probe=work/'source-link'
        run('link-resolution',image_command(context['archive'],probe,out/'source-link')+['--resolution-only'])
        resolution=['--resolution',probe/'resolved.bc.resolution.txt']
    versioned = work/'versions.bc'
    run('versions', [tool, reserved[0], args.functions.resolve(), versioned,
                     out/'functions.tsv', out/'versions.json',*resolution])
    archive = work/'native.a'
    archive.unlink(missing_ok=True)
    run('archive', ['llvm-ar-18', 'cDPrST', archive,
                    *[versioned if Path(member) == reserved[0] else member for member in members]])
    command=image_command(archive,work/'image',out/'image')
    if args.resolve_weak:command+=['--save-link-resolution']
    run('image', command)
    if args.resolve_weak:
        run('check-link-resolution',[tool,'--check-resolution',versioned,out/'functions.tsv',
            work/'image/vmlinux.o.resolution.txt',out/'final-link-resolution.json'])
    source=Path(context['source']) if 'source' in context else reserved[0].parents[1]/'source'
    image=complete_contracts(args.base.resolve(),source,work,out,run,
        table_ir=work/'source-link/resolved.bc' if args.table_contracts else None)
    if args.include_resident_entries:
        image=include_resident_entries(args.base.resolve(),source,image,
            out/'functions-ready.tsv',work,out,run)
    (out/'ready.json').write_text(json.dumps(dict(image=str(image/'arch/x86/boot/bzImage'),
                                                versions=str(out/'functions-ready.tsv')))+'\n')


if __name__ == '__main__':
    main()
