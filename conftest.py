"""Shared discovery and options for host and real guest tests."""
import tempfile
import os
import json
import resource
import shutil
import sys
from pathlib import Path

import pytest

collect_ignore = [str(Path(__file__).parent / row['path']) for row in
                  json.loads((Path(__file__).parent / 'tests/compiler/cases.json').read_text())]
sys.path.insert(0, str(Path(__file__).parent / 'tools/eval/whole_image'))
# Child Python helpers run from fixture directories as well as the checkout.
# Give them the same imports as the pytest controller.
os.environ['PYTHONPATH'] = str(Path(__file__).resolve().parent) + (
    os.pathsep + os.environ['PYTHONPATH'] if os.environ.get('PYTHONPATH') else '')
bpftool = Path('/workspaces/store/trees/edit-loop-native/build/tools/bpf/bpftool/bpftool')
if shutil.which('bpftool') is None and bpftool.is_file():
    os.environ['PATH'] = str(bpftool.parent) + os.pathsep + os.environ.get('PATH', '')

# Test scratch belongs on the node disk, including legacy TemporaryDirectory calls.
tempfile.tempdir = '/var/tmp'
os.environ['TMPDIR'] = '/var/tmp'
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def pytest_configure(config):
    if config.getoption('--guest'):
        return
    if config.args and all(str(path).split('::', 1)[0].startswith('tools/eval') for path in config.args):
        return
    work = Path(os.environ.get('EBPFOS_TEST_TOOLS', '/var/tmp/orgt-test-tools'))
    work.mkdir(exist_ok=True)
    pahole = Path('/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole')
    os.environ.setdefault('RT_NATIVE_PAHOLE', str(pahole if pahole.exists() else Path('/usr/bin/pahole')))


def pytest_addoption(parser):
    parser.addoption('--guest', action='store_true', help='run real KVM tests')
    parser.addoption('--kernel-image', type=Path, help='existing kernel bzImage')
    parser.addoption('--guest-results', type=Path, help='raw guest output directory')
    parser.addoption('--runtime-tree', type=Path, help='shared persistent tree for runtime controls')
    parser.addoption('--source-baseline', action='store_true', help='expect the Native source-address baseline refusals')
    parser.addoption('--image-link-inputs', type=Path, help='prepared image-link fixture directory')
    parser.addoption('--tier-loader', type=Path, help='existing image-link loader for tier controls')
    parser.addoption('--aot-export', type=Path, help='existing exporter for empty-plan controls')
    parser.addoption('--minimal-holders-inputs', type=Path, help='prepared reader and source/native holder inputs')
    parser.addoption('--guest-config', type=Path, help='JSON mapping guest node IDs, test files or case directories to argument lists')


@pytest.fixture
def guest_arguments(request):
    from tools.kvm_guest import case_arguments
    config = request.config.getoption('--guest-config')
    case = request.node.path.parent.relative_to(Path(__file__).resolve().parent).as_posix()
    arguments = case_arguments(config, request.node.nodeid)
    if arguments is None:
        pytest.skip('prepared inputs required: add ' + case + ' to --guest-config')
    arguments = list(arguments)
    if '--out' not in arguments:
        output = request.config.getoption('--guest-results')
        if output is None:
            pytest.fail('provide --guest-results for raw KVM evidence')
        output.mkdir(parents=True, exist_ok=True)
        arguments += ['--out', str(output / request.node.path.parent.name)]
    return arguments


def pytest_collection_modifyitems(config, items):
    guest = config.getoption('--guest')
    selected = [item for item in items if ('guest' in item.keywords) == guest]
    deselected = [item for item in items if ('guest' in item.keywords) != guest]
    items[:] = selected
    config.hook.pytest_deselected(items=deselected)
