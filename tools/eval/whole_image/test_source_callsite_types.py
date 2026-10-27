"""A declared-type repair must reach compiler invocations and saved replays."""
import gzip
import hashlib
import json
import os
import shutil
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from cache import Cache
import run
import source_callsite_types
from source_callsite_types import INPUT, VARIABLE, SourceCallsiteTypes


class CallsiteInputs(unittest.TestCase):
    def test_explicit_input_reaches_environment_and_retained_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'facts.json';source.write_bytes(b'{"calls":[]}')
            raw=root/'raw';raw.mkdir()
            previous=run.SOURCE_CALLSITE_TYPES
            self.addCleanup(setattr,run,'SOURCE_CALLSITE_TYPES',previous)
            with patch.dict(os.environ,{VARIABLE:'/unrelated/facts.json'}):
                run.configure_image(SimpleNamespace(kernel_build=None,source_callsite_types=source))
                self.assertEqual(run.environment()[VARIABLE],str(source))
                captured=run.SOURCE_CALLSITE_TYPES.capture(root/'build',raw)
                saved=Path(run.environment()[VARIABLE])
            self.assertEqual(saved.read_bytes(),source.read_bytes())
            self.assertEqual(gzip.decompress((raw/'source-callsite-types.json.gz').read_bytes()),source.read_bytes())
            self.assertEqual(captured,{INPUT:run.digest(saved)})
            source.write_bytes(b'changed external file')
            self.assertNotEqual(saved.read_bytes(),source.read_bytes())

    def test_changed_facts_invalidate_the_actual_lowering_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'facts.json';source.write_bytes(b'first frontend facts')
            facts=SourceCallsiteTypes(source)
            cache=Cache(root/'cache',root/'raw');cache.context={};self.addCleanup(cache.close)
            invocations=[]
            original_invoke=run.invoke
            def invoke(*args):
                invocations.append(args)
                return original_invoke(*args)
            with patch.object(run,'CACHE',cache),patch.object(run,'invoke',side_effect=invoke):
                for version in [b'first frontend facts',b'first frontend facts',b'other frontend facts']:
                    source.write_bytes(version)
                    run.cached_command('lower/types',['/bin/true'],root/'receipt.gz',{}, {},
                                       env=facts.environment({}))
            self.assertEqual(len(invocations),2)

    def test_replay_uses_recorded_facts_and_refuses_changed_or_removed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'facts.json';source.write_text('retained input')
            facts=SourceCallsiteTypes(source)
            identity={'source_callsite_types':str(source),'input':{INPUT:facts.digest()}}
            with patch.dict(os.environ,{VARIABLE:'/unrelated/input'}):
                restored=SourceCallsiteTypes.configure(SimpleNamespace(),identity)
            self.assertEqual(restored.path,source)
            source.write_text('changed source')
            with self.assertRaisesRegex(RuntimeError,'fresh compilation'):
                SourceCallsiteTypes.configure(SimpleNamespace(),identity)
            with self.assertRaisesRegex(RuntimeError,'fresh compilation'):
                SourceCallsiteTypes.configure(SimpleNamespace(),{'input':{INPUT:facts.digest()}})

    def test_historical_replay_keeps_no_input_despite_inherited_variable(self):
        with patch.dict(os.environ,{VARIABLE:'/unrelated/input'}):
            facts=SourceCallsiteTypes.configure(SimpleNamespace(),{'input':{}})
            self.assertNotIn(VARIABLE,facts.environment(os.environ))
            self.assertEqual(facts.capture(Path('/unused'),Path('/unused')), {})

    def test_fresh_environment_input_is_retained_without_a_command_line_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'facts.json';source.write_text('frontend input')
            with patch.dict(os.environ,{VARIABLE:str(source)}):
                self.assertEqual(SourceCallsiteTypes.configure(SimpleNamespace()).path,source)


