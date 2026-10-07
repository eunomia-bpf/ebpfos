"""Controls for the observed changed-ELF/source-declaration accounting error."""
import unittest
from source_btf_recheck import compare_projection, source_options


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


if __name__=='__main__':unittest.main()
