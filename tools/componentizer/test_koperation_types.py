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

ROOT = Path(__file__).resolve().parents[2]
SOURCE = r'''
struct child { unsigned long value, next_value; struct child *next; };
struct root { unsigned long pad; struct child *child; };
struct root *pointer_result(void) { return (void *)0; }
struct root *pointer_with_argument(unsigned long address) { return (void *)address; }
struct root *bpf_ebpfos_kop_current_task(void) { return (void *)0; }
unsigned long scalar_result(void) { return 0; }
void *opaque_result(void) { return (void *)0; }
struct root __attribute__((btf_type_tag("special"))) *tagged_result(void) { return (void *)0; }
void *bpf_rdonly_cast(const void *value, unsigned type) { return (void *)value; }
unsigned long native_read(struct root *value) { return value->child->value; }
unsigned long native_read_child(struct child *value) { return value->value; }
struct root *current_task;
unsigned long scalar_storage;
struct root __attribute__((btf_type_tag("special"))) *tagged_root;
void *opaque_storage;
'''
EMITTER_SOURCE = r'''
struct child { unsigned long value; };
struct root { unsigned long pad; struct child *child; };
extern struct root *current_task;
unsigned long from_current(void) {
  unsigned long value;
  asm("movq %%gs:%a1, %0" : "=r"(value) : "i"(&current_task));
  return ((struct root *)value)->child->value;
}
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
    parser.add_argument('--consumer', type=Path, required=True)
    parser.add_argument('--lifter', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='koperation-types-') as tmp:
        out=Path(tmp)
        (out/'native.c').write_text(SOURCE)
        run('clang','-target','bpf','-O1','-g','-c',out/'native.c','-o',out/'native.o')
        flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','irreader','bitwriter').stdout.split()
        lib=ROOT/'.build/libbpf-syscall-probe/build'
        run('clang++',ROOT/'tools/componentizer/test_koperation_types.cpp',
            '-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),
            '-o',out/'inspect',*flags)
        run(out/'inspect','make',out/'native.o','unused',out/'input.bc')
        env={**os.environ,'EBPFOS_TYPE_BTF':str(out/'native.o')}
        for before,after in [('input','typed'),('typed','twice')]:
            report=json.loads(run('opt','-load-pass-plugin='+str(args.plugin.resolve()),
                '-passes=ebpfos-btf-types,verify',out/(before+'.bc'),'-o',out/(after+'.bc'),env=env).stdout)
            assert report['koperation_pointer_results']==3,report
            assert report['native_variable_pointer_results']==1,report
            print(run(out/'inspect','typed',out/'native.o',out/(after+'.bc'),'unused').stdout.strip())
            print(json.dumps(report,sort_keys=True))
        for name in ['input','typed','twice']:
            run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/(name+'.bc'),'-o',out/(name+'.o'))
        assert executable(out/'input.o')==executable(out/'typed.o')==executable(out/'twice.o')
        report=json.loads(run('opt','-load-pass-plugin='+str(args.consumer.resolve()),
            '-passes=ebpfos-btf-native-pointer-reads,verify',out/'typed.bc','-o',out/'consumed.bc',env=env).stdout)
        assert report['native_pointer_reads']==4,report
        print(run(out/'inspect','consumer',out/'native.o',out/'consumed.bc','unused').stdout.strip())
        run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'consumed.bc','-o',out/'consumed.o')
        assert executable(out/'typed.o')!=executable(out/'consumed.o')
        second=json.loads(run('opt','-load-pass-plugin='+str(args.consumer.resolve()),
            '-passes=ebpfos-btf-native-pointer-reads,verify',out/'consumed.bc','-o',out/'repeat.bc',env=env).stdout)
        assert second['native_pointer_reads']==0,second
        run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'repeat.bc','-o',out/'repeat.o')
        assert executable(out/'repeat.o')==executable(out/'consumed.o')
        (out/'emitter.c').write_text(EMITTER_SOURCE)
        run('clang','-O1','-g','-fno-pic','-fno-pie','-emit-llvm','-c',out/'emitter.c','-o',out/'emitter.bc')
        run('opt','-load-pass-plugin='+str(args.lifter.resolve()),'-passes=p-x86-inventory',
            '-disable-output',out/'emitter.bc',env={**env,'P_X86_RECORD':str(out/'inventory.tsv')})
        records=list(csv.reader((out/'inventory.tsv').open(),delimiter='\t'))
        assert len(records)==1,records
        record=records[0]
        for rule in ['current_task','kop_current_task']:
            # The C++ inventory supplies all source instruction/type fields.
            # Python only selects the test rule in the reported table.
            row=['0',record[0],'fixture',*record[1:4],*record[5:7],'1','1','1',rule]
            assert len(row)==12
            with (out/'emitter-table.tsv').open('w') as f:
                csv.writer(f,delimiter='\t',lineterminator='\n').writerow(row)
            function_id=run(out/'inspect','--id',out/'native.o','unused','unused').stdout.strip()
            emitter_env={**env,'P_X86_TABLE':str(out/'emitter-table.tsv'),'P_X86_KOP_CURRENT_TASK_BTF_ID':function_id}
            run('opt','-load-pass-plugin='+str(args.lifter.resolve()),'-passes=p-x86-lower,verify',
                out/'emitter.bc','-o',out/'emitted.bc',env=emitter_env)
            run('opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-btf-types,verify',
                out/'emitted.bc','-o',out/'emitted-typed.bc',env=env)
            print(run(out/'inspect','origin' if rule=='current_task' else 'kop-origin',
                out/'native.o',out/'emitted-typed.bc','unused').stdout.strip())
        print('Executable bytes preserved by type recovery; consumer idempotent.')

if __name__=='__main__':
    main()
