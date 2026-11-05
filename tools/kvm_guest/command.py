"""The shared QEMU command, including the legacy shell launch entry point."""
from pathlib import Path
import sys


def qemu_command(image, initrd, kernel_args='console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
                 *, options=('-enable-kvm', '-cpu', 'host', '-smp', '4', '-m', '1024'),
                 extra_qemu_args=()):
    return list(map(str, ['qemu-system-x86_64', *options, '-kernel', image,
                         '-initrd', initrd, '-append', kernel_args,
                         '-nographic', '-no-reboot', *extra_qemu_args]))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.kvm_guest import cli
    seconds, image, initrd, kernel_args, *options = sys.argv[1:]
    sys.argv[1:] = ['--timeout', seconds,
                   *qemu_command(image, initrd, kernel_args, options=options)]
    cli()
