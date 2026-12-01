"""Package existing images and installed userspace without compiling images."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tomllib

from tools.eval.workloads.applications import python_runtime_files, runtime_dependencies

ROOT = Path(__file__).resolve().parents[2]
PATHS = dict(native='native.bzImage', aot='aot.bzImage', rootfs='rootfs.tar.gz',
             catalog='catalog.json.gz', library='libcomponent.so', btf='native.btf',
             driver='driver', codegen='bpf-codegen', packager='native-component')


def members(directory):
    result = {}
    for path in sorted(directory.rglob('*')):
        if path.is_file() and path.name != 'manifest.json':
            result[str(path.relative_to(directory))] = dict(size=path.stat().st_size)
    return result


def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def rootfs(directory, sdk, paths=PATHS, *, revision=None, extra_files=None):
    """Prepare the userspace tar payload consumed by tools.kvm_guest.guest."""
    revision = revision or subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    fs = directory/'root'
    fs.mkdir(exist_ok=True)
    for name in ['dev','proc','sys','run','tmp','workspace','root','bin','usr/bin']:
        (fs/name).mkdir(parents=True, exist_ok=True)
    files = python_runtime_files()
    for name in ['busybox','clang-18','opt-18']:
        source = Path(shutil.which(name))
        files['bin/busybox' if name == 'busybox' else 'usr/bin/'+name] = source
    for name in ['driver','codegen','packager','library']:
        files['usr/share/ebpfos/'+paths[name]] = sdk/paths[name]
    files.update(runtime_dependencies(files, ()))
    files.update(extra_files or {})
    for name, source in files.items():
        target = Path(name)
        if target.is_absolute() or ".." in target.parts:
            raise ValueError("guest file path must stay relative to the rootfs")
        copy(source, fs/target)
    resource = Path(subprocess.check_output(['clang-18','-print-resource-dir'], text=True).strip())
    shutil.copytree(resource/'include', fs/str(resource).lstrip('/')/'include', dirs_exist_ok=True)
    # Package committed Python sources; concurrent working drafts stay outside.
    with subprocess.Popen(['git','archive',revision,'runtime','tools'], cwd=ROOT,
                          stdout=subprocess.PIPE) as source:
        with tarfile.open(fileobj=source.stdout, mode='r|') as archive:
            for member in archive:
                if not member.isfile() or not member.name.endswith('.py'):
                    continue
                target = fs/'usr/lib/ebpfos'/member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.extractfile(member).read())
        if source.wait():
            raise RuntimeError('could not read committed runtime sources')
    guest_sdk = fs/'usr/share/ebpfos'
    selected = {name:paths[name] for name in ['driver','codegen','packager','library','btf']}
    for name in selected:
        copy(sdk/paths[name], guest_sdk/paths[name])
    (guest_sdk/'manifest.json').write_text(json.dumps(dict(paths=selected,files=members(guest_sdk)),indent=2)+'\n')
    script = tomllib.loads(subprocess.check_output(['git','show',revision+':pyproject.toml'],cwd=ROOT,text=True))['project']['scripts']['ebpfos']
    module, function = script.split(':')
    (fs/'usr/bin/ebpfos').write_text('#!/usr/bin/python3.12\nfrom '+module+' import '+function+'\nraise SystemExit('+function+'())\n')
    (fs/'usr/bin/ebpfos').chmod(0o755)
    if not (fs/'usr/bin/python3').is_symlink():
        (fs/'usr/bin/python3').symlink_to('python3.12')
    target = sdk/paths['rootfs']
    with tarfile.open(target, 'w:gz', compresslevel=1) as archive:
        archive.add(fs, arcname='.')
    return target


def prepare_assets(tree, catalog, toolchain, sdk):
    sdk.mkdir(exist_ok=True)
    sources = dict(native=tree/'inputs/native.bzImage', aot=tree/'inputs/aot.bzImage',
                   catalog=catalog, library=toolchain/'libcomponent.so',
                   btf=tree/'inputs/native.btf', driver=tree/'compiler/driver',
                   codegen=tree/'compiler/bpf-codegen', packager=toolchain/'native-component')
    for name, source in sources.items():
        copy(source, sdk/PATHS[name])


def manifest(sdk, *, revision=None):
    data = dict(format=1, architecture='x86_64', rootfs_format='tar', paths=PATHS,
        kernel_source='c6426300d83284b1a41d6fc039ca20944912e017',
        source_revision=revision or subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        compiler=subprocess.check_output(['clang-18','--version'],text=True).splitlines()[0],
        files=members(sdk))
    (sdk/'manifest.json').write_text(json.dumps(data,indent=2)+'\n')
    return data


def build(args):
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.work.mkdir(exist_ok=True)
    sdk = args.work/'bundle'
    prepare_assets(args.tree, args.catalog, args.toolchain, sdk)
    revision = subprocess.check_output(['git','rev-parse',args.source_revision],cwd=ROOT,text=True).strip()
    extra = {k:Path(v) for k,v in json.loads(args.extra_files.read_text()).items()} if args.extra_files else None
    rootfs(args.work, sdk, revision=revision, extra_files=extra)
    if (ROOT/'LICENSE').is_file():
        copy(ROOT/'LICENSE', sdk/'LICENSE')
    data = manifest(sdk, revision=revision)
    with tarfile.open(args.out,'w:gz',compresslevel=1) as archive:
        for path in sorted(sdk.iterdir()):
            archive.add(path, arcname=path.name, recursive=False)
    print(json.dumps(dict(bundle=str(args.out),size=args.out.stat().st_size,
                          files=len(data['files']),image_builds=0)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--toolchain', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--extra-files', type=Path, help='additional installed application and component files')
    parser.add_argument('--source-revision', default='HEAD', help='committed Python source snapshot')
    build(parser.parse_args())


if __name__ == '__main__':
    main()
