"""Run the real kernel build entry scripts against a committed Kbuild fixture.

This tests configuration selection and reuse, not a Linux build or image boot.
All executable inputs come from committed files; scratch holds data only.
"""
import argparse
import gzip
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest, wait_for_guest_memory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mode', choices=('before', 'after'), required=True)
    parser.add_argument('--kernel-image', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    extra = out/'extra.config'
    extra.write_text('CONFIG_AUDIT_REQUESTED=y\n')
    files = {'kernel/Makefile': Path(__file__).with_suffix('.mk'),
        'kernel/scripts/kconfig/merge_config.sh': ROOT/'kernel/scripts/kconfig/merge_config.sh',
        'extra.config': extra, 'bin/sh': Path('/bin/sh')}
    for name in ('build-kernel-image.sh', 'build-busybox-kernel.sh'):
        files['repo/scripts/'+name] = ROOT/'scripts'/name
    for name in ('ebpfos.config', 'kvm-minimal.config', 'busybox-minimal.config'):
        files['repo/configs/'+name] = ROOT/'configs'/name
    helper = ROOT/'tools/aot/kernel_config.sh'
    if helper.exists():
        files['repo/tools/aot/kernel_config.sh'] = helper
    commands = ('make', 'cmp', 'dirname', 'mkdir', 'readlink', 'mktemp', 'rm',
                'cat', 'awk', 'cp', 'mv', 'sed', 'grep', 'nproc')
    for command in commands:
        files['bin/'+command] = Path(shutil.which(command)).resolve()
    for binary in list(files.values()):
        if binary in (extra, helper) or not binary.read_bytes().startswith(b'\x7fELF'):
            continue
        for match in re.finditer(r'(?:=>\s+|^\s*)(/[^\s]+)',
                                  subprocess.check_output(['ldd', binary], text=True), re.M):
            files[match[1].lstrip('/')] = Path(match[1])
    launch = ['set -e', 'PATH=/bin:/usr/bin; export PATH']
    for label, script in (('kernel', 'build-kernel-image.sh'), ('busybox', 'build-busybox-kernel.sh')):
        command = '/bin/sh /repo/scripts/'+script+' /kernel 2'
        output = '/output/'+label
        launch += ['KERNEL_OUT='+output+' '+command+' > /output/'+label+'-fresh.log',
            'printf "CONFIG_AUDIT_KEEP=y\n" >> '+output+'/.config',
            'KERNEL_OUT='+output+' EXTRA_CONFIG=/extra.config '+command+' > /output/'+label+'-extra.log',
            'cp '+output+'/.config /output/'+label+'.config',
            'KERNEL_OUT='+output+' '+command+' > /output/'+label+'-reuse.log',
            'cmp '+output+'/.config /output/'+label+'.config',
            'cp '+output+'/calls /output/'+label+'.calls',
            'KERNEL_OUT=relative-'+label+' '+command+' > /output/'+label+'-relative.log',
            'cp /repo/relative-'+label+'/.config /output/'+label+'-relative.config',
            'LANE=TREE_'+label.upper()+' '+command+' > /output/'+label+'-default.log',
            'cp /workspaces/TREE_'+label.upper()+'-inputs/build/.config /output/'+label+'-default.config']
    subprocess.run(['free', '-g'], check=True)
    wait_for_guest_memory('TREE BACKLOG-023', minimum=12)
    guest(out/('work-'+args.mode), out/args.mode, args.kernel_image, files, '\n'.join(launch),
          'config', retire_staging=True)
    raw = out/args.mode/'config'
    read = lambda name: gzip.decompress((raw/(name+'.gz')).read_bytes())
    assert read('launch.rc').strip() == b'0'
    for label, base in (('kernel', 'x86_64_defconfig'), ('busybox', 'tinyconfig')):
        config = read(label+'.config')
        assert b'CONFIG_AUDIT_KEEP=y\n' in config and b'CONFIG_AUDIT_REQUESTED=y\n' in config
        assert read(label+'.calls').decode().splitlines() == [base, 'olddefconfig', 'olddefconfig', 'olddefconfig']
        for suffix in ('.config', '.calls', '-relative.config', '-default.config'):
            name = label+suffix
            if args.mode == 'after':
                assert read(name) == gzip.decompress((out/'before/config'/(name+'.gz')).read_bytes()), name
    print('PASS '+args.mode+': ten real script calls; both bases; explicit fragment/reuse; relative and lane-default roots', flush=True)


if __name__ == '__main__':
    main()
