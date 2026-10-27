#!/usr/bin/env python3
"""Scope metadata is not an admission verdict or a proof of absent options."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='scope-records-', dir='/var/tmp/ebpfos-p') as directory:
        root = Path(directory)
        source = root/'source.ll.gz'
        source.write_bytes(gzip.compress(b'''
define i64 @absent() { ret i64 0 }
define i64 @empty() !ebpfos.verifier.scope !0 { ret i64 0 }
define i64 @composed() !ebpfos.verifier.scope !1 { ret i64 0 }
define i64 @unknown() !ebpfos.verifier.scope !2 { ret i64 0 }
define i64 @nonstring() !ebpfos.verifier.scope !3 { ret i64 0 }
declare i64 @external()
!0 = !{}
!1 = !{!"F", !"C", !"B", !"A", !"D", !"E", !"A"}
!2 = !{!"A", !"G"}
!3 = !{!"A", i32 1}
''', mtime=0))
        names = ['absent', 'empty', 'composed', 'unknown', 'nonstring']
        manifest = root/'manifest.tsv'
        manifest.write_text(''.join(f'{i}\t{name}\t{source}\n' for i, name in enumerate(names)))
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        before = set(root.iterdir())
        command = [str(args.tool.resolve()), '--records', str(manifest)]
        rows = [json.loads(line) for line in subprocess.check_output(command, text=True).splitlines()]
        assert [(r['id'], r['function']) for r in rows] == [(str(i), n) for i, n in enumerate(names)]
        assert [r['scope_record_status'] for r in rows] == ['absent', 'recorded', 'recorded', 'invalid', 'invalid']
        assert [r['verifier_scope_options'] for r in rows] == [None, [], list('ABCDEF'), None, None]
        assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
        assert set(root.iterdir()) == before
        for name in ['external', 'missing']:
            manifest.write_text(f'0\t{name}\t{source}\n')
            result = subprocess.run(command, capture_output=True)
            assert result.returncode == 5 and not result.stdout
    print('five metadata states and two absent-body controls pass; inputs unchanged; no code emitted')


if __name__ == '__main__':
    main()
