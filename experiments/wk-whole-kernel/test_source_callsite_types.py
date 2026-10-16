"""A declared-type repair must reach compiler invocations and saved replays."""
import gzip
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from cache import Cache
import run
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


if __name__=='__main__':unittest.main()
