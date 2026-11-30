#!/usr/bin/env python3
"""Saved task-register typing at real sys_enter, in separate native/BPF KVM guests."""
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
    fields = ['run','implementation','record','name','accepted','error','type','insns','jit_bytes','processed','public_probe_loads','public_normal_loads','jit_bounds_checks',
              'sample','calls','argument_errors','return_errors','metadata_errors','result_errors','same_frame',
              'orig_ax','ax','ip','sp','flags','expected_ip','expected_sp','expected_flags','cs','ss',
              'arg0','arg1','arg2','arg3','arg4','arg5','cases','failures','status']
    with (out / 'measurements.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); writer.writeheader()
        for implementation in ('native', 'bpf'):
            console = out / implementation / 'linux-console.log.gz'
            if not console.exists(): continue
            text = gzip.decompress(console.read_bytes()).decode(errors='replace')
            for line in text.splitlines():
                if line.startswith('PX3_REG_'):
                    values = dict(re.findall(r'(\w+)=([\w.-]+)', line)); values.pop('implementation', None)
                    if line.startswith('PX3_REG_TEXT '):
                        values['public_probe_loads'] = values.pop('probe_loads')
                        values['public_normal_loads'] = values.pop('normal_loads')
                    writer.writerow(dict(run=out.name, implementation=implementation,
                                         record=line.split()[0][len('PX3_REG_'):].lower(), **values))
                elif line.startswith('PX3_EXIT='):
                    writer.writerow(dict(run=out.name, implementation=implementation, record='exit', status=line.split('=')[1]))
            archive = out / implementation / 'guest-logs.tar.gz'
            if implementation == 'bpf' and archive.exists():
                with tarfile.open(fileobj=io.BytesIO(gzip.decompress(archive.read_bytes()))) as logs:
                    for name in ('raw_cast','scalar_task','write_reg','typed_task','btf'):
                        try: log = logs.extractfile(name + '.log').read().decode()
                        except KeyError: continue
                        counts = re.findall(r'processed (\d+) insns', log)
                        if counts: writer.writerow(dict(run=out.name, implementation=implementation, record='verifier', name=name, processed=counts[-1]))
        for name in ('typed_task','btf'):
            dump = out/'bpf'/(name+'-jit-disassembly.log.gz')
            if dump.exists():
                text = gzip.decompress(dump.read_bytes()).decode()
                # These small bodies have no other JA branch: compare each with
                # the image's x86 PROBE_MEM sequence when interpreting the count.
                count = len(re.findall(r'\bja\s', text))
                writer.writerow(dict(run=out.name, implementation='bpf', record='jit_bounds', name=name, jit_bounds_checks=count))
        if error: writer.writerow(dict(run=out.name, record='error', error=error))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    parser.add_argument('--dump-only', action='store_true')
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
            for name, defines in [('typed_task',[]),('btf',['-DBTF_ENTRY']),('raw_cast',['-DRAW_CAST']),
                                  ('scalar_task',['-DSCALAR_TASK']),('write_reg',['-DWRITE_REG'])]:
                obj = work/(name+'.o'); run(common + defines + ['-c',HERE / 'component.c','-o',obj]); files[name+'.o'] = obj
                ir = run(common + defines + ['-S','-emit-llvm',HERE / 'component.c','-o','-'])
                (out/(name+'.ll.gz')).write_bytes(gzip.compress(ir))
                dump = run(['llvm-objdump-18','-dr',obj]); (out/(name+'-disassembly.log.gz')).write_bytes(gzip.compress(dump))
            run(['clang++-18','-O2','-mno-red-zone','-Wall','-Wextra','-Werror','-static','-I'+str(ROOT/'kernel/tools/lib'),
                 '-I'+str(ROOT/'kernel/tools/include'),HERE / 'control.cpp',
                 '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'control'])
            files['control'] = work/'control'
            for argv in [['clang-18','--version'],['g++','--version'],['qemu-system-x86_64','--version']]: run(argv)
            dump = run(['llvm-objdump-18','-dr',module/'probe.o']); (out/'native-disassembly.log.gz').write_bytes(gzip.compress(dump))
            for name, path in files.items(): (out/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
            for implementation in (('bpf',) if args.dump_only else ('native','bpf')):
                target = out/implementation; target.mkdir()
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        text = guest.linux_guest(target,args.kernel.resolve()/'arch/x86/boot/bzImage',files,
                                                '/bin/busybox dmesg -n 1\n/bin/busybox insmod /probe.ko && /control '+implementation+(' dump' if args.dump_only else '')+'\n'
                                                'run_status=$?\n/bin/busybox dmesg > /kernel.log\necho 0 > /proc/sys/kernel/printk\n'
                                                '/bin/busybox test "$run_status" -eq 0')
                finally:
                    summary = target/'linux-summary.txt'
                    if summary.exists():
                        summary.with_suffix('.txt.gz').write_bytes(gzip.compress(summary.read_bytes())); summary.unlink()
                print('\n'.join(line for line in text.splitlines() if line.startswith(('PX3_REG_ADMISSION','PX3_REG_PROGRAM','PX3_REG_TEXT','PX3_REG_DONE','PX3_EXIT='))))
                wanted = 0 if args.dump_only else 128 if implementation == 'bpf' else 64
                if f'PX3_REG_DONE implementation={implementation} cases={wanted} failures=0' not in text:
                    raise RuntimeError('task-register control did not complete')
            if args.dump_only:
                target = out/'bpf'
                with tarfile.open(fileobj=io.BytesIO(gzip.decompress((target/'guest-logs.tar.gz').read_bytes()))) as logs:
                    for name in ('typed_task','btf'):
                        for kind in ('xlated','jit'):
                            data = bytes.fromhex(logs.extractfile(name+'-'+kind+'.log').read().decode())
                            (target/(name+'-'+kind+'.bin.gz')).write_bytes(gzip.compress(data))
                            if kind == 'jit':
                                (work/'jit.bin').write_bytes(data)
                                run(['llvm-objcopy-18','-I','binary','-O','elf64-x86-64',
                                     '--rename-section','.data=.text,alloc,load,readonly,code',work/'jit.bin',work/'jit.elf'])
                                dump = run(['llvm-objdump-18','-d',work/'jit.elf'])
                                (target/(name+'-jit-disassembly.log.gz')).write_bytes(gzip.compress(dump))
    except Exception as exc:
        error = str(exc); raise
    finally:
        extract(out,error)


if __name__ == '__main__': main()
