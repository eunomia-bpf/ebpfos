"""Build entry points preserve supplied outputs and configurations."""
import gzip
import os
from pathlib import Path
import re
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ('build-kernel-image.sh', 'build-busybox-kernel.sh')


def fixture_kernel(path):
    path.mkdir(parents=True, exist_ok=True)
    (path / 'Makefile').write_text('''
.PHONY: x86_64_defconfig tinyconfig olddefconfig bzImage vmlinux
x86_64_defconfig tinyconfig:
\t@mkdir -p "$(O)"
\t@echo CONFIG_FIXTURE_BASE=y > "$(O)/.config"
\t@echo $@ >> "$(O)/calls"
olddefconfig:
\t@echo $@ >> "$(O)/calls"
bzImage:
\t@mkdir -p "$(O)/arch/x86/boot"
\t@echo fixture > "$(O)/arch/x86/boot/bzImage"
vmlinux:
\t@echo fixture > "$(O)/vmlinux"
''')
    merge = path / 'scripts/kconfig/merge_config.sh'
    merge.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / 'kernel/scripts/kconfig/merge_config.sh', merge)
    merge.chmod(0o755)
    return path


@pytest.mark.parametrize('script', SCRIPTS)
def test_build_preserves_existing_config_and_applies_explicit_fragments(tmp_path, script):
    kernel = fixture_kernel(tmp_path / 'kernel')
    output = tmp_path / 'output'
    environment = {**os.environ, 'KERNEL_OUT': str(output)}
    subprocess.run(['sh', ROOT / 'scripts' / script, kernel, '2'], env=environment, check=True)
    with (output / '.config').open('a') as stream:
        stream.write('CONFIG_AUDIT_KEEP=y\n')
    extra = tmp_path / 'extra.config'
    extra.write_text('CONFIG_AUDIT_REQUESTED=y\n')
    subprocess.run(['sh', ROOT / 'scripts' / script, kernel, '2'],
                   env={**environment, 'EXTRA_CONFIG': str(extra)}, check=True)
    config = (output / '.config').read_text()
    assert 'CONFIG_AUDIT_KEEP=y' in config and 'CONFIG_AUDIT_REQUESTED=y' in config
    subprocess.run(['sh', ROOT / 'scripts' / script, kernel, '2'], env=environment, check=True)
    assert (output / '.config').read_text() == config
    calls = (output / 'calls').read_text().splitlines()
    assert calls.count('tinyconfig' if 'busybox' in script else 'x86_64_defconfig') == 1
    assert (output / 'arch/x86/boot/bzImage').is_file()


def test_make_build_roots_follow_lane_and_environment_overrides(tmp_path):
    target = 'print-audit-root:;@echo $(KERNEL_OUT) $(LIBBPF_OUT) $(BPFTOOL_OUT) $(KERNEL_IMAGE)'
    def roots(lane, **values):
        return subprocess.check_output(['make', '-s', '--no-print-directory',
            '--eval=' + target, 'print-audit-root', 'LANE=' + lane], cwd=ROOT,
            env={**os.environ, **values}, text=True).strip().split()
    first, second = roots('AUDIT'), roots('OTHER')
    assert all(value.startswith('/workspaces/AUDIT-inputs/build') for value in first)
    assert all(value.startswith('/workspaces/OTHER-inputs/build') for value in second)
    override = str(tmp_path / 'supplied')
    assert roots('AUDIT', KERNEL_OUT=override, LIBBPF_OUT=override)[0:2] == [override, override]
    for target in ['kernel-image', 'busybox-kernel']:
        command = subprocess.check_output(['make', '-n', target, 'LANE=AUDIT'], cwd=ROOT, text=True)
        assert 'KERNEL_OUT="/workspaces/AUDIT-inputs/build"' in command


@pytest.mark.guest
def test_build_config_reuse_in_kvm(request, tmp_path):
    from tools.kvm_guest import guest
    image, output = (request.config.getoption(name) for name in ('--kernel-image', '--guest-results'))
    assert image and output
    kernel = fixture_kernel(tmp_path / 'kernel')
    files = {'kernel/Makefile': kernel / 'Makefile',
             'kernel/scripts/kconfig/merge_config.sh': kernel / 'scripts/kconfig/merge_config.sh'}
    for script in SCRIPTS:
        files['repo/scripts/' + script] = ROOT / 'scripts' / script
    for config in ['ebpfos.config', 'kvm-minimal.config', 'busybox-minimal.config']:
        files['repo/configs/' + config] = ROOT / 'configs' / config
    for tool in ['make', 'readlink', 'sh']:
        binary = Path(shutil.which(tool))
        files['gnu/' + tool] = binary
        for name in re.findall(r'/[^\s()]+', subprocess.check_output(['ldd', binary], text=True)):
            files[name.lstrip('/')] = Path(name)
    launch = '''/bin/busybox --install -s /bin
/bin/busybox ln -sf /gnu/sh /bin/sh
export PATH=/gnu:$PATH
set -e
for script in build-kernel-image.sh build-busybox-kernel.sh; do
 export KERNEL_OUT="/workspaces/AUDIT-inputs/build/$script"
 /gnu/sh "/repo/scripts/$script" /kernel 2
 echo CONFIG_AUDIT_KEEP=y >> "$KERNEL_OUT/.config"
 echo CONFIG_AUDIT_REQUESTED=y > /extra.config
 EXTRA_CONFIG=/extra.config /gnu/sh "/repo/scripts/$script" /kernel 2
 grep -q '^CONFIG_AUDIT_KEEP=y$' "$KERNEL_OUT/.config"
 grep -q '^CONFIG_AUDIT_REQUESTED=y$' "$KERNEL_OUT/.config"
 /gnu/sh "/repo/scripts/$script" /kernel 2
 case "$script" in *busybox*) base=tinyconfig;; *) base=x86_64_defconfig;; esac
 test "$(grep -c "^$base$" "$KERNEL_OUT/calls")" = 1
 test -f "$KERNEL_OUT/arch/x86/boot/bzImage"
done
echo 'configuration reuse controls passed'
'''
    guest(tmp_path / 'guest', output, image, files,
          '(\n' + launch + '\n) > /output/check.stdout 2> /output/check.stderr\necho $? > /output/check.rc\n',
          'scripts', memory_mib=2048, timeout_seconds=180,
          retire_staging=True, require_tsc=False)
    read = lambda name: gzip.decompress((output / 'scripts' / (name + '.gz')).read_bytes())
    assert read('check.rc').strip() == b'0', read('check.stderr')
    assert b'configuration reuse controls passed' in read('check.stdout')
