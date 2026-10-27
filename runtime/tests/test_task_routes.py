"""Native private routes keep helper bodies and the original shared storage."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.environ.get('RT_TASK_ROUTES'), 'set RT_TASK_ROUTES')
class NativeRoutes(unittest.TestCase):
    source = '''static int shared;
static int helper(int value){return shared+value+1;}
static int bridge(int value){return helper(value);}
int entry(int value){return bridge(value);}
int other(int value){return value*3;}
void set(int value){shared=value;}
'''

    def package(self, change=lambda text: text.replace('value+1', 'value+2'), *, original=None, new_flags=(), reference_change=None):
        temporary = tempfile.TemporaryDirectory(dir='/var/tmp')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        before = original or self.source
        (root/'source.c').write_text(before)
        (root/'variant.c').write_text(change(before))
        overlay = dict(version=0, roots=[dict(type='file', name=str(root/'source.c'),
            **{'external-contents':str(root/'variant.c'), 'use-external-name':False})])
        (root/'overlay.json').write_text(json.dumps(overlay))
        def run(*command):
            return subprocess.run(list(map(str,command)),capture_output=True,check=True)
        for label, flags in [('old',[]),('new',['-ivfsoverlay',root/'overlay.json',*new_flags])]:
            run('clang-18','-O1','-g','-fno-pie','-fno-pic','-Xclang','-disable-llvm-passes',
                *flags,'-emit-llvm','-c',root/'source.c','-o',root/(label+'.bc'))
        reference = root/'old.bc'
        if reference_change:
            (root/'reference.c').write_text(reference_change(before))
            overlay['roots'][0]['external-contents']=str(root/'reference.c')
            (root/'reference-overlay.json').write_text(json.dumps(overlay))
            reference=root/'reference-source.bc'
            run('clang-18','-O1','-g','-fno-pie','-fno-pic','-Xclang','-disable-llvm-passes',
                '-ivfsoverlay',root/'reference-overlay.json','-emit-llvm','-c',root/'source.c','-o',reference)
        run('opt-18','-passes=default<O2>',reference,'-o',root/'reference.bc')
        (root/'changes').write_text('helper\n')
        (root/'roots').write_text('entry\n')
        result = subprocess.run([os.environ['RT_TASK_ROUTES'],str(root/'reference.bc'),
            str(root/'old.bc'),str(root/'new.bc'),str(root/'changes'),str(root/'roots'),
            'replacement',str(root/'package.bc'),str(root/'receipt.json')],capture_output=True)
        return root,result

    def test_out_of_line_helper_calls_original_storage(self):
        root,result = self.package()
        self.assertEqual(result.returncode,0,result.stderr)
        receipt=json.loads((root/'receipt.json').read_text())
        self.assertEqual(receipt['members'],['bridge','entry','helper'])
        self.assertEqual(receipt['emitted'],['entry','helper'])
        entry=next(row for row in receipt['functions'] if row['source']=='entry')
        self.assertTrue(entry['forwarder'])
        self.assertEqual(entry['callees'],['replacement_helper'])
        (root/'main.c').write_text('int entry(int),replacement_entry(int);void set(int);'
            'int main(void){if(entry(9)!=10||replacement_entry(9)!=11)return 1;'
            'set(7);return entry(9)!=17||replacement_entry(9)!=18;}')
        subprocess.run(['clang-18','-no-pie',str(root/'package.bc'),str(root/'main.c'),
            '-o',str(root/'check')],check=True,capture_output=True)
        subprocess.run([str(root/'check')],check=True)

    def test_escaped_address_and_assembly_callers_refuse(self):
        for extra in ['int (*saved)(int)=helper;', 'asm(".quad helper");']:
            with self.subTest(extra=extra):
                root,result=self.package(original=self.source+extra)
                self.assertNotEqual(result.returncode,0)
                self.assertIn(b'private caller path refused',result.stderr)
                self.assertFalse((root/'package.bc').exists())

    def test_public_intermediate_caller_refuses(self):
        _,result=self.package(original=self.source.replace('static int bridge','int bridge'))
        self.assertNotEqual(result.returncode,0)
        self.assertIn(b'private caller path refused',result.stderr)

    def test_direct_callee_address_passed_as_argument_refuses(self):
        original=self.source.replace('return helper(value);','return helper((int)(__UINTPTR_TYPE__)helper);')
        _,result=self.package(original=original)
        self.assertNotEqual(result.returncode,0)
        self.assertIn(b'private caller path refused',result.stderr)

    def test_non_forwarding_caller_refuses(self):
        _,result=self.package(original=self.source.replace('return bridge(value);','return bridge(value)+3;'))
        self.assertNotEqual(result.returncode,0)
        self.assertIn(b'not a read-only forwarder',result.stderr)

    def test_undeclared_body_and_initializer_changes_refuse(self):
        for change,reason in [(lambda t:t.replace('value*3','value*4'),b'undeclared changed body'),
                              (lambda t:t.replace('int shared;','int shared=5;'),b'initializer changed')]:
            with self.subTest(reason=reason):
                _,result=self.package(change)
                self.assertNotEqual(result.returncode,0)
                self.assertIn(reason,result.stderr)

    def test_equal_shaped_changed_storage_type_refuses(self):
        original='struct state {int left; int right;};static struct state shared;'+self.source.replace('static int shared;','').replace('shared+value','shared.left+value').replace('shared=value','shared.left=value')
        _,result=self.package(lambda t:t.replace('int left; int right;','int right; int left;'),original=original)
        self.assertNotEqual(result.returncode,0)
        self.assertIn(b'storage type changed',result.stderr)

    def test_original_call_stays_bound_through_final_optimization(self):
        original='int original(int value){return value*7;}\n'+self.source.replace('shared+value+1','shared+original(value)+1')
        root,result=self.package(lambda t:t.replace('original(value)+1','original(value)+2'),original=original)
        self.assertEqual(result.returncode,0,result.stderr)
        subprocess.run(['opt-18','-passes=default<O2>',str(root/'package.bc'),
                        '-o',str(root/'linked.bc')],check=True,capture_output=True)
        text=subprocess.check_output(['llvm-dis-18',str(root/'linked.bc'),'-o','-'],text=True)
        body=text[text.index('define dso_local i32 @replacement_helper'):]
        body=body[:body.index('\n}')]
        self.assertIn('call i32 @original(',body)

    def test_original_storage_nominal_layout_must_match(self):
        original='struct state {int left; int right;};struct state shared;'+self.source.replace('static int shared;','').replace('shared+value','shared.left+value').replace('shared=value','shared.left=value')
        _,result=self.package(original=original,
            reference_change=lambda t:t.replace('int left; int right;','int right; int left;'))
        self.assertNotEqual(result.returncode,0)
        self.assertIn(b'original storage type differs',result.stderr)

    def test_stack_sensitive_body_and_changed_codegen_flags_refuse(self):
        for original,flags,reason in [
            (self.source.replace('shared+value+1','value+(int)(__UINTPTR_TYPE__)__builtin_return_address(0)'),(),b'stack-sensitive'),
            (self.source,('-fPIC',),b'source module shape changed')]:
            with self.subTest(reason=reason):
                _,result=self.package(original=original,new_flags=flags)
                self.assertNotEqual(result.returncode,0)
                self.assertIn(reason,result.stderr)


if __name__=='__main__':
    unittest.main()
