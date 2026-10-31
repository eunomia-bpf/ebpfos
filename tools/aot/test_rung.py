"""A rung uses one Kbuild directory; output tests do not require a timing clock."""
import gzip
import argparse
import json
from pathlib import Path
import subprocess

import pytest

from tools.aot import rung
from tools.eval.whole_image import image_workloads as boot


def function_inputs(arguments):
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    options = parser.parse_args(arguments)
    return json.loads(options.config.read_text()), options.out


@pytest.mark.function_check
@pytest.mark.guest
@pytest.mark.parametrize('level', range(1, 7))
def test_rung_source_compiles_and_loads(tmp_path, guest_arguments, level):
    config, output = function_inputs(guest_arguments)
    case = config['rungs'][str(level)]
    # The prepared transaction must consume this compilation's objects. A
    # saved compilation receipt or an unrelated smoke object cannot replace it.
    if not case.get('compile_and_load'):
        pytest.fail('IMAGE: no production compile-to-load workload recipe for '+case['name'])
    recipe = case['compile_and_load']
    raw = output / ('compile-'+case['name'])
    raw.mkdir(parents=True, exist_ok=True)
    for index, command in enumerate(recipe['commands']):
        result = subprocess.run(command, capture_output=True)
        (raw / f'{index}.stdout').write_bytes(result.stdout)
        (raw / f'{index}.stderr').write_bytes(result.stderr)
        result.check_returncode()
    boot.run({**recipe['runtime'], 'cycles': 1}, raw, tmp_path/'runtime')


@pytest.mark.function_check
@pytest.mark.guest
@pytest.mark.parametrize('level', range(1, 7))
def test_rung_aot_boot_matches_native(tmp_path, guest_arguments, level):
    config, output = function_inputs(guest_arguments)
    case = config['rungs'][str(level)]
    recipe = json.loads(Path(case['config']).read_text())
    recipe.setdefault('aot_image', str(Path(recipe['inputs'])/'aot.bzImage'))
    # Let the guest runner report missing images and real boot/workload errors.
    boot.run({**recipe, 'mode': 'jit', 'cycles': 1},
             output/('boot-'+case['name']), tmp_path/'boots')


@pytest.mark.function_check
@pytest.mark.guest
def test_full_configuration_aot_boot(tmp_path, guest_arguments):
    config, output = function_inputs(guest_arguments)
    from tools.aot.btf import required_ids, resolve, record_sizes
    from tools.aot.link import link
    supplied = config['full_link']
    entries = json.loads(Path(supplied['manifest']).read_text())
    ids = resolve(supplied['btf_ids_tool'], supplied['btf_image'], required_ids(entries))
    widths = record_sizes(supplied['btf_ids_tool'], supplied['btf_image'])
    link(supplied['native_object'], tmp_path/'vmlinux.o', tmp_path/'tiers.csv',
         replacements=entries, btf_ids=ids, record_sizes=widths,
         decoder=Path(supplied['x86_decoder']))
    boot.run({**config['full_configuration'], 'cycles': 1},
             output/'full-configuration', tmp_path/'boots')


@pytest.mark.function_check
@pytest.mark.guest
def test_native_aot_performance_baseline(tmp_path, guest_arguments):
    config, output = function_inputs(guest_arguments)
    _, timings = boot.run({**config['performance'], 'cycles': 1},
                         output/'performance', tmp_path/'boots')
    assert {row['arm'] for row in timings} == {'native', 'aot'}
    assert all(row['nanoseconds'] != '' for row in timings)


@pytest.mark.guest
def test_virtio_console_bytes_match_native_and_aot(tmp_path, guest_arguments):
    config, raw = function_inputs(guest_arguments)
    raw = raw.resolve()
    raw.mkdir(parents=True,exist_ok=True)
    (raw/'config.json').write_text(json.dumps(config,indent=2)+'\n')
    boot.run({**config, 'cycles': 1}, raw, tmp_path/'boots')
    for arm in ['native','aot']:
        console=raw/f'00-{arm}-chardev-rungconsole.bytes'
        assert console.read_bytes()==config.get('expected_console_bytes','EBPFOS-VIRTIO-CONSOLE').encode(),arm


