"""Exercise the real guest shell transport with distinct linked authorities."""
import gzip
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import run
from linked_authority import table

class StopArchive(Exception):
    pass

class GuestFields(unittest.TestCase):
    def test_compressed_authorities_keep_exact_bytes_and_do_not_persist_expanded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);build=root/'build';raw=root/'raw'
            build.mkdir();(raw/'load-objects').mkdir(parents=True)
            (build/'loader').write_text('#!/bin/busybox sh\n/bin/busybox cp "$3" "$2.observed"\n')
            header=b'function\tbtf_id\toffset\tsize\n'
            (raw/'field-authority.tsv.gz').write_bytes(gzip.compress(header+b'base\t1\t0\t8\n'))
            for index in [1,2,3]:
                (raw/'load-objects'/f'{index}.o.gz').write_bytes(gzip.compress(b'object'))
                if index<3:
                    local=raw/'link'/str(index);local.mkdir(parents=True)
                    (local/'field-authority.tsv.gz').write_bytes(gzip.compress(
                        header+f'private\t2\t{index}\t1\n'.encode()))
            with patch.object(run.subprocess,'check_output',side_effect=StopArchive):
                with self.assertRaises(StopArchive):run.guest(build,raw,[1,2,3],0,4)
            fs=build/'guest-0/fs'
            self.assertFalse((fs/'field-authority.tsv').exists())
            for index in [1,2]:
                self.assertEqual(gzip.decompress((fs/'objects'/f'{index}.fields.gz').read_bytes()),table(raw,index))
                self.assertFalse((fs/'objects'/f'{index}.fields').exists())
            # Run the actual generated shell, relocating only its fixture paths.
            script=(fs/'one').read_text()
            for name in ['objects','output','loader','field-authority.tsv.gz']:
                script=script.replace('/'+name,str(fs/name))
            fixture=fs/'relocated-one';fixture.write_text(script)
            procs=[subprocess.Popen(['/bin/busybox','sh',str(fixture),str(i)]) for i in [1,2,3]]
            self.assertEqual([p.wait() for p in procs],[0,0,0])
            for index in [1,2,3]:
                self.assertEqual((fs/'output'/f'{index}.observed').read_bytes(),table(raw,index))
                self.assertFalse((fs/'output'/f'{index}.fields').exists())
            (fs/'objects/1.fields.gz').write_bytes(b'broken gzip')
            (fs/'output/1.observed').unlink()
            failed=subprocess.run(['/bin/busybox','sh',str(fixture),'1'],capture_output=True)
            self.assertNotEqual(failed.returncode,0)
            self.assertFalse((fs/'output/1.observed').exists())
            self.assertFalse((fs/'output/1.fields').exists())

if __name__=='__main__':unittest.main()
