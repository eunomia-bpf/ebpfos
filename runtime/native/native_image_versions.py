"""Build resident same-source native versions with the stock Linux image link."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path

from runtime.link.pipeline import ROOT


def complete_contracts(base, source, work, out, run):
    """Carry completed source ABI prototypes onto identical native bodies."""
    import importlib.util
    import shlex
    flags=shlex.split(subprocess.check_output(
        ['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True))
    library=base/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    tool=work/'native-version-btf'
    run('contract-compiler',['clang++-18','-O1',*flags,'-std=c++17','-fexceptions',
        '-I'+str(source/'tools/lib'),ROOT/'tools/componentizer/native_set/native_version_btf.cpp',
        library,'-lelf','-lz','-lzstd','-o',tool])
    contracts=work/'native-versions.btf'
    run('source-contracts',[tool,work/'versions.bc',work/'image/vmlinux',
        out/'functions.tsv',contracts,out/'contract-copy.json'])
    image=work/'image'
    if json.loads((out/'contract-copy.json').read_text())['updated_functions']:
        image=work/'contract-image';image.mkdir()
        # Only BTF prototype references change. Native instructions, type IDs,
        # symbol addresses and the allocated BTF extent remain unchanged.
        run('contract-embed',['llvm-objcopy-18','--update-section','.BTF='+str(contracts),
                             work/'image/vmlinux',image/'vmlinux'])
        spec=importlib.util.spec_from_file_location('native_boot',ROOT/'tools/componentizer/native_set/relink_registered_image.py')
        boot=importlib.util.module_from_spec(spec);spec.loader.exec_module(boot)
        def saved(path):
            return shlex.split((base/path).read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#'))
        def package_run(label,command,**kwargs):
            return run('contract-'+label,command,cwd=image,**kwargs)
        boot.package_boot_image(base,source,image,package_run,saved,
                                lambda command:boot.configured_dependencies(command,base,source))
        records=image/'inlining';records.mkdir()
        for record in (work/'image/inlining').glob('*.yaml'):
            (records/record.name).symlink_to(record.resolve())
    names=work/'native-version-names'
    run('name-reader-compiler',['clang++-18','-O2','-I'+str(source/'tools/lib'),
        ROOT/'tools/componentizer/native_set/native_version_names.cpp',library,
        '-lelf','-lz','-lzstd','-o',names])
    run('name-readiness',[names,image/'vmlinux',out/'functions.tsv',
                          out/'functions-ready.tsv',out/'btf-names.csv'])
    return image


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['prepared', 'functions', 'base', 'pahole', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--resolve-weak',action='store_true',
                        help='Use stock whole-image symbol resolution for weak source bodies; check the final link again')
    args = parser.parse_args(arguments)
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
        for record in sorted((reserved[0].parents[1]/'inlining').glob('*.yaml')):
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
    image=complete_contracts(args.base.resolve(),source,work,out,run)
    (out/'ready.json').write_text(json.dumps(dict(image=str(image/'arch/x86/boot/bzImage'),
                                                versions=str(out/'functions-ready.tsv')))+'\n')


if __name__ == '__main__':
    main()
