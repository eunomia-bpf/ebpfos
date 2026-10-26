"""A retained vmlinux symlink must keep its actual kernel-build directory."""
from pathlib import Path
import tempfile
import unittest

from scope_class_load import kernel_directory


class KernelDirectory(unittest.TestCase):
    def test_retained_file_alias_does_not_select_the_raw_artifact_parent(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as tmp:
            root = Path(tmp); raw = root/'raw'; raw.mkdir()
            image = raw/'candidate.vmlinux'; image.write_bytes(b'retained BTF fixture')
            build = root/'build'; build.mkdir(); (build/'vmlinux').symlink_to(image)
            actual = kernel_directory(dict(image_BTF=str(build/'vmlinux')))
            self.assertEqual(actual, build)
            self.assertEqual((actual/'vmlinux').read_bytes(), image.read_bytes())

    def test_explicit_build_directory_can_accompany_a_named_raw_btf(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as tmp:
            root = Path(tmp); build = root/'build'; build.mkdir()
            self.assertEqual(kernel_directory(dict(image_BTF=str(root/'candidate.vmlinux'),
                                                   kernel_build=str(build))), build)


if __name__ == '__main__':
    unittest.main()
