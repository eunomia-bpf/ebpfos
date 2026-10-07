#!/usr/bin/env python3
"""Host controls for the guarded coupled-index exit; no admission claim."""
import argparse
import subprocess
import tempfile
from pathlib import Path


def fixture(name, *, guard='ult', counter_start='0', step='1', delta='sub',
            wrong_start=False, noundef=True, frozen=False, predicate='eq',
            reversed_guard=False):
    attr = 'noundef ' if noundef else ''
    start, end = ('%a', '%b') if frozen else ('%start', '%end')
    freeze = '  %a = freeze i8 %start\n  %b = freeze i8 %end\n' if frozen else ''
    entry = 'exit0, label %pre' if reversed_guard else 'pre, label %exit0'
    destinations = 'loop, label %exit' if predicate == 'ne' else 'exit, label %loop'
    return f'''define i64 @{name}(i8 {attr}%start, i8 {attr}%end, i8 {attr}%other) {{
entry:
{freeze}  %allowed = icmp {guard} i8 {start}, {end}
  br i1 %allowed, label %{entry}
pre:
  %base = zext i8 {'%other' if wrong_start else start} to i64
  %delta = {delta} i8 {end}, {start}
  %distance = zext i8 %delta to i64
  br label %loop
loop:
  %counter = phi i64 [ {counter_start}, %pre ], [ %next, %loop ]
  %index = phi i64 [ %base, %pre ], [ %advance, %loop ]
  %hash = phi i64 [ 0, %pre ], [ %hash.next, %loop ]
  %scaled = mul i64 %index, 6364136223846793005
  %value = add i64 %scaled, %counter
  %hash.next = xor i64 %hash, %value
  %advance = add i64 %index, {step}
  %next = add i64 %counter, 1
  %done = icmp {predicate} i64 %next, %distance
  br i1 %done, label %{destinations}
exit:
  ret i64 %hash.next
exit0:
  ret i64 0
}}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    plugin = parser.parse_args().plugin.resolve()
    with tempfile.TemporaryDirectory(prefix='coupled-bounds-') as directory:
        build = Path(directory)
        cases = (
            ('guarded', {}, True),
            ('negated_guard', dict(guard='uge', reversed_guard=True), True),
            ('inequality', dict(predicate='ne'), True),
            ('frozen', dict(noundef=False, frozen=True), True),
            ('signed', dict(guard='slt'), False),
            ('weak_guard', dict(guard='ule'), False),
            ('reversed_unsigned', dict(guard='ugt'), False),
            ('different_start', dict(wrong_start=True), False),
            ('different_step', dict(step='2'), False),
            ('nonzero_counter', dict(counter_start='1'), False),
            ('not_a_distance', dict(delta='add'), False),
            ('undef_bounds', dict(noundef=False), False),
        )
        for name, arguments, changed in cases:
            source, before, after = [build / (name + suffix) for suffix in ('.ll', '-before.bc', '-after.bc')]
            source.write_text(fixture(name, **arguments))
            subprocess.run(['opt-18', '-passes=verify', source, '-o', before], check=True)
            result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                '-passes=function(ebpfos-coupled-bounds),verify', source, '-o', after],
                capture_output=True, text=True, check=True)
            assert ('COUPLED_BOUND ' in result.stderr) == changed, (name, result.stderr)
            if not changed:
                assert before.read_bytes() == after.read_bytes(), name
            else:
                ir = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
                assert '%coupled.end = zext i8 ' in ir and '%advance, %coupled.end' in ir, (name, ir)
            print(name + ' PASS', flush=True)

        source = build / 'semantics.ll'
        source.write_text(fixture('original') + fixture('wide').replace('i8', 'i32'))
        lowered = build / 'semantics.bc'
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=function(ebpfos-coupled-bounds),verify', source, '-o', lowered], check=True)
        driver = build / 'driver.c'
        driver.write_text('''
#include <stdint.h>
#include <stdio.h>
extern uint64_t original(uint8_t,uint8_t,uint8_t);
extern uint64_t wide(uint32_t,uint32_t,uint32_t);
int main(void) {
  for(unsigned int a=0;a<256;++a)for(unsigned int b=0;b<256;++b) {
    uint64_t hash=0;
    if(a<b)for(unsigned int k=0;k<b-a;++k)
      hash^=(uint64_t)(a+k)*UINT64_C(6364136223846793005)+k;
    if(original(a,b,37)!=hash)return 1;
  }
  const uint32_t bases[]={0,1,254,256,32768,0x7fffffff,0x80000000,0xffffff00,0xffffffff};
  unsigned int wide_cases=0;
  for(unsigned int i=0;i<sizeof(bases)/sizeof(bases[0]);++i) {
    uint32_t a=bases[i];
    for(unsigned int n=0;n<32 && (uint64_t)a+n<=UINT32_MAX;++n) {
      uint64_t hash=0;
      for(unsigned int k=0;k<n;++k)
        hash^=(uint64_t)(a+k)*UINT64_C(6364136223846793005)+k;
      if(wide(a,a+n,37)!=hash)return 1;
      ++wide_cases;
    }
    if(wide(a,a,37) || (a && wide(a,a-1,37)))return 1;
  }
  printf("HOST_COUPLED cases=65536 wide_cases=%u PASS\\n",wide_cases);return 0;
}
''')
        for label, module in (('baseline', source), ('lowered', lowered)):
            executable = build / label
            subprocess.run(['clang-18', '-O2', driver, module, '-o', executable], check=True)
            assert subprocess.check_output([executable], text=True) == 'HOST_COUPLED cases=65536 wide_cases=257 PASS\n'
        print('exhaustive_8bit_semantics PASS', flush=True)


if __name__ == '__main__':
    main()
