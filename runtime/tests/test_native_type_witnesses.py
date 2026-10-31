"""Actual C declaration/ABI comparisons for a data-only type object."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from runtime.native.native_entries import source_type_command


class TypeWitnesses(unittest.TestCase):
    def test_data_only_object_retains_C_types_and_refuses_nominal_or_ABI_changes(self):
        required=['RT_NATIVE_TYPE_WITNESSES','RT_NATIVE_SOURCE_DECLARATIONS']
        if any(not os.environ.get(name)for name in required):self.skipTest('set type producer tools')
        tool,plugin=[Path(os.environ[name])for name in required]
        for metadata,variadic,change in [(mode,variadic,change) for mode in ['legacy','abi-types']
                                for variadic in [True,False]
                                for change in ['none','nominal','calling_convention','ellipsis']]:
            with self.subTest(metadata=metadata,variadic=variadic,change=change),tempfile.TemporaryDirectory()as directory:
                r=Path(directory)
                def run(*args):return subprocess.run(list(map(str,args)),check=True,capture_output=True)
                before='struct item{long value;};\nlong entry(const struct item*p'+(',...'if variadic else'')+'){return p->value;}\n'
                (r/'source.c').write_text(before)
                base=['clang-18','-O2','-g','-fno-pie','-fno-pic','-fcf-protection=branch']
                frontend=[]
                if metadata=='abi-types':
                    alias=r/'source-declarations.so';alias.symlink_to(plugin)
                    frontend=['-Xclang','-load','-Xclang',str(alias),'-Xclang','-add-plugin',
                        '-Xclang','ebpfos-source-declarations','-Xclang',
                        '-plugin-arg-ebpfos-source-declarations','-Xclang','abi-types']
                flags=[*base,*frontend]
                run(*flags,'-emit-llvm','-c',r/'source.c','-o',r/'native.bc')
                run(*base,'-c',r/'native.bc','-o',r/'native.o')
                after=(before.replace('struct item','struct other')if change=='nominal'else
                       before.replace('long entry','__attribute__((ms_abi)) long entry')
                       if change=='calling_convention'else
                       before.replace(',...', '')if change=='ellipsis'and variadic else
                       before.replace('*p)', '*p,...)')if change=='ellipsis'else before)
                (r/'source.c').write_text(after)
                command=source_type_command([*flags,'-emit-llvm','-c',str(r/'source.c'),
                    '-o',str(r/'declarations.bc')],['entry'],plugin,r)
                run(*command)
                run(tool,r/'declarations.bc',r/'native.bc',r/'native.o',r/'types.bc',
                    r/'aliases',r/'report.json')
                report=json.loads((r/'report.json').read_text())
                self.assertEqual(report['defined_functions'],0)
                self.assertEqual(report['retained'],int(change=='none'))
                row,=report['rows']
                if change!='none':
                    self.assertEqual(row['reason'],'source_declaration_type_differs'
                        if change in ['nominal','ellipsis']else'not_complete_C_ABI')
                else:
                    run(*base,'-c',r/'types.bc','-o',r/'types.o')
                    sections=run('llvm-size-18','-A',r/'types.o').stdout.decode()
                    self.assertRegex(sections,r'(?m)^\.text\s+0\s')
                    text=run('llvm-dis-18',r/'types.bc','-o','-').stdout.decode()
                    self.assertNotIn('\ndefine ',text)
                    self.assertIn('__ebpfos_source_function_type_',text)
                    self.assertIn('!DISubroutineType',text)
                    self.assertEqual('bpf:abi-align:' in text,metadata=='abi-types')
                    if variadic:
                        # Matching debug metadata cannot hide a changed physical
                        # LLVM function type, even when both use opaque pointers.
                        declaration=run('llvm-dis-18',r/'declarations.bc','-o','-').stdout.decode()
                        self.assertIn(', ...)',declaration)
                        (r/'fixed.ll').write_text(declaration.replace(', ...)',')'))
                        run(tool,r/'fixed.ll',r/'native.bc',r/'native.o',r/'bad.bc',
                            r/'bad-aliases',r/'bad-report.json')
                        bad=json.loads((r/'bad-report.json').read_text())
                        self.assertEqual(bad['retained'],0)
                        self.assertEqual(bad['rows'][0]['reason'],'physical_return_ABI_differs')
