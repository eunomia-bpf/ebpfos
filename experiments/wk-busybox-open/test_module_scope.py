import importlib.util
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location('scoped',Path(__file__).with_name('scoped.py'))
scoped=importlib.util.module_from_spec(spec);spec.loader.exec_module(scoped)
class ModuleScopeTests(unittest.TestCase):
    def test_complete_member_selection_and_missing_body_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);m=p/'members.csv';o=p/'original.tsv'
            m.write_text('module,function\na,inside\nb,outside\n');o.write_text('function\ninside\noutside\n')
            self.assertEqual(scoped.module_scope(m,'a',o),({'inside'},{'inside','outside'}))
            with self.assertRaises(ValueError):scoped.module_scope(m,'absent',o)
    def test_native_edges_are_satisfied_but_outside_bpf_support_is_refused(self):
        record=dict(callees='inside,outside,native,generated',native_callees='native',native_entry='')
        self.assertEqual(scoped.outside_bpf_dependencies(record,{'inside'},{'inside','outside','native'}),['outside'])
if __name__=='__main__':unittest.main()
