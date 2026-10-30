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
from tools.aot.prepare import prepare as prepare_export
from tools.aot.sections import load_sections
from tools.aot.test_section_metadata import prepare_fixture, FAMILIES
from tools.kvm_guest import guest


@pytest.mark.guest
def test_section_metadata_jit_link_and_execution(request, tmp_path):
    supplied = os.environ.get('SECTION_EXPORT_DRIVER')
    if not supplied:
        pytest.skip('set SECTION_EXPORT_DRIVER to the image_export driver')
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'section-metadata'
    output.mkdir(parents=True, exist_ok=True)
    native, entries = prepare_fixture(tmp_path)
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
    def read(folder, name):
        return gzip.decompress((folder/'run'/(name+'.gz')).read_bytes())
    assert read(output/'export', 'export.rc').strip() == b'0', read(output/'export', 'export.stderr').decode()
    exports = collect(output/'export', tmp_path/'objects', native, None, None, sections=sections)
    for entry in exports:
        family = FAMILIES[int(entry['function'].split('_')[1])]
        assert entry['section'] == (family if family == '.custom.text' else family+'.'+entry['function'])
        obj = ELF(entry['object'])
        assert obj.sections[next(obj.functions())[2]].name == entry['section']
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    check = tmp_path/'check.c'
    check.write_text('#include <stdio.h>\n'+
        '\n'.join(f'extern long body_{i}(long);' for i in range(len(FAMILIES)))+
        '\nint main(void){'+''.join(f'if(body_{i}(17)!={18+i})return 1;' for i in range(len(FAMILIES)))+
        'puts("section bodies match native");return 0;}\n')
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
