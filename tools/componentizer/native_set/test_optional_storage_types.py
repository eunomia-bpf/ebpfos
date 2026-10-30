"""Native references emit even when the entire image type graph is absent."""
import json
import os
import re
import subprocess

import pytest
from tests.toolchain import build


@pytest.mark.parametrize('image_kind',['unset','missing','invalid','elf-without-btf','pointer-width'])
def test_optional_storage_types(tmp_path,image_kind):
    def run(label,argv,env=None):
        result=subprocess.run(list(map(str,argv)),env=env,capture_output=True)
        (tmp_path/(label+'.log')).write_bytes(result.stdout+result.stderr)
        result.check_returncode()
        return result.stdout.decode()
    native=tmp_path/'native.c'
    native.write_text('unsigned long word=17; int main(void){return word;}\n')
    image=tmp_path/'image'
    if image_kind=='invalid':image.write_text('not an ELF or BTF image\n')
    elif image_kind in ['elf-without-btf','pointer-width']:
        flags=['-target','i386-linux-gnu','-c'] if image_kind=='pointer-width' else ['-no-pie']
        run('native',['clang-18','-O0','-g',*flags,native,'-o',image])
        if image_kind=='pointer-width':run('btf',['pahole','-J',image])
    source=tmp_path/'source.c'
    source.write_text('''
unsigned long word=999;
static volatile unsigned long local __attribute__((used,section(".data..native")))=123;
volatile unsigned long cpu_word __attribute__((section(".data..percpu")))=777;
unsigned long reader(unsigned long input) {
 static volatile unsigned long cache __attribute__((section(".data..native")))=321;
 return word ^ local ^ cpu_word ^ cache ^ input;
}
''')
    run('source',['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'])
    env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_IMAGE','EBPFOS_TYPE_BTF']}
    if image_kind!='unset':env['EBPFOS_NATIVE_IMAGE']=str(image)
    plugin=build('native_set/kernel_global_storage_pass.cpp',plugin=True)
    result=json.loads(run('bind',['opt-18','-load-pass-plugin='+str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify',tmp_path/'source.bc','-o',tmp_path/'bound.bc'],env))
    assert any(row['status']=='native type information unavailable' for row in result['bindings'])
    if image_kind=='pointer-width':
        assert any('pointer storage sizes differ' in row.get('reason','') for row in result['bindings'])
    symbols=['word','local','cpu_word','reader.cache']
    assert not any(row['status']=='typed kernel symbol' for row in result['bindings'])
    for symbol in symbols:
        assert any(row.get('symbol')==symbol and row['status']=='native symbol relocation'
            for row in result['bindings'])
    text=run('ir',['llvm-dis-18',tmp_path/'bound.bc','-o','-'])
    for symbol in symbols:
        line=next(line for line in text.splitlines() if line.startswith('@'+symbol+' ='))
        assert 'external' in line and 'section ".ksyms"' in line
        assert '999' not in line and '123' not in line
    assert 'arg:trusted' not in text and 'arg:nonnull' not in text
    run('unchanged',['llvm-diff-18',tmp_path/'source.bc',tmp_path/'bound.bc','reader'])
    run('codegen',['llc-18','-march=bpf','-filetype=obj',tmp_path/'bound.bc','-o',tmp_path/'program.o'])
    relocations=run('relocations',['llvm-readelf-18','-r',tmp_path/'program.o'])
    assert all(re.search(r'R_BPF_64_64\s+\S+\s+'+re.escape(symbol)+r'\b',relocations) for symbol in symbols)
    binder=build('native_set/typed_kernel_globals.cpp')
    for mode in [[],['--require-bound']]:
        label='cli-strict' if mode else 'cli'
        rows=json.loads(run(label,[binder,tmp_path/'source.bc',image,tmp_path/(label+'.bc'),*mode],env))
        assert any(row.get('symbol')=='word' and row['status']=='native symbol relocation' for row in rows)
