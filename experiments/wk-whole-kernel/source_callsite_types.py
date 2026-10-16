"""Retain the compiler's optional pre-optimization call-type input."""
import gzip
import hashlib
import os
import json
from pathlib import Path

VARIABLE = 'EBPFOS_CHECKED_CALLSITE_TYPES'
INPUT = 'source-callsite-types'
BUNDLED = Path(__file__).resolve().with_name('source-callsite-types.json')


class SourceCallsiteTypes:
    def __init__(self, path=None):
        self.path = Path(path).resolve() if path else None

    @staticmethod
    def bundled_digest():
        return hashlib.sha256(BUNDLED.read_bytes()).hexdigest() if BUNDLED.is_file() else None

    @classmethod
    def configure(cls, args, identity=None, *, source_btf=None):
        explicit = getattr(args, 'source_callsite_types', None)
        # An old run had no such input; an inherited variable cannot change it.
        selected = explicit or (identity.get('source_callsite_types') if identity is not None
                                else os.environ.get(VARIABLE))
        # Fresh compiles use the frontend proof input from this compiler's
        # snapshot when it describes the source BTF. Historical replays retain
        # their recorded absence. Explicit inputs still reach the compiler's
        # strict BTF/checksum/prototype validation, including stale inputs.
        if not selected and identity is None and source_btf is not None and BUNDLED.is_file():
            expected = json.loads(BUNDLED.read_bytes()).get('source_btf_sha256')
            actual = hashlib.sha256(Path(source_btf).read_bytes()).hexdigest()
            if expected == actual:
                selected = BUNDLED
        result = cls(selected)
        if identity is not None and result.digest() != identity['input'].get(INPUT):
            raise RuntimeError('resume requires the recorded source callsite types; use fresh compilation after changing them')
        return result

    def digest(self):
        return hashlib.sha256(self.path.read_bytes()).hexdigest() if self.path else None

    def environment(self, env):
        result = {k:v for k,v in env.items() if k != VARIABLE}
        if self.path:
            result[VARIABLE] = str(self.path)
        return result

    def capture(self, build, raw):
        if not self.path:
            return {}
        data = self.path.read_bytes()
        target = build/'inputs/source-callsite-types.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        (raw/'source-callsite-types.json.gz').write_bytes(gzip.compress(data, mtime=0))
        self.path = target.resolve()
        return {INPUT: self.digest()}
