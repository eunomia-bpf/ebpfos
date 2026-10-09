#!/usr/bin/env python3
"""Scoped extraction keeps inventory IDs and composes with range/shard filters."""
import csv
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
UNITS=Path(os.environ['WK_UNITS']).resolve()

class Selection(unittest.TestCase):
    def test_selection_keeps_the_original_indices(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            (work/'input.ll').write_text('target triple="x86_64-pc-linux-gnu"\n'+''.join(f'define i32 @f{i}(i32 %x) {{ret i32 %x}}\n' for i in range(4)))
            def extract(name,*options):
                out=work/name
                subprocess.run([UNITS,'--input',work/'input.ll','--out',out,*options],capture_output=True,check=True)
                with (out/'functions-0.tsv').open() as stream:
                    rows={int(r['id']):r['function'] for r in csv.DictReader(stream,delimiter='\t')}
                return rows,out
            original,_=extract('all')
            selected,out=extract('selected','--select','1,3')
            self.assertEqual(selected,{i:original[i] for i in (1,3)})
            self.assertEqual({p.stem for p in out.glob('*.bc')},{'1','3'})
            ranged,_=extract('range','--select','1,3','--start','2','--count','2')
            self.assertEqual(ranged,{3:original[3]})
            inventory,out=extract('inventory','--select','1,3','--inventory')
            self.assertEqual(inventory,selected);self.assertFalse(list(out.glob('*.bc')))

if __name__=='__main__':unittest.main()
