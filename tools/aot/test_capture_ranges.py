"""Runtime constants belong to the instruction's function, not its section."""
import json
import subprocess

from tools.aot.capture_sites import bind
from tools.aot.elf import ELF, RELA


def test_neighbour_in_shared_text_does_not_inherit_a_runtime_capture(tmp_path):
    source, native = tmp_path/'native.c', tmp_path/'native.o'
    source.write_text('int before(void) { return 11; }\n'
        'static __attribute__((used)) int patched(void) { return 17; }\n'
        'int neighbour(void) { return 19; }\n'
        'asm(".pushsection runtime_ptr_USER_PTR_MAX,\\\"a\\\"\\n"\n'
        '    ".long patched+1-.\\n.popsection");\n')
    subprocess.run(['clang-18', '-O2', '-fno-function-sections', '-c', source,
                    '-o', native], check=True)
    image = ELF(native)
    table = next(s for s in image.sections if s.header[1] == 4 and
                 image.sections[s.header[7]].name == 'runtime_ptr_USER_PTR_MAX')
    _, info, addend = RELA.unpack(table.data)
    assert image.symbols[info >> 32][1] & 15 == 3  # section symbol + instruction offset
    assert addend > 1
    prepared = tmp_path/'prepared'
    prepared.mkdir()
    (prepared/'preparation.csv').write_text('id,function,status\n')
    manifest, output = tmp_path/'manifest.json', tmp_path/'bound.json'
    entry = dict(function='neighbour', object=str(native), tier='trusted')
    manifest.write_text(json.dumps([entry]))
    # No compiler input exists for the neighbour, since it has no capture.
    bind(native, prepared, manifest, tmp_path/'unused-compiler', output)
    assert json.loads(output.read_text()) == [entry]
