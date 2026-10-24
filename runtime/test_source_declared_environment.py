"""An explicit native set reaches import before pointer-use checking."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from runtime import source


class DeclaredSourceEnvironmentTests(unittest.TestCase):
    def test_declared_set_environment_and_early_stage_use_the_shared_compiler(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            args=SimpleNamespace(compiler_source=Path(__file__).resolve().parents[1]/'experiments/wk-whole-kernel',
                btf=root/'vmlinux',image=root/'bzImage',compiler_tools=root/'tools',
                bpf_cpu='v4',native_set=root/'selected.def',callsite_types=None,
                native_units=None,native_inline_ir=None)
            wk=source.configure(args)
            self.assertEqual(wk.environment()['EBPFOS_STATIC_CALL_BTF'],str(root/'vmlinux'))
            for name in ('EBPFOS_ASM_FILES_FEATURES','P_X86_TABLE'):
                if name in wk.environment():self.assertTrue(Path(wk.environment()[name]).is_file())
            with patch.dict('os.environ',{'EBPFOS_NATIVE_REGISTRY':'/unrelated/registry.def'}):
                self.assertNotIn('EBPFOS_NATIVE_REGISTRY',wk.environment())
            args.native_registry=root/'registry.def'
            wk=source.configure(args)
            self.assertEqual(wk.environment()['EBPFOS_NATIVE_REGISTRY'],str(root/'registry.def'))
            self.assertEqual(wk.environment()['EBPFOS_NATIVE_SET'],str(root/'selected.def'))
            planned=wk.stages(root/'tools',root/'source.bc',root/'work')
            stages=[stage[0]for stage in planned]
            # The mandatory source-control check must see undefined control
            # before import/optimization can remove it. Native import still
            # precedes the pointer-use checker that this test protects.
            self.assertEqual(stages[0],'source-control')
            self.assertLess(stages.index('native-boundary'),stages.index('types'))
            self.assertEqual(sum(s[0]=='native-boundary'for s in planned),1)
            wk.NATIVE_UNITS=SimpleNamespace(environment=lambda env:dict(env,EBPFOS_NATIVE_SET='per-unit.def'))
            self.assertEqual(wk.environment()['EBPFOS_NATIVE_SET'],'per-unit.def')
            wk.NATIVE_UNITS=None;wk.NATIVE_SET=None
            self.assertNotIn('EBPFOS_NATIVE_SET',wk.environment())
            self.assertNotIn('EBPFOS_NATIVE_REGISTRY',wk.environment())
            self.assertNotIn('native-boundary',[stage[0]for stage in
                wk.stages(root/'tools',root/'source.bc',root/'work')])

    def test_explicit_source_btf_and_feature_inputs_do_not_fall_back(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            args=SimpleNamespace(compiler_source=Path(__file__).resolve().parents[1]/'experiments/wk-whole-kernel',
                btf=root/'target',source_btf=root/'source-types',image=root/'bzImage',compiler_tools=root/'tools',
                asm_features=root/'missing-explicit-features',bpf_cpu='v4',native_set=root/'selected.def',
                callsite_types=None,native_units=None,native_inline_ir=None)
            env=source.configure(args).environment()
            self.assertEqual(env['EBPFOS_STATIC_CALL_BTF'],str(args.source_btf))
            # An explicitly supplied missing input is an error in the lifter,
            # never permission to discard the caller's requested decisions.
            self.assertEqual(env['EBPFOS_ASM_FILES_FEATURES'],str(args.asm_features))

    def test_root_alias_and_its_contracts_are_excluded_without_changing_other_lines(self):
        from per_function_native import without_root
        root='NATIVE_FUNCTION(original, native, KF_DESTRUCTIVE)\n'
        root+='NATIVE_ALIAS(alias, native)\nNATIVE_ARG(native, 0, "arg:trusted")\n'
        root+='NATIVE_POINTEE_TAG(native, 0, "owner")\n'
        kept='/* original is the measured body */\nNATIVE_PROTOTYPE(original)\n'
        kept+='NATIVE_FUNCTION(other, other, KF_SLEEPABLE)\nNATIVE_ARG(other, 0, "arg:nullable")\n'
        self.assertEqual(without_root(root+kept,'original'),kept)
        self.assertEqual(without_root(root+kept,'native'),kept)
        self.assertEqual(without_root(root+kept,'alias'),(root+kept).replace('NATIVE_ALIAS(alias, native)\n',''))
        self.assertEqual(without_root(root+kept,'unrelated'),root+kept)


if __name__=='__main__':
    unittest.main()
