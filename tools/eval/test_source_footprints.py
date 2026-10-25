"""Configured Clang macro controls and joins to shared source link units."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from tools.eval.change_study import changed_sources, source_targets

ROOT=Path(__file__).resolve().parents[2]


class MacroFootprintTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory=tempfile.TemporaryDirectory();cls.plugin=Path(cls.directory.name)/'spans.so'
        flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core'],text=True))
        subprocess.run(['clang++-18','-O1','-shared','-fPIC',*flags,'-std=c++17',
            ROOT/'tools/componentizer/changes/function_spans.cpp','/usr/lib/llvm-18/lib/libclang-cpp.so.18.1',
            '-Wl,-z,defs','-o',cls.plugin],capture_output=True,check=True)

    @classmethod
    def tearDownClass(cls):cls.directory.cleanup()

    def changed(self,text,line):
        source=Path(self.directory.name)/'input.c';out=source.with_suffix('.json');source.write_text(text)
        subprocess.run(['clang-18','-fsyntax-only','-Xclang','-load','-Xclang',self.plugin,
            '-Xclang','-add-plugin','-Xclang','ebpfos-function-spans',source],capture_output=True,check=True,
            env=dict(os.environ,EBPFOS_FUNCTION_SPANS=str(out)))
        return changed_sources(json.loads(out.read_text()),[dict(new=[line,1])],'new')

    def test_changed_macro_adds_its_real_consumer_and_not_an_unrelated_function(self):
        text='#define LEN_OR_ZERO (len > pos ? len-pos : 0)\nint used(int len,int pos){return LEN_OR_ZERO;}\nint other(int len,int pos){return len-pos;}\n'
        self.assertEqual(self.changed(text,1),{'used'})

    def test_nested_macro_expansion_reaches_the_containing_function(self):
        text='#define INNER(x) ((x)+1)\n#define OUTER(x) INNER(x)\nint used(int x){return OUTER(x);}\n'
        self.assertEqual(self.changed(text,1),{'used'})

    def test_unused_macro_does_not_invent_a_changed_function(self):
        self.assertEqual(self.changed('#define UNUSED 1\nint other(void){return 0;}\n',1),set())

    def test_callbacks_keep_their_data_alive_for_a_large_initializer(self):
        text='#define CELL 7\nint used(void){int values[]={'+','.join(['CELL']*10000)+'};return values[0];}\n'
        self.assertEqual(self.changed(text,1),{'used'})


class InlineFootprintTest(unittest.TestCase):
    def test_inline_source_uses_observed_owners_and_keeps_other_files_separate(self):
        inventory=dict(functions=[
            dict(function='owner',source_name='owner',file='/image/mm/memory.c',line=20,native_definitions=['owner'],native_copies=['owner']),
            dict(function='foreign',source_name='foreign',file='/image/fs/other.c',line=1,native_definitions=['foreign'],native_copies=['foreign']),
            dict(function='source:helper',source_name='helper',file='/image/mm/memory.c',line=9,origin='dwarf_inline',native_definitions=[],native_copies=['owner']),
            dict(function='source:otherhelper',source_name='helper',file='/image/fs/other.c',line=9,origin='dwarf_inline',native_definitions=[],native_copies=['foreign'])])
        targets,dependencies,external=source_targets({'helper'},dict(path='mm/memory.c',image_functions=['owner']),
            dict(functions=[dict(function='helper',begin=8,end=12)]),inventory)
        self.assertEqual(targets,{'owner'});self.assertEqual(dependencies,{'helper':['owner']});self.assertEqual(external,set())

    def test_copy_outside_the_configured_tu_is_reported_without_borrowing_its_body(self):
        inventory=dict(functions=[
            dict(function='foreign',source_name='foreign',file='/image/fs/other.c',line=1,native_definitions=['foreign'],native_copies=['foreign']),
            dict(function='source:helper',source_name='helper',file='/image/mm/memory.c',line=9,origin='dwarf_inline',native_definitions=[],native_copies=['foreign'])])
        targets,_,external=source_targets({'helper'},dict(path='mm/memory.c',image_functions=['owner']),
            dict(functions=[dict(function='helper',begin=8,end=12)]),inventory)
        self.assertEqual(targets,set());self.assertEqual(external,{'foreign'})


if __name__=='__main__':unittest.main()
