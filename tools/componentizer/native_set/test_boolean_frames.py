#!/usr/bin/env python3
"""Host controls for the C boolean object and LLVM register representations."""
import argparse
import os
from pathlib import Path
import re
from test_native_set import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--pahole', type=Path, required=True)
    parser.add_argument('--expect-width-refusal', action='store_true')
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(exist_ok=True, parents=True)
    source = work / 'boolean.c'
    source.write_text('''
static __attribute__((always_inline)) inline _Bool native_boolean_frame(void) {
    unsigned char value;
    asm volatile("" : "=q"(value) : : "memory");
    return value != 0;
}
#ifdef RETAIN_ORIGINAL
static __typeof__(&native_boolean_frame) const __attribute__((used)) retained = &native_boolean_frame;
#endif
_Bool caller(void) { return native_boolean_frame(); }
''')
    run('clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'source.bc')
    run('clang-18', '-O1', '-g', '-DRETAIN_ORIGINAL', '-emit-llvm', '-c', source, '-o', work / 'retained.bc')
    run('clang-18', '-O1', '-g', '-DRETAIN_ORIGINAL', '-c', source, '-o', work / 'image.o')
    run(args.pahole, '-j1', '-J', work / 'image.o')
    (work / 'set.def').write_text('NATIVE_INLINE_FUNCTION(native_boolean_frame, native_boolean_frame, 0)\n')
    env = {**os.environ, 'EBPFOS_NATIVE_SET': str(work / 'set.def'),
           'EBPFOS_TYPE_BTF': str(work / 'image.o'), 'EBPFOS_NATIVE_INLINE_IR': str(work / 'retained.bc')}
    plugin = '-load-pass-plugin=' + str(args.plugin.resolve())
    before = run('llvm-dis-18', work / 'source.bc', '-o', '-').stdout
    assert 'define dso_local zeroext i1 @caller' in before
    assert 'size: 8, encoding: DW_ATE_boolean' in before
    result = run('opt-18', plugin, '-passes=ebpfos-native-set,verify', work / 'source.bc',
                 '-o', work / 'import.bc', env=env, good=not args.expect_width_refusal)
    if args.expect_width_refusal:
        assert 'unsupported source scalar result' in result.stderr
        print('boolean object/register width baseline refusal PASS')
        return
    assert '"native_inline_frames":1' in result.stdout, result.stdout
    after = run('llvm-dis-18', work / 'import.bc', '-o', '-').stdout
    assert re.search(r'call (?:zeroext )?i1 @native_boolean_frame\(\)', after) and ' asm ' not in after
    print('boolean object/register width exact-frame import PASS')
    for name, ir in [
        ('source-encoding', before.replace('encoding: DW_ATE_boolean', 'encoding: DW_ATE_unsigned')),
        ('source-width', before.replace('size: 8, encoding: DW_ATE_boolean', 'size: 16, encoding: DW_ATE_boolean')),
        ('checksum', re.sub(r'checksum: "[0-9a-f]+"', 'checksum: "' + '0' * 32 + '"', before)),
        ('comparison', before.replace('icmp ne i8', 'icmp eq i8')),
    ]:
        assert ir != before, name
        path = work / (name + '.ll')
        path.write_text(ir)
        refused = run('opt-18', plugin, '-passes=ebpfos-native-set,verify', path,
                      '-o', work / (name + '.bc'), env=env)
        assert '"native_inline_frames":0' in refused.stdout and 'refused frame' in refused.stderr, name
        unchanged = run('llvm-dis-18', work / (name + '.bc'), '-o', '-').stdout
        assert ' asm sideeffect ' in unchanged and not re.search(r'call (?:zeroext )?i1 @native_boolean_frame\(\)', unchanged)
        print(name + ' refusal PASS')


if __name__ == '__main__':
    main()
