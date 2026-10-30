"""Export sectioned source bodies with the real kernel JIT, link and execute."""
import gzip
import json
import os
from pathlib import Path
import subprocess

import pytest

from runtime.link.image import prepare
from tools.aot.elf import ELF
from tools.aot.export import collect
from tools.aot.frames import frames
from tools.aot.link import link
from tools.aot.place_sections import place
from tools.aot.prepare import prepare as prepare_export
from tools.aot.sections import load_sections
from tools.aot.test_section_metadata import prepare_fixture, FAMILIES
from tools.kvm_guest import guest


def read(folder, name):
    return gzip.decompress((folder/'run'/(name+'.gz')).read_bytes())


def export_fixture(tmp_path, output, kernel, supplied, native, entries):
    prepared = tmp_path/'prepared'
    prepare(entries, prepared, frame_reader=frames)
    (prepared/'entries.json').write_text(json.dumps(entries)+'\n')
    prepare_export(prepared, prepared/'export')
    files = {name: Path(path) for name, path in json.loads((prepared/'export/files.json').read_text()).items()}
    sections = load_sections(files)
    files['image_export'] = Path(supplied)
    guest(tmp_path/'export-guest', output/'export', kernel, files,
          '/image_export /image.tsv /output/objects > /output/export.stdout 2> /output/export.stderr\n'
          'echo $? > /output/export.rc\n', 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)
    assert read(output/'export', 'export.rc').strip() == b'0', read(output/'export', 'export.stderr').decode()
    return collect(output/'export', tmp_path/'objects', native, None, None, sections=sections)


def execute_pair(tmp_path, output, kernel, native, linked, source):
    check = tmp_path/'check.c'
    check.write_text(source)
    thunk = tmp_path/'return.S'
    thunk.write_text('.text\n.globl __x86_return_thunk\n__x86_return_thunk: ret\n'
                     '.section .note.GNU-stack,"",@progbits\n')
    for label, obj in [('native', native), ('jit', linked)]:
        subprocess.run(['clang-18', '-static', check, obj, thunk, '-o', tmp_path/label], check=True)
    guest(tmp_path/'execution-guest', output/'execution', kernel,
          {label: tmp_path/label for label in ('native', 'jit')},
          '/native > /output/native.stdout\necho $? > /output/native.rc\n'
          '/jit > /output/jit.stdout\necho $? > /output/jit.rc\n', 'run',
          memory_mib=2048, timeout_seconds=180, retire_staging=True)
    for label in ('native', 'jit'):
        assert read(output/'execution', label+'.rc').strip() == b'0'
    assert read(output/'execution', 'native.stdout') == read(output/'execution', 'jit.stdout')


@pytest.mark.guest
def test_section_metadata_jit_link_and_execution(request, tmp_path):
    supplied = os.environ.get('SECTION_EXPORT_DRIVER')
    if not supplied:
        pytest.skip('set SECTION_EXPORT_DRIVER to the image_export driver')
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'section-metadata'
    output.mkdir(parents=True, exist_ok=True)
    native, entries = prepare_fixture(tmp_path)
    exports = export_fixture(tmp_path, output, kernel, supplied, native, entries)
    for entry in exports:
        family = FAMILIES[int(entry['function'].split('_')[1])]
        assert entry['section'] == (family if family == '.custom.text' else family+'.'+entry['function'])
        obj = ELF(entry['object'])
        assert obj.sections[next(obj.functions())[2]].name == entry['section']
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked, '#include <stdio.h>\n'+
        '\n'.join(f'extern long body_{i}(long);' for i in range(len(FAMILIES)))+
        '\nint main(void){'+''.join(f'if(body_{i}(17)!={18+i})return 1;' for i in range(len(FAMILIES)))+
        'puts("section bodies match native");return 0;}\n')


@pytest.mark.guest
def test_retained_mixed_lifetime_helper_jit_link_and_execution(request, tmp_path):
    supplied = os.environ.get('SECTION_EXPORT_DRIVER')
    if not supplied:
        pytest.skip('set SECTION_EXPORT_DRIVER to the image_export driver')
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'mixed-helper'
    output.mkdir(parents=True, exist_ok=True)
    source, obj, native = (tmp_path/name for name in ('source.c', 'source.o', 'native.o'))
    # Retained load objects predate section metadata. Their source roots live
    # in init/ref text, and their newly outlined helper has no native body.
    source.write_text('__attribute__((noinline)) long helper(long x){return x+7;}\n'
        '__attribute__((section("syscall"))) long boot(void *ctx){return helper(11);}\n'
        '__attribute__((section("syscall"))) long resident(void *ctx){return helper(17);}\n'
        'char LICENSE[] __attribute__((section("license"),used))="GPL";\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstack-size-section',
                    '-c', source, '-o', obj], check=True)
    controls = [('untouched', 'test %rdi,%rdi', 'jz', 'boot'),
                ('native_jump', '', 'jmp', 'boot'),
                ('native_loop', 'mov %rdi,%rcx', 'loop', 'boot'),
                ('native_jecxz', 'mov %rdi,%rcx', 'jecxz', 'resident')]
    assembly = '.text\n'
    for name, setup, branch, target in controls:
        assembly += (f'.globl {name}\n.type {name},@function\n{name}:\n{setup}\n'
                     f'{branch} .L{target}\nmov $31,%eax\nret\n.size {name},.-{name}\n')
    assembly += '.set .Lboot,boot\n.set .Lresident,resident\n'
    source.write_text('long boot(void){return 18;}\nlong resident(void){return 24;}\n'
                      '__asm__('+json.dumps(assembly)+');\n')
    subprocess.run(['clang-18', '-O2', '-c', source, '-o', native], check=True)
    entries = [dict(object=str(obj), program=name, target=name, tier='auto')
               for name in ('boot', 'resident')]
    exports = export_fixture(tmp_path, output, kernel, supplied, native, entries)
    # Use the same upstream decoder builder as the host placement controls.
    from tools.aot.x86 import build_decoder
    from tests.toolchain import ROOT
    decoder = tmp_path/'decoder.so'
    build_decoder(ROOT/'kernel', ROOT/'.build/kernel-x86_64', decoder)
    placed, _ = place(exports, native, {'boot': '.init.text', 'resident': '.ref.text'}, decoder, tmp_path/'placed')
    assert next(e for e in placed if e['function'] == 'helper')['section'] == '.text.helper'
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=placed, decoder=decoder)
    from tools.aot.link import read_tiers
    assert next(r for r in read_tiers(tmp_path/'tiers.csv') if r['function'] == 'untouched')['tier'] == 'native'
    execute_pair(tmp_path, output, kernel, native, linked,
        '#include <stdio.h>\nextern long boot(void),resident(void);\n'
        'extern long untouched(long),native_jump(long),native_loop(long),native_jecxz(long);\n'
        'int main(void){if(boot()!=18||resident()!=24||untouched(0)!=18||untouched(1)!=31||'
        'native_jump(0)!=18||native_loop(2)!=18||native_loop(1)!=31||'
        'native_jecxz(0x100000000L)!=24||native_jecxz(1)!=31)return 1;'
        'puts("shared helper matches native");return 0;}\n')
