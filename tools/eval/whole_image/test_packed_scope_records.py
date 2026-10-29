import gzip
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from retention import load_records
from tools.kvm_guest import wait_for_guest_memory,owned_exec


def archive(rows):
    data=io.BytesIO()
    with tarfile.open(fileobj=data,mode='w:gz')as out:
        for name,value in rows.items():
            entry=tarfile.TarInfo(name);entry.size=len(value);out.addfile(entry,io.BytesIO(value))
    return data.getvalue()


class PackedScopeRecords(unittest.TestCase):
    def read(self,data):
        with tempfile.TemporaryDirectory(dir='/var/tmp')as folder:
            path=Path(folder)/'records.tar.gz';path.write_bytes(data)
            return list(load_records(path))

    def test_mixed_original_and_packed_records_are_lossless(self):
        first=dict(json=b'{"transport_only":true}',verifier=b'raw\0\xff\n'*2000,libbpf=b'original failure text\n')
        second={key:value+b'2'for key,value in first.items()}
        packed=archive({'8.'+kind:value for kind,value in second.items()})
        outer=archive({**{'7.'+kind:value for kind,value in first.items()},'subdir/8.records.tar.gz':packed})
        self.assertEqual(dict(self.read(outer)),{7:first,8:second})

    def test_damaged_packed_record_never_becomes_a_complete_triplet(self):
        result=self.read(archive({'9.records.tar.gz':b'incomplete gzip'}))
        self.assertEqual(result,[(9,{})])

    def test_bad_gzip_footer_cannot_supply_verifier_evidence(self):
        packed=bytearray(archive({'9.json':b'{}','9.verifier':b'raw','9.libbpf':b'log'}))
        packed[-8]^=1
        self.assertEqual(self.read(archive({'9.records.tar.gz':bytes(packed)})),[(9,{})])

    def test_streamed_stderr_preserves_bytes_and_retry_logs_are_not_primary(self):
        rows={'9.json':b'{}','9.verifier':b'primary','9.libbpf.gz':gzip.compress(b'stderr\x00\xff'),
            '9.log-8388608.json':b'{}','9.log-8388608.verifier.gz':gzip.compress(b'retry diagnostic')}
        result=self.read(archive({'9.records.tar.gz':archive(rows)}))
        self.assertEqual(result,[(9,dict(json=b'{}',verifier=b'primary',libbpf=b'stderr\x00\xff'))])

    def test_flat_streamed_stderr_remains_recoverable_on_bundle_failure(self):
        result=self.read(archive({'9.json':b'{}','9.verifier':b'primary','9.libbpf.gz':gzip.compress(b'failure text')}))
        self.assertEqual(result,[(9,dict(json=b'{}',verifier=b'primary',libbpf=b'failure text'))])

    def test_memory_rule_waits_below_six_gib(self):
        with patch('tools.kvm_guest.available_memory_gib',side_effect=[5,6]),patch('tools.kvm_guest.time.sleep')as sleep:
            wait_for_guest_memory();sleep.assert_called_once_with(10)

    def test_memory_rule_starts_without_wait_at_six_gib(self):
        with patch('tools.kvm_guest.available_memory_gib',return_value=6),patch('tools.kvm_guest.time.sleep')as sleep:
            wait_for_guest_memory();sleep.assert_not_called()

    def test_fresh_launcher_also_checks_memory_for_old_controllers(self):
        class Libc:
            def prctl(self,*args):return 0
        for parent in (0,123):
            with self.subTest(parent=parent),patch('tools.kvm_guest.os.getppid',return_value=123),patch('tools.kvm_guest.ctypes.CDLL',return_value=Libc()),\
                 patch('tools.kvm_guest.wait_for_guest_memory')as guard,patch('tools.kvm_guest.os.execvp',side_effect=RuntimeError('test exec')):
                # Model the old controller's real timeout/guest command.
                with self.assertRaisesRegex(RuntimeError,'test exec'):owned_exec(parent,['timeout','2s','qemu-system-x86_64'])
                guard.assert_called()
