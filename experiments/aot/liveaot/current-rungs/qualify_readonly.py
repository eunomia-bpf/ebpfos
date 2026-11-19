"""Build the current types pass and run its existing positive import KVM case.

Invoke with the project test Python and positional IMAGE COMPILER RAW paths.
The compiler input retains the other tools from the controlled comparison.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.aot.build import compile_pass
from tools.kvm_guest import write_case_arguments


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('image', 'compiler', 'raw'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    image, compiler, raw = (p.resolve() for p in (args.image, args.compiler, args.raw))
    raw.mkdir(parents=True, exist_ok=True)
    compile_pass(ROOT/'tools/componentizer/btf_type_pass.cpp', raw/'types.so',
                 libraries=('all',), extra_flags=(
                     '-fexceptions', '-std=c++17', '-I'+str(ROOT/'kernel/tools/lib'),
                     '-I'+str(ROOT/'kernel/tools/include'), '-l:libbpf.so.1',
                     '-lelf', '-lz', '-lzstd'))
    with tempfile.TemporaryDirectory(prefix='live-readonly-', dir='/var/tmp') as name:
        scratch = Path(name)
        profile = scratch/'compiler'
        profile.mkdir()
        for item in compiler.iterdir():
            if item.name != 'types.so':
                (profile/item.name).symlink_to(item)
        (profile/'types.so').symlink_to(raw/'types.so')
        env = dict(os.environ, PYTHONPATH=str(ROOT), TMPDIR=str(scratch),
                   EBPFOS_TEST_TOOLS=str(scratch/'tools'))
        guest_config = write_case_arguments(raw/'guest-config.json',
            'runtime/tests/test_section_metadata_kvm.py',
            ['--source-compiler', str(profile), '--codegen', str(compiler/'bpf-codegen')])
        with (raw/'pytest.log').open('wb') as log:
            return subprocess.call([
                sys.executable, '-m', 'pytest', '-q', '--guest',
                '--basetemp='+str(scratch/'test'), '--kernel-image='+str(image),
                '--guest-results='+str(raw/'kvm'),
                '--guest-config='+str(guest_config),
                'runtime/tests/test_section_metadata_kvm.py::test_header_layout_refresh_keeps_current_native_fields',
            ], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)


if __name__ == '__main__':
    raise SystemExit(main())
