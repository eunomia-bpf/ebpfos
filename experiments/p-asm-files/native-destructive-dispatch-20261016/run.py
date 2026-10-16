#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Consolidated reproduction of the native-refresh/checked-boundary KVM class.

Consume the matched image and the family/load binaries built from the generic
refresh test and load.c. Does not run an admission batch or scheduler originals.
"""
from pathlib import Path
import argparse
import sys

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tools/componentizer/native_set'))
from user_window_run import guest

parser = argparse.ArgumentParser(description=__doc__)
for name in ('image', 'family', 'load', 'scratch', 'raw'):
    parser.add_argument('--' + name, type=Path, required=True)
args = parser.parse_args()
args.scratch.mkdir(parents=True, exist_ok=True)
args.raw.mkdir(parents=True, exist_ok=True)
result = guest(args.raw, args.scratch, args.image,
               {'family': args.family, 'guard-load': args.load},
               ['/family > /output/execution.log 2>&1',
                'rc=$?; if [ "$rc" = 0 ]; then /guard-load >> /output/execution.log 2>&1; rc=$?; fi',
                'echo "$rc" > /output/execution.rc'], 'dispatch-effects')
text = result['execution.log'].decode()
assert 'native refresh: 16384 complete return/state pairs, 0 differences' in text
assert 'destructive kfunc calls require CAP_SYS_BOOT' in text
assert 'P_TYPED_INVALID_TARGET,0,1' in text
kernel = result['kernel.log'].decode()
assert 'native kfunc set: count=8459 registration=0 replacement=0' in kernel
print(text)
