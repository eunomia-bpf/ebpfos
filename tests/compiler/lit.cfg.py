"""LLVM pass tests run by make test."""
import os
import json
from pathlib import Path
import subprocess
import tempfile
import shlex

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
from tests.toolchain import kernel_build
from tools import toolchain
plugin = toolchain.path('test-idioms-constant_loop_counts-plugin')
assembly = toolchain.path('test-plan-x86_ir_pass-plugin')
# Cases run from a temporary directory and may import host test dependencies.
paths = [str(root), str(root / 'tools/eval/whole_image')]
paths.extend(os.path.abspath(p) for p in os.environ.get('PYTHONPATH', '').split(os.pathsep) if p)
config.environment['PYTHONPATH'] = os.pathsep.join(paths)
config.environment['TMPDIR'] = '/var/tmp'
configuration = lit_config.params.get('compiler-config')
runtime_tree = lit_config.params.get('runtime-tree')
build = kernel_build(runtime_tree)
overrides = json.loads(Path(configuration).read_text()) if configuration else {}
for case in json.loads((root / 'tests/compiler/cases.json').read_text()):
    available = not case['external'] and not case['unknown']
    for specification in case['args'].values():
        if 'kernel_build' in specification and not (build / specification['kernel_build']).is_file():
            available = False
    if available or case['path'] in overrides:
        name = case['path'].removesuffix('.py').replace('/', '__')
        config.available_features.add('case-' + name)
config.substitutions.extend([
    ('%compiler_case', shlex.join([sys.executable, '-m', 'tests.compiler.run_case',
                                 *(['--config', str(configuration)] if configuration else []),
                                 *(['--runtime-tree', runtime_tree] if runtime_tree else [])])),
    ('%python', sys.executable),
    ('%constant_loops', str(plugin)),
    ('%x86_lower', str(assembly)),
    ('%opt', 'opt-18'),
    ('%FileCheck', 'FileCheck-18'),
])
