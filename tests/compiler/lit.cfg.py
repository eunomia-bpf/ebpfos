"""LLVM pass tests run by make test."""
import os
import json
from pathlib import Path
import shlex
import subprocess
import tempfile

import lit.formats

config.name = 'eBPFOS compiler'
config.test_format = lit.formats.ShTest()
config.suffixes = ['.ll', '.test']
config.test_source_root = os.path.dirname(__file__)
config.test_exec_root = tempfile.mkdtemp(prefix='ebpfos-lit-', dir='/var/tmp')
lit_config.note('execution directory: ' + config.test_exec_root)
Path(config.test_exec_root).mkdir(exist_ok=True)
root = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0, str(root))
from tests.toolchain import build
plugin = build('idioms/constant_loop_counts.cpp', plugin=True)
assembly = build('plan/x86_ir_pass.cpp', plugin=True)
loop_steps = build('plan/loop_steps.cpp', plugin=True)
config.environment['PYTHONPATH'] = str(root) + os.pathsep + str(root / 'tools/eval/whole_image')
config.environment['TMPDIR'] = '/var/tmp'
if 'EBPFOS_TEST_TOOLS' in os.environ:
    config.environment['EBPFOS_TEST_TOOLS'] = os.environ['EBPFOS_TEST_TOOLS']
for name in ('P_STOS_PLUGIN', 'P_MEMCPY_PLUGIN', 'P_MEMSET_PLUGIN'):
    config.environment[name] = str(assembly)
config.environment['P_LARGE_LOOP_PLUGIN'] = str(loop_steps)
configuration = os.environ.get('COMPILER_TEST_CONFIG')
overrides = json.loads(Path(configuration).read_text()) if configuration else {}
if configuration:
    config.environment['COMPILER_TEST_CONFIG'] = configuration
for case in json.loads((root / 'tests/compiler/cases.json').read_text()):
    available = not case['external'] and not case['unknown']
    for specification in case['args'].values():
        source = specification.get('source', '')
        if source.startswith('path:') and not Path(source[5:]).exists():
            available = False
    if available or case['path'] in overrides:
        name = case['path'].removesuffix('.py').replace('/', '__')
        config.available_features.add('case-' + name)
config.substitutions.extend([
    ('%python', sys.executable),
    ('%constant_loops', str(plugin)),
    ('%x86_lower', str(assembly)),
    ('%opt', 'opt-18'),
    ('%FileCheck', 'FileCheck-18'),
])
