#!/usr/bin/env python3
"""Original-image comparison and restored assembly metadata, host diagnostics."""
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

HERE=Path(__file__).resolve().parent


class RetainedObjects(unittest.TestCase):
    def test_original_archive_not_rebuilt_vmlinux_and_changed_bytes_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            images={}
            for value in (1,2):
                (work/'fixture.S').write_text(f'''.text
.globl leaf
.type leaf,@function
leaf: movq %rdi,%rax
xorq ${value},%rax
retq
.size leaf,.-leaf
''')
                obj=work/f'input{value}.o';image=work/f'image{value}.elf'
                subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',obj],check=True,capture_output=True)
                subprocess.run(['ld.lld-18','-e','leaf','-Map='+str(work/'linker.map'),obj,'-o',image],check=True,capture_output=True)
                images[value]=image.read_bytes()
            # This is exactly the former input-selection defect: vmlinux
            # beside the map is a different build, with the same extent.
            (work/'vmlinux').write_bytes(images[2])
            census={'functions':[{'function':'leaf','size':8,
                'source_candidates':[{'object':str(work/'old/arch/input.o'),'nonrelocated_bytes_match':True}]}]}
            with tarfile.open(work/'census.tar.gz','w:gz') as archive:
                raw=json.dumps(census).encode();member=tarfile.TarInfo('census.json');member.size=len(raw);archive.addfile(member,io.BytesIO(raw))
            with tarfile.open(work/'objects.tar.gz','w:gz') as archive:
                archive.add(work/'input1.o',arcname='objects/source-objects/arch/input.o')
            for value in (1,2):
                image_archive=work/f'image{value}.tar.gz'
                with tarfile.open(image_archive,'w:gz') as archive:
                    member=tarfile.TarInfo('image.elf');member.size=len(images[value]);archive.addfile(member,io.BytesIO(images[value]))
                out=work/f'out{value}/catalog.json'
                subprocess.run(['python3',HERE/'prepare-batch.py','--archive',work/'census.tar.gz','--member','census.json',
                    '--native-linker-map',work/'linker.map','--previous-object-build',work/'old',
                    '--source-object-archive',work/'objects.tar.gz','--image-archive',image_archive,
                    '--image-member','image.elf','--out',out],check=True,capture_output=True)
                candidate=json.loads(out.read_text())['functions'][0]['source_candidates'][0]
                self.assertEqual(candidate['nonrelocated_bytes_match'],value==1,candidate)
                self.assertEqual(Path(candidate['object']).read_bytes(),(work/'input1.o').read_bytes())
            out=work/'linked/catalog.json'
            subprocess.run(['python3',HERE/'prepare-batch.py','--archive',work/'census.tar.gz','--member','census.json',
                '--native-linker-map',work/'linker.map','--source-object-archive',work/'absent.tar.gz',
                '--linked-only','--out',out],check=True,capture_output=True)
            self.assertEqual(json.loads(out.read_text())['functions'],census['functions'])

    def test_missing_source_archive_cannot_silently_drop_object_context(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            out=work/'catalog.json'
            out.write_text('previous catalog\n')
            run=subprocess.run(['python3',HERE/'prepare-batch.py',
                '--source-object-archive',work/'absent.tar.gz','--out',out],capture_output=True,text=True)
            self.assertEqual(run.returncode,2,run.stderr)
            self.assertIn('required source-object archive is missing',run.stderr)
            self.assertEqual(out.read_text(),'previous catalog\n')

    def test_archive_without_objects_is_not_a_linked_only_batch(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            with tarfile.open(work/'census.tar.gz','w:gz') as archive:
                raw=b'{"functions":[]}'
                member=tarfile.TarInfo('census.json');member.size=len(raw)
                archive.addfile(member,io.BytesIO(raw))
            with tarfile.open(work/'empty.tar.gz','w:gz'):
                pass
            out=work/'catalog.json'
            out.write_text('previous catalog\n')
            run=subprocess.run(['python3',HERE/'prepare-batch.py',
                '--archive',work/'census.tar.gz','--member','census.json',
                '--source-object-archive',work/'empty.tar.gz','--out',out],
                capture_output=True,text=True)
            self.assertEqual(run.returncode,2,run.stderr)
            self.assertIn('contains no source-objects/*.o',run.stderr)
            self.assertEqual(out.read_text(),'previous catalog\n')


if __name__=='__main__':unittest.main()