class BundledCallsiteInputs(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name)
        self.btf=self.root/'source.btf';self.btf.write_bytes(b'source BTF bytes')
        self.bundle=self.root/'source-callsite-types.json'
        self.bundle.write_text(json.dumps({'source_btf_sha256':hashlib.sha256(self.btf.read_bytes()).hexdigest(),'calls':[]}))
        replacement=patch.object(source_callsite_types,'BUNDLED',self.bundle)
        replacement.start();self.addCleanup(replacement.stop)
        environment=patch.dict(os.environ,{},clear=True)
        environment.start();self.addCleanup(environment.stop)

    def configure(self, **kwargs):
        return SourceCallsiteTypes.configure(SimpleNamespace(),source_btf=self.btf,**kwargs)

    def test_fresh_compile_uses_matching_bundle_and_captures_immutable_bytes(self):
        facts=self.configure();self.assertEqual(facts.path,self.bundle)
        raw=self.root/'raw';raw.mkdir()
        captured=facts.capture(self.root/'build',raw)
        self.assertEqual(captured[INPUT],SourceCallsiteTypes.bundled_digest())
        before=facts.path.read_bytes();self.bundle.write_bytes(b'changed live bundle')
        self.assertEqual(facts.path.read_bytes(),before)
        self.assertEqual(gzip.decompress((raw/'source-callsite-types.json.gz').read_bytes()),before)

    def test_changed_source_btf_has_no_bundled_proof(self):
        self.btf.write_bytes(b'another source BTF')
        self.assertIsNone(self.configure().path)

    def test_watcher_refreshes_live_facts_after_completed_build_retirement(self):
        previous=run.SOURCE_CALLSITE_TYPES
        self.addCleanup(setattr,run,'SOURCE_CALLSITE_TYPES',previous)
        canonical=self.root/'canonical';canonical.mkdir()
        (canonical/'vmlinux.btf').write_bytes(self.btf.read_bytes())
        raw=self.root/'raw';raw.mkdir()
        run.SOURCE_CALLSITE_TYPES=self.configure()
        run.SOURCE_CALLSITE_TYPES.capture(self.root/'build',raw)
        shutil.rmtree(self.root/'build')
        with self.assertRaises(FileNotFoundError):run.SOURCE_CALLSITE_TYPES.digest()
        with patch.object(run,'CANONICAL',canonical):run.refresh_watch_inputs(SimpleNamespace())
        self.assertEqual(run.SOURCE_CALLSITE_TYPES.path,self.bundle)
        self.assertEqual(run.SOURCE_CALLSITE_TYPES.digest(),SourceCallsiteTypes.bundled_digest())

    def test_explicit_and_environment_inputs_override_bundle_even_when_stale(self):
        external=self.root/'external.json';external.write_text('explicit proof is validated by compiler')
        with patch.dict(os.environ,{VARIABLE:str(external)}):
            self.assertEqual(self.configure().path,external)
            explicit=self.root/'explicit.json';explicit.write_text('explicit override')
            self.assertEqual(SourceCallsiteTypes.configure(SimpleNamespace(source_callsite_types=explicit),
                             source_btf=self.btf).path,explicit)

    def test_historical_absence_wins_over_matching_bundle_and_environment(self):
        with patch.dict(os.environ,{VARIABLE:str(self.bundle)}):
            self.assertIsNone(self.configure(identity={'input':{}}).path)

    def test_recorded_input_wins_over_new_bundle(self):
        saved=self.root/'captured.json';saved.write_bytes(self.bundle.read_bytes())
        facts=SourceCallsiteTypes(saved)
        self.bundle.write_text('new compiler input')
        restored=self.configure(identity={'source_callsite_types':str(saved),'input':{INPUT:facts.digest()}})
        self.assertEqual(restored.path,saved)

    def test_missing_bundle_does_not_invent_proof(self):
        self.bundle.unlink()
        self.assertIsNone(self.configure().path)
        self.assertIsNone(SourceCallsiteTypes.bundled_digest())

    def test_actual_runner_selects_bundle_and_watcher_sees_changed_bytes(self):
        canonical=self.root/'canonical';canonical.mkdir()
        (canonical/'vmlinux.btf').write_bytes(self.btf.read_bytes())
        previous=run.SOURCE_CALLSITE_TYPES
        self.addCleanup(setattr,run,'SOURCE_CALLSITE_TYPES',previous)
        with patch.object(run,'CANONICAL',canonical):
            run.configure_image(SimpleNamespace(kernel_build=None))
        self.assertEqual(run.SOURCE_CALLSITE_TYPES.path,self.bundle)
        # A captured active input must not stop the watcher seeing a new bundle.
        raw=self.root/'raw';raw.mkdir()
        run.SOURCE_CALLSITE_TYPES.capture(self.root/'build',raw)
        source=self.root/'repo';here=source/'experiments/wk-whole-kernel'
        here.mkdir(parents=True)
        (here/'run.py').write_text('fixed runner')
        names=['tools/ownership/btf_model.cpp','tools/ownership/btf_model.h',
               'tools/componentizer/scope/prepare.py','tools/componentizer/scope/argument_preparation.py',
               'experiments/p-asm-files/prepare-batch.py','experiments/p-asm-files/rebind-objects.cpp',
               'experiments/p-asm-files/image_input.py']
        for name in names:
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('fixed input')
        with patch.object(run,'ROOT',source),patch.object(run,'HERE',here), \
             patch.object(run,'TOOLS',source/'tools/componentizer'), \
             patch.object(run,'digest',return_value='fixed other input'):
            before=run._source_key()
            self.bundle.write_text('changed bundled frontend facts')
            self.assertNotEqual(before,run._source_key())
