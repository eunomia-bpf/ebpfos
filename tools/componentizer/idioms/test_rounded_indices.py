#!/usr/bin/env python3
"""Host controls for closed-caller rounded indices; no admission claim."""
import argparse
import subprocess
import tempfile
from pathlib import Path


def fixture(*, name='entry', width=8, mask=31, rounding=7, power=3,
            guard_mask=15, predicate='ne', guarded=True, reverse=False,
            tail_shift=1, decrement=-1, local=True, noundef=True,
            escaped=False, extra_caller=False, called=True, joined_guard=False):
    linkage = 'internal ' if local else ''
    attr = 'noundef ' if noundef else ''
    kind = f'i{width}'
    condition = '%n'
    masking = ''
    if guard_mask is not None:
        masking = f'  %masked = and {kind} %n, {guard_mask}\n'
        condition = '%masked'
    operands = f'0, {condition}' if reverse else f'{condition}, 0'
    edges = 'tail, label %exit' if predicate == 'ne' else 'exit, label %tail'
    if joined_guard:
        edges = 'tail, label %tail'
    branch = f'{masking}  %guard = icmp {predicate} {kind} {operands}\n  br i1 %guard, label %{edges}\n' if guarded else '  br label %tail\n'
    shift = f'  %index = lshr {kind} %last, {tail_shift}\n' if tail_shift is not None else ''
    value = '%index' if tail_shift is not None else '%last'
    escape = f'@escaped = global ptr @{name}_tail\n' if escaped else ''
    caller = f'''define i64 @{name}({kind} %x) {{
  %bounded = and {kind} %x, {mask}
  %result = call i64 @{name}_tail({kind} %bounded)
  ret i64 %result
}}
''' if called else ''
    extra = f'''define i64 @{name}_other({kind} %x) {{
  %result = call i64 @{name}_tail({kind} %x)
  ret i64 %result
}}
''' if extra_caller else ''
    return escape + f'''define {linkage}i64 @{name}_tail({kind} {attr}%n) {{
entry:
  %rounded = add {kind} %n, {rounding}
  %count = lshr {kind} %rounded, {power}
{branch}tail:
  %last = add {kind} %count, {decrement}
{shift}  %wide = zext {kind} {value} to i64
  ret i64 %wide
exit:
  ret i64 123456
}}
''' + caller + extra


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    plugin = parser.parse_args().plugin.resolve()
    with tempfile.TemporaryDirectory(prefix='rounded-indices-') as directory:
        build = Path(directory)
        cases = (
            ('bounded_mask_guard', {}, True),
            ('direct_nonzero', dict(guard_mask=None), True),
            ('equal_exit', dict(predicate='eq'), True),
            ('reversed_operands', dict(reverse=True), True),
            ('unshifted', dict(tail_shift=None), True),
            ('signed_boundary', dict(width=32, mask=2147483647, rounding=31, power=5), True),
            ('unsigned_no_wrap_boundary', dict(width=32, mask=4294967263, rounding=31, power=5), True),
            ('overflow_possible', dict(mask=255), False),
            ('unbounded_extra_caller', dict(extra_caller=True), False),
            ('public_definition', dict(local=False), False),
            ('escaped_definition', dict(escaped=True), False),
            ('uncalled', dict(called=False), False),
            ('undef_argument', dict(noundef=False), False),
            ('no_nonzero_guard', dict(guarded=False), False),
            ('rejoined_nonzero_guard', dict(joined_guard=True), False),
            ('zero_mask', dict(guard_mask=0), False),
            ('wrong_rounding', dict(rounding=6), False),
            ('zero_rounding_power', dict(power=0, rounding=0), False),
            ('different_decrement', dict(decrement=-2), False),
            ('unknown_tail_shift', dict(tail_shift='%n'), False),
        )
        for name, arguments, changed in cases:
            source, before, after = [build/(name+suffix) for suffix in ('.ll','-before.bc','-after.bc')]
            source.write_text(fixture(**arguments))
            subprocess.run(['opt-18','-passes=verify',source,'-o',before],check=True)
            result = subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),
                '-passes=ebpfos-rounded-indices,verify',source,'-o',after],
                capture_output=True,text=True,check=True)
            assert ('ROUNDED_INDEX ' in result.stderr) == changed, (name,result.stderr)
            if changed:
                ir = subprocess.check_output(['llvm-dis-18',after,'-o','-'],text=True)
                assert '%rounded.count = zext ' in ir and '%rounded.last = add i64 ' in ir, (name,ir)
                if arguments.get('tail_shift',1) is not None:
                    assert '%rounded.words = lshr i64 ' in ir, (name,ir)
            else:
                assert before.read_bytes() == after.read_bytes(), name
            print(name+' PASS',flush=True)
        source=build/'semantics.ll'
        source.write_text(fixture(name='narrow')+fixture(name='wide',width=32,
            mask=2147483647,rounding=31,power=5)+fixture(name='unsigned_bounded',width=32,
            mask=4294967263,rounding=31,power=5)+fixture(name='wrapping',width=32,
            mask=4294967295,rounding=31,power=5))
        lowered=build/'semantics.bc'
        subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),
            '-passes=ebpfos-rounded-indices,verify',source,'-o',lowered],check=True)
        driver=build/'driver.c'
        driver.write_text('''#include <stdint.h>
#include <stdio.h>
extern uint64_t narrow(uint8_t),wide(uint32_t),unsigned_bounded(uint32_t),wrapping(uint32_t);
int main(void) {
  for(unsigned n=0;n<256;++n) printf("n %u %llu\\n",n,(unsigned long long)narrow(n));
  uint32_t edges[]={0,1,7,8,15,16,31,32,63,64,255,256,0x7fffffe0,
    0x7fffffff,0x80000000,0x80000001,0xffffffdf,0xffffffe0,0xffffffe1,0xffffffff};
  for(unsigned i=0;i<sizeof(edges)/sizeof(*edges);++i) {
    uint32_t n=edges[i]; printf("w %u %llu %llu %llu\\n",n,
      (unsigned long long)wide(n),(unsigned long long)unsigned_bounded(n),(unsigned long long)wrapping(n));
  }
  uint32_t n=0xabcdef;
  for(unsigned i=0;i<10000;++i) {
    n=n*1664525U+1013904223U; printf("w %u %llu %llu %llu\\n",n,
      (unsigned long long)wide(n),(unsigned long long)unsigned_bounded(n),(unsigned long long)wrapping(n));
  }
}
''')
        outputs=[]
        for name,module in (('original',source),('lowered',lowered)):
            program=build/name
            subprocess.run(['clang-18','-O2',driver,module,'-o',program],check=True)
            outputs.append(subprocess.check_output([program]))
        assert outputs[0]==outputs[1]
        assert len(outputs[0].splitlines())==10276
        print('host semantics: 256 byte inputs/10020 32-bit inputs per arm PASS')
        print('21 rounded-index controls PASS')


if __name__=='__main__':
    main()
