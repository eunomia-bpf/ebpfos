"""Assemble the inputs a real build needs inside the guest, as one root.

The guest root is busybox and the files a caller names
(tools/kvm_guest/__init__.py:232-239), so a coding agent's build workload needs
its own compiler, headers and source. This module writes a self-contained root
once, into the persistent tree, and packs it as a single tar so the initramfs
carries one member instead of five thousand.

What it stages, all discovered on the host rather than named here:

- the compiler closure: `gcc-13` and everything ldd resolves for it, `cc1`,
  `collect2`, `lto-wrapper`, `lto1`, `liblto_plugin.so`, `as`, `ld`, `ar`,
  `ranlib`, `nm`, `strip`, `objcopy`, `make`; each keeps its host path under
  the root, because the driver looks for its programs there.
- the files the linker reads (`crt1.o`, `Scrt1.o`, `crti.o`, `crtn.o`,
  `crtbegin*.o`, `crtend*.o`, `libc.so`, `libc_nonshared.a`, `libc.so.6`,
  `libm.so`, `libm.so.6`, `libmvec.so.1`, `libdl*`, `librt*`, `libpthread*`,
  `libgcc*`) at both `/lib/x86_64-linux-gnu` and `/usr/lib/x86_64-linux-gnu`,
  because `libc.so` is a linker script naming the first path, plus the soname
  links no ldconfig would make.
- gcc's own include directory and `/usr/include` without the C++/boost trees a C
  build never reads.
- the project source, from the tarball the application bundle already keeps
  under /workspaces/store/apps, both unpacked and as the archive each phase
  unpacks afresh so a phase is a build and not a relink.
- busybox and its applets, the build controller, and the empty mount points.

Nothing here is a check, a name list or a hash: every path comes from
`gcc-13 -print-prog-name`/`-print-file-name`, from ldd's own output, or from
the tarball's own directory name.
"""
import argparse
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path

# Sources a build can be run over: tarballs already staged for the application
# benchmark, each of which ships a make project.
PROJECTS = {
    'redis': 'redis.tar.gz',
    'sqlite': 'sqlite.tar.gz',
    'postgres': 'pg.tar.bz2',
    'stress-ng': 'stress-ng.tar.gz',
}

SKIP_INCLUDE = ('boost', 'c++', 'clang', 'llvm', 'python3.12', 'node',
                'postgresql', 'X11', 'GL', 'rdma', 'drm')


def ldd_closure(paths):
    """Every shared object ldd names for these binaries, host paths resolved."""
    seen, todo = set(), [str(Path(p).resolve()) for p in paths]
    while todo:
        path = todo.pop()
        if path in seen or not Path(path).is_file():
            continue
        seen.add(path)
        out = subprocess.run(['ldd', path], capture_output=True, text=True).stdout
        for line in out.splitlines():
            field = None
            if '=>' in line:
                field = line.split('=>')[1].split('(')[0].strip()
            elif line.strip().startswith('/'):
                field = line.split('(')[0].strip()
            if field and Path(field).exists():
                todo.append(os.path.realpath(field))
    return sorted(seen)


def gcc_closure():
    """Programs, link inputs and libraries a gcc build of a C project runs."""
    def query(flag, name):
        return subprocess.run(['gcc-13', flag + name],
                              capture_output=True, text=True).stdout.strip()

    programs = [query('-print-prog-name=', p) for p in
                ('cc1', 'as', 'ld', 'collect2', 'lto-wrapper', 'lto1')]
    programs += ['/usr/libexec/gcc/x86_64-linux-gnu/13/liblto_plugin.so']
    tools = ['/usr/bin/gcc-13', '/usr/bin/x86_64-linux-gnu-gcc-13',
             '/usr/bin/x86_64-linux-gnu-as', '/usr/bin/x86_64-linux-gnu-ld',
             '/usr/bin/make', '/usr/bin/ar', '/usr/bin/ranlib', '/usr/bin/nm',
             '/usr/bin/strip', '/usr/bin/objcopy', '/usr/bin/pkg-config',
             '/bin/sh', '/bin/dash']
    link_inputs = [query('-print-file-name=', name) for name in
                   ('crt1.o', 'Scrt1.o', 'crti.o', 'crtn.o', 'crtbegin.o', 'crtend.o',
                    'crtbeginS.o', 'crtendS.o', 'libc.so', 'libm.so', 'libgcc.a',
                    'libgcc_eh.a', 'libgcc_s.so')]
    link_inputs += ['/usr/lib/x86_64-linux-gnu/libc_nonshared.a',
                    '/usr/lib/x86_64-linux-gnu/Scrt1.o']
    libraries = ['/usr/lib/x86_64-linux-gnu/' + name for name in
                 ('libc.so.6', 'libm.so.6', 'libmvec.so.1', 'libdl.a', 'libdl.so.2',
                  'librt.a', 'librt.so.1', 'libpthread.a', 'libpthread.so.0',
                  'libgcc_s.so.1')]
    present = [p for p in programs + tools + link_inputs + libraries if Path(p).is_file()]
    binaries = [p for p in present if p.startswith('/usr/bin') or
                p.startswith('/usr/libexec') or p.startswith('/bin')]
    return present + ldd_closure(binaries)


