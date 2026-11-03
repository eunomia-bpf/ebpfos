"""A bisection keeps its exported bytes when the exporting lane retires them."""
import gzip
from pathlib import Path
import struct
import subprocess

from tools.aot.bisect_inputs import prepare
from tools.aot.elf import ELF


def test_pin_and_raw_export_recovery_survive_owner_retirement(tmp_path):
    source, obj = tmp_path/'source.c', tmp_path/'source.o'
    source.write_text('int sample(void) { return 7; }')
    subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-c', str(source), '-o', str(obj)], check=True)
    raw_object = ELF(obj)
    function = next(raw_object.functions())
    raw_object.add_section('.bpf.aot.offsets', struct.pack('<II', 0, function[4]))
    raw_object.write(obj)
    exports, raw = tmp_path/'exports', tmp_path/'raw'
    missing = exports/'batch-000/objects/entry-0-1.o'
    archive = raw/'batch-000/run/objects/entry-0-1.o.gz'
    archive.parent.mkdir(parents=True)
    archive.write_bytes(gzip.compress(obj.read_bytes()))
    pool = tmp_path/'constants.o'
    pool.write_bytes(b'original constant bytes')
    entries = [dict(function='sample', object=str(missing), data=str(pool), tier='trusted')]
    pinned, restored = prepare(entries, obj, exports, raw, tmp_path/'pinned')
    assert restored == 1
    pool.unlink()
    recovered = ELF(pinned[0]['object'])
    assert next(recovered.functions())[1] == 'sample'
    assert recovered.sections[next(recovered.functions())[2]].data == raw_object.sections[function[2]].data
    assert Path(pinned[0]['data']).read_bytes() == b'original constant bytes'
    # An ordinary existing exported file is pinned without another producer.
    final, restored = prepare(pinned, obj, exports, raw, tmp_path/'second-consumer')
    # The exporter can overwrite its path as well as retire its directory.
    Path(pinned[0]['object']).write_bytes(b'exporter started a new generation')
    assert next(ELF(final[0]['object']).functions())[1] == 'sample'
    Path(pinned[0]['object']).unlink()
    assert restored == 0 and next(ELF(final[0]['object']).functions())[1] == 'sample'


def test_repin_replaces_stale_backend_bytes_and_constant_pools(tmp_path):
    source, obj = tmp_path/'source.c', tmp_path/'source.o'
    def compile(value):
        source.write_text(f'int sample(void) {{ return {value}; }}')
        subprocess.run(['clang-18', '-O2', '-c', str(source), '-o', str(obj)], check=True)
    compile(1)
    pool = tmp_path/'constants.o'
    pool.write_bytes(b'old constants')
    entries = [dict(function='sample', object=str(obj), data=str(pool))]
    output = tmp_path/'pinned'
    pinned, _ = prepare(entries, obj, tmp_path, tmp_path, output)
    previous = Path(pinned[0]['object']).read_bytes()
    compile(2)
    pool.write_bytes(b'new constants')
    pinned, _ = prepare(entries, obj, tmp_path, tmp_path, output)
    assert Path(pinned[0]['object']).read_bytes() == obj.read_bytes() != previous
    assert Path(pinned[0]['data']).read_bytes() == b'new constants'
