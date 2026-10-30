"""BusyBox pipeline and file access in the selected real guest kernel."""
import pytest

from tools.kvm_guest import run_test as run


@pytest.mark.guest
def test_busybox(request, tmp_path):
    hello = tmp_path / 'hello'
    hello.write_text('hello from the initramfs\n')
    text = run(request, tmp_path, {'hello': hello},
               "/bin/busybox echo; /bin/busybox sh -c 'echo EBPFOS | /bin/busybox cat; /bin/busybox cat /bin/hello'")
    assert 'EBPFOS' in text.splitlines()
    assert 'hello from the initramfs' in text.splitlines()
