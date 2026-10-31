#!/usr/bin/env python3
"""Batch binding and overlay diagnostics; host runs do not claim admission."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
BUILD = Path(os.environ.get('ASM_FILE_BATCH_BUILD', '.build/p-asm-batch')).resolve()


class AssemblyBatch(unittest.TestCase):
    def test_declared_native_entries_keep_their_declaration(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                HERE/'fixtures/asm_files.S','-o',work/'fixture.o'],check=True,capture_output=True)
            (work/'features.tsv').write_text('7 0\n')
            (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(
                function='sum_loop',size=1,source_candidates=[dict(
                object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])])))
            for mode in ('imported','unmarked','wrong-name','wrong-section','malformed','defined'):
                marked=mode!='unmarked'
                section='.text' if mode=='wrong-section' else '.ksyms'
                entry='!{!"sum_loop", !"other", i32 7, i32 8}' if mode=='wrong-name' else \
                    '!{!"sum_loop"}' if mode=='malformed' else \
                    '!{!"sum_loop", !"sum_loop", i32 7, i32 8}'
                metadata=' !ebpfos.native.entry !0' if marked else ''
                declaration=f'declare{metadata} i64 @sum_loop(i64) section "{section}"\n'
                if mode=='defined':
                    declaration=f'define i64 @sum_loop(i64 %n) section "{section}"{metadata} {{ ret i64 %n }}\n'
                source='target triple = "x86_64-pc-linux-gnu"\n'+declaration+'''
@callbacks=global ptr @sum_loop
define i64 @caller(i64 %n) {
 %r=call i64 @sum_loop(i64 %n)
 ret i64 %r
}
'''+('!0='+entry+'\n' if marked else '')
                (work/'input.ll').write_text(source)
                subprocess.run(['opt-18','-load-pass-plugin',BUILD/'batch.so',
                    '-passes=ebpfos-asm-file-batch,verify',work/'input.ll','-S','-o',work/'output.ll'],
                    check=True,capture_output=True,env=dict(os.environ,
                    EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),
                    EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'),EBPFOS_ASM_FILES_IMAGE='none',
                    EBPFOS_ASM_FILES_REPORT=str(work/'report.json')))
                report=json.loads((work/'report.json').read_text());row=report['functions'][0]
                self.assertEqual(row['lifted'],mode not in ('imported','defined'),(mode,row))
                ir=(work/'output.ll').read_text()
                self.assertIn('@callbacks = global ptr @sum_loop',ir)
                self.assertIn('call i64 @sum_loop(i64 %n)',ir)
                if mode=='imported':
                    self.assertIn('declare !ebpfos.native.entry !0 i64 @sum_loop(i64) section ".ksyms"',ir)
                    self.assertEqual(row['status'],'declared native entry')
                    before=subprocess.check_output(['opt-18',work/'input.ll','-S','-o','-'],text=True)
                    self.assertEqual(ir,before)
                if mode=='defined':
                    self.assertEqual(row['status'],'existing IR body')
                    self.assertIn('ret i64 %n',ir)

    def test_source_call_ranges_qualify_phase_frame_variants_only(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            fixture=HERE/'fixtures/asm_phase_frames.S'
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                fixture,'-o',work/'fixture.o'],check=True,capture_output=True)
            (work/'features.tsv').write_text('7 0\n')
            (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(
                function='phase_frame_state',size=1,source_candidates=[dict(
                object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])])))
            source="""target triple = "x86_64-pc-linux-gnu"
