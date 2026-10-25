#!/usr/bin/env python3
"""Changed write permissions cannot reuse a previous verifier verdict."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
import run
import cache
from cache import Cache,verdict_key


class AuthorityProtocol(unittest.TestCase):
    def test_absent_table_keeps_stock_protocol(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(run.load_protocol(Path(folder)), dict(
                verifier_log_level=2, section_layout='ordinary BPF sections',
                guest_sysfs='mounted before loading',guest_cpus=4,guest_memory_mb=4096))

    def test_actual_memory_and_cpu_settings_invalidate_verdict(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            protocols=[run.load_protocol(root,cpus=cpus,memory_mb=memory)
                       for cpus,memory in [(4,4096),(4,1024),(2,4096)]]
            self.assertEqual(len({verdict_key(b'whole ELF','image','btf','loader',p)
                                  for p in protocols}),3)

    def legacy(self,root,cpus=4,memory=4096,header=True):
        store=Cache(root/'cache',root/'control')
        protocol=run.load_protocol(root)
        old={k:v for k,v in protocol.items() if k not in {'guest_cpus','guest_memory_mb'}}
        serial=root/'origin/kvm/0.serial.gz';serial.parent.mkdir(parents=True)
        if header:serial.write_bytes(gzip.compress(json.dumps(dict(argv=[
            'qemu-system-x86_64','-enable-kvm','-smp',str(cpus),'-m',str(memory)])).encode()+b'\n'))
        payload={'json':b'{"rc":0}', 'verifier':b'actual fixture log','libbpf':b'fixture'}
        record=dict(kind='verdict',origin=dict(run=str(root/'origin'),archive='0.tar.gz',load_id=1))
        store.put(verdict_key(b'whole ELF','image','btf','loader',old),record,payload)
        self.addCleanup(store.lease.close)
        return store,protocol,record,payload,serial

    def test_legacy_receipt_migrates_only_matching_recorded_guest(self):
        with tempfile.TemporaryDirectory() as folder:
            store,protocol,record,payload,_=self.legacy(Path(folder))
            identity,saved=cache.read_verdict(store,b'whole ELF','image','btf','loader',protocol)
            self.assertEqual(identity,verdict_key(b'whole ELF','image','btf','loader',protocol))
            self.assertEqual(saved[:2],(record,payload))
            self.assertEqual(store.counts['verdict_guest_protocol_migration_reused'],1)
            self.assertEqual(cache.read_verdict(store,b'whole ELF','image','btf','loader',protocol)[1][:2],(record,payload))
            self.assertEqual(store.counts['verdict_guest_protocol_migration_reused'],1)

    def test_legacy_different_machine_or_missing_command_stays_cold(self):
        for cpus,memory,header in [(4,1024,True),(2,4096,True),(4,4096,False)]:
            with self.subTest(cpus=cpus,memory=memory,header=header),tempfile.TemporaryDirectory() as folder:
                store,protocol,_,_,_=self.legacy(Path(folder),cpus,memory,header)
                identity,saved=cache.read_verdict(store,b'whole ELF','image','btf','loader',protocol)
                self.assertIsNone(saved)
                self.assertIsNone(store.read_packed_record(identity))

    def test_damaged_legacy_guest_header_does_not_migrate(self):
        with tempfile.TemporaryDirectory() as folder:
            store,protocol,_,_,serial=self.legacy(Path(folder))
            serial.write_bytes(b'incomplete gzip')
            self.assertIsNone(cache.read_verdict(store,b'whole ELF','image','btf','loader',protocol)[1])
            serial.write_bytes(gzip.compress(json.dumps(dict(argv=['qemu','-smp','4','-m'])).encode()+b'\n'))
            self.assertIsNone(cache.read_verdict(store,b'whole ELF','image','btf','loader',protocol)[1])

    def test_legacy_machine_match_cannot_hide_changed_loaded_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            store,protocol,_,_,_=self.legacy(Path(folder))
            for args in [(b'changed callee','image','btf','loader',protocol),
                         (b'whole ELF','changed image','btf','loader',protocol),
                         (b'whole ELF','image','changed BTF','loader',protocol),
                         (b'whole ELF','image','btf','changed loader',protocol),
                         (b'whole ELF','image','btf','loader',dict(protocol,field_authority_sha256='changed writer set'))]:
                self.assertIsNone(cache.read_verdict(store,*args)[1])

    def test_sysfs_setup_cannot_reuse_unmounted_guest_verdict(self):
        with tempfile.TemporaryDirectory() as folder:
            mounted = run.load_protocol(Path(folder))
            previous = dict(mounted)
            previous.pop('guest_sysfs')
            self.assertNotEqual(
                verdict_key(b'unchanged ELF', 'image', 'btf', 'loader', previous),
                verdict_key(b'unchanged ELF', 'image', 'btf', 'loader', mounted))

    def test_field_and_writer_changes_invalidate_verdict(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            keys = []
            for row in (b'writer\t12\t8\t8\n', b'writer\t12\t0\t8\n', b'other\t12\t8\t8\n'):
                (root/'field-authority.tsv.gz').write_bytes(gzip.compress(row))
                keys.append(verdict_key(b'unchanged instructions', 'image', 'btf', 'loader', run.load_protocol(root)))
            self.assertEqual(len(set(keys)), 3)

    def test_compression_does_not_change_authority(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            table = b'writer\t12\t8\t8\n'
            protocols = []
            for stamp in (0, 1):
                (root/'field-authority.tsv.gz').write_bytes(gzip.compress(table, mtime=stamp))
                protocols.append(run.load_protocol(root))
            self.assertEqual(*protocols)


if __name__ == '__main__':
    unittest.main()
