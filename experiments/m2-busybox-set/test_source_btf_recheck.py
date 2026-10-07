"""Controls for the observed changed-ELF/source-declaration accounting error."""
import unittest
from source_btf_recheck import compare_projection, source_options, source_globals


class Projection(unittest.TestCase):
    def test_each_source_artifact_must_match_not_just_the_graph(self):
        original={name:name.encode() for name in ('closure.bc','types.h','source-closure.tsv')}
        self.assertEqual(set(compare_projection(original,dict(original))),set(original))
        for name in original:
            changed={**original,name:b'changed'}
            with self.assertRaisesRegex(ValueError,name):compare_projection(original,changed)

    def test_selection_retained_without_replaying_foreign_output_paths(self):
        command={'label':'closure-and-types','argv':['tool','--input','foreign.bc','--root','a',
            '--root','b','--retain-members','--out','foreign-out.bc','--graph','foreign.tsv',
            '--btf','changed-vmlinux','--header','foreign.h','--type','type_a']}
        self.assertEqual(source_options([command]),['--root','a','--root','b','--retain-members',
                                                   '--type','type_a'])
        for bad in [[],[command,command],
                    [{'label':'closure-and-types','argv':command['argv']+['--unknown']}],
                    [{'label':'closure-and-types','argv':['tool','--root','a']}]]:
            with self.assertRaises(ValueError):source_options(bad)

    def test_scalar_closure_needs_no_fabricated_struct_type(self):
        command={'label':'closure-and-types','argv':['tool','--input','foreign.bc','--root','a',
            '--out','foreign-out.bc','--graph','foreign.tsv','--btf','saved.btf','--header','foreign.h']}
        self.assertEqual(source_options([command]),['--root','a'])
        command['argv']+=['--type','actual_struct']
        self.assertEqual(source_options([command]),['--root','a','--type','actual_struct'])

    def test_ordinary_inlining_option_preserves_recorded_source_selection(self):
        command={'label':'closure-and-types','argv':['tool','--input','foreign.bc','--root','a',
            '--allow-root-inlining','--out','out.bc','--graph','graph.tsv',
            '--btf','saved.btf','--header','types.h']}
        self.assertEqual(source_options([command]),['--root','a','--allow-root-inlining'])

    def test_enum_selection_comes_from_recorded_cpp_command(self):
        command={'label':'closure-and-types','argv':['tool','--input','foreign.bc','--root','a',
            '--out','out.bc','--graph','graph.tsv','--btf','saved.btf','--header','types.h',
            '--enum','descriptor_kind']}
        self.assertEqual(source_options([command]),['--root','a','--enum','descriptor_kind'])

    def test_explicit_global_definitions_survive_replay_without_foreign_output(self):
        command={'label':'extract-source','argv':['llvm-extract-18','--recursive','--func=a',
            '--glob=source_limit','canonical.bc','-o','foreign.bc']}
        self.assertEqual(source_globals([command]),['--glob=source_limit'])
        self.assertEqual(source_globals([]),[])
        with self.assertRaises(ValueError):source_globals([command,command])


if __name__=='__main__':unittest.main()
