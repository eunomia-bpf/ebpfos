"""Recovery regression: changed pass wiring with unchanged saved binaries."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from pipeline import recorded_stages, discard_changed_preparations
import run


class PipelineRecovery(unittest.TestCase):
    def test_kernel_storage_follows_assembly_and_precedes_optimization(self):
        with patch.object(run,'FROZEN_STAGES',None):
            stages=run.stages(None,None,None)
        names=[s[0] for s in stages]
        self.assertLess(names.index('assembly'),names.index('kernel-globals'))
        self.assertLess(names.index('kernel-globals'),names.index('optimize'))

    def test_typed_objects_follow_live_l1_recipe(self):
        with patch.object(run,'FROZEN_STAGES',None):
            for kernel,expected in [(None,'ebpfos-btf-types'),(Path('/l1'),'ebpfos-btf-object-types')]:
                with patch.object(run,'KERNEL_BUILD',kernel):
                    stage=next(s for s in run.stages(None,None,None) if s[0]=='types')
                    self.assertIn(expected,stage[2].split(','))
                    self.assertEqual('ebpfos-checked-null-uses' in stage[2].split(','),kernel is not None)
                    self.assertEqual('null-checks' in stage[1],kernel is not None)
                    if kernel is not None:
                        # Units saved for standalone load preparation are types.bc;
                        # keeping the guard here covers that codegen path too.
                        self.assertLess(stage[2].index('ebpfos-component-subprograms'),
                                        stage[2].index('ebpfos-checked-null-uses'))
        frozen=[['types',[],'historical-btf']]
        with patch.object(run,'FROZEN_STAGES',frozen),patch.object(run,'KERNEL_BUILD',Path('/l1')):
            self.assertEqual(run.stages(None,None,None),frozen)

    def test_saved_late_stage_failure_survives_recovery(self):
        # A new diagnostic pass ran after types, before codegen. Recovery
        # must retain its rejection even when today's wiring differs.
        for stage in ['assembly-requirements','later-saved-diagnostic']:
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); logs=root/'link/7'; logs.mkdir(parents=True)
                text='error: unlowered x86 assembly: exception opcode=MOV64rm type=3'
                for name,rc in [('types',0),(stage,1)]:
                    with gzip.open(logs/(name+'.gz'),'wt') as stream:
                        json.dump(dict(rc=rc),stream); stream.write('\n'+(text if rc else ''))
                recipe=[['types',[], 'saved-types'],[stage,[], 'saved-diagnostic']]
                row=dict(id=7,compiled=True,admitted=False,verification='pending')
                with patch.object(run,'FROZEN_STAGES',recipe):
                    self.assertTrue(run.recover_preparation(root,row))
                self.assertEqual(row['verification'],'link_failure')
                self.assertEqual(row['verifier_class'],'linked_'+stage)
                self.assertEqual(row['verifier_message'],text)
                self.assertFalse(row['admitted'])
                self.assertFalse((root/'load-objects/7.o.gz').exists())

    def test_legacy_recipe_comes_from_real_saved_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'rows').mkdir(); (root/'compile/7').mkdir(parents=True)
            with gzip.open(root/'rows/7.json.gz','wt') as stream: json.dump(dict(id=7,compiled=True),stream)
            expected=[]
            for stage in ['idioms','assembly','optimize','types']:
                recipe=[stage,[stage],stage+'-original,verify']; expected.append(recipe)
                with gzip.open(root/'compile/7'/f'{stage}.gz','wt') as stream:
                    json.dump(dict(rc=0,argv=['opt-18',f'-load-pass-plugin=/old/{stage}.so',
                        f'-passes={recipe[2]}','source.bc','-o','result.bc']),stream)
                    stream.write('\n')
            self.assertEqual(recorded_stages(root,{}),expected)
            current=run.FROZEN_STAGES
            try:
                run.FROZEN_STAGES=recorded_stages(root,{})
                actual=run.stages(Path('/new-build'),None,None)
                self.assertEqual(actual,expected)
                self.assertNotIn('wide-integers',str(actual))
            finally: run.FROZEN_STAGES=current
            # New metadata preserves this recipe without reopening old logs.
            self.assertEqual(recorded_stages(Path('/not-a-run'),dict(lowering_stages=expected)),expected)

    def test_changed_preparations_are_archived_and_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'load-objects').mkdir()
            recipe=[['types',['types'],'original-types,verify']]
            for index in ['7','8']:
                logs=root/'link'/index; logs.mkdir(parents=True)
                argv=['opt-18','-load-pass-plugin=/old/types.so','-passes=original-types,verify']
                if index=='8':
                    argv[1:1]=['-load-pass-plugin=/old/wide-integers.so']
                    argv[-1]='-passes=wide-integers,original-types,verify'
                with gzip.open(logs/'types.gz','wt') as stream:
                    json.dump(dict(rc=1 if index=='8' else 0,argv=argv),stream)
                    stream.write('\nmissing plugin\n' if index=='8' else '\n')
                with gzip.open(root/'load-objects'/f'{index}.o.gz','wb') as stream: stream.write(b'recorded object')
            self.assertEqual(discard_changed_preparations(root,recipe),['8'])
            self.assertTrue((root/'load-objects/7.o.gz').exists())
            self.assertTrue((root/'link/7/types.gz').exists())
            self.assertFalse((root/'load-objects/8.o.gz').exists())
            self.assertFalse((root/'link/8').exists())
            partial=next(root.glob('interrupted-load-preparation-*'))
            with gzip.open(partial/'link/8/types.gz','rt') as stream: self.assertIn('missing plugin',stream.read())
            self.assertTrue((partial/'load-objects/8.o.gz').exists())
            with gzip.open(partial/'recipe-recovery.json.gz','rt') as stream: self.assertEqual(json.load(stream)['retry_ids'],['8'])
            self.assertEqual(discard_changed_preparations(root,recipe),[])


if __name__=='__main__': unittest.main()
