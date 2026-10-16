"""Compiler-only progress must use a whole named module and no verifier flags."""
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('checkpoint',Path(__file__).with_name('compile_checkpoint.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

def fixture(root):
    raw=root/'raw';raw.mkdir()
    members=root/'members.csv'
    members.write_text('module,function\nkernel/sched,kept\nkernel/sched,gained\nkernel/sched,lost\n')
    previous=root/'previous';previous.mkdir()
    (previous/'functions-01.csv').write_text(
        'module,function,compiled\nkernel/sched,kept,True\nkernel/sched,gained,False\nkernel/sched,lost,True\n')
    rows=[dict(id=i,function=name,compiled=compiled,admitted=False,
               own_body_verdict='not_checked',compiler_cause=cause,
               compiler_message=cause,compiler_stage='codegen')
          for i,(name,compiled,cause)in enumerate([
              ('kept',True,''),('gained',True,''),
              ('lost',False,'codegen: BPF stack limit exceeded')])]
    (raw/'root-compile-checkpoint.json.gz').write_bytes(
        gzip.compress(json.dumps(dict(roots=rows)).encode()))
    return raw,members,previous


class CompilerCheckpoint(unittest.TestCase):
    def test_complete_saved_cohort_keeps_verdicts_pending_and_named_delta(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            root=Path(directory);raw,members,previous=fixture(root);out=root/'out'
            counts=module.emit(raw,out,members,'kernel/sched',previous)
            self.assertEqual((counts['functions'],counts['compiled']),(3,2))
            self.assertEqual((counts['gained'],counts['lost']),(1,1))
            self.assertEqual((counts['own_body_admitted'],counts['closure_complete']),('pending','pending'))
            with (out/'functions-01.csv').open() as stream:rows=list(csv.DictReader(stream))
            self.assertEqual({r['function'] for r in rows if r['movement']=='lost compilation'},{'lost'})
            self.assertEqual({r['function'] for r in rows if r['movement']=='gained compilation'},{'gained'})
            with (out/'causes.csv').open() as stream:causes={r['cause']:r for r in csv.DictReader(stream)}
            self.assertEqual(causes['dependency not compiled']['functions'],'pending')
            self.assertIn('codegen: unimplemented opcode',causes)
            self.assertIn('assembly: inline asm',causes)

    def test_partial_saved_module_refuses_before_writing_progress(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            root=Path(directory);raw,members,previous=fixture(root)
            payload=json.load(gzip.open(raw/'root-compile-checkpoint.json.gz','rt'))
            payload['roots']=payload['roots'][:-1]
            (raw/'root-compile-checkpoint.json.gz').write_bytes(gzip.compress(json.dumps(payload).encode()))
            with self.assertRaisesRegex(ValueError,'complete named module cohort'):
                module.emit(raw,root/'out',members,'kernel/sched',previous)
            self.assertFalse((root/'out').exists())


if __name__=='__main__':unittest.main()
