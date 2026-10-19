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
            m.write_text('module,function,unit\na,inside,a.c\nb,outside,b.c\n');o.write_text('function\ninside\noutside\n')
            self.assertEqual(scoped.module_scope(m,'a',o),({'inside'},{'inside','outside'}))
            with self.assertRaises(ValueError):scoped.module_scope(m,'absent',o)
    def test_missing_source_unit_refuses_before_tool_preparation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);m=p/'members.csv';o=p/'original.tsv'
            o.write_text('function\ninside\n')
            m.write_text('module,function\na,inside\n')
            with self.assertRaisesRegex(ValueError,'unit columns'):scoped.module_scope(m,'a',o)
            m.write_text('module,function,unit\na,inside,\n')
            with self.assertRaisesRegex(ValueError,'original source unit'):scoped.module_scope(m,'a',o)
    def test_native_edges_are_satisfied_but_outside_bpf_support_is_refused(self):
        record=dict(callees='inside,outside,native,generated',native_callees='native',native_entry='')
        self.assertEqual(scoped.outside_bpf_dependencies(record,{'inside'},{'inside','outside','native'}),['outside'])
    def test_native_storage_binding_removes_initializer_only_dependency(self):
        members={'inside'};originals={'inside','outside','native'}
        source=dict(function='inside',callees='outside,native',native_callees='native',native_entry='')
        emitted=dict(source,callees='native')
        self.assertEqual(scoped.outside_bpf_unit([source],members,originals),['outside'])
        self.assertEqual(scoped.outside_bpf_unit([emitted],members,originals),[])
    def test_outlined_helper_keeps_real_outside_edges(self):
        members={'inside'};originals={'inside','outside','other'}
        root=dict(function='inside',callees='generated',native_callees='',native_entry='')
        helper=dict(function='generated',callees='outside',native_callees='',native_entry='')
        self.assertEqual(scoped.outside_bpf_unit([root,helper],members,originals),['outside'])
        self.assertEqual(scoped.outside_bpf_unit([dict(root,callees='outside'),helper],members,originals),['outside'])
        self.assertEqual(scoped.outside_bpf_unit([root,dict(helper,function='other',callees='')],members,originals),['other'])
    def test_marked_native_declaration_does_not_hide_ordinary_edge(self):
        members={'inside'};originals={'inside','outside'}
        declaration=dict(function='outside',callees='',native_callees='',native_entry='outside')
        root=dict(function='inside',callees='outside',native_callees='',native_entry='')
        self.assertEqual(scoped.outside_bpf_unit([root,declaration],members,originals),['outside'])
        self.assertEqual(scoped.outside_bpf_unit([dict(root,native_callees='outside'),declaration],members,originals),[])
if __name__=='__main__':unittest.main()
