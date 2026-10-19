#!/usr/bin/env python3
"""Read-only CPU-mask forwarding versus separate native Linux affinity queries."""
import csv
import gzip
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tarfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=ROOT/'.build/u-const-forwarding-20261019'
RAW=ROOT/'results/u-const-forwarding-20261019'
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')


def main():
    spec=importlib.util.spec_from_file_location('alias_differential_guest',
        ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    guest=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guest)
    guest.BUILD=WORK/'differential'
    guest.RAW=RAW/'differential'
    guest.BUILD.mkdir(parents=True,exist_ok=True)
    guest.RAW.mkdir(parents=True,exist_ok=True)
    work=guest.BUILD
    run=guest.run
    run('program',['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',HERE/'program.c','-o',work/'program.bc'])
    (work/'native.def').write_text('NATIVE_FUNCTION(bpf_cpumask_weight, bpf_cpumask_weight, 0)\n')
    import os
    environment=dict(os.environ,EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux'),
                     EBPFOS_NATIVE_SET=str(work/'native.def'))
    run('types',['opt-18','-load-pass-plugin='+str(WORK/'types.so'),
        '-passes=ebpfos-native-set,ebpfos-btf-native-object-arguments,ebpfos-btf-object-types,verify',
        work/'program.bc','-o',work/'typed.bc'],env=environment)
    run('codegen',[ROOT/'.build/wk-whole-kernel/wk-open-image-20261019T033119Z/bpf-codegen',
        '-mtriple=bpf','-mcpu=v4','-filetype=obj',work/'typed.bc','-o',work/'program.o'])
    for arm in ['native','compiled']:
        run(arm+'-client',['clang++-18','-O2','-static','-I'+str(ROOT/'runtime/testing'),
            '-I'+str(ROOT/'kernel/tools/lib'),'-DEBPFOS_'+arm.upper()+'_FIXTURE',HERE/'client.cpp',
            *([Path('/workspaces/canonical/u-entry-spans-20261019/libbpf.a'),'-lelf','-lz','-lzstd']if arm=='compiled'else []),
            '-o',work/arm])
    records=[]
    for arm,image in [('native',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')),
                      ('compiled',IMAGE/'arch/x86/boot/bzImage')]:
        files=[(work/arm,'execute')]
        if arm=='compiled':files.append((work/'program.o','program.o'))
        retained=guest.RAW/'query-native-outputs.tar.gz'
        if arm=='native' and retained.exists():
            with tarfile.open(retained,'r:gz')as archive:
                output={item.name.removeprefix('./'):archive.extractfile(item).read()
                        for item in archive if item.isfile()}
        else:
            output=guest.guest('query-'+arm+'-sysfs',image,
                '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'+
                '/execute'+(' /program.o'if arm=='compiled'else '')+
                ' > /output/records.csv 2> /output/errors\necho $? > /output/rc',files)
        if output['rc'].strip()!=b'0':
            raise RuntimeError((arm,output['rc'],output.get('errors'),output.get('verifier.log',b'')[-3500:]))
        records.append(list(csv.DictReader(io.StringIO(output['records.csv'].decode()))))
    assert len(records[0])==len(records[1])==2048
    assert records[0]==records[1]
    with(HERE/'differential.csv').open('w',newline='')as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(['cases','record_bytes','source_queries','different_records','raw'])
        writer.writerow([2048,96,2048*11,0,str(guest.RAW.relative_to(ROOT))])
    result=dict(cases=2048,record_bytes=96,source_queries=2048*11,different_records=0)
    (guest.RAW/'summary.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()))
    print(json.dumps(result))


if __name__=='__main__':main()