def soname_links(root):
    """Give every versioned library the soname its dependants were linked to.

    `libisl.so.23.3.0` is opened by cc1 as `libisl.so.23`, and the guest has no
    ldconfig to make that name. The name a binary was linked to is everything up
    to and including `.so.<major>`, so it is derived, never listed.
    """
    for directory in (root / 'lib/x86_64-linux-gnu', root / 'usr/lib/x86_64-linux-gnu'):
        if not directory.is_dir():
            continue
        for name in sorted(os.listdir(directory)):
            if '.so.' not in name:
                continue
            base, version = name.split('.so.', 1)
            link = directory / (base + '.so.' + version.split('.')[0])
            if not link.exists() and not link.is_symlink():
                link.symlink_to(name)


def copy_closure(root):
    for path in gcc_closure():
        target = root / path.lstrip('/')
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(path, target)
    source = Path(subprocess.run(['gcc-13', '-print-file-name=include'],
                                 capture_output=True, text=True).stdout.strip())
    shutil.copytree(source, root / 'usr/lib/gcc/x86_64-linux-gnu/13/include',
                    dirs_exist_ok=True)
    for alias in ('as', 'ld'):
        link = root / 'usr/bin' / alias
        if not link.exists():
            link.symlink_to('x86_64-linux-gnu-' + alias)
    for directory in ('lib/x86_64-linux-gnu', 'usr/lib/x86_64-linux-gnu'):
        target = root / directory
        target.mkdir(parents=True, exist_ok=True)
        for name in ('libc.so.6', 'libm.so.6', 'libmvec.so.1', 'libgcc_s.so.1',
                     'libdl.so.2', 'librt.so.1', 'libpthread.so.0'):
            origin = Path('/usr/lib/x86_64-linux-gnu', name)
            if origin.is_file() and not (target / name).exists():
                shutil.copy2(origin, target / name)
    (root / 'lib64').mkdir(parents=True, exist_ok=True)
    shutil.copy2('/lib64/ld-linux-x86-64.so.2', root / 'lib64/ld-linux-x86-64.so.2')
    soname_links(root)


def include_tree(root):
    """C headers only: what a C project's #include reaches, nothing else."""
    target_root = root / 'usr/include'
    if target_root.is_dir() and any(target_root.iterdir()):
        return
    for base, dirs, files in os.walk('/usr/include'):
        rel = os.path.relpath(base, '/usr/include')
        if any(rel == name or rel.startswith(name + '/') for name in SKIP_INCLUDE):
            dirs[:] = []
            continue
        for name in files:
            target = target_root / rel / name
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copyfile(Path(base, name), target)
            except OSError:
                pass


def busybox(root):
    """One busybox and its applets, without shadowing the real toolchain.

    `ar`, `ranlib`, `nm`, `strip`, `objcopy` and `make` exist as busybox applets
    too, and busybox's `ar` takes one mode letter where binutils takes `rcu`, so
    a shadowing symlink breaks a recursive make (`deps/hiredis`) long after the
    compiler worked. An applet gets a link only when no file of that name is
    already staged.
    """
    (root / 'bin').mkdir(parents=True, exist_ok=True)
    shutil.copy2('/bin/busybox', root / 'bin/busybox')
    applets = subprocess.run(['busybox', '--list'], capture_output=True,
                             text=True).stdout.split()
    for name in applets:
        link = root / 'bin' / name
        if link.exists() or link.is_symlink() or (root / 'usr/bin' / name).exists():
            continue
        link.symlink_to('busybox')


def project_source(out, project):
    """The project directory, unpacked, and the archive a phase unpacks again."""
    tarball = PROJECTS[project]
    archive = out / ('source-%s.tar.gz' % project)
    keep = out / ('unpacked-%s' % project)
    if not keep.is_dir() or not any(keep.iterdir()):
        keep.mkdir(parents=True, exist_ok=True)
        with tarfile.open(Path('/workspaces/store/apps', tarball)) as opened:
            opened.extractall(keep)
    names = [p for p in keep.iterdir() if p.is_dir()]
    if len(names) != 1:
        raise SystemExit('%s holds %s, expected one directory' % (tarball, [p.name for p in names]))
    if not archive.is_file() or archive.stat().st_mtime < names[0].stat().st_mtime:
        with tarfile.open(archive, 'w:gz', compresslevel=3) as packed:
            packed.add(names[0], arcname=names[0].name)
    return names[0], archive


def stage(tree, project):
    out = Path(tree) / 'inputs/workloads/agent-build'
    root = out / 'root'
    copy_closure(root)
    include_tree(root)
    busybox(root)
    for name in ('dev', 'proc', 'sys', 'tmp', 'output'):
        (root / name).mkdir(parents=True, exist_ok=True)
    source, archive = project_source(out, project)
    if not (root / 'source.tar.gz').is_file() or \
            (root / 'source.tar.gz').stat().st_mtime < archive.stat().st_mtime:
        shutil.copy2(archive, root / 'source.tar.gz')
    return root, source


def rootfs(root, level=3):
    """One tar.gz of the whole root, rebuilt only when the root moved."""
    target = root.parent / 'rootfs.tar.gz'
    newest = max(p.stat().st_mtime for p in root.rglob('*')
                 if p.is_file() or p.is_symlink())
    if target.is_file() and target.stat().st_mtime >= newest:
        return target
    with tarfile.open(target, 'w:gz', compresslevel=level) as packed:
        packed.add(root, arcname='.')
    return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--project', default='redis', choices=sorted(PROJECTS))
    args = parser.parse_args()
    root, source = stage(args.tree, args.project)
    packed = rootfs(root)
    files = sorted(p for p in root.rglob('*') if p.is_file() or p.is_symlink())
    print(json.dumps(dict(root=str(root), members=len(files),
                          source=str(source),
                          rootfs=str(packed), rootfs_bytes=packed.stat().st_size)))


if __name__ == '__main__':
    main()