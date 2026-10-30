#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Native static VAR encoding: real ELF allocations, not computed locations."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import struct
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_elf_types import sections



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before', 'after', 'reader', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    work = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(*argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (work/'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result.stdout

    source = '''typedef unsigned long word;
struct cell {word a;unsigned b;};
word top_level=17;
word scalar(word x){static volatile word count=19;return count+=x;}
word record(word x){static volatile struct cell state={7,13};state.a+=x;return state.a+state.b;}
word array(word x){static volatile word values[4]={1,3,5,7};return values[x&3];}
word pointer(word x){static word *volatile target;return (word)target^x;}
word tiny(word x){static volatile _Bool active;active=x;return active;}
word shrunk(word x){static struct cell state={7,13};state.a+=x;return state.a;}
word aliased(word x){static volatile word shared=23;return shared+=x;}
asm(".local second_alias\\n.type second_alias,@object\\n.set second_alias,aliased.shared\\n.size second_alias,8");
word tls(word x){static _Thread_local word value;return value+=x;}
word stack(word x){volatile word local=x;return local;}
word computed(word x){static volatile word count=29;return count+=x;}
int main(void){return top_level+scalar(1)+record(2)+array(3)+pointer(4)+tiny(5)+shrunk(6)+aliased(7)+tls(8)+stack(9)+computed(10);}
'''
    (work/'fixture.c').write_text(source)
    run('clang-18', '-O1', '-g', '-fno-pie', '-emit-llvm', '-S',
        work/'fixture.c', '-o', work/'fixture.ll')
    text = (work/'fixture.ll').read_text()
    line = next(x for x in text.splitlines() if x.startswith('@computed.count ='))
    index = re.search(r'!dbg !(\d+)', line)[1]
    pattern = r'(!'+index+r' = !DIGlobalVariableExpression\(var: !\d+, expr: )!DIExpression\(\)'
    text, count = re.subn(pattern, r'\1!DIExpression(DW_OP_deref)', text)
    assert count == 1
    (work/'fixture.ll').write_text(text)
    run('clang-18', '-no-pie', work/'fixture.ll', '-o', work/'fixture')
    expected = {'scalar.count': 8, 'record.state': 16, 'array.values': 32,
                'pointer.target': 8, 'tiny.active': 1}
    observed = {}
    for arm in ('before', 'after'):
        image = work/arm
        image.write_bytes((work/'fixture').read_bytes())
        run(getattr(args, arm).resolve(), '-J', '-j1',
            '--btf_features=var,global_var', image)
        rows = [line.split('\t') for line in run(args.reader.resolve(), image).splitlines()]
        observed[arm] = {row[0]: int(row[4]) for row in rows}
        assert observed[arm].get('top_level') == 8
        _, original = sections((work/'fixture').read_bytes())
        _, encoded = sections(image.read_bytes())
        for name, (header, data) in original.items():
            if header[2] & 2 and header[1] != 8:
                assert data == encoded[name][1], (arm, name)
    assert observed['before'] == {'top_level': 8}, observed
    assert observed['after'] == dict(top_level=8, **expected), observed
    # Interior aliases and incompatible ELF extents refuse independently of
    # source type size. No invalid fixture is ever executed.
    for label, declaration in [
        ('interior', '.local interior_alias\\n.type interior_alias,@object\\n.set interior_alias,scalar.count+1\\n.size interior_alias,7'),
        ('wrong_extent', '.size scalar.count,4')]:
        native = source + ('\nasm("'+declaration+'");\n' if label == 'interior' else '')
        (work/(label+'.c')).write_text(native)
        run('clang-18', '-O1', '-g', '-fno-pie', '-no-pie',
            work/(label+'.c'), '-o', work/label)
        if label == 'wrong_extent':
            image = bytearray((work/label).read_bytes())
            _, areas = sections(image)
            header, entries = areas['.symtab']
            strings = areas['.strtab'][1]
            changed = 0
            for offset in range(0, len(entries), header[9]):
                name = struct.unpack_from('<I', entries, offset)[0]
                spelling = strings[name:strings.index(0, name)].decode()
                if spelling == 'scalar.count':
                    struct.pack_into('<Q', image, header[4]+offset+16, 4)
                    changed += 1
            assert changed == 1
            (work/label).write_bytes(image)
        run(args.after.resolve(), '-J', '-j1', '--btf_features=var,global_var', work/label)
        names = {line.split('\t')[0] for line in run(args.reader.resolve(), work/label).splitlines()}
        assert 'scalar.count' not in names, (label, names)
    # objcopy namespaces change ELF identities while keeping source DWARF
    # names. Reuse the product BTF reader; no test-specific type parser.
    root = Path(__file__).resolve().parents[3]
    function_reader = work/'native-functions'
    run('clang-18', '-O2', '-I'+str(root/'kernel/tools/lib'),
        '-I'+str(root/'kernel/tools/include/uapi'),
        root/'tools/aot/native_functions.c', '-l:libbpf.so.1', '-lelf', '-lz',
        '-o', function_reader)
    for label, alias, linked in [('namespaced', False, True),
                                 ('ambiguous', True, True),
                                 ('section-relative', False, False)]:
        source = work/(label+'.c')
        source.write_text('long original(long x){return x+13;}\n'
                          'long second(long x){return x*7;}\n'+
                          ('extern long alternate(long) __attribute__((alias("original")));\n'
                           if alias else ''))
        original, renamed = work/(label+'-source.o'), work/(label+'-renamed.o')
        run('clang-18', '-O1', '-g', '-gdwarf-4', '-ffreestanding', '-c',
            source, '-o', original)
        run('llvm-objcopy-18', '--prefix-symbols=renamed_', original, renamed)
        native = work/(label+'-native')
        if linked:
            run('ld.lld-18', '-e', 'renamed_original', renamed, '-o', native)
        else:
            native.write_bytes(renamed.read_bytes())
        for arm in ('before', 'after'):
            image = work/(label+'-'+arm)
            image.write_bytes(native.read_bytes())
            run(getattr(args, arm).resolve(), '-J', '-j1', image)
            names = set(run(function_reader, image).splitlines())
            expected = ({'renamed_second'} | (set() if alias else {'renamed_original'})) \
                if arm == 'after' and linked else set()
            assert names == expected, (label, arm, names)
            _, original_sections = sections(native.read_bytes())
            _, described_sections = sections(image.read_bytes())
            for name, (header, data) in original_sections.items():
                if header[2] & 2 and header[1] != 8:
                    assert data == described_sections[name][1], (label, arm, name)
    result = dict(representative_functions=10, newly_described=5,
                  negative_functions=5, allocation_controls=2,
                  top_level_unchanged=True, allocated_bytes_unchanged=True)
    (work/'summary.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


def test_relocatable_storage_ignores_debug_section_addresses(tmp_path):
    """A later loaded section must not bind into an earlier debug section."""
    import os
    import pytest
    from tests.toolchain import build
    encoder=os.environ.get('RT_STATIC_STORAGE_ENCODER')
    if not encoder:
        pytest.skip('set RT_STATIC_STORAGE_ENCODER to the patched upstream pahole')
    first=tmp_path/'first.c';second=tmp_path/'second.c'
    first.write_text('long callback(long x){return x+1;}\n')
    second.write_text('''extern long callback(long);
struct callbacks {long (*call)(long);};
static const struct callbacks methods __attribute__((used,section(".binding_methods")))={callback};
long use(long x){return (*(long (*const volatile *)(long))&methods.call)(x);}
''')
    for source in (first,second):
        subprocess.run(['clang-18','-O1','-g','-fno-pie','-c',source,
                        '-o',source.with_suffix('.o')],check=True)
    image=tmp_path/'native.o'
    subprocess.run(['ld.lld','-r',first.with_suffix('.o'),second.with_suffix('.o'),'-o',image],check=True)
    _,before=sections(image.read_bytes())
    names=list(before)
    assert names.index('.debug_info')<names.index('.binding_methods')
    subprocess.run([encoder,'-J','-j1','--btf_features=var,global_var',image],check=True)
    reader=build('native_set/test_static_storage_vars.cpp')
    rows=[line.split('\t') for line in subprocess.check_output([reader,image],text=True).splitlines()]
    method,=[row for row in rows if row[0]=='methods']
    assert method[2:5]==['.binding_methods','0','8']
    _,after=sections(image.read_bytes())
    for name,(header,data) in before.items():
        if header[2]&2 and header[1]!=8:
            assert after[name][1]==data
