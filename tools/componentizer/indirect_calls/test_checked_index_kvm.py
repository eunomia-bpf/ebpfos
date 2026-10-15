#!/usr/bin/env python3
"""Replay the existing ramfs class driver with the product metadata index."""
import argparse
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import resource
import shutil
import subprocess


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--linear-source', type=Path, required=True)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    root = here.parents[2]
    fixture = root/'experiments/proto/btf-checked-file-dispatch'
    native = root/'.build/kvm-test-kernel-x86_64'
    out, work = args.out.resolve(), args.build.resolve()
    out.mkdir(exist_ok=False)
    work.mkdir(parents=True, exist_ok=False)

    def packed(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(gzip.compress(data))

    def command(label, argv):
        argv = list(map(str, argv))
        run = subprocess.run(argv, capture_output=True)
        packed(out/(label+'.log.gz'), json.dumps(dict(argv=argv, rc=run.returncode)).encode()+b'\n'+run.stdout+run.stderr)
        if run.returncode:
            raise RuntimeError(label + ': ' + run.stderr.decode(errors='replace')[-3000:])

    module = work/'module'
    module.mkdir()
    sources = {
        'probe.c': fixture/'probe.c', 'abi.h': fixture/'abi.h',
        'checked_dispatch.c': here/'checked_index_probe.inc',
        'linear.c': args.linear_source.resolve(),
        'index_guard.c': root/'kernel/kernel/ebpfos/checked_dispatch.c',
        'checked_dispatch_types.h': root/'kernel/kernel/ebpfos/checked_dispatch_types.h',
        'checked_dispatch_index.h': root/'kernel/kernel/ebpfos/checked_dispatch_index.h',
    }
    for name, source in sources.items():
        shutil.copyfile(source, module/name)
        packed(out/(name+'.gz'), source.read_bytes())
    (module/'Makefile').write_text('obj-m += probe.o\n')
    command('module-build', ['make', '-C', root/'kernel', 'O='+str(native), 'M='+str(module), 'modules', '-j2'])
    packed(out/'probe.ko.gz', (module/'probe.ko').read_bytes())
    command('caller-build', ['clang-18', '-target', 'bpf', '-O2', '-g', '-I', root/'kernel/tools/lib',
                            '-I', root/'kernel/tools/include/uapi', '-I', '/usr/include/x86_64-linux-gnu',
                            '-c', fixture/'caller.bpf.c', '-o', work/'caller.o'])
    command('control-build', ['clang++-18', '-O2', '-static', '-I', root/'kernel/tools/lib',
                             '-I', root/'kernel/tools/include', fixture/'control.cpp',
                             '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                             '-lelf', '-lz', '-lzstd', '-o', work/'control'])
    for name in ('caller.bpf.c', 'control.cpp'):
        packed(out/(name+'.gz'), (fixture/name).read_bytes())
    image = native/'arch/x86/boot/bzImage'
    packed(out/'context.json.gz', json.dumps(dict(image=str(image),
        image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
        scope='existing three ramfs callbacks; one module/caller/control across separate native/linear/indexed KVM',
        native_effects='historical image; explicit three-function ordinary C-ABI catalog; no declared-native effects set',
        compiler=subprocess.check_output(['clang-18', '--version'], text=True).splitlines()[0])).encode())
    transport = root/'experiments/proto/percpu-gs-origin/run.py'
    spec = importlib.util.spec_from_file_location('transport', transport)
    guest = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guest)
    packed(out/'transport.py.gz', transport.read_bytes())
    base = ['/bin/busybox mkdir /fixture', '/bin/busybox mount -t ramfs ramfs /fixture',
            '/bin/busybox touch /fixture/alpha /fixture/beta /fixture/gamma']
    keys = [('get_btf', 'bpf_get_btf_vmlinux'), ('name', 'btf_name_by_offset'), ('nr', 'btf_nr_types'),
            ('core', 'core_kernel_text'), ('symbol_lookup', 'kallsyms_lookup'), ('lookup_name', 'kallsyms_lookup_name')]
    for key, symbol in keys:
        base.append(key+'_address=$(/bin/busybox awk \'$3=="'+symbol+'"{print "0x"$1}\' /proc/kallsyms)')
    for label in ('native', 'linear', 'indexed'):
        load = '/bin/busybox insmod /probe.ko indexed='+str(int(label == 'indexed'))+' '
        load += ' '.join(key+'_address="$'+key+'_address"' for key, _ in keys)+' > /output/module.log 2>&1'
        commands = base+[load, 'echo $? > /output/module.rc',
            '/control '+('native' if label == 'native' else 'compiled')+' > /output/cases.csv 2> /output/control.log',
            'echo $? > /output/control.rc']
        guest.guest(out, work, image, {'control':work/'control', 'caller.o':work/'caller.o',
                    'probe.ko':module/'probe.ko'}, '\n'.join(commands), label)
        for name in ('module', 'control'):
            assert gzip.decompress((out/label/(name+'.rc.gz')).read_bytes()).strip() == b'0', label+' '+name
        print(label+' KVM complete', flush=True)


if __name__ == '__main__':
    main()