declare i64 @phase_frame_state(i64,i64)
define i64 @bounded(i64 %a,i64 %b) {
 %masked=and i64 %a,127
 %count=add i64 %masked,64
 %r=call i64 @phase_frame_state(i64 %count,i64 %b)
 ret i64 %r
}
define i64 @same(i64 %a,i64 %b) {
 %masked=and i64 %a,127
 %count=add i64 %masked,64
 %r=call i64 @phase_frame_state(i64 %count,i64 %b)
 ret i64 %r
}
define i64 @unbounded(i64 %a,i64 %b) {
 %r=call i64 @phase_frame_state(i64 %a,i64 %b)
 ret i64 %r
}
@escaped=global ptr @phase_frame_state
"""
            # Invalid entry ranges and a changed padding-mode path must never
            # borrow the valid caller's bounds or another phase's counter.
            for mode in ('valid','overrun','changed-phase','stale-iteration'):
                text=fixture.read_text()
                if mode=='overrun':text=text.replace('56(%rsp,%rax)','80(%rsp,%rax)')
                if mode=='changed-phase':text=text.replace('.Lpad:\n addq $64,%rdi\n movl $2,%edx',
                    '.Lpad:\n addq $256,%rdi\n movl $0,%edx')
                if mode=='stale-iteration':text=text.replace('movq $0,%rdi\n movl $1,%edx',
                    'movq $-1,%rdi\n movl $0,%edx')
                (work/'fixture.S').write_text(text)
                subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                    work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
                (work/'input.ll').write_text(source)
                subprocess.run(['opt-18','-load-pass-plugin',BUILD/'batch.so',
                    '-passes=ebpfos-asm-file-batch,verify',work/'input.ll','-S','-o',work/'prepared.ll'],
                    check=True,capture_output=True,env=dict(os.environ,
                    EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),
                    EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'),EBPFOS_ASM_FILES_IMAGE='none',
                    EBPFOS_ASM_FILES_REPORT=str(work/'report.json')))
                report=json.loads((work/'report.json').read_text());row=report['functions'][0]
                self.assertFalse(row['lifted'],(mode,row))
                self.assertEqual(report['caller_variants'],int(mode=='valid'),(mode,row))
                ir=(work/'prepared.ll').read_text()
                self.assertIn('call i64 @phase_frame_state(i64 %a',ir)
                self.assertIn('@escaped = global ptr @phase_frame_state',ir)
                if mode=='valid':
                    self.assertEqual(row['rebound_c_call_sites'],2)
                    self.assertEqual(row['caller_variants'][0]['argument_ranges'],
                        [dict(argument=0,range='[64,192)')])
                    self.assertEqual(ir.count('call i64 @__ebpfos_asm_call_phase_frame_state'),2)

    def test_relocatable_constant_contents_and_complete_accesses(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\n'
                'declare i64 @word(i64)\ndeclare ptr @address()\n')
            (work/'features.tsv').write_text('7 0\n')
            for mode in ('readonly','store','nobits','crossing','relocated'):
                kind='nobits' if mode=='nobits' else 'progbits'
                value='.zero 8' if mode=='nobits' else '.quad word' if mode=='relocated' else '.quad 0xfedcba9876543210'
                offset='+4' if mode=='crossing' else ''
                instruction='movq %rdi,table(%rip)\nmovq %rdi,%rax' if mode=='store' else f'movq table{offset}(%rip),%rax'
                (work/'fixture.S').write_text(f''' .section .literal,"a",@{kind}
table: {value}
.text
.globl word
.type word,@function
word: {instruction}
xorq %rdi,%rax
retq
.size word,.-word
.globl address
.type address,@function
address: leaq table+8(%rip),%rax
retq
.size address,.-address
''')
                subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                    work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
                (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(function=name,size=1,
                    source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])
                    for name in ('word','address')])))
                subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv','none',
                    work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
                rows={r['function']:r for r in json.loads((work/'report.json').read_text())['functions']}
                self.assertEqual(rows['word']['lifted'],mode=='readonly',(mode,rows))
                if mode=='crossing':self.assertIn('constant access',rows['word']['failure'])
                if mode=='nobits':self.assertIn('file-backed',rows['word']['failure'])
                if mode=='store':self.assertIn('write to ELF constant',rows['word']['failure'])
                if mode in ('readonly','crossing'):
                    self.assertTrue(rows['address']['lifted'],rows)
                    subprocess.run(['llvm-dis-18',work/'overlay.bc','-o',work/'output.ll'],check=True,capture_output=True)
                    self.assertEqual((work/'output.ll').read_text().count('private constant [8 x i8]'),1)

    def test_stripped_image_exact_linked_entries_and_tail_prototypes(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            (work/'features.tsv').write_text('7 0\n')
            template=''' .text
.globl entry
.type entry,@function
entry: endbr64
jmp hiddenOFFSET
.size entry,.-entry
.globl hidden
.type hidden,@function
hidden: leaq 19(%rdi),%rax
retq
.size hidden,.-hidden
.section .text.calls,"ax"
.globl calling
.type calling,@function
calling: pushq %rbp
call known
popq %rbp
retq
.size calling,.-calling
.globl known
.type known,@function
known: leaq 23(%rdi),%rax
retq
.size known,.-known
.section .rodata,"a"
.globl data_entry
.type data_entry,@object
data_entry: .quad 0
.size data_entry,.-data_entry
'''
            source='''target triple = "x86_64-pc-linux-gnu"
declare i64 @entry(i64)
declare i64 @calling(i64)
define i64 @known(i64 %v) { %r=add i64 %v,23
ret i64 %r }
'''
            (work/'input.ll').write_text(source)
            for mode in ('exact','interior','missing-map','oversized','alias','data','unknown'):
                (work/'fixture.S').write_text(template.replace('hiddenOFFSET',
                    'hidden+1' if mode=='interior' else 'data_entry' if mode=='data' else 'hidden'))
                subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                    work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
                subprocess.run(['ld.lld-18','-e','entry',work/'fixture.o','-o',work/'image.elf'],
                    check=True,capture_output=True)
                symbols={}
                for line in subprocess.check_output(['llvm-nm-18','-S','--defined-only',work/'image.elf'],text=True).splitlines():
                    fields=line.split()
                    if len(fields)==4:
                        symbols[fields[3]]=(int(fields[0],16),int(fields[1],16))
                subprocess.run(['llvm-strip-18','--strip-all',work/'image.elf'],check=True,capture_output=True)
                names=['entry','calling']+([] if mode=='unknown' else ['hidden'])
                rows=[dict(function=name,address=f'{symbols[name][0]:x}',size=symbols[name][1],
                    source_candidates=[]) for name in names]
                maps=dict(symbols)
                if mode=='oversized':maps['hidden']=(symbols['hidden'][0],1<<30)
                if mode=='alias':
                    maps['duplicate']=symbols['hidden']
                    rows.append(dict(function='duplicate',address=f'{symbols["hidden"][0]:x}',size=symbols['hidden'][1],source_candidates=[]))
                if mode=='data':
                    rows.append(dict(function='data_entry',address=f'{symbols["data_entry"][0]:x}',size=8,source_candidates=[]))
                (work/'linker.map').write_text(''.join(f'{address:x} {address:x} {size:x} 1 {name}\n'
                    for name,(address,size) in maps.items()))
                catalog=dict(functions=rows)
                if mode!='missing-map':catalog['linker_map']=str(work/'linker.map')
                (work/'catalog.json').write_text(json.dumps(catalog))
                subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv',
                    work/'image.elf',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
                report={r['function']:r for r in json.loads((work/'report.json').read_text())['functions']}
                self.assertEqual(report['entry']['lifted'],mode=='exact',(mode,report))
                self.assertEqual(report['calling']['lifted'],mode!='missing-map',(mode,report))
                if 'hidden' in report:self.assertEqual(report['hidden']['lifted'],mode=='exact',(mode,report))
                if mode=='exact':
                    subprocess.run(['llvm-dis-18',work/'overlay.bc','-o',work/'output.ll'],check=True,capture_output=True)
                    ir=(work/'output.ll').read_text()
                    self.assertIn('define i64 @hidden(i64',ir)
                    self.assertIn('call i64 @hidden(',ir)
                    self.assertIn('call i64 @known(',ir)

    def test_constant_operands_select_calls_without_register_arguments(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            assembly=''.join(f'''
.text
.globl selected_leaf_{i}
.type selected_leaf_{i},@function
selected_leaf_{i}: leaq {i*17}(%rdi,%rdi,2),%rax
retq
.size selected_leaf_{i},.-selected_leaf_{i}
''' for i in (1,2))
            (work/'fixture.S').write_text(assembly)
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
            (work/'features.tsv').write_text('7 0\n')
            (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(function=f'selected_leaf_{i}',
                size=1,source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])
                for i in (1,2)])))
            source='target triple = "x86_64-pc-linux-gnu"\n'+''.join(f'''
define i64 @caller{i}(i64 %v) {{
 %r=call i64 asm sideeffect "call selected_leaf_${{2:c}}", "={{ax}},{{di}},i,~{{flags}}"(i64 %v,i32 {i})
 ret i64 %r
}}
''' for i in (1,2))
            def run(text):
                (work/'input.ll').write_text(text)
                subprocess.run(['opt-18','-load-pass-plugin',BUILD/'batch.so',
                    '-passes=ebpfos-asm-file-batch,verify',work/'input.ll','-S','-o',work/'prepared.ll'],
                    check=True,capture_output=True,env=dict(os.environ,
                    EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'),
                    EBPFOS_ASM_FILES_IMAGE='none',EBPFOS_ASM_FILES_REPORT=str(work/'report.json')))
                return json.loads((work/'report.json').read_text()),(work/'prepared.ll').read_text()
            report,ir=run(source)
            self.assertEqual(report['lifted'],2,report)
            self.assertNotIn('asm sideeffect',ir)
            for i in (1,2):
                self.assertIn(f'call i64 @__ebpfos_asm_view_selected_leaf_{i}(i64 %v)',ir)
                self.assertIn(f'define i64 @selected_leaf_{i}(i64',ir)
            # Invalid immediate constraints and symbol-interior CALLs are
            # not register-ABI evidence. Ancillary sections are retained.
            for text in (source.replace('i32 1','i32 %missing').replace('i64 %v)', 'i64 %v,i32 %missing)'),
                         source.replace(',i,', ',K,').replace('i32 1','i32 256'),
                         source.replace('${2:c}', '${2:c}+1')):
                report,ir=run(text)
                self.assertIn('asm sideeffect',ir)
            text=source.replace('call selected_leaf_${2:c}',
                'call selected_leaf_${2:c}\\0A.pushsection __ex_table,\\22a\\22\\0A.long 0,0,3\\0A.popsection')
            report,ir=run(text)
            self.assertEqual(report['lifted'],0,report)
            self.assertIn('__ex_table',ir)

    def test_missing_module_object_uses_original_module_assembly(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            source='target triple = "x86_64-pc-linux-gnu"\n'
            assembly=".text\n.globl original\n.type original,@function\noriginal: leaq 7(%rdi),%rax\nretq\n.size original,.-original\n"
            for line in assembly.splitlines():
                source+='module asm "'+line+'"\n'
            source+='declare i64 @original(i64)\n'
            (work/'input.ll').write_text(source)
            (work/'features.tsv').write_text('7 0\n')
            (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(function='original',size=1,
                source_candidates=[dict(object=str(work/'deleted.o'),nonrelocated_bytes_match=True)])])))
            def run(text):
                (work/'input.ll').write_text(text)
                subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv',
                    'none',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
                return json.loads((work/'report.json').read_text())['functions'][0]
            row=run(source)
            self.assertTrue(row['lifted'],row)
            self.assertEqual(row['object'],'LLVM module assembly')
            subprocess.run(['llvm-dis-18',work/'overlay.bc','-o',work/'output.ll'],check=True,capture_output=True)
            self.assertIn('add i64',(work/'output.ll').read_text())
            # A declaration or unrelated label supplies no missing body.
            for text in ('target triple = "x86_64-pc-linux-gnu"\ndeclare i64 @original(i64)\n',
                         source.replace('module asm "','; module asm "')):
                row=run(text)
                self.assertFalse(row['lifted'],row)
                self.assertIn('No such file',row['failure'])
            # A corrupt existing object remains a compiler failure.
            (work/'deleted.o').write_bytes(b'not an ELF object')
            row=run(source)
            self.assertFalse(row['lifted'],row)

    def test_computational_opcode_helper_is_defined_in_overlay(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                HERE/'fixtures/asm_sha256_state.S','-o',work/'fixture.o'],check=True,capture_output=True)
            (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\n'
                'declare i32 @sha256_state(ptr,ptr,ptr,ptr,i32,i32)\n')
            (work/'features.tsv').write_text('7 0\n')
            (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(function='sha256_state',
                size=1,source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])])))
            subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv',
                'none',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
            report=json.loads((work/'report.json').read_text())
            self.assertEqual(report['lifted'],1,report)
            self.assertEqual(len(report['auxiliary_definitions']),1,report)
            # Verify the serialized overlay, not just the in-memory module:
            # calls must retain the compiled opcode body and private linkage.
            subprocess.run(['opt-18','-passes=verify','-S',work/'overlay.bc','-o',work/'overlay.ll'],
                check=True,capture_output=True)
            ir=(work/'overlay.ll').read_text();helper=report['auxiliary_definitions'][0]
            self.assertIn('define private void @'+helper+'(ptr',ir)
            self.assertIn('call void @'+helper+'(ptr',ir)
            self.assertNotIn('declare void @'+helper,ir)

    def test_original_entry_tail_jump_binds_abi_after_alternative_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            template=''' .text
.globl entry
.type entry,@function
entry: endbr64
PREFIX
old: jmp hidden
old_end:
movq %rdi,%rax
retq
.size entry,.-entry
.globl hidden
.type hidden,@function
hidden: subq $16,%rsp
movq %rbx,(%rsp)
movq %r12,8(%rsp)
xorl %ebx,%ebx
xorl %r12d,%r12d
movq %rdi,%rax
movq (%rsp),%rbx
movq 8(%rsp),%r12
addq $16,%rsp
retq
.size hidden,.-hidden
.pushsection .altinstructions,"a",@progbits
.long old-.
.long replacement-.
.long 7
.byte old_end-old
.byte 0
.popsection
.pushsection .altinstr_replacement,"ax",@progbits
replacement:
.popsection
'''
            (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\ndeclare ptr @entry(ptr)\n')
            (work/'features.tsv').write_text('7 1\n')
            for prefix in ('nop','addq $1,%rdi'):
                (work/'fixture.S').write_text(template.replace('PREFIX',prefix))
                subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
                (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(function=name,size=1,
                    source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)]) for name in ('hidden','entry')])))
                subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv','none',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
                rows={r['function']:r for r in json.loads((work/'report.json').read_text())['functions']}
                self.assertTrue(rows['entry']['lifted'],rows)
                self.assertEqual(rows['hidden']['lifted'],prefix=='nop',rows)
                if prefix=='nop':
                    subprocess.run(['llvm-dis-18',work/'overlay.bc','-o',work/'output.ll'],check=True,capture_output=True)
                    self.assertIn('define ptr @hidden(ptr',(work/'output.ll').read_text())
                    self.assertNotIn('call ptr @hidden',(work/'output.ll').read_text())
            # Conflicting observed C signatures do not choose the first
            # caller's convention. Discover all original entry jumps first.
            (work/'fixture.S').write_text(template.replace('PREFIX','nop')+'''
.globl other
.type other,@function
other: jmp hidden
.size other,.-other
''')
            (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\ndeclare ptr @entry(ptr)\ndeclare void @other(ptr)\n')
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
            subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv','none',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
            rows={r['function']:r for r in json.loads((work/'report.json').read_text())['functions']}
            self.assertFalse(rows['hidden']['lifted'],rows)
            self.assertIn('incompatible observed prototypes',rows['hidden']['failure'])
            # The post-frame dead-code pass must retain an incoming register
            # that reaches the result, even after a balanced save/restore.
            (work/'fixture.S').write_text(template.replace('PREFIX','nop').replace('addq $16,%rsp\nretq','addq $16,%rsp\nmovq %r12,%rax\nretq'))
            (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\ndeclare ptr @entry(ptr)\n')
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
            subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv','none',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
            rows={r['function']:r for r in json.loads((work/'report.json').read_text())['functions']}
            self.assertFalse(rows['hidden']['lifted'],rows)
            self.assertIn('incoming state',rows['hidden']['failure'])


    def test_memory_intrinsics_recover_runtime_prototypes_without_replacing_bodies(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            (work/'fixture.S').write_text('''.text
.globl memset
.type memset,@function
memset: movq %rdi,%rax
jmp fill_alternative
.size memset,.-memset
.globl fill_alternative
.type fill_alternative,@function
fill_alternative: movb %sil,(%rdi)
movq %rdi,%rax
retq
.size fill_alternative,.-fill_alternative
.globl memmove
.type memmove,@function
memmove: movb (%rsi),%cl
movb %cl,(%rdi)
movq %rdi,%rax
retq
.size memmove,.-memmove
''')
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
            rows=[dict(function=name,size=1,source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])
                  for name in ('memset','memmove','fill_alternative')]
            (work/'catalog.json').write_text(json.dumps(dict(functions=rows)))
            (work/'features.tsv').write_text('7 0\n')
            source='''target triple = "x86_64-pc-linux-gnu"
target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
declare void @llvm.memmove.p0.p0.i64(ptr,ptr,i64,i1 immarg)
declare void @llvm.memset.p0.i64(ptr,i8,i64,i1 immarg)
define void @source(ptr %d,ptr %s,i64 %n) {
call void @llvm.memmove.p0.p0.i64(ptr %d,ptr %s,i64 %n,i1 false)
call void @llvm.memset.p0.i64(ptr %d,i8 7,i64 %n,i1 false)
ret void
}
'''
            def run(text):
                (work/'input.ll').write_text(text)
                subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv','none',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
                return {r['function']:r for r in json.loads((work/'report.json').read_text())['functions']}
            report=run(source)
            self.assertTrue(all(r['lifted'] for r in report.values()),report)
            self.assertIn('memory intrinsic',report['memset']['abi_source'])
            subprocess.run(['llvm-dis-18',work/'overlay.bc','-o',work/'output.ll'],check=True,capture_output=True)
            ir=(work/'output.ll').read_text()
            self.assertIn('define ptr @memset(ptr',ir)
            self.assertIn('i32 %arg1, i64 %arg2)',ir)
            self.assertIn('load i8',ir);self.assertIn('store i8',ir)
            # No intrinsic, foreign target ABI, and occupied non-function
            # names cannot supply an absent source convention.
            for control in (source.split('define void @source',1)[0],
                            source.replace('x86_64-pc-linux-gnu','x86_64-pc-windows-msvc'),
                            source+'@memset = global i8 0\n@memmove = global i8 0\n'):
                report=run(control)
                self.assertFalse(report['memset']['lifted'],report)
                self.assertFalse(report['memmove']['lifted'],report)
            # An existing incompatible declaration remains the source ABI;
            # the rule does not silently replace it with a library prototype.
            report=run(source+'declare fastcc ptr @memset(ptr,i32,i64)\n')
            self.assertFalse(report['memset']['lifted'],report)
            self.assertIn('unsupported declared ABI',report['memset']['failure'])

    def test_call_contexts_are_bound_individually_and_balanced_stack_is_projected(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            assembly=(HERE/'fixtures/asm_calls.S').read_text()+'''
.text
.globl call_effect
.type call_effect,@function
call_effect: retq
.size call_effect,.-call_effect
.globl call_scalar64
call_scalar64: retq
.globl call_scalar32
call_scalar32: retq
.globl call_scalar_pointer
call_scalar_pointer: retq
'''
            (work/'fixture.S').write_text(assembly)
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
            subprocess.run(['ld.lld-18',work/'fixture.o','-e','saved_stack_call','-o',work/'native.elf','-Map='+str(work/'linker.map')],check=True,capture_output=True)
            functions=[]
            for name,set_df,escape in [('clear',False,False),('set',True,False),('escaped',False,True)]:
                before='call void asm sideeffect "std", "~{dirflag},~{flags}"()\n' if set_df else ''
                escaped='store i64 %sp,ptr @observation\n' if escape else ''
                after='call void asm sideeffect "cld", "~{dirflag},~{flags}"()\n' if set_df else ''
                functions.append(f'''define void @{name}() {{
{before}%sp = call i64 @llvm.read_register.i64(metadata !0)
{escaped}%out = call i64 asm sideeffect "call saved_stack_call", "={{rsp}},0,~{{memory}},~{{dirflag}},~{{flags}}"(i64 %sp)
call void @llvm.write_register.i64(metadata !0,i64 %out)
{after}ret void
}}
''')
            (work/'input.ll').write_text('''target triple = "x86_64-pc-linux-gnu"
@observation = global i64 0
define void @call_effect() {ret void}
declare i64 @llvm.read_register.i64(metadata)
declare void @llvm.write_register.i64(metadata,i64)
!0 = !{!"rsp"}
'''+''.join(functions))
            row=dict(function='saved_stack_call',size=1,source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])
            (work/'catalog.json').write_text(json.dumps(dict(functions=[row],linker_map=str(work/'linker.map'))))
            (work/'features.tsv').write_text('7 0\n')
            subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv',work/'native.elf',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
            outcome=json.loads((work/'report.json').read_text())['functions'][0]
            self.assertTrue(outcome['lifted'],outcome)
            self.assertEqual(outcome['failure'],'')
            self.assertEqual(outcome['rebound_single_call_sites'],2)
            self.assertEqual(outcome['unresolved_inline_call_sites'],1)
            env=dict(os.environ,EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),
                EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'),EBPFOS_ASM_FILES_IMAGE=str(work/'native.elf'),
                EBPFOS_ASM_FILES_REPORT=str(work/'pass.json'))
            subprocess.run(['opt-18','-load-pass-plugin='+str(BUILD/'batch.so'),'-passes=ebpfos-asm-file-batch,verify',
                '-S',work/'input.ll','-o',work/'output.ll'],env=env,check=True,capture_output=True)
            ir=(work/'output.ll').read_text()
            clear=ir.split('define void @clear()',1)[1].split('}',1)[0]
            self.assertIn('call void @__ebpfos_asm_view_saved_stack_call()',clear)
            self.assertNotIn('read_register',clear);self.assertNotIn('write_register',clear)
            self.assertEqual(ir.count('asm sideeffect "call saved_stack_call"'),1)
            escaped=ir.split('define void @escaped()',1)[1].split('}',1)[0]
            self.assertIn('read_register',escaped);self.assertIn('write_register',escaped)

    def test_stack_byval_argument_is_not_a_c_register_slot(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\ndeclare i32 @whole(ptr byval(i64),i32)\n')
            (work/'fixture.S').write_text('.text\n.globl whole\n.type whole,@function\nwhole: movl %esi,%eax\nretq\n.size whole,.-whole\n')
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
            (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(function='whole',size=1,
                source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])])))
            (work/'features.tsv').write_text('7 0\n')
            subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv','none',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
            outcome=json.loads((work/'report.json').read_text())['functions'][0]
            self.assertFalse(outcome['lifted'],outcome)
            self.assertEqual(outcome['abi_failure'],'unsupported declared ABI')

    def test_c_call_context_variants_preserve_unknown_callers(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            source='''target triple = "x86_64-pc-linux-gnu"
declare i64 @whole(i64,i64,i32)
define i64 @known(i64 %a,i64 %b,i32 %count) {
 %r=call i64 @whole(i64 %a,i64 %b,i32 %count)
 ret i64 %r
}
define i64 @unknown(i64 %a,i64 %b,i32 %count) {
 %r=tail call i64 @whole(i64 %a,i64 %b,i32 %count)
 ret i64 %r
}
'''
            template='''.text
.globl whole
.type whole,@function
whole: movq %rdx,%rax
addq %rdi,%rax
xorq %rsi,%rax
retq
.size whole,.-whole
.globl known
.type known,@function
known: PREFIX
call whole
retq
.size known,.-known
.globl unknown
.type unknown,@function
unknown: jmp whole
.size unknown,.-unknown
'''
            (work/'features.tsv').write_text('7 0\n')
            for prefix,success in [('movl %edx,%edx',True),
                                   ('bswapl %edx',True),('imull $7,%edx,%edx',True),
                                   ('notl %edx',True),('negl %edx',True),
                                   ('incl %edx',True),('decl %edx',True),
                                   ('stc; adcl $-1,%edx',True),('stc; sbbl $-1,%edx',True),
                                   ('bswapq %rdx',False),('imulq $7,%rdx,%rdx',False),
                                   ('notw %dx',False),('negw %dx',False),
                                   ('incw %dx',False),('decw %dx',False),
                                   ('stc; adcw $-1,%dx',False),('stc; sbbw $-1,%dx',False),
                                   ('movabsq $0x100000000,%rdx',False),
                                   ('movw %dx,%dx',False),('nop',False),
                                   ('movl %edx,%edx; call whole; movabsq $0x100000000,%rdx',False)]:
                with self.subTest(prefix=prefix):
                    (work/'input.ll').write_text(source)
                    (work/'fixture.S').write_text(template.replace('PREFIX',prefix))
                    subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
                    subprocess.run(['ld.lld-18',work/'fixture.o','-e','known','-o',work/'native.elf','-Map='+str(work/'linker.map')],check=True,capture_output=True)
                    (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(function='whole',size=1,
                        source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])],linker_map=str(work/'linker.map'))))
                    subprocess.run(['opt-18','-load-pass-plugin',BUILD/'batch.so',
                        '-passes=ebpfos-asm-file-batch,verify',work/'input.ll','-S','-o',work/'prepared.ll'],
                        check=True,capture_output=True,env=dict(os.environ,EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),
                        EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'),EBPFOS_ASM_FILES_IMAGE=str(work/'native.elf'),
                        EBPFOS_ASM_FILES_REPORT=str(work/'report.json')))
                    report=json.loads((work/'report.json').read_text());outcome=report['functions'][0]
                    self.assertFalse(outcome['lifted'],outcome)
                    self.assertEqual(report['lifted'],0,report)
                    self.assertEqual(report['caller_variants'],int(success),report)
                    ir=(work/'prepared.ll').read_text()
                    self.assertIn('tail call i64 @whole',ir)
                    if success:
                        self.assertEqual(outcome['caller_variants'][0]['zero_high_inputs'],[2])
                        self.assertEqual(outcome['rebound_c_call_sites'],1)
                        self.assertIn('call i64 @__ebpfos_asm_call_whole_zh_2',ir)
                        self.assertIn('zext i32 %arg2 to i64',ir)
                    else:self.assertNotIn('__ebpfos_asm_call_whole',ir)

    def test_c_abi_upper_halves_follow_native_tail_callers(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            source='''target triple = "x86_64-pc-linux-gnu"
declare i64 @whole(i64,i64,i32)
define i64 @forward(i64 %a,i64 %b,i32 %count) {
 %r=tail call i64 @whole(i64 %a,i64 %b,i32 %count)
 ret i64 %r
}
define i64 @seed(i64 %a,i64 %b,i32 %count) {
 %r=call i64 @forward(i64 %a,i64 %b,i32 %count)
 ret i64 %r
}
'''
            template=''' .text
.globl whole
.type whole,@function
whole: movq %rdx,%rax
addq %rdi,%rax
xorq %rsi,%rax
retq
.size whole,.-whole
.globl forward
.type forward,@function
forward: jmp whole
.size forward,.-forward
.globl seed
.type seed,@function
seed: PREFIX
call forward
retq
.size seed,.-seed
EXTRA
'''
            (work/'features.tsv').write_text('7 0\n')
            cases=[('defined','movl %edx,%edx','',source,True),
                   ('wide','movabsq $0x100000000,%rdx','',source,False),
                   ('partial','movw %dx,%dx','',source,False),
                   ('unknown-entry','nop','',source,False),
                   ('escape','movl %edx,%edx','',source+'@escape=global ptr @forward\n',False),
                   ('unseen-native-caller','movl %edx,%edx',
                    '.globl unseen\n.type unseen,@function\nunseen: jmp forward\n.size unseen,.-unseen',source,False),
                   ('incomplete-native-code','movl %edx,%edx',
                    '.globl incomplete\n.type incomplete,@function\nincomplete: .byte 0x0f\n.size incomplete,.-incomplete',source,False),
                   ('native-data-address','movl %edx,%edx',
                    '.data\n.quad forward',source,False),
                   ('native-code-address','movl %edx,%edx',
                    '.globl escape_native\n.type escape_native,@function\nescape_native: leaq forward(%rip),%rax\nretq\n.size escape_native,.-escape_native',source,False),
                   ('native-immediate-address','movl %edx,%edx',
                    '.globl escape_native\n.type escape_native,@function\nescape_native: movabsq $forward,%rax\nretq\n.size escape_native,.-escape_native',source,False),
                   ('noncode-data','movl %edx,%edx',
                    '.data\n.globl noncode\n.type noncode,@object\nnoncode: .byte 0x0f\n.size noncode,.-noncode',source,True)]
            for name,prefix,extra,text,success in cases:
                with self.subTest(case=name):
                    (work/'input.ll').write_text(text)
                    (work/'fixture.S').write_text(template.replace('PREFIX',prefix).replace('EXTRA',extra))
                    subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
                    subprocess.run(['ld.lld-18',work/'fixture.o','-e','seed','-o',work/'native.elf','-Map='+str(work/'linker.map')],check=True,capture_output=True)
                    row=dict(function='whole',size=1,source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])
                    (work/'catalog.json').write_text(json.dumps(dict(functions=[row],linker_map=str(work/'linker.map'))))
                    subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv',work/'native.elf',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
                    outcome=json.loads((work/'report.json').read_text())['functions'][0]
                    self.assertEqual(outcome['lifted'],success,outcome)
                    if success:self.assertEqual(outcome['native_caller_zero_high_inputs'],[2])
                    else:self.assertIn('incoming state',outcome['failure'])

    def test_native_callers_prove_narrow_register_high_halves(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            cases={
                'defined':'movl %edi,%eax',
                'partial_after_defined':'movl %edi,%eax\nmovw %di,%ax',
                'partial_only':'movw %di,%ax',
                'wide_overwrite':'movl %edi,%eax\nmovabsq $0x100000000,%rax',
                'call_clobber':'movl %edi,%eax\ncall other',
                'branch_bypass':'testq %rsi,%rsi\njz .Lcall_branch_bypass\nmovl %edi,%eax',
                'loop_preserved':'movl %edi,%eax\nmovl $2,%ecx\n.Lagain_preserved: call keep\ndecq %rcx\njnz .Lagain_preserved',
                'loop_clobbered':'movl %edi,%eax\nmovl $2,%ecx\n.Lagain_clobbered: call helper\ndecq %rcx\njnz .Lagain_clobbered',
                'patched_jump':'1: .byte 0x0f,0x1f,0x44,0,0\nmovl %edi,%eax',
                'fault_edge':'1: movl (%rdi),%eax',
                'replacement_overwrite':'1: movl %edi,%eax\n.skip 10-(.-1b),0x90',
            }
            assembly=['.text\n.globl helper\n.type helper,@function\nhelper: addq $1,%rax\nretq\n.size helper,.-helper\n',
                '.globl keep\n.type keep,@function\nkeep: retq\n.size keep,.-keep\n',
                '.globl other\n.type other,@function\nother: movabsq $0x100000000,%rax\nretq\n.size other,.-other\n']
            for name,body in cases.items():
                target='keep' if name=='loop_preserved' else 'helper'
                assembly.append(f'.globl {name}\n.type {name},@function\n{name}:\n{body}\n.Lcall_{name}: call {target}\nretq\n.size {name},.-{name}\n')
                if name=='patched_jump':
                    assembly.append('.pushsection __jump_table,"aw"\n.p2align 3\n.long 1b-.,.Lcall_patched_jump-.\n.quad 0\n.popsection\n')
                if name=='fault_edge':
                    assembly.append('.pushsection __ex_table,"a"\n.p2align 2\n.long 1b-.,.Lcall_fault_edge-.,3\n.popsection\n')
                if name=='replacement_overwrite':
                    assembly.append('.pushsection .altinstructions,"a"\n.long 1b-.,2f-.\n.long 7\n.byte 10,10\n.popsection\n.pushsection .altinstr_replacement,"ax"\n2: movabsq $0x100000000,%rax\n.popsection\n')
            (work/'fixture.S').write_text(''.join(assembly))
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'fixture.S','-o',work/'fixture.o'],check=True,capture_output=True)
            subprocess.run(['ld.lld-18',work/'fixture.o','-e','defined','-o',work/'native.elf','-Map='+str(work/'linker.map')],check=True,capture_output=True)
            (work/'features.tsv').write_text('7 0\n')
            for name in cases:
                (work/'features.tsv').write_text('7 '+str(int(name=='replacement_overwrite'))+'\n')
                with self.subTest(name=name):
                    target='keep' if name=='loop_preserved' else 'helper'
                    (work/'input.ll').write_text(f'target triple = "x86_64-pc-linux-gnu"\ndefine i64 @{name}(i32 %value) {{\n%v = call i64 asm sideeffect "call {target}", "={{ax}},{{ax}}"(i32 %value)\nret i64 %v\n}}\n')
                    row=dict(function=target,size=5,source_candidates=[dict(object=str(work/'fixture.o'),nonrelocated_bytes_match=True)])
                    (work/'catalog.json').write_text(json.dumps(dict(functions=[row],linker_map=str(work/'linker.map'))))
                    subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv',work/'native.elf',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
                    outcome=json.loads((work/'report.json').read_text())['functions'][0]
                    success=name in ('defined','partial_after_defined','loop_preserved')
                    self.assertEqual(outcome['lifted'],success,outcome)
                    if success:self.assertEqual(outcome['native_caller_zero_high_inputs'],[0])
                    else:self.assertIn('incoming state',outcome['failure'])
            # The exact same narrow constraints without original caller bytes
            # still leave the upper half unknown.
            (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\ndefine i64 @defined(i32 %value) {\n%v = call i64 asm sideeffect "call helper", "={ax},{ax}"(i32 %value)\nret i64 %v\n}\n')
            subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv','none',work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
            self.assertFalse(json.loads((work/'report.json').read_text())['functions'][0]['lifted'])

    def test_sectioned_register_calls_and_unchanged_result_projection(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'fixture.S').write_text(''.join(f'''
.text
.globl {name}
.type {name},@function
{name}:
 movl %edi,%eax
 shrl $1,%eax
 retq
.size {name},.-{name}
''' for name in ('plain_helper', 'alternative_helper', 'side_helper'))+'''
.globl changed_helper
.type changed_helper,@function
changed_helper:
 movl %edi,%eax
 shrl $1,%eax
 addq $1,%rsi
 retq
.size changed_helper,.-changed_helper
''')
            subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
                            work/'fixture.S', '-o', work/'fixture.o'], check=True, capture_output=True)
            def sectioned(name, prefix=''):
                return prefix+f'''661:
call {name}
662:
.skip 5-(662b-661b),0x90
663:
.pushsection .altinstructions,"a"
.long 661b-.
.long 664f-.
.long 7
.byte 663b-661b,665f-664f
.popsection
.pushsection .altinstr_replacement,"ax"
664: movl ${{2:k}},${{0:k}}
665:
.popsection
'''
            templates = ('call plain_helper', sectioned('alternative_helper'),
                         sectioned('side_helper', '.byte 0x31,0xff\n'), 'call changed_helper')
            ir = 'target triple = "x86_64-pc-linux-gnu"\n'
            for i,text in enumerate(templates):
                escaped=text.replace('"','\\22').replace('\n','\\0A')
                preserved='si' if i==3 else 'rsp'
                ir += f'''define {{ i32, i64 }} @caller{i}(i32 %value, i64 %stack) {{
 %r = call {{ i32, i64 }} asm sideeffect "{escaped}", "={{ax}},={{{preserved}}},{{di}},{{{preserved}}},~{{flags}}"(i32 %value, i64 %stack)
 ret {{ i32, i64 }} %r
}}
'''
            (work/'input.ll').write_text(ir)
            (work/'catalog.json').write_text(json.dumps(dict(functions=[
                dict(function=name, size=1, source_candidates=[dict(
                    object=str(work/'fixture.o'), nonrelocated_bytes_match=True)])
                for name in ('plain_helper', 'alternative_helper', 'side_helper', 'changed_helper')])))
            (work/'features.tsv').write_text('7 0\n')
            env = dict(os.environ, EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),
                       EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'), EBPFOS_ASM_FILES_IMAGE='none',
                       EBPFOS_ASM_FILES_REPORT=str(work/'report.json'))
            subprocess.run(['opt-18', '-load-pass-plugin', BUILD/'batch.so',
                            '-passes=ebpfos-asm-file-batch,verify', work/'input.ll',
                            '-S', '-o', work/'prepared.ll'], check=True, env=env, capture_output=True)
            report = json.loads((work/'report.json').read_text())
            self.assertEqual(report['lifted'], 3, report)
            outcomes = {r['function']:r for r in report['functions']}
            for name in ('plain_helper', 'alternative_helper'):
                self.assertEqual(outcomes[name]['result_identity_inputs'], [-1, 1])
            self.assertEqual(outcomes['side_helper']['abi_failure'], 'no observed caller ABI')
            self.assertNotIn('result_identity_inputs', outcomes['changed_helper'])
            prepared = (work/'prepared.ll').read_text()
            self.assertIn('define { i32, i64 } @plain_helper(', prepared)
            self.assertIn('call i32 @__ebpfos_asm_view_plain_helper(i32 %value)', prepared)
            self.assertIn(', i64 %stack, 1', prepared)
            self.assertIn('asm sideeffect ".byte 0x31,0xff', prepared)
            self.assertIn('call i32 @__ebpfos_asm_view_alternative_helper(i32 %value)', prepared)
            self.assertEqual(outcomes['alternative_helper']['rebound_single_call_sites'], 1)
            self.assertIn('define { i32, i64 } @changed_helper(', prepared)
            import re
            attributes={number:body for number,body in re.findall(r'attributes #(\d+) = \{([^\n]*)\}',prepared)}
            for name in ('plain_helper','alternative_helper'):
                number=re.search(r'define [^\n]*@__ebpfos_asm_view_'+name+r'\([^\n]*\) #(\d+)',prepared).group(1)
                self.assertIn('alwaysinline',attributes[number])
                self.assertIn('"ebpfos.asm.stack-identity"',attributes[number])
                self.assertNotIn('"ebpfos.asm.native-entry"',attributes[number])
                # The native entry keeps both the balanced stack result and
                # its incoming value. The projected view needs neither.
                original=re.search(r'define \{ i32, i64 \} @'+name+
                    r'\(i32 [^,]+, i64 [^)]+\) #(\d+)',prepared)
                self.assertIsNotNone(original)
                contract=attributes[original.group(1)]
                self.assertIn('"ebpfos.asm.native-entry"',contract)
                self.assertIn('"ebpfos.asm.input-registers"="RDI,RSP"',contract)
                self.assertIn('"ebpfos.asm.output-registers"="RAX,RSP"',contract)
            changed=re.search(r'define [^\n]*@changed_helper\([^\n]*\)([^\n]*)',prepared).group(1)
            match=re.search(r'#(\d+)',changed)
            self.assertNotIn('"ebpfos.asm.stack-identity"',attributes[match.group(1)] if match else '')
            # The real byte instruction before side_helper prevents binding;
            # metadata and CPU alternatives are retained, never deleted.
            self.assertIn('.byte 0x31,0xff', prepared)

    def test_original_pointer_prototypes_and_linked_extent_function_records(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'fixture.S').write_text((HERE/'fixtures/asm_files.S').read_text() + '''
.globl copy_alias
.type copy_alias,@function
.set copy_alias,rep_copy
.text
.globl return_only
.type return_only,@function
return_only: retq
.size return_only,.-return_only
''')
            subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
                            work/'fixture.S', '-o', work/'fixture.o'], check=True, capture_output=True)
            (work/'input.ll').write_text('''
target triple = "x86_64-pc-linux-gnu"
target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
declare !dbg !4 ptr @rep_copy(ptr, ptr, i64)
declare void @linked_return()
!llvm.dbg.cu = !{!1}
!llvm.module.flags = !{!9}
!0 = !DIFile(filename: "prototype.h", directory: "/")
!1 = distinct !DICompileUnit(language: DW_LANG_C99, file: !0, producer: "fixture", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug)
!2 = !DISubroutineType(types: !3)
!3 = !{!5, !5, !6, !7}
!4 = !DISubprogram(name: "rep_copy", scope: !0, file: !0, line: 1, type: !2, spFlags: 0)
!5 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !8, size: 64)
!6 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!7 = !DIBasicType(name: "size_t", size: 64, encoding: DW_ATE_unsigned)
!8 = !DIBasicType(name: "declared_byte", size: 8, encoding: DW_ATE_unsigned_char)
!9 = !{i32 2, !"Debug Info Version", i32 3}
''')
            symbols = subprocess.check_output(['llvm-nm-18', work/'fixture.o'], text=True)
            address = next(line.split()[0] for line in symbols.splitlines() if line.endswith(' return_only'))
            rows = [dict(function=name, size=1, source_candidates=[
                dict(object=str(work/'fixture.o'), nonrelocated_bytes_match=True)])
                for name in ('copy_alias', 'rep_copy')]
            rows.append(dict(function='linked_return', size=1, address=address,
                source_candidates=[dict(object=str(work/'retired/fixture.o'),
                    nonrelocated_bytes_match=True)]))
            (work/'catalog.json').write_text(json.dumps(dict(functions=rows)))
            (work/'features.tsv').write_text('7 0\n8 0\n')
            subprocess.run([BUILD/'batch', work/'input.ll', work/'catalog.json', work/'features.tsv',
                            work/'fixture.o', work/'overlay.bc', work/'report.json'], check=True, capture_output=True)
            report = json.loads((work/'report.json').read_text())
            self.assertEqual(report['lifted'], 3, report)
            overlay = subprocess.check_output(['llvm-dis-18', work/'overlay.bc', '-o', '-'], text=True)
            self.assertIn('name: "declared_byte"', overlay)
            self.assertIn('baseType: null, size: 64', overlay)
            # Pointee metadata reaches both function prototypes and parameters;
            # the anonymous decoded extent also needs a BTF function record.
            for name in ('copy_alias', 'rep_copy', 'linked_return'):
                declaration = next(line for line in overlay.splitlines() if line.startswith('define ') and '@'+name+'(' in line)
                self.assertIn('!dbg', declaration)
            subprocess.run(['opt-18', '-passes=verify', '-disable-output', work/'overlay.bc'],
                           check=True, capture_output=True)

    def test_retired_object_recovery_needs_an_image_and_preserves_bad_object_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            (work/'fixture.S').write_text('.text\n.globl leaf\n.type leaf,@function\nleaf: retq\n.size leaf,.-leaf\n')
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                work/'fixture.S','-o',work/'image.o'],check=True,capture_output=True)
            (work/'input.ll').write_text('target triple="x86_64-pc-linux-gnu"\ndeclare void @leaf()\n')
            (work/'features.tsv').write_text('7 0\n')
            (work/'corrupt.o').write_text('not an assembled object')
            for source,image,address,lifted in (
                ('retired.o','none','0',0),
                ('retired.o',str(work/'image.o'),'0',1),
                ('corrupt.o',str(work/'image.o'),'0',0),
                ('retired.o',str(work/'image.o'),'FFFFFFFF',0)):
                with self.subTest(source=source,image=image,address=address):
                    row=dict(function='leaf',size=1,address=address,source_candidates=[
                        dict(object=str(work/source),nonrelocated_bytes_match=True)])
                    (work/'catalog.json').write_text(json.dumps(dict(functions=[row])))
                    subprocess.run([BUILD/'batch',work/'input.ll',work/'catalog.json',work/'features.tsv',
                        image,work/'overlay.bc',work/'report.json'],check=True,capture_output=True)
                    report=json.loads((work/'report.json').read_text())
                    self.assertEqual(report['lifted'],lifted,report)
                    if lifted:
                        self.assertEqual(report['functions'][0]['object'],'linked image extent')
                        self.assertEqual(report['functions'][0]['missing_source_object'],str(work/source))

    def test_partial_batch_predeclares_callees_and_preserves_original_callers(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'fixture.S').write_text((HERE/'fixtures/asm_files.S').read_text() + '''
.globl fixed_alias
.type fixed_alias,@function
.set fixed_alias,fixed
.globl different_extent
.type different_extent,@function
.set different_extent,fixed
.size different_extent,1
''')
            subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
                            work/'fixture.S', '-o', work/'fixture.o'], check=True, capture_output=True)
            (work/'input.ll').write_text('''
target triple = "x86_64-pc-linux-gnu"
target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
@original = internal global i64 42
declare i64 @tail_forward(i64, i64)
declare i64 @unbound()
declare ptr @constant_address_a()
declare ptr @constant_address_b()
define i64 @unrelated() { ret i64 99 }
define i64 @entry(i64 %value) {
  %seed = load i64, ptr @original
  %v = call i64 asm sideeffect "call fixed", "={ax},{di},~{memory},~{cc}"(i64 %value)
  %r = add i64 %v, %seed
  ret i64 %r
}
define i64 @side_instructions(i64 %value) {
  %v = call i64 asm sideeffect "xorq %rdi, %rdi; call sum_loop", "={ax},{di},~{memory},~{cc}"(i64 %value)
  ret i64 %v
}
''')
            # A missing leaf comes before its caller; a missing alias comes
            # before the observed prototype. Both need the finite worklist.
            names = ['tail_leaf', 'tail_forward', 'fixed_alias', 'fixed', 'different_extent', 'unbound', 'sum_loop',
                     'constant_address_a', 'constant_address_b']
            rows = [dict(function=name, size=1, closures_blocked=0,
                         source_candidates=[dict(object=str(work/'fixture.o'), nonrelocated_bytes_match=True)])
                    for name in names]
            rows.append(dict(function='__SCT__excluded', size=1))
            rows.append(dict(function='weak_alias', size=17, module_asm_alias_target='unrelated'))
            (work/'catalog.json').write_text(json.dumps(dict(functions=rows)))
            (work/'features.tsv').write_text('7 0\n8 0\n')
            subprocess.run([BUILD/'batch', work/'input.ll', work/'catalog.json', work/'features.tsv',
                            'none', work/'overlay.bc', work/'report.json'], check=True, capture_output=True)
            report = json.loads((work/'report.json').read_text())
            self.assertEqual(report['selected'], 10)
            self.assertEqual(report['lifted'], 6, report)
            self.assertEqual(report['assembly_aliases'], 1)
            self.assertEqual(report['rebound_callers'], ['entry'])
            outcomes = {row['function']: row for row in report['functions']}
            self.assertEqual(outcomes['weak_alias']['alias_target'], 'unrelated')
            self.assertEqual(outcomes['fixed_alias']['abi_source']['kind'], 'same ELF entry and extent')
            self.assertEqual(outcomes['different_extent']['abi_failure'], 'no observed caller ABI')
            self.assertIn('incoming state', outcomes['unbound']['failure'])
            self.assertEqual(outcomes['sum_loop']['abi_failure'], 'no observed caller ABI')
            self.assertGreater(outcomes['sum_loop']['decoded_instructions'], 0)
            self.assertEqual(outcomes['sum_loop']['unresolved_inline_call_sites'], 1)
            overlay = subprocess.check_output(['llvm-dis-18', work/'overlay.bc', '-o', '-'], text=True)
            self.assertNotIn('@original', overlay)
            self.assertNotIn('@entry', overlay)
            self.assertNotIn('@unrelated', overlay)
            self.assertNotIn('@__SCT__excluded', overlay)
            self.assertEqual(overlay.count('private constant'), 1)
            env = dict(os.environ, EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),
                       EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'), EBPFOS_ASM_FILES_IMAGE='none',
                       EBPFOS_ASM_FILES_REPORT=str(work/'pass-report.json'))
            subprocess.run(['opt-18', '-load-pass-plugin', BUILD/'batch.so',
                            '-passes=ebpfos-asm-file-batch,verify', work/'input.ll',
                            '-S', '-o', work/'prepared.ll'], check=True, env=env, capture_output=True)
            prepared = (work/'prepared.ll').read_text()
            self.assertIn('call i64 @__ebpfos_asm_view_fixed(i64 %value)', prepared)
            self.assertIn('%seed = load i64, ptr @original', prepared)
            self.assertIn('asm sideeffect "xorq %rdi, %rdi; call sum_loop"', prepared)
            self.assertEqual(json.loads((work/'pass-report.json').read_text())['definitions'], report['definitions'])
            # Fixed-register inputs alone cannot invent the ABI of a different
            # tail target. Keep that dependency unavailable until observed.
            (work/'register.ll').write_text('''
target triple = "x86_64-pc-linux-gnu"
define i64 @entry(i64 %a, i64 %b) {
  %v = call i64 asm sideeffect "call tail_forward", "={ax},{si},{dx},~{memory},~{cc}"(i64 %a, i64 %b)
  ret i64 %v
}
''')
            (work/'register-catalog.json').write_text(json.dumps(dict(functions=rows[:2])))
            subprocess.run([BUILD/'batch', work/'register.ll', work/'register-catalog.json', work/'features.tsv',
                            'none', work/'register.bc', work/'register-report.json'], check=True, capture_output=True)
            register = json.loads((work/'register-report.json').read_text())
            self.assertEqual(register['lifted'], 0)
            failures = {row['function']: row['failure'] for row in register['functions']}
            self.assertEqual(failures['tail_forward'], 'tail transfer requires a linked scalar C register ABI')
            self.assertEqual(failures['tail_leaf'], 'no observed caller ABI')
