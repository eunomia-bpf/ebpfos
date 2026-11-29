"""Check every commit-looking token in the digest against what can answer without a fetch.

The kernel submodule is a blob:none partial clone, so `cat-file` on an absent
object starts a 1-1.4 GB lazy download (docs/lessons/kernel-object-read-fetches-1gb.md).
Every kernel query here sets GIT_NO_LAZY_FETCH=1, and a token counts as cited
when any of three things answers locally: a commit in this repository, a commit
in the kernel submodule, or a retained patch file named after it.

Usage: python3 experiments/measure/paper-host-analyses-20261122/check-digest-tokens.py
Exit code 1 when a token resolves through none of the three, so the digest can
quote a commit whose body was never retained.
"""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DIGEST = ROOT/'docs/paper-1201/evidence-digest.md'
GUARD = dict(os.environ, GIT_NO_LAZY_FETCH='1')
TOKEN = re.compile(r'(?<![0-9a-f])([0-9a-f]{10}|[0-9a-f]{12})(?![0-9a-f])')
# Tokens the digest names itself as unretainable identities, with the reason it gives.
UNRETAINED = {'621aff8d1b': 'namei_ext source-tree object; digest row 25 says it is no longer available'}
# A decimal measurement such as "6.2060187345 s" reads as a 10-digit run.
DECIMAL = re.compile(r'\d\.' + TOKEN.pattern.replace('(?<![0-9a-f])','',1) + r'\s*(?:s|ms|us|ns|B|KiB|MiB)\b')


def is_commit(repository, token):
    return subprocess.run(['git', '-C', str(repository), 'cat-file', '-e', token + '^{commit}'],
                          capture_output=True, env=GUARD).returncode == 0


def retained_patch(token):
    """The rule's substitute for reading an upstream object."""
    for folder in (ROOT/'experiments/case5-verified-view/view-selection-20261128',
                   ROOT/'experiments/usecases/uc2-agent-self-change/memory-safety-fixes-20261127/discovery',
                   ROOT/'experiments/final-real-applications/upstream-diffs'):
        if folder.is_dir() and any(path.name.startswith(token) for path in folder.iterdir()):
            return True
    return False


def main():
    text = DIGEST.read_text(encoding='utf-8')
    measured = {match.group(1) for match in DECIMAL.finditer(text)}
    tokens = sorted(set(TOKEN.findall(text)) - measured)
    rows = []
    for token in tokens:
        if is_commit(ROOT, token):
            how = 'repository'
        elif is_commit(ROOT/'kernel', token):
            how = 'kernel'
        elif retained_patch(token):
            how = 'patch'
        elif token in UNRETAINED:
            how = 'unretained'
        else:
            how = 'UNRESOLVED'
        rows.append((token, how))
    for token, how in rows:
        if how in ('patch', 'kernel', 'UNRESOLVED'):
            print(f'{token} {how}')
    missing = [token for token, how in rows if how == 'UNRESOLVED']
    print(f'{len(tokens)} tokens, {len(missing)} unresolved: {missing}')
    for token, why in UNRETAINED.items():
        if any(name == token for name, _ in rows):
            print(f'{token} named unretainable: {why}')
    return 1 if missing else 0


if __name__ == '__main__':
    raise SystemExit(main())