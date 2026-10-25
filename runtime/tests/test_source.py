"""Observed authority and own-body/complete-load distinctions survive orchestration."""
import json
import os
import tempfile
import unittest
import gzip
import hashlib
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from runtime.link import source

class SourcePipelineTests(unittest.TestCase):
    def test_joined_bodies_reach_native_boundary_and_retry_clears_them(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);unit=root/'input.bc';unit.write_bytes(b'host orchestration only')
            args=SimpleNamespace(work=root/'work',out=root/'out',compiler_tools=root/'tools')
            units=SimpleNamespace(components={2:{'unrelated'}});seen=[]
            def lower(*args):
                seen.append(dict(units.components));return 'types','host-only refusal',None
            wk=SimpleNamespace(NATIVE_UNITS=units,stages=lambda *a:[],lower=lower)
            source.compile_one(wk,args,dict(id=1,function='caller',source=str(unit),
                                            source_component_imports=['provider']))
            source.compile_one(wk,args,dict(id=1,function='caller',source=str(unit)))
            self.assertEqual(seen,[{1:{'provider'},2:{'unrelated'}},{1:set(),2:{'unrelated'}}])

    def test_old_native_recipe_cannot_silently_discard_joined_bodies(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);unit=root/'input.bc';unit.write_bytes(b'host orchestration only')
            args=SimpleNamespace(work=root/'work',out=root/'out',compiler_tools=root/'tools')
            wk=SimpleNamespace(NATIVE_UNITS=SimpleNamespace(),stages=lambda *a:[])
            result=source.compile_one(wk,args,dict(id=1,function='caller',source=str(unit),
                                                  source_component_imports=['provider']))
            self.assertFalse(result['ready']);self.assertEqual(result['stage'],'source-components')

    def test_compile_resume_manifest_is_published_after_all_roots_finish(self):
        for fail_last in [False,True]:
            with self.subTest(fail_last=fail_last),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary);out=root/'out';manifest=root/'manifest.json'
                rows=[dict(id=i,function='member'+str(i),source='input.bc')for i in [1,2]]
                manifest.write_text(json.dumps(rows))
                argv=['source','--manifest',str(manifest),'--work',str(root/'work'),
                      '--out',str(out),'--compiler-tools',str(root/'tools'),
                      '--runtime-tools',str(root/'tools'),'--btf',str(root/'vmlinux'),
                      '--image',str(root/'bzImage'),'--native-set',str(root/'native.def'),
                      '--through','compile']
                def compile(wk,args,row):
                    if fail_last and row['id']==2:raise RuntimeError('observed worker failure')
                    return dict(row,ready=True,stage='ready')
                def completion(futures):
                    yield futures[0]
                    self.assertEqual(len(source.read(out/'compile-progress.json.gz')),1)
                    self.assertFalse((out/'compiled.json.gz').exists())
                    yield futures[1]
                with patch('sys.argv',argv),\
                     patch.object(source,'configure',return_value=SimpleNamespace(NATIVE_UNITS=None)),\
                     patch('runtime.link.source_completion.native_text_tool',return_value=root/'audit'),\
                     patch.object(source,'prepare_sources',side_effect=lambda args,rows:rows),\
                     patch.object(source,'compile_one',side_effect=compile),\
                     patch.object(source,'as_completed',side_effect=completion):
                    if fail_last:
                        with self.assertRaisesRegex(RuntimeError,'observed worker failure'):source.main()
                    else:source.main()
                self.assertEqual((out/'compiled.json.gz').exists(),not fail_last)
                if not fail_last:self.assertEqual(len(source.read(out/'compiled.json.gz')),2)

    def test_source_plugin_symlink_keeps_selected_frontend_siblings(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);toolkit=root/'toolkit';storage=root/'binary-storage'
            toolkit.mkdir();storage.mkdir()
            plugin=storage/'boundaries.so';plugin.write_bytes(b'host packaging control')
            (toolkit/'source-boundaries.so').symlink_to(plugin)
            (toolkit/'source-declarations.so').write_bytes(b'selected declarations')
            (toolkit/'source-context.so').write_bytes(b'selected context')
            manifest=root/'manifest.json';manifest.write_text('[]')
            argv=['source','--manifest',str(manifest),'--source-plugin',
                  str(toolkit/'source-boundaries.so'),'--work',str(root/'work'),
                  '--out',str(root/'out'),'--compiler-tools',str(toolkit),
                  '--runtime-tools',str(toolkit),'--btf',str(root/'vmlinux'),
                  '--image',str(root/'bzImage'),'--native-set',str(root/'native.def'),
                  '--through','compile']
            def intake(args,rows):
                self.assertEqual(args.source_plugin.resolve(),plugin)
                self.assertEqual(args.source_plugin.with_name('source-declarations.so').read_bytes(),
                                 b'selected declarations')
                self.assertEqual(args.source_plugin.with_name('source-context.so').read_bytes(),
                                 b'selected context')
                return rows
            with patch('sys.argv',argv),\
                 patch.object(source,'configure',return_value=SimpleNamespace(NATIVE_UNITS=None)),\
                 patch('runtime.link.source_completion.native_text_tool',return_value=root/'audit'),\
                 patch.object(source,'prepare_sources',side_effect=intake)as prepare:
                source.main()
            self.assertEqual(prepare.call_count,1)

    def test_borrowed_and_compressed_inputs_keep_exact_bytes_without_disk_copies(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);data=b'scoped compiler input\x00'*10000
            plain=root/'input.bc';plain.write_bytes(data)
            compressed=root/'input.bc.gz';compressed.write_bytes(gzip.compress(data))
            for path in [plain,compressed]:
                with source.source_input(path)as(borrowed,digest):
                    self.assertEqual(digest,hashlib.sha256(data).hexdigest())
                    child=subprocess.run([sys.executable,'-c',
                        'import pathlib,sys;sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes())',
                        str(borrowed)],capture_output=True,check=True)
                    self.assertEqual(child.stdout,data)
                    if path==plain:self.assertEqual(borrowed,plain)
                if path==compressed:self.assertFalse(borrowed.exists())
            self.assertEqual({p.name for p in root.iterdir()},{'input.bc','input.bc.gz'})

    def test_codegen_dependency_ir_does_not_become_a_load_offer(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);unit=root/'input.bc';unit.write_bytes(b'orchestration diagnostic')
            args=SimpleNamespace(work=root/'work',out=root/'out',compiler_tools=root/'tools',
                                 source_btf=None,btf=root/'image')
            for index,stage in enumerate(['codegen','types'],1):
                def lower(tools,source_unit,work,logs,planned,completed):
                    (work/'terminal.bc').write_bytes(b'not execution evidence')
                    return stage,'observed failure',None
                wk=SimpleNamespace(stages=lambda *a:[],lower=lower,
                                   final_lowered_unit=lambda work,planned:work/'terminal.bc')
                with patch.object(source,'load_unit')as load:
                    row=source.compile_one(wk,args,dict(id=index,function='f',source=str(unit)))
                load.assert_not_called();self.assertFalse(row['ready'])
                self.assertEqual('native_dependency_ir'in row,stage=='codegen')
                self.assertNotIn('object',row);self.assertNotIn('fields',row)

    def test_erased_native_text_stops_before_load_driver(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);original=root/'original.bc'
            original.write_bytes(b'host orchestration fixture; not execution evidence')
            args=SimpleNamespace(work=root/'work',out=root/'out',compiler_tools=root/'tools',
                runtime_tools=root/'tools',source_btf=None,btf=root/'image',
                native_text_tool=root/'text-audit')
            args.work.mkdir();args.out.mkdir()
            wk=SimpleNamespace(stages=lambda *a:[],lower=lambda *a:('compiled','',root/'object'),
                               final_lowered_unit=lambda *a:root/'terminal.bc')
            commands=[]
            def run(argv,**kwargs):
                commands.append(argv)
                return SimpleNamespace(returncode=1,stdout=b'',
                    stderr=b'constant_source_has_unresolved_native_text_variants\n')
            with patch.object(source.subprocess,'run',side_effect=run):
                row=source.compile_one(wk,args,dict(id=1,function='member',source=str(original)))
            self.assertFalse(row['ready'])
            self.assertEqual(row['stage'],'native-text-variants')
            self.assertEqual(len(commands),1)
            self.assertEqual(commands[0][0],str(args.native_text_tool))
            self.assertFalse((args.work/'compile/1/load').exists())

    def test_named_entry_resume_does_not_reopen_retired_name_or_native_inputs(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);out=root/'out'
            row=dict(id=1,function='member',source='retired.c',ready=True,
                     verdict=dict(admitted=True,load_verification='admitted'))
            for name,data in [('named-source-manifest',[row]),('verified',[row]),('prepared',[])]:
                source.packed(out/(name+'.json.gz'),data)
            argv=['source','--functions-file',str(root/'retired-names.txt'),
                  '--work',str(root/'work'),'--out',str(out),
                  '--compiler-tools',str(root/'retired-tools'),'--runtime-tools',str(root/'tools'),
                  '--btf',str(root/'vmlinux'),'--image',str(root/'bzImage'),
                  '--native-set',str(root/'native.def'),'--from-phase','run','--through','run']
            with patch('sys.argv',argv),\
                 patch.object(source,'configure',side_effect=AssertionError('retired compiler reopened')),\
                 patch('runtime.link.source_names.source_manifest',side_effect=AssertionError('archive reopened')):
                source.main()
            self.assertTrue((out/'runtime-skipped.json.gz').exists())

    def test_entry_phases_resume_without_retired_compile_inputs(self):
        for phase in ['prepare','run']:
            with self.subTest(phase=phase),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary);out=root/'out';manifest=root/'manifest.json'
                row=dict(id=1,function='member',source='retired.bc',ready=True,
                    verdict=dict(admitted=True,load_verification='admitted'))
                manifest.write_text(json.dumps([row]))
                source.packed(out/'verified.json.gz',[row]);source.packed(out/'prepared.json.gz',[])
                argv=['source','--manifest',str(manifest),'--work',str(root/'work'),'--out',str(out),
                    '--compiler-tools',str(root/'retired-tools'),'--runtime-tools',str(root/'tools'),
                    '--btf',str(root/'vmlinux'),'--image',str(root/'bzImage'),
                    '--native-set',str(root/'native.def'),'--native-units',str(root/'retired-catalog.gz'),
                    '--from-phase',phase,'--through',phase]
                with patch('sys.argv',argv),\
                     patch.object(source,'configure',side_effect=AssertionError('compile input reopened')),\
                     patch.object(source,'prepare',return_value=[])as prepare:
                    source.main()
                self.assertEqual(prepare.call_count,int(phase=='prepare'))
                if phase=='run':self.assertTrue((out/'runtime-skipped.json.gz').exists())

    def test_source_intake_records_explicit_scopes_without_discovering_hidden_inputs(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);image=root/'image';tools=root/'tools'
            image.mkdir();(tools/'inputs').mkdir(parents=True)
            args=SimpleNamespace(btf=image/'vmlinux',compiler_tools=tools,
                source_plugin=tools/'source-boundaries.so',source_scopes=None,
                manifest=root/'manifest.json',native_set=root/'native.def',
                work=root/'work',out=root/'out')
            # Profiles beside an image/toolkit do not silently change the
            # source's preemption effects. Only the selected input is consumed.
            profiles=[image/'stock-source-scopes.json',tools/'inputs/stock-source-scopes.json']
            for path in profiles:path.write_text(json.dumps(dict(aliases=[])))
            row=dict(id=1,function='member',source=str(root/'source.c'),
                     source_build=str(root),source_command='source.cmd')
            seen=[]
            def preserve(build,command,output,plugin,run,**kwargs):
                self.assertEqual(kwargs['context_plugin'],tools/'source-context.so'if args.source_scopes else None)
                output.write_bytes(b'host-only source fixture')
                run('preserve-source-calls',['clang','source.c'])
            def command(argv,**kwargs):
                seen.append(kwargs['env'].get('EBPFOS_STOCK_SOURCE_SCOPES'))
                argv=list(map(str,argv))
                if '--out'in argv:
                    out=Path(argv[argv.index('--out')+1]);out.mkdir(exist_ok=True)
                    (out/'functions-0.tsv').write_text('id\tfunction\tnative_entry\n1\tmember\t0\n')
                    (out/'1.bc').write_bytes(b'host-only named fixture')
                return SimpleNamespace(returncode=0,stdout=b'',stderr=b'')
            with patch('tools.componentizer.native_set.compile_original_unit.preserve_source',side_effect=preserve),\
                 patch.object(source.subprocess,'run',side_effect=command),\
                 patch.dict('os.environ',{'EBPFOS_STOCK_SOURCE_SCOPES':'/unrelated/inherited-profile'}):
                result=source.prepare_sources(args,[dict(row)])
                self.assertFalse((args.out/'source-scopes-input.json.gz').exists())
                args.source_scopes=Path(os.path.relpath(profiles[1]))
                result=source.prepare_sources(args,[dict(row)])
            self.assertNotIn('source_error',result[0])
            self.assertEqual(seen,[None,None,str(profiles[1]),str(profiles[1])])
            self.assertEqual(source.read(args.out/'source-scopes-input.json.gz'),dict(aliases=[]))

    def test_component_extraction_uses_source_aware_closure_inventory(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary)
            args=SimpleNamespace(manifest=root/'manifest.json',source_scopes=None,
                source_plugin=root/'source-boundaries.so',native_set=root/'native.def',
                btf=root/'image',compiler_tools=root/'tools',work=root/'work',
                out=root/'out',component_closure=True)
            row=dict(id=99,function='member',source=str(root/'source.c'),
                source_build=str(root),source_command='source.cmd')
            commands=[]
            def preserve(build,command,output,plugin,run,**kwargs):
                output.write_bytes(b'host-only fixture')
            def command(argv,**kwargs):
                argv=list(map(str,argv));commands.append(argv)
                out=Path(argv[argv.index('--out')+1]);out.mkdir(exist_ok=True)
                if '--prepare'in argv:(out/'linked.bc').write_bytes(b'host-only prepared fixture')
                else:
                    ident='7'if '--direct-call-closure'in argv else'1'
                    (out/'functions-0.tsv').write_text('id\tfunction\tnative_entry\n'+ident+'\tmember\t0\n')
                    (out/(ident+'.bc')).write_bytes(b'host-only extracted fixture')
                return SimpleNamespace(returncode=0,stdout=b'',stderr=b'')
            with patch('tools.componentizer.native_set.compile_original_unit.preserve_source',side_effect=preserve),\
                 patch.object(source.subprocess,'run',side_effect=command):
                result=source.prepare_sources(args,[row])
            self.assertNotIn('source_error',result[0])
            self.assertEqual(Path(result[0]['source']),args.work/'frontend/0/component-units/7.bc')
            self.assertEqual(sum('--direct-call-closure'in c for c in commands),2)
            self.assertEqual(sum('--preserve-root-inlining'in c for c in commands),1)
            self.assertEqual(Path(result[0]['source_provider']),args.work/'frontend/0/source-provider-units/7.bc')
            self.assertTrue(result[0]['component_closure'])

    def test_explicit_inline_input_survives_both_pipeline_phases(self):
        with tempfile.TemporaryDirectory()as temporary:
            path=Path(temporary)/'inline.bc';path.write_bytes(b'fixture')
            args=SimpleNamespace(native_inline_ir=path,compiler_tools=Path('/unused'),btf=Path('/unused/vmlinux'))
            self.assertEqual(source.native_inline_input(args),path.resolve())

    def test_retained_compiler_inline_input_is_selected(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);path=root/'inputs/native-inline.bc';path.parent.mkdir();path.write_bytes(b'fixture')
            self.assertEqual(source.native_inline_input(SimpleNamespace(compiler_tools=root,btf=root/'image/vmlinux')),path.resolve())

    def test_missing_inline_input_is_not_invented(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary)
            self.assertIsNone(source.native_inline_input(SimpleNamespace(compiler_tools=root,btf=root/'image/vmlinux')))

    def test_missing_load_records_retry_only_missing_and_do_not_admit(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);work=root/'work';out=root/'out';tools=root/'tools'
            for directory in [work,out,tools]:directory.mkdir()
            for name in ['loader','result-codec']:(tools/name).write_bytes(b'host fixture')
            fields=root/'fields';fields.write_text('function\tbtf_id\toffset\tsize\n')
            rows=[]
            for index in range(3):
                obj=root/str(index);obj.write_bytes(str(index).encode())
                rows.append(dict(id=index,function='f'+str(index),ready=True,object=str(obj),fields=str(fields)))
            calls=[]
            def guest(work,out,indices,label,cpus):
                calls.append((indices,label))
                complete=([1]if len(indices)>1 else[2]if indices==[2]else[])
                return{i:dict(verifier_log='',libbpf_log='')for i in complete}
            def verdict(row,*args):row.update(admitted=True,own_body_verdict='admitted')
            args=SimpleNamespace(work=work,out=out,compiler_tools=tools,memory_mib=4096)
            result=source.verify(SimpleNamespace(guest=guest,apply_verdict=verdict),args,rows)
            self.assertEqual(calls,[([1,2,3],'named-source-list'),([2],'named-source-retry-2'),([3],'named-source-retry-3')])
            self.assertEqual([r['verdict']['admitted']for r in result],[True,True,False])
            self.assertEqual(result[2]['verdict']['own_body_verdict'],'measurement_incomplete')

    def test_identical_objects_with_different_authority_load_separately(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);work=root/'work';out=root/'out';tools=root/'tools'
            for directory in [work,out,tools]:directory.mkdir()
            for name in ['loader','result-codec']:(tools/name).write_bytes(b'host test; not executed')
            obj=root/'object';obj.write_bytes(b'identical host fixture; not an ELF')
            rows=[]
            for index,offset in enumerate([176,512]):
                fields=root/('fields'+str(index));fields.write_text('function\tbtf_id\toffset\tsize\nf\t9\t'+str(offset)+'\t8\n')
                rows.append(dict(id=index,function='f'+str(index),ready=True,object=str(obj),fields=str(fields)))
            calls=[]
            def guest(work,out,indices,label,cpus):
                calls.append(indices)
                return{index:dict(verifier_log='',libbpf_log='')for index in indices}
            def verdict(row,value,verifier,libbpf):
                # A checked global can still have a refused synthetic caller.
                # WK's admitted flag describes the root, even when another
                # subprogram prevents the complete object from loading.
                row.update(own_body_verdict='admitted',admitted=True,load_verification='verifier_failure')
            wk=SimpleNamespace(guest=guest,apply_verdict=verdict)
            args=SimpleNamespace(work=work,out=out,compiler_tools=tools,memory_mib=4096)
            result=source.verify(wk,args,rows)
            self.assertEqual(calls,[[1,2]])
            self.assertEqual([r['load_index']for r in result],[1,2])
            # Own-body admission must not become a common entry offer.
            with patch.object(source,'execute',side_effect=AssertionError('must not prepare a refused load')):
                self.assertEqual(source.prepare(args,result),[])

    def test_original_and_lowered_source_writes_both_reach_admission(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);unit=root/'input.bc';unit.write_bytes(b'host source fixture')
            args=SimpleNamespace(work=root/'work',out=root/'out',compiler_tools=root/'tools',
                                 btf=root/'vmlinux',bpf_cpu='v4',native_text_tool=root/'text-audit')
            def lower(tools,source,work,logs,planned,complete):
                terminal=work/'terminal.bc';terminal.write_bytes(b'host lowered fixture')
                complete('terminal',terminal);return'compiled','',work/'unused.o'
            wk=SimpleNamespace(stages=lambda *a:[('terminal',[], '')],lower=lower,
                               final_lowered_unit=lambda work,planned:work/'terminal.bc')
            commands=[]
            def command(argv,**kwargs):
                argv=list(map(str,argv));commands.append(argv)
                if '--out'in argv:Path(argv[argv.index('--out')+1]).write_bytes(b'host driver fixture')
                if '-o'in argv:Path(argv[argv.index('-o')+1]).write_bytes(b'host object fixture')
                if '--load-table'in argv:
                    output=Path(argv[argv.index('--load-table')+1]);offset=176 if output.name=='original.fields'else 512
                    output.write_text('function\tbtf_id\toffset\tsize\nf\t9\t'+str(offset)+'\t8\n')
                return SimpleNamespace(returncode=0,stdout=b'',stderr=b'')
            with patch.object(source.subprocess,'run',side_effect=command):
                row=source.compile_one(wk,args,dict(id=1,function='f',source=str(unit)))
            self.assertTrue(row['ready'])
            self.assertEqual(set(Path(row['fields']).read_text().splitlines()[1:]),{'f\t9\t176\t8','f\t9\t512\t8'})
            self.assertTrue(any('--published-contracts'in c for c in commands))

if __name__=='__main__':unittest.main()
