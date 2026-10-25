"""Changed-function mode selection uses the ordinary compiler and verifier."""
import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from runtime.link import source
from runtime.link.source_checks import checked_stages,needs_checked_retry,retry_source,source_mode


class CheckedSourceTests(unittest.TestCase):
    def test_direct_keeps_source_proofs_and_removes_fallback_checks(self):
        planned=[('types',['types','null-checks'],
                  'ebpfos-btf-object-types,ebpfos-checked-null-uses,verify'),
                 ('loops',['loop-counts'],'ebpfos-checked-loop-backedges,verify'),
                 ('bounds',['global-bounds'],'ebpfos-checked-global-words,verify'),
                 ('cpu',['percpu-bounds'],'ebpfos-checked-percpu-arrays,verify')]
        result=checked_stages(planned,'direct','changed')
        self.assertEqual(result[0],('check-scope',['null-checks'],'ebpfos-check-scope<>,verify'))
        self.assertEqual(result[1][2],'ebpfos-btf-object-types,verify')
        self.assertEqual([r[2]for r in result[2:]],['verify']*3)
        self.assertIn('ebpfos-checked-null-uses',planned[0][2])

    def test_checked_preserves_pipeline_with_one_explicit_body(self):
        planned=[('types',['types'],'ebpfos-btf-object-types,verify')]
        result=checked_stages(planned,'checked','changed.isra.0')
        self.assertEqual(result[0][2],'ebpfos-check-scope<changed.isra.0>,verify')
        self.assertEqual(result[1:],planned)
        self.assertIs(checked_stages(planned,None,'changed'),planned)

    def test_pass_delimiters_cannot_add_another_function_or_pass(self):
        for value in ['', 'one,two', 'one>,verify', 'one\ntwo']:
            with self.subTest(value=value),self.assertRaises(ValueError):
                checked_stages([],'checked',value)

    def test_auto_starts_with_direct_checks_disabled(self):
        self.assertEqual(checked_stages([],'auto','changed'),
                         checked_stages([],'direct','changed'))

    def test_unchanged_source_provider_never_receives_fallback_checks(self):
        planned=[('loops',['loop-counts'],'ebpfos-checked-loop-backedges,verify')]
        for mode in [None,'direct','auto','checked']:
            actual=source_mode(dict(unchanged_provider=True),mode)
            self.assertEqual(actual,'direct')
            self.assertEqual(checked_stages(planned,actual,'helper'),
                             checked_stages(planned,'direct','helper'))
        refused=dict(unchanged_provider=True,ready=True,verdict=dict(
            verification='verifier_failure',stock_verifier_attempted=True,admitted=False))
        self.assertFalse(needs_checked_retry(refused))

    def test_only_complete_program_rejections_retry(self):
        rejected=dict(ready=True,verdict=dict(verification='verifier_failure',
                      stock_verifier_attempted=True,admitted=False))
        self.assertTrue(needs_checked_retry(rejected))
        for changes in [dict(ready=False),dict(verdict={}),
                        dict(verdict=dict(verification='measurement_incomplete')),
                        dict(verdict=dict(verification='btf_failure')),
                        dict(verdict=dict(verification='admitted',admitted=True))]:
            self.assertFalse(needs_checked_retry(dict(rejected,**changes)))

    def test_retry_preserves_other_versions_and_both_verdicts(self):
        for compiled in [True,False]:
            with self.subTest(compiled=compiled),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary);out=root/'out';out.mkdir()
                args=SimpleNamespace(compile_mode='auto',work=root/'work',out=out,
                                     runtime_tools=root/'tools',jobs=2)
                unchanged=dict(id=1,function='same_name',ready=True,
                               verdict=dict(verification='admitted',admitted=True))
                refused=dict(id=2,function='same_name',source='original.bc',version='fixed',
                             ready=True,object='old.o',terminal='old.bc',fields='old.fields',
                             elf_sha256='old',authority_sha256='old',load_index=1,
                             verdict=dict(verification='verifier_failure',
                                 stock_verifier_attempted=True,admitted=False))
                def compile(wk,retry,row):
                    self.assertEqual(retry.compile_mode,'checked')
                    self.assertEqual(row,dict(id=2,function='same_name',source='original.bc',version='fixed'))
                    return dict(row,ready=compiled,compile_mode='checked')
                def verify(wk,retry,rows):
                    rows[0]['verdict']=dict(admitted=compiled,
                        verification='admitted'if compiled else'not_compiled')
                    return rows
                with patch.object(source,'compile_one',side_effect=compile)as compiler,\
                     patch.object(source,'verify',side_effect=verify)as verifier,\
                     patch('runtime.link.source_completion.native_text_tool',return_value=root/'audit'):
                    result=source.retry_checked(None,args,[unchanged,refused])
                self.assertIs(result[0],unchanged)
                self.assertTrue(result[1]['checked_retry'])
                self.assertEqual(result[1]['direct_verdict'],refused['verdict'])
                self.assertEqual(result[1]['verdict']['admitted'],compiled)
                self.assertEqual(compiler.call_count,1);self.assertEqual(verifier.call_count,1)
                self.assertEqual(source.read(out/'direct-verified.json.gz'),[unchanged,refused])
                self.assertEqual(source.read(out/'checked-retry/verified.json.gz'),[result[1]])

    def test_success_and_non_auto_modes_do_not_recompile(self):
        for mode in ['direct','checked','auto']:
            rows=[dict(ready=True,verdict=dict(admitted=True,verification='admitted'))]
            with patch.object(source,'compile_one')as compile:
                self.assertIs(source.retry_checked(None,SimpleNamespace(compile_mode=mode),rows),rows)
                compile.assert_not_called()


if __name__=='__main__':unittest.main()
