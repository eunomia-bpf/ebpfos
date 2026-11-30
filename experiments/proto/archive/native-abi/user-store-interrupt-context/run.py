#!/usr/bin/env python3
"""User-store context limits at native task and hard-timer entries in separate KVM guests."""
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
    fields = ['run','implementation','record','method','name','sample','kind','accepted','error','type','insns','jit_bytes',
              'processed','status','wanted','changed','expected_changed','changed_mask','wrong','errors','calls',
              'program_calls','cpu','timeout','irq_disabled','interrupt','hard','has_mm','same_task','changed_state',
              'pagefault_before','pagefault_after','rcu_before','rcu_after','preempt_before','preempt_after',
              'cases','hard_calls','failures']
    with (out / 'measurements.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); writer.writeheader()
        for implementation in ('native', 'bpf'):
            console = out / implementation / 'linux-console.log.gz'
            if not console.exists(): continue
            text = gzip.decompress(console.read_bytes()).decode(errors='replace')
            for line in text.splitlines():
                if line.startswith('PX3_UCTX_'):
                    values = dict(re.findall(r'(\w+)=([\w.-]+)', line)); values.pop('implementation', None)
                    writer.writerow(dict(run=out.name, implementation=implementation,
                                         record=line.split()[0][len('PX3_UCTX_'):].lower(), **values))
                elif line.startswith('PX3_EXIT='):
                    writer.writerow(dict(run=out.name, implementation=implementation, record='exit', status=line.split('=')[1]))
            archive = out / implementation / 'guest-logs.tar.gz'
            if implementation == 'bpf' and archive.exists():
                with tarfile.open(fileobj=io.BytesIO(gzip.decompress(archive.read_bytes()))) as logs:
                    for name in ('component',):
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
            for name in ('probe.c','abi.h','px3_trace.h','Makefile'): shutil.copy2(HERE/name, module/name)
            run(['make','-s','-C',ROOT/'kernel','O='+str(args.kernel.resolve()),'M='+str(module),'-j2','modules'])
            files = {'probe.ko': module/'probe.ko'}
            (out/'probe.ko.gz').write_bytes(gzip.compress((module/'probe.ko').read_bytes()))
            common = ['clang-18','-O2','-g','-target','bpf','-mcpu=v3','-I/usr/include/x86_64-linux-gnu','-I'+str(ROOT/'kernel/tools/lib')]
            for name, defines in [('component',[])]:
                obj = work/(name+'.o'); run(common + defines + ['-c',HERE / 'component.c','-o',obj]); files[name+'.o'] = obj
                (out/(name+'.o.gz')).write_bytes(gzip.compress(obj.read_bytes()))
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
                print('\n'.join(line for line in text.splitlines() if line.startswith(('PX3_UCTX_ADMISSION','PX3_UCTX_PROGRAM','PX3_UCTX_DONE','PX3_EXIT='))))
                wanted = 288
                if f'PX3_UCTX_DONE implementation={implementation} cases={wanted} hard_calls=96 failures=0' not in text:
                    raise RuntimeError('user-store context control did not complete')
    except Exception as exc:
        error = str(exc); raise
    finally:
        extract(out,error)


if __name__ == '__main__': main()
