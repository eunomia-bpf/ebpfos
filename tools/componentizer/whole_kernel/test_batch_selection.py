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
    def test_independent_body_preparation_keeps_outside_aggregate_call(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory);source=work/'input.ll'
            source.write_text('''target triple="x86_64-pc-linux-gnu"
define internal { i64, i64 } @outside(i64 %x) {
 %a = add i64 %x, 3
 %p = insertvalue {i64,i64} poison, i64 %a, 0
 %q = insertvalue {i64,i64} %p, i64 %x, 1
 ret {i64,i64} %q
}
define i64 @root(i64 %x) {
 %p = call {i64,i64} @outside(i64 %x)
 %a = extractvalue {i64,i64} %p, 0
 ret i64 %a
}
''')
            driver=work/'driver.c'
            driver.write_text('extern long root(long);int main(void){for(long x=-100;x<=100;x++)if(root(x)!=x+3)return 1;return 0;}')
            for label,options in [('ordinary',[]),('independent',['--preserve-source-bodies'])]:
                output=work/label
                subprocess.run([UNITS,'--input',source,'--out',output,'--prepare',*options],check=True,capture_output=True)
                unit=output/'linked.bc'
                text=subprocess.check_output(['llvm-dis-18',unit,'-o','-'],text=True)
                body=text.split('define i64 @root(',1)[1]
                self.assertEqual('@outside(' in body,label=='independent')
                executable=work/(label+'-native')
                subprocess.run(['clang-18',unit,driver,'-o',executable],check=True,capture_output=True)
                subprocess.run([executable],check=True)
                if label=='independent':
                    extracted=work/'root-unit'
                    subprocess.run([UNITS,'--input',unit,'--out',extracted,'--select-function','root'],check=True,capture_output=True)
                    selected=next(extracted.glob('*.bc'))
                    isolated=subprocess.check_output(['llvm-dis-18',selected,'-o','-'],text=True)
                    self.assertEqual(isolated.count('define '),1)
                    self.assertRegex(isolated,r'declare (?:dso_local )?\{ i64, i64 \} @outside\(')

    def test_preparation_does_not_ignore_extraction_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            for options in [('--select','1'),('--select-function','wanted'),
                            ('--limit','1'),('--start','1'),('--count','1'),
                            ('--shards','2'),('--shards','2','--shard','1'),('--inventory',)]:
                with self.subTest(options=options):
                    out=work/'output'
                    result=subprocess.run([UNITS,'--input',work/'missing.bc','--out',out,
                                           '--prepare',*options],capture_output=True,text=True)
                    self.assertEqual(result.returncode,2)
                    self.assertIn('apply selection/range/shard/inventory options during extraction',result.stderr)
                    self.assertFalse(out.exists())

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

    def test_named_selection_survives_changed_module_order(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            for variant,names in enumerate((['first','wanted','last'],['extra','last','first','wanted'])):
                source=work/f'{variant}.ll'
                source.write_text('target triple="x86_64-pc-linux-gnu"\n'+''.join(
                    f'define i32 @{name}(i32 %x) {{ret i32 %x}}\n' for name in names))
                bitcode=source.with_suffix('.bc')
                subprocess.run(['llvm-as-18',source,'-o',bitcode],check=True,capture_output=True)
                for suffix,input_path in [('text',source),('bitcode',bitcode)]:
                    out=work/f'{variant}-{suffix}'
                    subprocess.run([UNITS,'--input',input_path,'--out',out,
                                    '--select-function','wanted,last'],check=True,capture_output=True)
                    with (out/'functions-0.tsv').open() as stream:
                        rows={int(r['id']):r['function'] for r in csv.DictReader(stream,delimiter='\t')}
                    self.assertEqual(rows,{i:name for i,name in enumerate(names) if name in ('wanted','last')})
                    self.assertEqual({p.stem for p in out.glob('*.bc')},{str(i) for i in rows})
                    for index,name in rows.items():
                        ir=subprocess.check_output(['llvm-dis-18',out/f'{index}.bc','-o','-'],text=True)
                        self.assertIn(f'define i32 @{name}(',ir)
                out=work/f'{variant}-filtered'
                subprocess.run([UNITS,'--input',bitcode,'--out',out,
                                '--select-function','wanted,last','--select',str(names.index('last')),
                                '--inventory'],check=True,capture_output=True)
                with (out/'functions-0.tsv').open() as stream:
                    rows=list(csv.DictReader(stream,delimiter='\t'))
                self.assertEqual([(int(r['id']),r['function']) for r in rows],[(names.index('last'),'last')])
                self.assertFalse(list(out.glob('*.bc')))

if __name__=='__main__':unittest.main()
