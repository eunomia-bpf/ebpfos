"""Replay the production source pass over the retained real LLVM input."""
import importlib.util
from pathlib import Path
import subprocess
spec = importlib.util.spec_from_file_location('storage_tests', 'tests/test_source_pointer_storage.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
case = module.SourcePointerStorageTests
case.setUpClass()
try:
    source = Path('.build/selfhost-successor-load-image-compiler-kvm-v82/successor.resolved.ll')
    output = Path('/tmp/source-pointer-array-v82.ll')
    result = subprocess.run([str(case.binary), str(source), 'all', str(output)],
                            check=True, text=True, capture_output=True)
    print('v82 materialized loads:', result.stdout.strip())
    subprocess.run(['opt', '-passes=verify', '-disable-output', str(output)], check=True)
    print('LLVM verification: PASS')
finally:
    case.tearDownClass()
