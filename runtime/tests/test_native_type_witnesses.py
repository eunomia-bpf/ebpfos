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
        for change in ['none','nominal','calling_convention']:
            with self.subTest(change=change),tempfile.TemporaryDirectory()as directory:
                r=Path(directory)
                def run(*args):return subprocess.run(list(map(str,args)),check=True,capture_output=True)
                before='struct item{long value;};\nlong entry(const struct item*p){return p->value;}\n'
                (r/'source.c').write_text(before)
                flags=['clang-18','-O2','-g','-fno-pie','-fno-pic','-fcf-protection=branch']
                run(*flags,'-emit-llvm','-c',r/'source.c','-o',r/'native.bc')
                run(*flags,'-c',r/'native.bc','-o',r/'native.o')
                after=(before.replace('struct item','struct other')if change=='nominal'else
                       before.replace('long entry','__attribute__((ms_abi)) long entry')
                       if change=='calling_convention'else before)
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
                        if change=='nominal'else'not_complete_C_ABI')
                else:
                    run(*flags,'-c',r/'types.bc','-o',r/'types.o')
                    sections=run('llvm-size-18','-A',r/'types.o').stdout.decode()
                    self.assertRegex(sections,r'(?m)^\.text\s+0\s')
                    text=run('llvm-dis-18',r/'types.bc','-o','-').stdout.decode()
                    self.assertNotIn('\ndefine ',text)
                    self.assertIn('__ebpfos_source_function_type_',text)
                    self.assertIn('!DISubroutineType',text)


if __name__=='__main__':unittest.main()
