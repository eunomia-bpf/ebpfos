#!/usr/bin/env python3
"""Per-CPU width retention must not change atomics or infer unknown roots."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

IMAGE = r'''#include <bpf/btf.h>
#include <cassert>
#include <cstdio>
int main(int argc,char **argv){assert(argc==2);auto *b=btf__new_empty();assert(b);
assert(!btf__set_pointer_size(b,8));int byte=btf__add_int(b,"byte",1,0);
assert(btf__add_int(b,"long unsigned int",8,0)>0);
int word=btf__add_int(b,"word",4,0),ptr=btf__add_ptr(b,word);
int area=btf__add_struct(b,"__percpu_layout",16);
assert(!btf__add_field(b,"left",byte,0,0));assert(!btf__add_field(b,"right",byte,8,0));
assert(!btf__add_field(b,"word",word,32,0));assert(!btf__add_field(b,"pointer",ptr,64,0));
int var=btf__add_var(b,"__percpu_area",BTF_VAR_GLOBAL_ALLOCATED,area);
assert(btf__add_datasec(b,".data..percpu",16)>0);assert(!btf__add_datasec_var_info(b,var,0,16));
unsigned size;const void *data=btf__raw_data(b,&size);FILE *f=fopen(argv[1],"wb");
assert(f&&fwrite(data,1,size,f)==size);fclose(f);btf__free(b);}
'''

PREFIX = '''target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
%opaque = type {}
@__percpu_area = external global %opaque, section ".ksyms", !ebpfos.percpu.symbol !0, !ebpfos.percpu.area.root !1
@unknown = external global %opaque, section ".ksyms", !ebpfos.percpu.symbol !0, !ebpfos.percpu.area.root !1
!0 = !{i32 1,i32 2}
!1 = !{}
'''
BODY = '''define void @entry() {
 %p = call ptr inttoptr (i64 154 to ptr)(ptr @__percpu_area)
 store i8 0,ptr %p,align 1
 %q = getelementptr i8,ptr %p,i64 1
 store i8 1,ptr %q,align 1
 ret void
}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['tool', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[3]; commands, rows = [], []

    def run(argv):
        argv = list(map(str, argv)); r = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, rc=r.returncode, stdout=r.stdout, stderr=r.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        r.check_returncode(); return r.stdout

    (out / 'image.cpp').write_text(IMAGE)
    run(['clang++-18', '-std=c++17', '-O1', '-I' + str(root / 'kernel/tools/lib'),
         '-I' + str(root / 'kernel/tools/include/uapi'), out / 'image.cpp',
         root / 'kernel/tools/lib/bpf/libbpf.a', '-lelf', '-lz', '-lzstd', '-o', out / 'image'])
    run([out / 'image', out / 'image.btf'])
    cases = [
        ('current_cpu', PREFIX, BODY, 0, 2),
        ('explicit_cpu', PREFIX, BODY.replace('i64 154', 'i64 153').replace(
            '(ptr @__percpu_area)', '(ptr @__percpu_area,i32 1)'), 0, 2),
        ('same_field', PREFIX, BODY.replace('store i8', 'store i16').replace(
            'ptr %p,align 1', 'ptr %q,align 1').replace(
            ' %q = getelementptr i8,ptr %p,i64 1\n', '').replace(
            ' store i16 0', ' %q = getelementptr i8,ptr %p,i64 4\n store i16 0').replace(
            ' store i16 1,ptr %q', ' %r = getelementptr i8,ptr %p,i64 6\n store i16 1,ptr %r'), 0, 0),
        ('missing_symbol', PREFIX, BODY.replace('ptr @__percpu_area', 'ptr @unknown'), 0, 0),
        ('unmarked', PREFIX.replace(', !ebpfos.percpu.symbol !0', ''), BODY, 0, 0),
        ('wrong_helper', PREFIX, BODY.replace('i64 154', 'i64 155'), 0, 0),
        ('wrong_cpu_width', PREFIX, BODY.replace('i64 154', 'i64 153').replace(
            '(ptr @__percpu_area)', '(ptr @__percpu_area,i64 1)'), 0, 0),
        ('atomic', PREFIX, BODY.replace('store i8', 'store atomic i8').replace(
            ',align 1', ' monotonic,align 1'), 0, 0),
        ('volatile', PREFIX, BODY.replace('store i8', 'store volatile i8'), 2, 2),
        ('wide_atomic', PREFIX, BODY.replace('store i8 0', 'store atomic i16 0').replace(
            'ptr %p,align 1', 'ptr %p monotonic,align 2').replace(
            ' store i8 1,ptr %q,align 1\n', ''), 0, 0),
        ('combined', PREFIX, BODY.replace('store i8 0', 'store i16 256').replace(
            ' store i8 1,ptr %q,align 1\n', ''), 0, 2),
        ('combined_big_endian', PREFIX.replace('"e-m:', '"E-m:'),
         BODY.replace('store i8 0', 'store i16 256').replace(
             ' store i8 1,ptr %q,align 1\n', ''), 0, 2),
        ('constant_symbol', PREFIX.replace('external global', 'external constant'), BODY, 0, 0),
        ('different_results', PREFIX, BODY.replace(' %q =',
            ' %r = call ptr inttoptr (i64 154 to ptr)(ptr @__percpu_area)\n %q =').replace(
            'getelementptr i8,ptr %p,i64 1', 'getelementptr i8,ptr %r,i64 1'), 0, 0),
        ('pointer_halves', PREFIX, BODY.replace('store i8', 'store i32').replace(
            'store i32 0,ptr %p', 'store i32 0,ptr %r').replace(
            ' store i32 0', ' %r = getelementptr i8,ptr %p,i64 8\n store i32 0').replace(
            'i64 1\n', 'i64 12\n'), 0, 0),
    ]
    for name, prefix, body, old_volatile, new_volatile in cases:
        d = out / name; d.mkdir(exist_ok=True); (d / 'source.ll').write_text(prefix + body)
        run(['llvm-as-18', d / 'source.ll', '-o', d / 'source.bc'])
        for mode in ['control', 'selectors']:
            run([a.tool.resolve(), d / 'source.bc', out / 'image.btf', d / (mode + '.bc'),
                 d / (mode + '.jsonl'), mode])
            report = json.loads((d / (mode + '.jsonl')).read_text())
            assert report['after_volatile'] == (old_volatile if mode == 'control' else new_volatile), (name, mode, report)
            run(['opt-18', '-passes=verify', d / (mode + '.bc'), '-disable-output'])
        if name.startswith('combined'):
            text = run(['llvm-dis-18', d / 'selectors.bc', '-o', '-'])
            import re
            values = re.findall(r'store volatile i8 (\d+),', text)
            assert values == (['1', '0'] if name.endswith('big_endian') else ['0', '1']), (name, values)
        rows.append(dict(case=name,control_volatile=old_volatile,selected_volatile=new_volatile,passed=1,kvm_runs=0))
    with (out / 'results.csv').open('w') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print(json.dumps(dict(controls=len(rows), passed=True, kvm_runs=0)))


if __name__ == '__main__':
    main()
