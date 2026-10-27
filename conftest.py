"""Shared discovery and options for host and real guest tests."""
import tempfile
import os
import json
from pathlib import Path

import pytest
from tests.toolchain import build, libbpf

# Test scratch belongs on the node disk, including legacy TemporaryDirectory calls.
tempfile.tempdir = '/var/tmp'


def pytest_configure(config):
    if config.getoption('--guest'):
        return
    root = Path(__file__).resolve().parent
    work = Path('/var/tmp/orgt-test-tools')
    work.mkdir(exist_ok=True)
    sources = {
        'RT_LINK_UNITS_READER': 'component_link/link_units.cpp',
        'RT_NATIVE_ENTRY_RESERVER': 'native_set/reserve_entry_slots.cpp',
        'RT_NATIVE_ENTRY_BODIES': 'native_set/native_entry_bodies.cpp',
        'RT_NATIVE_VERSION_EXTRACTOR': 'component_link/native_version.cpp',
        'RT_SOURCE_EFFECTS_READER': 'effects/source_effects.cpp',
        'RT_NATIVE_IMPORT_GENERATOR': 'native_set/native_imports.cpp',
        'RT_NATIVE_IMAGE_VERSIONS': 'native_set/native_image_versions.cpp',
        'RT_NATIVE_VERSION_BTF': 'native_set/native_version_btf.cpp',
        'RT_NATIVE_SOURCE_NAMES': 'native_set/native_source_names.cpp',
        'RT_NATIVE_TYPE_WITNESSES': 'native_set/native_type_witnesses.cpp',
        'RT_NATIVE_TABLE_TYPES': 'native_set/complete_table_entry_types.cpp',
        'RT_NOMINAL_POPULATION': 'migrate/nominal_population.cpp',
        'RT_EPOCH_EQUIVALENCE': 'migrate/epoch_equivalence.cpp',
        'RT_NATIVE_EPOCH': 'migrate/native_epoch.cpp',
        'RT_STATIC_POPULATION': 'migrate/static_population.cpp',
        'RT_TASK_ROUTES': 'component_link/task_routes.cpp',
        'RT_SOURCE_POPULATION': 'migrate/source_population.cpp',
        'RT_NATIVE_SOURCE_DECLARATIONS': 'native_set/source_declarations.cpp',
    }
    for variable, relative in sources.items():
        if variable not in os.environ:
            plugin = variable in ('RT_SOURCE_POPULATION', 'RT_NATIVE_SOURCE_DECLARATIONS')
            options = dict(companions=('migrate/epoch_equivalence.cpp',),
                           defines=('EBPFOS_EPOCH_EQUIVALENCE_LIBRARY',)) if variable == 'RT_NATIVE_EPOCH' else {}
            os.environ[variable] = str(build(relative, plugin=plugin, **options))
    library = libbpf()
    if 'EBPFOS_TEST_SOURCE_UNITS' not in os.environ:
        splitter = build('whole_kernel/batch_units.cpp')
        units = splitter.with_name('units')
        if not units.exists() or units.resolve() != splitter:
            units.unlink(missing_ok=True)
            units.symlink_to(splitter)
        os.environ['EBPFOS_TEST_SOURCE_UNITS'] = str(units)
    os.environ.setdefault('EBPFOS_TEST_SOURCE_BTF', '/sys/kernel/btf/vmlinux')
    pahole = Path('/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole')
    for name, path in {
        'RT_TEST_SDK': root / 'kernel',
        'RT_TEST_LIBBPF': library,
        'RT_NATIVE_SDK': root / 'kernel',
        'RT_NATIVE_LIBBPF': library,
        'RT_NATIVE_PAHOLE': pahole if pahole.exists() else Path('/usr/bin/pahole'),
    }.items():
        os.environ.setdefault(name, str(path))


def pytest_addoption(parser):
    parser.addoption('--guest', action='store_true', help='run real KVM tests')
    parser.addoption('--kernel-image', type=Path, help='existing kernel bzImage')
    parser.addoption('--guest-results', type=Path, help='raw guest output directory')
    parser.addoption('--guest-config', type=Path, help='JSON mapping guest case directories to argument lists')


@pytest.fixture
def guest_arguments(request):
    config = request.config.getoption('--guest-config')
    case = request.node.path.parent.relative_to(Path(__file__).resolve().parent).as_posix()
    cases = json.loads(config.read_text()) if config else {}
    if case not in cases:
        pytest.skip('prepared inputs required: add ' + case + ' to --guest-config')
    arguments = list(cases[case])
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
