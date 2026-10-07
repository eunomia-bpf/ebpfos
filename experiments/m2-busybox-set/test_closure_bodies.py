"""Check read-only LLVM body evidence rather than treating debug names as code."""
import csv
import io
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[2]
TOOL=ROOT/'.build/m2-idiom-census/inlined-bodies'
FIXTURE=ROOT/'tools/componentizer/idioms/closure-body-fixture.ll'


class Bodies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=FIXTURE.read_bytes()
        cls.inline=subprocess.check_output([TOOL,FIXTURE],text=True)
        cls.graph=subprocess.check_output([TOOL,'--graph',FIXTURE],text=True)

    def test_surviving_instruction_not_debug_only_name(self):
        rows=list(csv.DictReader(io.StringIO(self.inline),delimiter='\t'))
        self.assertEqual(rows,[{'containing_function':'root','inlined_source':'leaf','instructions':'1'}])

    def test_graph_resolves_alias_and_keeps_open_edges(self):
        rows=list(csv.DictReader(io.StringIO(self.graph),delimiter='\t'))
        calls=[r for r in rows if r['kind']!='definition']
        self.assertEqual(calls,[{'caller':'caller','callee':callee,'kind':kind}
            for callee,kind in [('leaf','direct'),('native','direct'),('','indirect'),('','inline_assembly')]])
        self.assertNotIn('native',{r['caller'] for r in rows if r['kind']=='definition'})

    def test_input_unchanged(self):
        self.assertEqual(self.before,FIXTURE.read_bytes())


if __name__=='__main__': unittest.main()
