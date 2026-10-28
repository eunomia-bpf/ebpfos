"""A retained vmlinux symlink must keep its actual kernel-build directory."""
from pathlib import Path
import tempfile
import unittest

from scope_class_load import kernel_directory, variant_facts


class KernelDirectory(unittest.TestCase):
    def test_failed_extra_variant_cannot_reuse_a_compiled_baseline_provider(self):
        facts=[dict(source_id=1,mode='before',compiled=True),
               dict(source_id=1,mode='after',compiled=True),
               dict(source_id=2,mode='after',compiled=True)]
        extra=[dict(source_id=1,mode='after',compiled=False)]
        actual=variant_facts(facts,extra,'after')
        self.assertFalse(actual[1]['compiled'])
        self.assertTrue(actual[2]['compiled'])
        self.assertTrue(variant_facts(facts,extra,'before')[1]['compiled'])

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
