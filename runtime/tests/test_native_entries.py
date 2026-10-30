"""Native entry aggregation preserves replacement and initcall membership."""
import unittest
import os
import subprocess
import tempfile
import gzip
import json
from unittest.mock import patch
from pathlib import Path
from runtime.native.native_entries import aggregate_members, source_member, reservation_sources


class EntryArchives(unittest.TestCase):
    def test_closed_boolean_formal_retains_its_source_representation(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'functions').write_text('candidate\n')
            (root/'source.c').write_text('static __attribute__((noinline)) int candidate(int x,_Bool enabled){return enabled?x+3:x-7;}int entry(int x,_Bool enabled){return candidate(x,enabled);}')
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            run('clang-18','-O2','-g','-fcf-protection=branch','-emit-llvm','-c',root/'source.c','-o',root/'source.bc')
            text=run('llvm-dis-18',root/'source.bc','-o','-').stdout.decode()
            expression='DW_OP_LLVM_convert, 1, DW_ATE_unsigned, DW_OP_LLVM_convert, 8, DW_ATE_unsigned, DW_OP_stack_value'
            self.assertIn(expression,text)
            for variant in ['original','signed_debug','missing_zeroext']:
                with self.subTest(variant=variant):
                    changed=text
                    if variant=='signed_debug':changed=changed.replace(expression,expression.replace('1, DW_ATE_unsigned','1, DW_ATE_signed'))
                    if variant=='missing_zeroext':
                        lines=changed.splitlines();definition=next(i for i,line in enumerate(lines)if line.startswith('define internal')and'@candidate('in line)
                        self.assertIn('i1 noundef zeroext',lines[definition])
                        lines[definition]=lines[definition].replace('i1 noundef zeroext','i1 noundef');changed='\n'.join(lines)+'\n'
                    (root/'input.ll').write_text(changed)
                    result=subprocess.run([tool,str(root/'input.ll'),str(root/'functions'),str(root/'reserved.bc')],capture_output=True)
                    report=json.loads(result.stdout);row,=report['functions']
                    self.assertTrue(row['body_instructions_preserved'])
                    if variant!='original':
                        self.assertNotEqual(result.returncode,0);self.assertEqual(row['status'],'native_calling_convention');continue
                    self.assertEqual(result.returncode,0);self.assertTrue(row['closed_calling_convention_restored']);self.assertEqual(row['native_calls_retagged'],1)
                    (root/'main.c').write_text('int entry(int,_Bool);int main(void){return entry(9,0)!=2||entry(9,1)!=12;}')
                    run('clang-18',root/'reserved.bc',root/'main.c','-o',root/'check');run(root/'check')

    def test_entry_reservation_compares_a_self_callback(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'functions').write_text('entry\n')
            (root/'source.c').write_text('extern int walk(int (*)(int),int);int entry(int x){return x?walk(entry,x-1):7;}')
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            run('clang-18','-O2','-g','-fcf-protection=branch','-emit-llvm','-c',root/'source.c','-o',root/'source.bc')
            run(tool,root/'source.bc',root/'functions',root/'reserved.bc')
            (root/'main.c').write_text('int entry(int);int walk(int(*f)(int),int x){return f(x);}int main(void){return entry(3)!=7;}')
            run('clang-18',root/'reserved.bc',root/'main.c','-o',root/'check');run(root/'check')

    def test_source_pin_retains_weak_alias_without_selecting_its_fallback(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'functions').write_text('entry\n')
            (root/'source.c').write_text('static int fallback(int x,int y){return x+y;}extern typeof(fallback) entry __attribute__((weak,alias("fallback")));int original(int x){return fallback(x,7);}')
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            run('clang-18','-O2','-g','-fcf-protection=branch','-emit-llvm','-Xclang','-disable-llvm-passes','-c',root/'source.c','-o',root/'raw.bc')
            run(tool,'--prepare-source',root/'raw.bc',root/'functions',root/'prepared.bc')
            run('opt-18','-passes=default<O2>',root/'prepared.bc','-o',root/'optimized.bc')
            ir=run('llvm-dis-18',root/'optimized.bc','-o','-').stdout.decode()
            self.assertIn('@entry = weak',ir)
            body=next(line for line in ir.splitlines() if line.startswith('define internal'))
            self.assertNotIn('fastcc',body);self.assertEqual(body.count('i32 noundef'),2)
            # Source address preparation leaves the weak alias for the native linker.
            # It cannot claim a callable binding before that link resolves it.
            refused=subprocess.run([str(tool),str(root/'optimized.bc'),str(root/'functions'),str(root/'reserved.bc')],capture_output=True)
            self.assertNotEqual(refused.returncode,0)
            (root/'main.c').write_text('int entry(int,int),original(int);int main(void){return entry(3,7)!=10||original(3)!=10;}')
            run('clang-18',root/'optimized.bc',root/'main.c','-o',root/'fallback');run(root/'fallback')
            (root/'strong.c').write_text('int entry(int x,int y){return x-y;}')
            (root/'main.c').write_text('int entry(int,int),original(int);int main(void){return entry(3,7)!=-4||original(3)!=10;}')
            run('clang-18',root/'optimized.bc',root/'strong.c',root/'main.c','-o',root/'strong');run(root/'strong')

    def test_source_pin_refuses_a_differently_typed_alias(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'functions').write_text('entry\n')
            (root/'source.ll').write_text('target triple = "x86_64-pc-linux-gnu"\n@entry = weak alias i64 (i32), ptr @fallback\ndefine internal i32 @fallback(i32 %x) { ret i32 %x }\n')
            q=subprocess.run([str(tool),'--prepare-source',str(root/'source.ll'),str(root/'functions'),str(root/'prepared.bc')],capture_output=True)
            self.assertNotEqual(q.returncode,0);self.assertFalse((root/'prepared.bc').exists())

    def test_partial_source_pin_reports_missing_assembly_alias(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'functions').write_text('entry\nmissing\n')
            (root/'source.ll').write_text('target triple = "x86_64-pc-linux-gnu"\nmodule asm ".weak missing\\0A.set missing,entry"\ndefine i32 @entry(i32 %x) { ret i32 %x }\n')
            q=subprocess.run([str(tool),'--prepare-source-partial',str(root/'source.ll'),str(root/'functions'),str(root/'prepared.bc')],capture_output=True)
            self.assertEqual(q.returncode,0,q.stderr)
            rows=json.loads(q.stdout)['source_entries']
            self.assertEqual(rows[-1],dict(function='missing',status='source_definition_absent'))
            self.assertEqual(rows[0]['function'],'entry')

    def test_source_addresses_retain_private_formals_before_optimization(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'source.c').write_text('static __attribute__((noinline)) int private(int x,int revision){return x+revision;}int first(int x){return private(x,1);}')
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            run('clang-18','-O2','-g','-fcf-protection=branch','-emit-llvm','-c',root/'source.c','-o',root/'old.bc')
            old=run('llvm-dis-18',root/'old.bc','-o','-').stdout.decode()
            self.assertIn('fastcc',next(line for line in old.splitlines() if line.startswith('define internal')))
            (root/'functions').write_text('private\n')
            run('clang-18','-O2','-g','-fcf-protection=branch','-emit-llvm','-Xclang','-disable-llvm-passes','-c',root/'source.c','-o',root/'raw.bc')
            q=run(tool,'--prepare-source',root/'raw.bc',root/'functions',root/'prepared.bc')
            self.assertEqual(json.loads(q.stdout)['source_entries'],[dict(function='private',parameters=2,private=True)])
            run('opt-18','-passes=default<O2>',root/'prepared.bc','-o',root/'optimized.bc')
            ir=run('llvm-dis-18',root/'optimized.bc','-o','-').stdout.decode()
            line=next(line for line in ir.splitlines() if line.startswith('define internal'))
            self.assertNotIn('fastcc',line);self.assertIn('i32 noundef %1',line)
            run(tool,root/'optimized.bc',root/'functions',root/'reserved.bc')
            (root/'main.c').write_text('int first(int);int main(void){return first(3)!=4;}')
            run('clang-18',root/'reserved.bc',root/'main.c','-o',root/'check');run(root/'check')

    def test_source_entry_pin_does_not_externalize_equal_static_names(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'functions').write_text('private\n');modules=[]
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            for number in [1,2]:
                source=root/(str(number)+'.c');source.write_text('static int private(int x,int revision){return x+revision;}int first'+str(number)+'(int x){return private(x,'+str(number)+');}')
                raw=source.with_suffix('.bc');prepared=source.with_suffix('.prepared.bc')
                run('clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes','-c',source,'-o',raw)
                run(tool,'--prepare-source',raw,root/'functions',prepared);modules.append(prepared)
            run('llvm-link-18',*modules,'-o',root/'linked.bc');run('opt-18','-passes=default<O2>',root/'linked.bc','-o',root/'optimized.bc')
            ir=run('llvm-dis-18',root/'optimized.bc','-o','-').stdout.decode()
            functions=[line for line in ir.splitlines() if line.startswith('define internal')]
            self.assertEqual(len(functions),2);self.assertTrue(all('fastcc' not in line for line in functions))
            (root/'main.c').write_text('int first1(int),first2(int);int main(void){return first1(7)!=8||first2(7)!=9;}')
            run('clang-18',root/'optimized.bc',root/'main.c','-o',root/'check');run(root/'check')

    def test_source_entry_pin_keeps_variadic_source_type(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'functions').write_text('private\n')
            (root/'source.c').write_text('#include <stdarg.h>\nstatic int private(int n,...){va_list args;va_start(args,n);int value=va_arg(args,int);va_end(args);return n+value;}int first(int x){return private(x,7);}')
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            run('clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes','-c',root/'source.c','-o',root/'raw.bc')
            run(tool,'--prepare-source',root/'raw.bc',root/'functions',root/'prepared.bc')
            run('opt-18','-passes=default<O2>',root/'prepared.bc','-o',root/'optimized.bc')
            ir=run('llvm-dis-18',root/'optimized.bc','-o','-').stdout.decode()
            line=next(line for line in ir.splitlines() if line.startswith('define internal'))
            self.assertIn('...',line);self.assertNotIn('fastcc',line)
            (root/'main.c').write_text('int first(int);int main(void){return first(2)!=9;}')
            run('clang-18',root/'optimized.bc',root/'main.c','-o',root/'check');run(root/'check')

    def test_retained_c_alias_is_reserved_at_its_original_body(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'functions').write_text('public_alias\n')
            (root/'source.c').write_text('static int private(int x,int revision){return x+revision;}extern typeof(private) public_alias __attribute__((alias("private")));int first(int x){return private(x,1);}')
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            run('clang-18','-O2','-g','-fcf-protection=branch','-emit-llvm','-Xclang','-disable-llvm-passes','-c',root/'source.c','-o',root/'raw.bc')
            run(tool,'--prepare-source',root/'raw.bc',root/'functions',root/'prepared.bc')
            run('opt-18','-passes=default<O2>',root/'prepared.bc','-o',root/'optimized.bc')
            ir=run('llvm-dis-18',root/'optimized.bc','-o','-').stdout.decode();self.assertIn('@public_alias =',ir)
            receipt=json.loads(run(tool,root/'optimized.bc',root/'functions',root/'reserved.bc').stdout)
            self.assertEqual(receipt['prepared'],1);self.assertEqual(receipt['functions'][0]['status'],'prepared')
            (root/'main.c').write_text('int public_alias(int,int),first(int);int main(void){return public_alias(3,7)!=10||first(3)!=4;}')
            run('clang-18',root/'reserved.bc',root/'main.c','-o',root/'check');run(root/'check')

    def test_source_entry_pin_preserves_an_explicit_calling_convention(self):
        tool=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool:self.skipTest('set RT_NATIVE_ENTRY_RESERVER')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'functions').write_text('private\n')
            (root/'source.c').write_text('static __attribute__((preserve_most,noinline)) int private(int x,int revision){return x+revision;}int first(int x){return private(x,7);}')
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            run('clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes','-c',root/'source.c','-o',root/'raw.bc')
            run(tool,'--prepare-source',root/'raw.bc',root/'functions',root/'prepared.bc')
            run('opt-18','-passes=default<O2>',root/'prepared.bc','-o',root/'optimized.bc')
            ir=run('llvm-dis-18',root/'optimized.bc','-o','-').stdout.decode()
            line=next(line for line in ir.splitlines() if line.startswith('define internal'))
            self.assertIn('preserve_mostcc',line);self.assertIn('i32 noundef %1',line)
            (root/'main.c').write_text('int first(int);int main(void){return first(2)!=9;}')
            run('clang-18',root/'optimized.bc',root/'main.c','-o',root/'check');run(root/'check')
    def test_report_includes_secondary_sites_and_keeps_explicit_reservations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            names = root/'names'
            names.write_text('prior\nmissing\n')
            report = root/'report.json.gz'
            report.write_bytes(gzip.compress(json.dumps(dict(refused=[
                dict(function='missing', status='no_entry_trace_site'),
                dict(function='typed', status='emitted_native_contract_argument_0',
                     obligations=['no_entry_trace_site']),
                dict(function='init', status='outside_live_core_text'),
                dict(function='absent', status='native_symbol')])).encode()))
            with patch('runtime.link.source_names.source_manifest', return_value=[]) as intake:
                reservation_sources(names, root, root, report)
                intake.assert_called_once_with(['prior', 'missing', 'typed'], root, root)
                intake.reset_mock()
                reservation_sources(None, root, root, report)
                intake.assert_called_once_with(['missing', 'typed'], root, root)

    def test_merge_once_and_keep_original_tu_order(self):
        # Equal TU-local initcall ordinals must remain separate until Linux's
        # selector has been generated; its source archive cannot be aggregated.
        members = ['/base/a.o', '/base/b.o', '/base/c.o', '/base/d.o']
        replacements = ['/base/a.o=/new/a.o', '/base/c.o=/new/c.o',
                        '/base/d.o=/new/d.o', '/base/version.o=/new/version.o']
        combined, ordered = aggregate_members(members, replacements,
            {'/base/a.o', '/base/c.o'}, '/new/reserved.bc')
        self.assertEqual(combined, ['/new/reserved.bc', '/base/b.o', '/new/d.o'])
        self.assertEqual(ordered, ['/new/a.o', '/base/b.o', '/new/c.o', '/new/d.o'])

    def test_absent_selected_member_refuses(self):
        with self.assertRaises(ValueError):
            aggregate_members(['/base/a.o'], [], {'/base/missing.o'}, '/new/reserved.bc')

    def test_kbuild_source_member(self):
        self.assertEqual(str(source_member({'source_command':'kernel/sched/.fair.o.cmd'})),
                         'kernel/sched/fair.o')
