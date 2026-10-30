"""Missing native type descriptions become symbol relocations, never copies."""
import json
import os
import re
import subprocess

import pytest
from tests.toolchain import build


@pytest.mark.parametrize('case', ['missing-description', 'layout', 'missing-symbol', 'alias', 'unused-alias', 'no-debug', 'anonymous-pool'])
def test_native_symbol_relocations(tmp_path, case):
    def run(label, argv, env=None):
        result = subprocess.run(list(map(str, argv)), capture_output=True, env=env)
        (tmp_path/(label+'.log')).write_bytes(result.stdout+result.stderr)
        result.check_returncode()
        return result.stdout.decode()

    native = tmp_path/'native.c'
    native.write_text('unsigned marker;\n' + ('unsigned word=17;\n' if case == 'layout' else
        'asm(".data\\n.globl word\\n.type word,@object\\nword: .quad 17\\n.size word,8\\n");\n'
        if case != 'missing-symbol' else '') + 'int main(void){return marker;}\n')
    run('native', ['clang-18','-g','-O0','-no-pie',native,'-o',tmp_path/'native'])
    run('btf', ['pahole','-J',tmp_path/'native'])
    source = 'unsigned long word=999;\n'
    if case in ['alias', 'unused-alias']:
        source += 'extern unsigned long alternate __attribute__((alias("word")));\n'
    if case == 'missing-symbol':
        source += 'extern unsigned long optional __attribute__((weak));\nunsigned long maybe(void){return &optional ? optional : 0;}\n'
    source += 'unsigned long reader(unsigned long x){return '+('alternate' if case == 'alias' else 'word')+'^x;}\n'
    if case == 'anonymous-pool':
        source += 'unsigned char literal(unsigned x){return ((volatile unsigned char *)"native storage")[x%14];}\n'
    (tmp_path/'source.c').write_text(source)
    run('source', ['clang-18','-g0' if case == 'no-debug' else '-g','-O0','-target','bpf',
        '-emit-llvm','-c',tmp_path/'source.c','-o',tmp_path/'source.bc'])
    plugin = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    result = json.loads(run('bind', ['opt-18','-load-pass-plugin='+str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify',tmp_path/'source.bc','-o',tmp_path/'bound.bc'],
        env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(tmp_path/'native')}))
    symbol = 'alternate' if case == 'alias' else 'word'
    assert any(row.get('symbol') == symbol and row['status'] == 'native symbol relocation'
        for row in result['bindings'])
    after = run('ir',['llvm-dis-18',tmp_path/'bound.bc','-o','-'])
    line = next(line for line in after.splitlines() if line.startswith('@'+symbol+' ='))
    assert 'external' in line and 'section ".ksyms"' in line and '999' not in line
    assert 'arg:trusted' not in after and 'arg:nonnull' not in after
    if case == 'alias':
        # llvm-diff treats an alias and an external VAR as different operand
        # kinds even when both name exactly the same native symbol.
        before = run('source-ir',['llvm-dis-18',tmp_path/'source.bc','-o','-'])
        def body(text):
            function = text[text.index('define '):].split('\n}',1)[0]
            function = '\n'.join(line for line in function.splitlines() if 'llvm.dbg.' not in line and '#dbg_' not in line)
            return re.sub(r',? !dbg ![0-9]+', '', function)
        assert body(before) == body(after)
    else:
        run('unchanged',['llvm-diff-18',tmp_path/'source.bc',tmp_path/'bound.bc','reader'])
    run('codegen',['llc-18','-march=bpf','-filetype=obj',tmp_path/'bound.bc','-o',tmp_path/'program.o'])
    relocations = run('relocations',['llvm-readelf-18','-r',tmp_path/'program.o'])
    assert symbol in relocations and 'R_BPF_64_64' in relocations
    if case == 'anonymous-pool':
        assert '@.str = external' in after and '.str' in relocations
    if case == 'missing-symbol':
        symbols = run('symbols',['llvm-readelf-18','-s',tmp_path/'program.o'])
        assert any('WEAK' in line and line.split()[-1:] == ['optional'] for line in symbols.splitlines())
    run('repeat',['opt-18','-load-pass-plugin='+str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify',tmp_path/'bound.bc','-o',tmp_path/'repeat.bc'],
        env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(tmp_path/'native')})
    run('repeat-identical',['llvm-diff-18',tmp_path/'bound.bc',tmp_path/'repeat.bc'])
