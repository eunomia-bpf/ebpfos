"""LLVM pass tests run by make test."""
import os
from pathlib import Path
import shlex
import subprocess

import lit.formats

config.name = 'eBPFOS compiler'
config.test_format = lit.formats.ShTest()
config.suffixes = ['.ll', '.test']
config.test_source_root = os.path.dirname(__file__)
config.test_exec_root = '/var/tmp/orgt-lit'
Path(config.test_exec_root).mkdir(exist_ok=True)
root = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0, str(root))
from tests.toolchain import build
plugin = build('idioms/constant_loop_counts.cpp', plugin=True)
config.environment['PYTHONPATH'] = str(root)
config.substitutions.extend([
    ('%python', sys.executable),
    ('%constant_loops', str(plugin)),
    ('%opt', 'opt-18'),
    ('%FileCheck', 'FileCheck-18'),
])
