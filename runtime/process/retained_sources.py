"""Read a diagnostic's original native-builder source IR after SDK cache loss."""
import gzip
import json
from pathlib import Path


def inputs(args, kind):
    path = getattr(args, 'source_inputs', None)
    if path is None:
        return None
    path = Path(path).resolve()
    return [(path.parent / name).resolve() for name in json.loads(path.read_text())[kind]]


def prepare(source, work, out, run):
    data = source.read_bytes()
    if source.suffix == '.gz':
        data = gzip.decompress(data)
    original, prepared = work / 'original.frontend.bc', work / 'original.bc'
    original.write_bytes(data)
    # The same ordinary source simplification used by compile_units.
    run('retained-source-locals', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', original, '-o', prepared])
    (out / 'original.frontend.bc.gz').write_bytes(gzip.compress(data))
    (out / 'original.bc.gz').write_bytes(gzip.compress(prepared.read_bytes()))
    return prepared
