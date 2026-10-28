#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Keep original native flags and argument contracts when composing exports."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    work = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    merge = args.tool.resolve()
    checks = []
    original=('NATIVE_FUNCTION(helper, helper, KF_DESTRUCTIVE)\n'
              'NATIVE_ARG(helper, 1, "arg:nonnull")\n'
              'NATIVE_ALIAS("source.alias", helper)\n'
              'NATIVE_FUNCTION(other, other, KF_SLEEPABLE)\n'
              'NATIVE_PROTOTYPE(other)\n'
              'NATIVE_FUNCTION(source_call, native_call, 0)\n')
    replacement=('NATIVE_FUNCTION(helper, exported, KF_DESTRUCTIVE)\n'
                 'NATIVE_ARG(exported, 1, "arg:nonnull")\n')
    (work/'merge-original.def').write_text(original)
    def merge_check(label,fragment,accept=True,extra=()):
        (work/'merge-fragment.def').write_text(fragment)
        p=subprocess.run([merge,work/'merge-original.def',work/'merged.def',
                          work/'merge-fragment.def',*extra],capture_output=True)
        (work/(label+'.log')).write_bytes(p.stdout+p.stderr)
        assert (p.returncode==0)==accept,label
        checks.append(label)
    merge_check('complete registration directives survive',replacement)
    merged=(work/'merged.def').read_text()
    assert 'NATIVE_PROTOTYPE(other)' in merged
    assert 'NATIVE_ALIAS("source.alias", exported)' in merged
    assert 'NATIVE_FUNCTION(source_call, native_call, 0)' in merged
    assert 'NATIVE_ARG(exported, 1, "arg:nonnull")' in merged
    merge_check('lost buffer or lifetime contract refuses',replacement.splitlines()[0]+'\n',False)
    merge_check('changed parameter contract refuses',replacement.replace('arg:nonnull','arg:nullable'),False)
    merge_check('changed native flags refuse',replacement.replace('KF_DESTRUCTIVE','0'),False)
    merge_check('undeclared replacement refuses',replacement.replace('helper, exported','absent, exported'),False)
    merge_check('repeated replacement refuses',replacement,False,[work/'merge-fragment.def'])
    print(json.dumps(dict(status='PASS', checks=checks)))
