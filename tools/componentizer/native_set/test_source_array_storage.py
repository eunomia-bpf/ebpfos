"""Configured C arrays describe actual native allocations without copies."""
import json
import os
import subprocess

import pytest
from tests.toolchain import build
from tools.componentizer.native_set.test_kernel_flexible_storage import library


def variables(path):
    lib = library(); btf = lib.btf__parse(os.fsencode(path), None)
    assert btf and btf < 2**63
    result = {}
    try:
        for index in range(1, lib.btf__type_cnt(btf)):
            record = lib.btf__type_by_id(btf, index)
            if record[1] >> 24 & 31 != 15:
                continue
            for at in range(record[1] & 65535):
                ident, offset, size = record[3+at*3:6+at*3]
                var = lib.btf__type_by_id(btf, ident)
                result[lib.btf__name_by_offset(btf, var[0]).decode()] = (offset, size)
    finally:
        lib.btf__free(btf)
    return result


@pytest.mark.parametrize('case', ['ordinary', 'bound', 'element', 'alias', 'tag', 'physical', 'external-init'])
def test_source_array_storage(tmp_path, case):
    encoder = os.environ.get('WK_NATIVE_PAHOLE')
    if not encoder:
        pytest.skip('set WK_NATIVE_PAHOLE to the native encoder')

    def run(label, argv, env=None):
        p = subprocess.run(list(map(str, argv)), capture_output=True, env=env)
        (tmp_path / (label + '.log')).write_bytes(p.stdout+p.stderr)
        p.check_returncode()
        return p

    declarations = build('native_set/source_declarations.cpp', plugin=True)
    boundaries = build('native_set/source_boundaries.cpp', plugin=True)
    completion = build('native_set/append_static_vars.cpp')
    storage = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    header = 'struct cell {unsigned long value;}; typedef unsigned long vector[];\n'
    assembly = ''
    for name, count in [('words', 3), ('cells', 3), ('grid', 4), ('aliases', 3), ('special', 1)]:
        assembly += f'.data\n.balign 8\n.globl {name}\n.type {name},@object\n{name}:\n'
        assembly += '.quad 17\n'*count + f'.size {name},.-{name}\n'
    if case == 'alias':
        assembly += '.globl second\n.type second,@object\n.set second,words\n.size second,24\n'
    native = tmp_path/'native.c'
    native.write_text(header+'struct cell vocabulary; unsigned long plain;\n'
        'asm('+json.dumps(assembly)+');\nint main(void){return 0;}\n')
    image = tmp_path/'native'
    run('native', ['clang-18','-g','-O0','-no-pie',native,'-o',image])
    run('native-btf', [encoder,'-j1','--btf_features=var,global_var',
        '--btf_encode_detached='+str(tmp_path/'old.btf'),image])
    source = header+'''extern unsigned long words[];
extern struct cell cells[];
extern unsigned long grid[][2];
extern vector aliases;
extern unsigned long special __attribute__((section(".data..read_mostly")));
unsigned long read_special(unsigned long i){return special^i;}
unsigned long read_words(unsigned long i){return words[i&1];}
unsigned long read_cells(unsigned long i){return cells[i&1].value;}
unsigned long read_grid(unsigned long i){return grid[i&1][1];}
unsigned long read_aliases(unsigned long i){return aliases[i&1];}
'''
    if case == 'bound':
        source = source.replace('words[]', 'words[4]')
    if case == 'element':
        source = source.replace('extern unsigned long words[];', 'extern unsigned int words[];')
    if case == 'tag':
        source = source.replace('words[];', 'words[] __attribute__((btf_decl_tag("keep_array")));')
    (tmp_path/'source.c').write_text(source)
    roots = tmp_path/'roots'; roots.write_text('read_words\nread_cells\nread_grid\nread_aliases\nread_special\n')
    env = {k:v for k,v in os.environ.items() if not k.startswith('EBPFOS_')}
    env['EBPFOS_SOURCE_ROOTS'] = str(roots)
    bc = tmp_path/'source.bc'
    run('source', ['clang-18','-g','-O0','-fno-eliminate-unused-debug-types','-emit-llvm','-c',
        '-Xclang','-load','-Xclang',declarations,'-Xclang','-add-plugin','-Xclang',
        'ebpfos-source-declarations','-fpass-plugin='+str(boundaries),tmp_path/'source.c','-o',bc], env=env)
    text = run('source-ir',['llvm-dis-18',bc,'-o','-']).stdout.decode()
    assert '!DISubrange(count: -1)' in text
    assert not any(l.startswith('@__ebpfos_source_decl_') for l in text.splitlines())
    if case == 'physical':
        text = text.replace('@words = external global [0 x i64]', '@words = external global [0 x i32]')
        (tmp_path/'physical.ll').write_text(text)
        run('physical',['llvm-as-18',tmp_path/'physical.ll','-o',bc])
    if case == 'external-init':
        text = text.replace('@special = external global', '@special = external externally_initialized global')
        (tmp_path/'external-init.ll').write_text(text)
        run('external-init',['llvm-as-18',tmp_path/'external-init.ll','-o',bc])
    if case == 'tag':
        assert 'keep_array' in text
    assert not {'words','cells','grid','aliases','special'} & variables(tmp_path/'old.btf').keys()
    result = run('complete',[completion,image,tmp_path/'old.btf',tmp_path/'new.btf',
        '--fresh-storage','--source-storage='+str(bc)])
    names = {line.split(b'\t')[0].decode() for line in result.stdout.splitlines()}
    expected = {'words','cells','grid','aliases','special'}
    if case not in ['ordinary', 'external-init']:
        expected.remove('words')
    assert names == expected
    actual = variables(tmp_path/'new.btf')
    for name in expected:
        assert actual[name][1] == (32 if name == 'grid' else 8 if name == 'special' else 24)
    run('attach',['llvm-objcopy-18','--add-section=.BTF='+str(tmp_path/'new.btf'),image,tmp_path/'bound-image'])
    selected = tmp_path/'selected.bc'
    run('select',['llvm-extract-18',*[f'--func=read_{name}' for name in expected],bc,'-o',selected])
    run('bind',['opt-18','-load-pass-plugin='+str(storage),'-passes=ebpfos-native-kernel-globals,verify',
        selected,'-o',tmp_path/'bound.bc'],env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(tmp_path/'bound-image')})
    run('unchanged',['llvm-diff-18',selected,tmp_path/'bound.bc',*[f'read_{name}' for name in expected]])
