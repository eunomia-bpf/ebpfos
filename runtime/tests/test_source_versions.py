"""Same-name candidates must not erase a refusal or borrow another version."""
import tempfile
import unittest
from pathlib import Path
from runtime.link.source import packed, runtime_catalog
from runtime.link.source_versions import provider_for, split_catalog
from runtime.link.catalogs import catalog_path, component_names, stage_sessions


class SourceVersions(unittest.TestCase):
    def test_refused_same_name_version_survives_preparation(self):
        rows=[dict(id=1,function='entry',version='a'),dict(id=2,function='entry',version='b',
              ready=False,stage='types',diagnostic='pointer lifetime refused')]
        result=runtime_catalog([dict(id=1,function='entry',status='emitted')],rows)
        by_version=dict(split_catalog(result))
        self.assertEqual(by_version['a'][0]['status'],'emitted')
        self.assertEqual(by_version['b'][0]['reason'],'pointer lifetime refused')
        with self.assertRaisesRegex(ValueError,'source instance id'):
            runtime_catalog([dict(function='entry',status='emitted')],rows)

    def test_unique_legacy_receipt_keeps_its_instance(self):
        result=runtime_catalog([dict(function='entry',status='emitted')],[dict(id=9,function='entry')])
        self.assertEqual(result[0]['id'],9)

    def test_local_refusal_wins_over_shared_admitted_provider(self):
        shared=dict(id=1,function='helper',ready=True)
        refused=dict(id=2,function='helper',version='a',ready=False)
        other=dict(id=3,function='helper',version='b',ready=True)
        self.assertEqual(provider_for(dict(version='a'),[shared,refused,other]),refused)
        self.assertEqual(provider_for(dict(version='c'),[shared,other]),shared)
        with self.assertRaisesRegex(ValueError,'version_unavailable'):
            provider_for(dict(version='c'),[other])
        with self.assertRaisesRegex(ValueError,'ambiguous_provider'):
            provider_for({},[shared,dict(shared,id=4)])

    def test_shared_exports_join_every_version_and_unknown_export_refuses(self):
        rows=[dict(function='entry',version='a',status='emitted'),
              dict(function='entry',version='b',status='native',reason='refused'),
              dict(function='shared',status='emitted'),dict(function='internal',status='native')]
        choices=dict(split_catalog(rows,['entry','shared','missing']))
        self.assertEqual(set(choices),{'a','b'})
        for version,selected in choices.items():
            byname={r['function']:r for r in selected}
            self.assertEqual(set(byname),{'entry','shared','missing'})
            self.assertEqual(byname['entry']['version'],version)
            self.assertEqual(byname['missing']['stage'],'version_selection')

    def test_plan_stages_indexed_catalogues_using_the_shared_named_protocol(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);work=root/'stage';work.mkdir()
            index=root/'versions.json.gz'
            for name in ['a','b']:
                packed(root/(name+'.json.gz'),[dict(function='entry',version=name,status='native',reason=name)])
            packed(index,[dict(version=name,catalog=name+'.json.gz')for name in ['a','b']])
            selections=[dict(index=str(index),version=name)for name in ['a','b']]
            self.assertEqual(component_names(selections),['entry'])
            self.assertEqual(catalog_path(selections[1]),root/'b.json.gz')
            import json
            commands=root/'commands.jsonl';commands.write_text(json.dumps(dict(op='link',functions=['entry'],catalog=selections[1]))+'\n')
            sessions=[dict(catalog=selections[0],commands=str(commands))];files={}
            stage_sessions(sessions,root,work,files)
            self.assertEqual(json.loads((work/'catalog-0-0.json').read_text())[0]['reason'],'a')
            self.assertEqual(json.loads((work/'catalog-0-1.json').read_text())[0]['reason'],'b')
            self.assertEqual(json.loads((work/'commands-0.jsonl').read_text())['catalog'],'/catalog-0-1.json')


if __name__=='__main__':unittest.main()
