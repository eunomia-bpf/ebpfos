"""Retained variadic discovery preserves refused calls and interface ownership."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from runtime.native.native_variadic import inventory_interfaces, export_interfaces


class NativeVariadic(unittest.TestCase):
    def test_registered_literal_profiles_keep_their_existing_providers(self):
        with tempfile.TemporaryDirectory()as temp:
            root=Path(temp);out=root/'out';out.mkdir()
            registry=root/'base.def';registry.write_text(
                'NATIVE_FUNCTION("__ebpfos_direct_varargs_format.native_words_1_w_hash.literal-format", entry, KF_DESTRUCTIVE)\n')
            profiles=root/'profiles.json';profiles.write_text(json.dumps([dict(
                callee='format',source='format.native_words_1_w_hash',reason='')]))
            def run(*args):self.fail('an existing checked provider needs no new export')
            with patch('runtime.native.native_variadic.build_tool',return_value=Path('exporter')):
                native,replacements=export_interfaces(profiles=profiles,registry=registry,
                    catalog=root/'unused',base=root,source=root,work=root/'work',out=out,
                    helper=root,replacements=[],run=run)
            self.assertEqual(native.read_text().strip(),registry.read_text().strip())
            self.assertFalse(replacements)
            report=json.load(gzip.open(out/'variadic-interfaces.json.gz','rt'))
            self.assertEqual(len(report['retained_profiles']),1)
    def test_same_terminal_basename_keeps_distinct_roots_and_refused_profiles(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);replay=root/'replay';work=root/'work';out=root/'out'
            for directory in [replay,work,out]:directory.mkdir()
            rows=[dict(id=i,function=name,version='fix'+str(i),ready=True,
                       terminal='/retired/compile/'+str(i)+'/final.bc')
                  for i,name in [(1,'first'),(2,'second')]]
            rows.append(dict(id=3,function='uncompiled',ready=False))
            (replay/'compiled.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
            for i in [1,2]:
                directory=root/'compiler/compile'/str(i);directory.mkdir(parents=True)
                (directory/'final.bc').write_text(str(i))
            def run(label,command):
                index=int(Path(command[2]).read_text())
                Path(command[3]).write_text(json.dumps([dict(callee='provider',
                    reason=''if index==1 else'dynamic string',format='%u',profile='w')]))
            with patch('runtime.native.native_variadic.build_tool',return_value=Path('reader')):
                target=inventory_interfaces(replay=replay,compiler_work=root/'compiler',
                    work=work,out=out,source=root,helper=root,run=run)
            profiles=json.loads(target.read_text())
            self.assertEqual([(r['source_id'],r['selected_function'],r['version'],r['reason'])
                for r in profiles],[(1,'first','fix1',''),(2,'second','fix2','dynamic string')])

    def test_missing_prototype_metadata_does_not_register_variadic_original(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);out=root/'out';out.mkdir()
            registry=root/'base.def';registry.write_text('NATIVE_FUNCTION(old, old, KF_SLEEPABLE)\n')
            catalog=root/'catalog.def';catalog.write_text(
                'NATIVE_FUNCTION(known, known, KF_DESTRUCTIVE)\nNATIVE_ARG(known, 0, "arg:max:7")\n')
            original=catalog.read_text();profiles=root/'profiles.json'
            profiles.write_text(json.dumps([dict(callee=n,reason=reason)for n,reason in
                [('missing',''),('known',''),('blocked','dynamic format')]]))
            def run(label,command):
                self.assertEqual(label,'variadic-prototypes')
                self.assertEqual(Path(command[1]).read_text(),'missing\n')
                self.assertEqual(Path(command[2]).read_text(),original)
                Path(command[-1]).write_text(original+'NATIVE_FUNCTION(missing, missing, KF_DESTRUCTIVE)\n')
            with patch('runtime.link.source_names.source_manifest',return_value=[])as manifest,patch(
                    'runtime.native.native_variadic.build_tool',return_value=Path('exporter')):
                native,replacements=export_interfaces(profiles=profiles,registry=registry,
                    catalog=catalog,base=root,source=root,work=root/'work',out=out,
                    helper=root,replacements=[],run=run,register_prototypes=Path('registrar'),image=root/'image',
                    functions=['missing'])
            self.assertEqual(manifest.call_args.args[0],['missing'])
            self.assertEqual(native.read_text().strip(),registry.read_text().strip())
            self.assertEqual(replacements,[])
            self.assertEqual(catalog.read_text(),original)


if __name__=='__main__':unittest.main()
