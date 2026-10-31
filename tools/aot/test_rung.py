"""A rung uses one Kbuild directory; output tests do not require a timing clock."""
import gzip
import argparse
import json
from pathlib import Path

import pytest

from tools.aot import rung
from tools.eval.whole_image import image_workloads as boot


@pytest.mark.guest
def test_virtio_console_bytes_match_native_and_aot(tmp_path, guest_arguments):
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    options=parser.parse_args(guest_arguments)
    config=json.loads(options.config.read_text());raw=options.out.resolve()
    raw.mkdir(parents=True,exist_ok=True)
    (raw/'config.json').write_text(json.dumps(config,indent=2)+'\n')
    script=tmp_path/'workloads.sh';script.write_text(boot.workload_script(config['workloads']))
    files={name:Path(path).resolve() for name,path in config.get('files',{}).items()}
    files['workloads.sh']=script
    launch='\n'.join(['set -e','/bin/busybox ln -s busybox /bin/sh',
                      *config.get('setup',[]),'/bin/busybox sh /workloads.sh'])+'\n'
    outputs={}
    for arm in ['native','aot']:
        console=raw/(arm+'-hvc.bytes');args=list(config['extra_qemu_args'])
        index=next(i for i,arg in enumerate(args) if arg=='null,id=rungconsole')
        args[index]='file,id=rungconsole,path='+str(console)
        boot.guest(tmp_path/arm,raw,Path(config[arm+'_image']),files,launch,
                   arm,memory_mib=config.get('memory_mib',2048),extra_qemu_args=args,
                   timeout_seconds=config.get('timeout_seconds',180),
                   retire_staging=True,require_tsc=False,kernel_args=config.get('kernel_args',''))
        def read(name):
            return gzip.decompress((raw/arm/(name+'.gz')).read_bytes()).decode()
        assert read('launch.rc').strip()=='0',arm
        outputs[arm]={}
        for case in config['workloads']:
            name=case['name'];assert read(name+'.rc').strip()=='0',(arm,name)
            outputs[arm][name]=(read(name+'.stdout'),read(name+'.stderr'))
        assert console.read_bytes()==b'EBPFOS-VIRTIO-CONSOLE',arm
    for case in config['workloads']:
        name=case['name'];native,aot=outputs['native'][name],outputs['aot'][name]
        assert boot.compare_output(case,native[0],aot[0]),name
        assert native[1]==aot[1],name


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
