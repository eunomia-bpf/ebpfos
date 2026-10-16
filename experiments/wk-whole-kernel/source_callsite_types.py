"""Retain the compiler's optional pre-optimization call-type input."""
import gzip
import hashlib
import os
from pathlib import Path

VARIABLE = 'EBPFOS_CHECKED_CALLSITE_TYPES'
INPUT = 'source-callsite-types'


class SourceCallsiteTypes:
    def __init__(self, path=None):
        self.path = Path(path).resolve() if path else None

    @classmethod
    def configure(cls, args, identity=None):
        explicit = getattr(args, 'source_callsite_types', None)
        # An old run had no such input; an inherited variable cannot change it.
        selected = explicit or (identity.get('source_callsite_types') if identity is not None
                                else os.environ.get(VARIABLE))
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
