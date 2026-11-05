"""Run existing section/component/backend checks with their committed recipe environment.

The narrow pytest options avoid the unrelated shared autouse tool build and
the unrelated receipt-writer plugin. Selected checks live in the test module.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import pytest
from tools.kvm_guest import wait_for_guest_memory


class GuestOptions:
    def __init__(self, mode):
        self.mode = mode
        self.calls = []

    @pytest.fixture
    def guest_arguments(self):
        return self.arguments

    def pytest_addoption(self, parser):
        parser.addoption('--kernel-image', type=Path)
        parser.addoption('--guest-results', type=Path)

    def pytest_runtest_setup(self, item):
        if self.mode == 'after':
            subprocess.run(['free', '-g'], check=True)
            wait_for_guest_memory('TREE BACKLOG-032', minimum=12)

    def pytest_runtest_logreport(self, report):
        if report.when == 'call':
            self.calls.append(dict(test=report.nodeid, outcome=report.outcome))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mode', choices=('before', 'after'), required=True)
    parser.add_argument('--census-compiler', type=Path)
    parser.add_argument('--test', choices=('no-debug', 'constant', 'component', 'provider', 'bit-count'))
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    recipe = json.loads((ROOT/'experiments/aot/section/config.json').read_text())
    # Qualify what the recipe supplies, without accidental ambient tools.
    for name in ('SECTION_SYMBOL_EXPORT_DRIVER', 'WK_NATIVE_CODEGEN', 'SECTION_CENSUS_COMPILER'):
        os.environ.pop(name, None)
    test_tools = os.environ.get('EBPFOS_TEST_TOOLS', str(out/'tools'))
    os.environ.update(recipe['test_environment'])
    if args.census_compiler is not None:
        os.environ['SECTION_CENSUS_COMPILER'] = str(args.census_compiler.resolve())
    os.environ['EBPFOS_TEST_TOOLS'] = test_tools
    options = GuestOptions(args.mode)
    tests = ('test_no_source_debug_info_exports_btf_and_calls_native',
             'test_guest_constant_import_executes_original_initializer')
    test_module = 'runtime/tests/test_section_metadata_kvm.py'
    if args.test == 'bit-count':
        test_module = 'tools/componentizer/whole_kernel/test_bit_count_guest.py'
        tests = ('test_bit_counts_guest',)
        options.arguments = ['--work', str(out/'work'), '--out', str(out/'raw'),
            '--image', recipe['kernel_image'], '--codegen', os.environ['WK_NATIVE_CODEGEN']]
    elif args.test == 'provider':
        tests = ('test_native_provider_assembly_does_not_enter_bpf',)
    elif args.test == 'component':
        tests = ('test_in_place_guest_import_closure_executes_compiled_callees',)
    elif args.test:
        tests = (tests[args.test == 'constant'],)
    arguments = ['--noconftest', '-o', 'addopts=--import-mode=importlib --tb=short -ra',
                 '-q', '-s', '--kernel-image', recipe['kernel_image'],
                 '--guest-results', str(out/('raw-'+args.mode)),
                 '--basetemp='+str(out/('pytest-'+args.mode))]
    arguments += [test_module+'::'+test for test in tests]
    rc = pytest.main(arguments, plugins=[options])
    summary = dict(mode=args.mode, pytest_exit=int(rc), calls=options.calls,
                   recipe_environment=recipe['test_environment'],
                   census_override=os.environ.get('SECTION_CENSUS_COMPILER'))
    (out/(args.mode+'-summary.json')).write_text(json.dumps(summary, indent=2)+'\n')
    wanted = 'skipped' if args.mode == 'before' else 'passed'
    assert rc == 0 and [row['outcome'] for row in options.calls] == [wanted]*len(tests), summary


if __name__ == '__main__':
    main()
