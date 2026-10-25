import gzip
from pathlib import Path
import subprocess
import tempfile
import unittest

from cache import Cache, content, read_verdict, verdict_key
from verdict_protocol import VerdictProtocols


class VerdictProtocol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.tmp.name)
        source = cls.directory/'root.c'
        source.write_text('__attribute__((section("syscall"))) int root(void) { return 0; }\n')
        obj = cls.directory/'root.o'
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-c', str(source), '-o', str(obj)], check=True)
        cls.obj = obj.read_bytes()
        source.write_text('__attribute__((section("syscall"))) int __wk_btf_726f6f74(void) { return 0; }\n')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-c', str(source), '-o', str(obj)], check=True)
        cls.encoded = obj.read_bytes()
        source.write_text('static __attribute__((noinline)) int callee(volatile int *p) { return *p; }\n'
                          '__attribute__((section("syscall"))) int root(void) { int x = 0; return callee(&x); }\n')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-c', str(source), '-o', str(obj)], check=True)
        cls.with_callee = obj.read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def protocol(self, table):
        (self.directory/'field-authority.tsv.gz').write_bytes(gzip.compress(table))
        full = dict(field_authority_sha256=content(table), guest_cpus=4, guest_memory_mb=4096,
                    verifier_log_level=2)
        return VerdictProtocols(self.directory, full)

    def test_unrelated_authority_changes_hit_but_bound_rows_and_limits_miss(self):
        first = self.protocol(b'root\t1\t0\t4\nother\t2\t0\t4\n').for_object(self.obj)
        unrelated = self.protocol(b'root\t1\t0\t4\nother\t3\t8\t8\n').for_object(self.obj)
        changed = self.protocol(b'root\t1\t4\t4\nother\t2\t0\t4\n').for_object(self.obj)
        key = lambda p: verdict_key(self.obj, 'image', 'btf', 'loader', p)
        self.assertEqual(key(first), key(unrelated))
        self.assertNotEqual(key(first), key(changed))
        self.assertNotEqual(key(first), key(dict(first, guest_memory_mb=2048)))
        self.assertNotEqual(key(first), verdict_key(self.obj, 'new image', 'btf', 'loader', first))

    def test_invalid_unrelated_rows_and_unknown_elf_keep_full_protocol(self):
        for table in [b'root\t1\t0\t4\nother\t+2\t0\t4\n',
                      b'root\t1\t0\t4\nother\t2\t0\t9\n',
                      b'root\t1\t0\t4\nother\0suffix\t2\t0\t4\n']:
            protocols = self.protocol(table)
            self.assertEqual(protocols.for_object(self.obj), protocols.full)
        protocols = self.protocol(b'root\t1\t0\t4\n')
        self.assertEqual(protocols.for_object(b'not ELF'), protocols.full)

    def test_encoded_root_and_real_callee_authority_remain_dependencies(self):
        first = self.protocol(b'root\t1\t0\t4\ncallee\t2\t0\t4\n')
        original_root = first.for_object(self.encoded)
        original_callee = first.for_object(self.with_callee)
        changed = self.protocol(b'root\t1\t4\t4\ncallee\t2\t4\t4\n')
        self.assertNotEqual(original_root, changed.for_object(self.encoded))
        self.assertNotEqual(original_callee, changed.for_object(self.with_callee))

    def test_existing_full_table_receipt_migrates_only_with_identical_inputs(self):
        protocols = self.protocol(b'root\t1\t0\t4\nother\t2\t0\t4\n')
        scoped = protocols.for_object(self.obj)
        with tempfile.TemporaryDirectory() as temporary:
            with_cache = Cache(Path(temporary)/'cache', Path(temporary)/'run')
            try:
                payload = dict(json=b'{"rc":-13,"errno":13,"stage":"load"}',
                               verifier=b'host control raw rejection', libbpf=b'BPF program load failed')
                old = verdict_key(self.obj, 'image', 'btf', 'loader', protocols.full)
                with_cache.save_verdict(old, payload, dict(run='host control', load_id=7))
                identity, saved = read_verdict(with_cache, self.obj, 'image', 'btf', 'loader', scoped, protocols.full)
                self.assertEqual(saved[1], payload)
                self.assertEqual(identity, verdict_key(self.obj, 'image', 'btf', 'loader', scoped))
                _, changed_image = read_verdict(with_cache, self.obj, 'changed image', 'btf', 'loader', scoped, protocols.full)
                self.assertIsNone(changed_image)
            finally:
                with_cache.close()


if __name__ == '__main__':
    unittest.main()
