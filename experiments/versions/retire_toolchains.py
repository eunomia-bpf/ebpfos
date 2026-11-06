"""Retire the citation-checked VTOOLS copies; restore by renaming backups back."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from tools.jobs import HOME, client, task_request

ROOT = Path('/workspaces')
BACKUP = ROOT / '.agent-state/claude/version-removed-20261105'
CANDIDATES = [
    'repro-inputs/queued-input-retention/compiler',
    *('.agent-state/' + name for name in (
        'toolchain-archive.fx7Ijf', 'toolchain-clean.IoIJTS',
        'toolchain-cli.5vr7ws', 'toolchain-comparison.HxF4ay')),
    *('.agent-state/toolchain/' + key for key in '''
000e311b489e694f 00dd49bbf7aca492 0db516fcd994fee0 12ad28e1ecbac09a
1787e307cbcca267 1a61ba6c8002e85e 1f1bd7dc41edaf85 3140b3ebdbcc9455
361ea2be40ad8a2b 4a8f995ac8a6481e 4cb7e5568a4a37be 6ece72575066b055
7293a0519f4e2049 74d9a2de041e62fa 7a1aac8ac8fc9672 8623d87057728ded
8f3183880fd0669e 968625254bd0314a a7cd09abcd71e367 a8e92ffbc15425c8
aadc8caf4527cc69 afd179e127667197 b40dab757bcf84c2 c25460303831287b
e439923ca3fc4272 ef238371d50fb810 fe03220cdda7f2d3
'''.split()),
]


def main():
    # Only live use is rechecked here; the kept-receipt citation audit is in VTOOLS.md.
    uses = []
    for process in Path('/proc').iterdir():
        if not process.name.isdigit() or int(process.name) == os.getpid():
            continue
        try:
            uses.append((process / 'cmdline').read_bytes())
            uses.append((process / 'maps').read_bytes())
            for link in [process / 'cwd', process / 'exe', *(process / 'fd').iterdir()]:
                try:
                    uses.append(os.fsencode(link.readlink()))
                except OSError:
                    pass
        except OSError:
            continue
    for task in json.loads(client(HOME, 'status', '--json'))['tasks'].values():
        if 'Done' not in task['status']:
            uses.append(json.dumps(task).encode())
            request = task_request(task)
            if request.is_file():
                uses.append(request.read_bytes())
    BACKUP.mkdir(parents=True, exist_ok=True)
    receipt = BACKUP / 'VTOOLS-retirement.jsonl'
    with receipt.open('a') as log:
        for relative in CANDIDATES:
            source, target = ROOT / relative, BACKUP / relative
            status = 'already-archived' if target.exists() and not source.exists() else 'missing'
            if source.exists():
                # No copy/delete fallback: every move is an atomic same-volume rename.
                if target.exists():
                    status = 'preserved-backup-exists'
                elif any(os.fsencode(str(source)) in use for use in uses):
                    status = 'preserved-live'
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.rename(source, target)
                    status = 'archived'
            row = dict(source=str(source), backup=str(target), status=status,
                       observed_utc=datetime.now(timezone.utc).isoformat())
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)


if __name__ == '__main__':
    main()