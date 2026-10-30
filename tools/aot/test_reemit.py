"""Re-emission preserves its producer and refreshes retained compiler bytes."""
import json
import shutil
import subprocess

from tools.aot.elf import ELF
from tools.aot.reemit import reemit


def test_boot_reemit_owns_outputs_and_survives_producer_retirement(tmp_path):
    prepared, output = tmp_path/'producer', tmp_path/'recompiled'
    unit = prepared/'17'
    unit.mkdir(parents=True)
    ir = 'define i32 @boot() { ret i32 7 }\n'
    (unit/'load.bc').write_text(ir)
    (unit/'source.bc').write_text(ir)
    (unit/'program.o').write_bytes(b'original producer object')
    entries = [dict(target='boot', object=str(unit/'program.o'), program='boot', tier='auto'),
               dict(target='resident', object='unused', program='resident', tier='auto')]
    (prepared/'entries.json').write_text(json.dumps(entries))
    source, native = tmp_path/'native.c', tmp_path/'native.o'
    source.write_text('__attribute__((section(".init.text"))) int boot(void) { return 7; } '
                      'int resident(void) { return 3; }')
    subprocess.run(['clang-18', '-c', str(source), '-o', str(native)], check=True)
    results = reemit(prepared, native, {}, '/usr/bin/llc-18', output, jobs=1)
    assert len(results) == 1 and results[0][0]['rc'] == 0
    assert (unit/'program.o').read_bytes() == b'original producer object'
    assert [f[1] for f in ELF(output/'17/program.o', machine=247).functions()] == ['boot']
    # A stale retained backend input must not survive a second emission.
    (output/'17/compiled.o').write_bytes(b'stale backend bytes')
    reemit(prepared, native, {}, '/usr/bin/llc-18', output, jobs=1)
    assert not (output/'17/compiled.o').exists()
    shutil.rmtree(prepared)
    assert (output/'17/load.bc').read_text() == ir
