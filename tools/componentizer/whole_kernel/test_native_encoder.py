"""Distinct LTO symbols with one source spelling retain their real BTF names."""
import json
import os
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import build


def test_distinct_native_symbols(tmp_path):
    encoder = os.environ.get('WK_NATIVE_PAHOLE')
    if not encoder:
        pytest.skip('set WK_NATIVE_PAHOLE to the native encoder under test')
    plugin = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    for name, amount in [('first', 1), ('second', 2)]:
        source = tmp_path/(name+'.c')
        source.write_text('static __attribute__((noinline)) long callback(long x){return x+'+str(amount)+';}\n'
                          'long (*volatile '+name+')(long)=callback;\n')
        subprocess.run(['clang-18', '-g', '-O2', '-flto=full', '-c', source,
                        '-o', tmp_path/(name+'.o')], check=True)
    source = tmp_path/'main.c'
    source.write_text('extern long (*volatile first)(long),(*volatile second)(long); '
                      'int main(void){return first(3)!=4 || second(3)!=5;}')
    image = tmp_path/'image'
    subprocess.run(['clang-18', '-g', '-O2', '-flto=full', '-fuse-ld=lld',
                    '-Wl,--load-pass-plugin='+str(plugin), source, tmp_path/'first.o',
                    tmp_path/'second.o', '-o', image], check=True)
    subprocess.run([image], check=True)
    symbols = subprocess.check_output(['llvm-nm-18', '--defined-only', image], text=True)
    names = [line.split()[-1] for line in symbols.splitlines() if line.split()[-1].startswith('callback')]
    assert len(names) == 2
    btf = tmp_path/'image.btf'
    subprocess.run([encoder, '-J', '--btf_features=optimized_func,consistent_func',
                    '--btf_encode_detached='+str(btf), image], check=True)
    entries = tmp_path/'entries.json'
    entries.write_text(json.dumps([dict(target=name) for name in names]))
    catalog = tmp_path/'catalog.json';catalog.write_text('{}')
    output = tmp_path/'targets.json'
    subprocess.run([build('whole_kernel/native_targets.cpp'), btf, entries, catalog, output], check=True)
    assert not json.loads(output.read_text())['unbound']


@pytest.mark.parametrize('linked',[False,True])
@pytest.mark.parametrize('aliased',[False,True])
def test_local_table_native_names_in_each_elf_form(tmp_path,linked,aliased):
    encoder=os.environ.get('WK_NATIVE_PAHOLE')
    if not encoder:
        pytest.skip('set WK_NATIVE_PAHOLE to the native encoder under test')
    # Modules use the toolchain's default DWARF5. Keep the allocation and
    # alias checks for indexed as well as traditional address encodings.
    for dwarf in (4,5):
        case=tmp_path/str(dwarf);case.mkdir()
        source=case/'table.c'
        source.write_text('struct callbacks {long(*call)(long);};\n'
                          'long entry(long x){return x+1;}\n'
                          'static const struct callbacks storage __asm__("native_callbacks") '
                          '__attribute__((used))={entry};\n'
                          'long execute(long x){return storage.call(x);}\n')
        if aliased:
            source.write_text(source.read_text()+'asm(".local alternate\\n.type alternate,@object\\n'
                              '.set alternate,native_callbacks\\n.size alternate,8");\n')
        obj=case/'table.o'
        subprocess.run(['clang-18','-O2','-g','-gdwarf-'+str(dwarf),'-ffreestanding','-fno-pie',
                        '-c',source,'-o',obj],check=True)
        image=case/'image'
        if linked:
            subprocess.run(['ld.lld-18','-e','execute',obj,'-o',image],check=True)
        else:
            image.write_bytes(obj.read_bytes())
        # Encoding only adds metadata. Retain the existing ELF parser's
        # allocated-section comparison, including relocatable module inputs.
        from tools.componentizer.tests.test_elf_types import sections
        _,original=sections(image.read_bytes())
        subprocess.run([encoder,'-J','-j1','--btf_features=var,global_var',image],check=True)
        reader=build('native_set/test_static_storage_vars.cpp')
        rows=[line.split('\t') for line in subprocess.check_output([reader,image],text=True).splitlines()]
        if aliased:
            assert not any(r[0] in ('native_callbacks','alternate') for r in rows)
        else:
            table=next(r for r in rows if r[0]=='native_callbacks')
            assert table[2]=='.rodata' and table[4]=='8' and table[6]=='8'
        assert not any(r[0]=='storage' for r in rows)
        _,encoded=sections(image.read_bytes())
        for name,(header,data) in original.items():
            if header[2]&2 and header[1]!=8:
                assert data==encoded[name][1],name


@pytest.mark.parametrize('linked',[False,True])
@pytest.mark.parametrize('flexible',[False,True])
@pytest.mark.parametrize('language',['c','cpp'])
def test_global_table_linkage_names_survive_nominal_prefixes(tmp_path,linked,flexible,language):
    encoder=os.environ.get('WK_NATIVE_PAHOLE')
    if not encoder:
        pytest.skip('set WK_NATIVE_PAHOLE to the native encoder under test')
    source=tmp_path/('table.'+language)
    definition=('namespace owner {extern const callbacks storage __asm__("native_callbacks");}\n'
                'const callbacks owner::storage __attribute__((used))={11,{first,second}};\n'
                'extern "C" long execute(long x){return owner::storage.entries[1](x);}\n'
                if language=='cpp' else
                'const struct callbacks storage __asm__("native_callbacks") '
                '__attribute__((used))={11,{first,second}};\n'
                'long execute(long x){return storage.entries[1](x);}\n')
    source.write_text('typedef long(*method)(long);\n'
                      'struct callbacks {unsigned long tag;method entries['+
                      ('' if flexible else '2')+'];};\n'
                      'long first(long x){return x+7;}\n'
                      'long second(long x){return x+9;}\n'
                      +definition)
    obj=tmp_path/'table.o'
    subprocess.run(['clang++-18' if language=='cpp' else 'clang-18',
                    '-O1','-g','-gdwarf-4','-ffreestanding','-fno-pie',
                    '-c',source,'-o',obj],check=True)
    image=tmp_path/'image'
    if linked:
        subprocess.run(['ld.lld-18','-e','execute',obj,'-o',image],check=True)
    else:
        image.write_bytes(obj.read_bytes())
    from tools.componentizer.tests.test_elf_types import sections
    _,original=sections(image.read_bytes())
    subprocess.run([encoder,'-J','-j1','--btf_features=var,global_var',image],check=True)
    reader=build('native_set/test_static_storage_vars.cpp')
    rows=[line.split('\t') for line in subprocess.check_output([reader,image],text=True).splitlines()]
    row=next(r for r in rows if r[0]=='native_callbacks')
    prefix='8' if flexible else '24'
    assert row[2]=='.rodata' and row[4]==prefix and row[6]==prefix
    assert not any(r[0]=='storage' for r in rows)
    _,encoded=sections(image.read_bytes())
    for name,(header,data) in original.items():
        if header[2]&2 and header[1]!=8:
            assert data==encoded[name][1],name
