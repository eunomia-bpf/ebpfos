import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run


class LibrarySelection(unittest.TestCase):
    def fixture(self, root):
        image = root/'image'
        source = root/'source/tools/lib/bpf/libbpf.a'
        built = image/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
        built.parent.mkdir(parents=True); built.write_bytes(b'actual image archive')
        return image, source, built

    def test_image_layout_works_without_refresh_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            image, source, built = self.fixture(Path(tmp))
            with patch.object(run, 'KERNEL_BUILD', image), patch.dict(os.environ, {}, clear=True):
                self.assertEqual(run.libbpf_archive(), built.resolve())
            self.assertFalse(source.exists())

    def test_existing_source_layout_keeps_its_selected_library(self):
        with tempfile.TemporaryDirectory() as tmp:
            image, source, _ = self.fixture(Path(tmp))
            source.parent.mkdir(parents=True); source.write_bytes(b'actual source archive')
            with patch.object(run, 'KERNEL_BUILD', image), patch.dict(os.environ, {}, clear=True):
                self.assertEqual(run.libbpf_archive(), source.resolve())

    def test_explicit_missing_override_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            image, _, _ = self.fixture(Path(tmp)); explicit = Path(tmp)/'missing.a'
            with patch.object(run, 'KERNEL_BUILD', image), patch.dict(os.environ, {'EBPFOS_LIBBPF_ARCHIVE':str(explicit)}, clear=True):
                self.assertEqual(run.libbpf_archive(), explicit.resolve())
            self.assertFalse(explicit.exists())

    def test_absent_l1_library_and_stock_selection_keep_existing_behavior(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); image = root/'image'
            with patch.dict(os.environ, {}, clear=True), patch.object(run, 'KERNEL_BUILD', image):
                self.assertEqual(run.libbpf_archive(), (root/'source/tools/lib/bpf/libbpf.a').resolve())
            with patch.dict(os.environ, {}, clear=True), patch.object(run, 'KERNEL_BUILD', None), patch.object(run, 'CANONICAL', root):
                self.assertEqual(run.libbpf_archive(), (root/'libbpf-current-cc0b.a').resolve())


if __name__ == '__main__':
    unittest.main()
