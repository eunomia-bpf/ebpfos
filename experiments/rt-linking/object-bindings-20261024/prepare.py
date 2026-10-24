#!/usr/bin/env python3
"""Freeze the landed kernel plus scoped object-binding changes and boot image."""
import argparse
import gzip
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--resume', action='store_true')
    p.add_argument('--source-run', type=Path, help='Restore scoped source snapshots from a retained build result')
    a = p.parse_args();w = a.work.resolve();r = a.out.resolve()
    w.mkdir(parents=True, exist_ok=True);r.mkdir(parents=True, exist_ok=True)
    def run(label, command, **kw):
        q = subprocess.run(list(map(str, command)), capture_output=True, **kw)
        (r / (label + '.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str, command)), rc=q.returncode)).encode() + b'\n' + q.stdout + q.stderr))
        print(label, q.returncode, flush=True)
        q.check_returncode();return q.stdout
    source = w/'source';build = w/'build';build.mkdir(exist_ok=True)
    pin = (HERE/'kernel-base.txt').read_text().strip()
    if not a.resume:
        source.mkdir()
        with subprocess.Popen(['git','-C',str(ROOT/'kernel'),'archive',pin], stdout=subprocess.PIPE) as archive:
            subprocess.run(['tar','-x','-C',str(source)],stdin=archive.stdout,check=True)
            archive.stdout.close();assert archive.wait() == 0
    paths = (HERE/'kernel-paths.txt').read_text().splitlines()
    for path in paths:
        content = (gzip.decompress((a.source_run/(path.replace('/', '-')+'.gz')).read_bytes())
                   if a.source_run else (ROOT/'kernel'/path).read_bytes())
        if not (source/path).exists() or (source/path).read_bytes() != content:
            (source/path).write_bytes(content)
        (r/(path.replace('/','-')+'.gz')).write_bytes(gzip.compress((source/path).read_bytes()))
    for name, destination in [('control.c', 'object_test.c'), ('control.h', 'object_control.h')]:
        content = (gzip.decompress((a.source_run/(name+'.gz')).read_bytes()) if a.source_run else (HERE/name).read_bytes())
        target = source/'kernel/ebpfos'/destination
        if not target.exists() or target.read_bytes() != content:target.write_bytes(content)
    with (source/'kernel/ebpfos/Makefile').open('a') as f:f.write('\nobj-y += object_test.o\n')
    # A small diagnostic image does not advertise unrelated native registrations.
    (source/'include/linux/ebpfos_native_set.def').write_text('/* No compiled-to-BPF native imports in this native object test. */\n')
    run('configure',['make','-s','-C',source,'O='+str(build),'allnoconfig'],env=dict(os.environ,KCONFIG_ALLCONFIG=str(HERE/'min.config')))
    run('build',['make','-s','-C',source,'O='+str(build),'-j4','bzImage'])
    for path,name in [(build/'.config','kernel.config'),(build/'arch/x86/boot/bzImage','kernel-image')]:
        (r/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    (r/'symbols.gz').write_bytes(gzip.compress(run('nm',['nm','-S','--size-sort',build/'vmlinux'])))
    for name in ['prepare.py','control.c','control.h','min.config','kernel-base.txt','kernel-paths.txt']:
        (r/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
    print(build/'arch/x86/boot/bzImage',flush=True)

if __name__ == '__main__':main()