@pytest.mark.parametrize('level', [1, 2, 3, 4])
def test_rung_enables_requested_features_in_kernel_kconfig(tmp_path, level):
    # tinyconfig disables the enclosing menu. Requesting only VIRTIO_PCI
    # silently loses the transport while the leaf drivers remain enabled.
    fragments = [rung.ROOT/'configs/busybox-minimal.config',
                 rung.ROOT/'configs/aot-minimal.config']
    if level >= 2:
        fragments.append(rung.ROOT/'configs/aot-network.config')
    if level >= 3:
        fragments.append(rung.ROOT/'configs/aot-filesystems.config')
    if level >= 4:
        fragments.append(rung.ROOT/'configs/aot-isolation.config')
    config = rung.configure(rung.ROOT/'kernel', tmp_path/'build', fragments)
    resolved = set(config.read_text().splitlines())
    for name in ('64BIT', 'LTO_CLANG_FULL', 'KALLSYMS', 'KALLSYMS_ALL', 'BINFMT_ELF', 'BLK_DEV_INITRD',
                 'PRINTK', 'TTY', 'VIRTIO_PCI', 'VIRTIO_CONSOLE', 'VIRTIO_BLK',
                 'BPF_EVENTS', 'KPROBE_EVENTS', 'MODULES'):
        assert 'CONFIG_'+name+'=y' in resolved, name
    # Opening ACPI for virtual CPU discovery must not select its ordinary
    # optional hardware drivers or debug output.
    assert 'CONFIG_ACPI_BATTERY=y' not in resolved
    assert 'CONFIG_ACPI_DEBUG=y' not in resolved
    for name in ('NET', 'INET', 'UNIX', 'NETDEVICES', 'NET_CORE', 'VIRTIO_NET'):
        assert ('CONFIG_'+name+'=y' in resolved) == (level >= 2), name
    for name in ('EXT4_FS', 'OVERLAY_FS'):
        assert ('CONFIG_'+name+'=y' in resolved) == (level >= 3), name
    for name in ('CGROUPS', 'NAMESPACES', 'UTS_NS', 'SYSVIPC', 'IPC_NS',
                 'USER_NS', 'PID_NS', 'NET_NS'):
        assert ('CONFIG_'+name+'=y' in resolved) == (level >= 4), name
    assert {'CONFIG_PROC_FS=y', 'CONFIG_SYSFS=y', 'CONFIG_TMPFS=y'} <= resolved


def test_rung_configures_tiny_before_ordered_fragments(tmp_path, monkeypatch):
    commands = []
    monkeypatch.setattr(rung.subprocess, 'run', lambda argv, **kw: commands.append(argv))
    source, work = tmp_path/'source', tmp_path/'build'
    fragments = [tmp_path/'first.config', tmp_path/'second.config']
    assert rung.configure(source, work, fragments) == work/'.config'
    assert commands == [
        ['make', '-C', str(source), 'O='+str(work), 'LLVM=-18', 'tinyconfig'],
        [str(source/'scripts/kconfig/merge_config.sh'), '-m', '-O', str(work),
         str(work/'.config'), *map(str, fragments)],
        ['make', '-C', str(source), 'O='+str(work), 'LLVM=-18',
         'KCONFIG_ALLCONFIG='+str(work/'.config'), 'allnoconfig']]


@pytest.mark.parametrize('timed', [False, True])
def test_clock_requirement_follows_actual_workload(tmp_path, monkeypatch, timed):
    clocks = []
    def guest(work, raw, image, files, launch, label, **options):
        clocks.append(options['require_tsc'])
        assert options['extra_qemu_args'] == ['-device', 'virtio-serial-pci']
        folder = raw/label
        folder.mkdir()
        for name, value in {'launch.rc':'0', 'busybox.rc':'0',
                            'busybox.stdout':'ok,42\n', 'busybox.stderr':''}.items():
            (folder/(name+'.gz')).write_bytes(gzip.compress(value.encode()))
    monkeypatch.setattr(boot, 'guest', guest)
    # The older shared boot tool also collected tiers; this test concerns
    # only the independent clock contract during that tool's transition.
    monkeypatch.setattr(boot, 'image_counts', lambda *args: {}, raising=False)
    case = dict(name='busybox', argv=['/bin/busybox', 'echo', 'ok,42'])
    if timed:
        case.update(elapsed_column=1, stable_csv_columns=[0])
    boot.run(dict(native_image='native', aot_image='aot', aot_vmlinux='image',
                  tiers_csv='tiers.csv', cycles=1, mode='jit',
                  extra_qemu_args=['-device', 'virtio-serial-pci'],
                  workloads=[case]), tmp_path/'raw', tmp_path/'work')
    assert clocks == [timed, timed]
