#!/usr/bin/env python3
"""User-store effects at actual sys_enter, with separate native/BPF KVM guests."""
import argparse
import contextlib
import csv
import gzip
import importlib.util
import io
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
spec = importlib.util.spec_from_file_location('px3_guest', HERE / '../koperation-instructions/run.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)


def extract(out, error=''):
    fields = ['run','implementation','record','name','method','accepted','error','type','insns','jit_bytes',
              'processed','readable','status','changed','changed_mask','wrong','uncopied','calls',
              'context_measured','irq_disabled','interrupt','changed_state','resident_before','resident_after','cases','failures']
    with (out / 'measurements.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); writer.writeheader()
        for implementation in ('native', 'bpf'):
            console = out / implementation / 'linux-console.log.gz'
            if not console.exists(): continue
            text = gzip.decompress(console.read_bytes()).decode(errors='replace')
            for line in text.splitlines():
                if line.startswith('PX3_STORE_'):
                    values = dict(re.findall(r'(\w+)=([\w.-]+)', line)); values.pop('implementation', None)
                    if line.startswith('PX3_STORE_CASE '):
                        # These fields are only sampled by the native entry callback.
                        measured = implementation == 'native' and values['method'] == 'nofault'
                        values['context_measured'] = int(measured)
                        if not measured:
                            for field in ('irq_disabled', 'interrupt', 'changed_state'):
                                values[field] = ''
                    writer.writerow(dict(run=out.name, implementation=implementation,
                                         record=line.split()[0][len('PX3_STORE_'):].lower(), **values))
                elif line.startswith('PX3_EXIT='):
                    writer.writerow(dict(run=out.name, implementation=implementation, record='exit', status=line.split('=')[1]))
            archive = out / implementation / 'guest-logs.tar.gz'
            if implementation == 'bpf' and archive.exists():
                with tarfile.open(fileobj=io.BytesIO(gzip.decompress(archive.read_bytes()))) as logs:
                    for name in ('direct', 'component'):
                        try: log = logs.extractfile(name + '.log').read().decode()
                        except KeyError: continue
                        counts = re.findall(r'processed (\d+) insns', log)
                        if counts: writer.writerow(dict(run=out.name, implementation=implementation, record='verifier', name=name, processed=counts[-1]))
        if error: writer.writerow(dict(run=out.name, record='error', error=error))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    args = parser.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    commands, error = [], ''
    try:
        with tempfile.TemporaryDirectory(prefix='build-', dir=out) as scratch:
            work = Path(scratch); module = work / 'module'; module.mkdir()
            def run(argv):
                commands.append(list(map(str, argv))); (out / 'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
                result = subprocess.run(commands[-1], capture_output=True, timeout=150)
                with gzip.open(out / 'build.log.gz', 'ab') as f: f.write(result.stdout + result.stderr)
                result.check_returncode(); return result.stdout
            for name in ('probe.c','abi.h','Makefile'): shutil.copy2(HERE/name, module/name)
            run(['make','-s','-C',ROOT/'kernel','O='+str(args.kernel.resolve()),'M='+str(module),'-j2','modules'])
            files = {'probe.ko': module/'probe.ko'}
            common = ['clang-18','-O2','-g','-target','bpf','-mcpu=v3','-I/usr/include/x86_64-linux-gnu','-I'+str(ROOT/'kernel/tools/lib')]
            for name, defines in [('component',[]),('direct',['-DDIRECT'])]:
                obj = work/(name+'.o'); run(common + defines + ['-c',HERE / 'component.c','-o',obj]); files[name+'.o'] = obj
                ir = run(common + defines + ['-S','-emit-llvm',HERE / 'component.c','-o','-'])
                (out/(name+'.ll.gz')).write_bytes(gzip.compress(ir))
                dump = run(['llvm-objdump-18','-dr',obj]); (out/(name+'-disassembly.log.gz')).write_bytes(gzip.compress(dump))
            run(['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I'+str(ROOT/'kernel/tools/lib'),
                 '-I'+str(ROOT/'kernel/tools/include'),HERE / 'control.cpp',
                 '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'control'])
            files['control'] = work/'control'
            for argv in [['clang-18','--version'],['g++','--version'],['qemu-system-x86_64','--version']]: run(argv)
            dump = run(['llvm-objdump-18','-dr',module/'probe.o']); (out/'native-disassembly.log.gz').write_bytes(gzip.compress(dump))
            for name, path in files.items(): (out/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
            for implementation in ('native','bpf'):
                target = out/implementation; target.mkdir()
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        text = guest.linux_guest(target,args.kernel.resolve()/'arch/x86/boot/bzImage',files,
                                                '/bin/busybox dmesg -n 1\n/bin/busybox insmod /probe.ko && /control '+implementation+'\n'
                                                'run_status=$?\n/bin/busybox dmesg > /kernel.log\necho 0 > /proc/sys/kernel/printk\n'
                                                '/bin/busybox test "$run_status" -eq 0')
                finally:
                    summary = target/'linux-summary.txt'
                    if summary.exists():
                        summary.with_suffix('.txt.gz').write_bytes(gzip.compress(summary.read_bytes())); summary.unlink()
                print('\n'.join(line for line in text.splitlines() if line.startswith(('PX3_STORE_','PX3_EXIT='))))
                wanted = 21 if implementation == 'bpf' else 42
                if f'PX3_STORE_DONE implementation={implementation} cases={wanted} failures=0' not in text:
                    raise RuntimeError('user-store control did not complete')
            with tarfile.open(fileobj=io.BytesIO(gzip.decompress((out/'bpf/guest-logs.tar.gz').read_bytes()))) as logs:
                direct = logs.extractfile('direct.log').read().decode()
                if "invalid mem access 'scalar'" not in direct: raise RuntimeError('direct store rejection differs; inspect raw verifier log')
    except Exception as exc:
        error = str(exc); raise
    finally:
        extract(out,error)


if __name__ == '__main__': main()
