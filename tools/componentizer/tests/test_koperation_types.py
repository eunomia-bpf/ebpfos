#!/usr/bin/env python3
"""Exercise native KOperation result metadata through LLVM and libbpf APIs."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import tempfile
from test_elf_types import sections

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
struct child { unsigned long value, next_value; struct child *next; };
struct root { unsigned long pad; struct child *child; };
struct root *pointer_result(void) { return (void *)0; }
struct root *pointer_with_argument(unsigned long address) { return (void *)address; }
struct root *bpf_ebpfos_kop_current_task(void) { return (void *)0; }
unsigned long scalar_result(void) { return 0; }
void *opaque_result(void) { return (void *)0; }
struct root __attribute__((btf_type_tag("special"))) *tagged_result(void) { return (void *)0; }
unsigned long native_read(struct root *value) { return value->child->value; }
unsigned long native_read_child(struct child *value) { return value->value; }
struct root *current_task;
unsigned long scalar_storage;
struct root __attribute__((btf_type_tag("special"))) *tagged_root;
void *opaque_storage;
'''
def run(*args, **kwargs):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, **kwargs)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result

def executable(path):
    return {name:data for name,(header,data) in sections(path.read_bytes())[1].items() if header[2] & 4}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='koperation-types-') as tmp:
        out=Path(tmp)
        (out/'native.c').write_text(SOURCE)
        run('clang','-target','bpf','-O1','-g','-c',out/'native.c','-o',out/'native.o')
        flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','irreader','bitwriter').stdout.split()
        lib=ROOT/'.build/libbpf-syscall-probe/build'
        run('clang++',ROOT/'tools/componentizer/tests/test_koperation_types.cpp',
            '-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),
            '-o',out/'inspect',*flags)
        run(out/'inspect','make',out/'native.o','unused',out/'input.bc')
        env={**os.environ,'EBPFOS_TYPE_BTF':str(out/'native.o')}
        for before,after in [('input','typed'),('typed','twice')]:
            report=json.loads(run('opt','-load-pass-plugin='+str(args.plugin.resolve()),
                '-passes=ebpfos-btf-types,verify',out/(before+'.bc'),'-o',out/(after+'.bc'),env=env).stdout)
            assert report['koperation_pointer_results']==3,report
            print(run(out/'inspect','typed',out/'native.o',out/(after+'.bc'),'unused').stdout.strip())
            print(json.dumps(report,sort_keys=True))
        for name in ['input','typed','twice']:
            run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/(name+'.bc'),'-o',out/(name+'.o'))
        assert executable(out/'input.o')==executable(out/'typed.o')==executable(out/'twice.o')
        print('KOperation source type recovery: executable bytes preserved and metadata idempotent; host only.')

if __name__=='__main__':
    main()
