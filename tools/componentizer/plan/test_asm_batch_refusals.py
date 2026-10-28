#!/usr/bin/env python3
"""Actual file-batch MC refusals; host controls, no admission claims."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_FILE_BATCH_PLUGIN']).resolve()


class BatchRefusals(unittest.TestCase):
    def report(self, body, declaration='declare i64 @body(i64)', extra=''):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / 'input.ll').write_text(
                'target triple = "x86_64-pc-linux-gnu"\n' + declaration + '\n')
            (work / 'body.S').write_text(
                '.text\n.globl body\n.type body,@function\nbody:\n' + body +
                '\n.size body,.-body\n' + extra)
            subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu',
                            '-filetype=obj', work / 'body.S', '-o', work / 'body.o'],
                           check=True, capture_output=True)
            (work / 'features.tsv').write_text('7 0\n')
            (work / 'catalog.json').write_text(json.dumps({'functions': [{
                'function': 'body', 'size': 1, 'source_candidates': [{
                    'object': str(work / 'body.o'),
                    'nonrelocated_bytes_match': True}]}]}))
            subprocess.run(['opt-18', '-load-pass-plugin=' + str(PLUGIN),
                            '-passes=ebpfos-asm-file-batch,verify',
                            work / 'input.ll', '-o', work / 'prepared.bc'],
                           check=True, capture_output=True, env=dict(os.environ,
                EBPFOS_ASM_FILES_CATALOG=str(work / 'catalog.json'),
                EBPFOS_ASM_FILES_FEATURES=str(work / 'features.tsv'),
                EBPFOS_ASM_FILES_IMAGE='none',
                EBPFOS_ASM_FILES_REPORT=str(work / 'report.json')))
            return json.loads((work / 'report.json').read_text())['functions'][0]

    def test_actual_later_instruction_and_prefix(self):
        for body, declaration, opcode, prefixes in (
            ('movq %rdi,%rax\ncli\nretq', 'declare i64 @body(i64)', 'CLI', 0),
            ('movq %rdi,%rax\nlock addq %rdi,(%rsi)\nretq',
             'declare i64 @body(i64,ptr)', 'ADD64mr', 16)):
            with self.subTest(opcode=opcode):
                row = self.report(body, declaration)
                self.assertFalse(row['lifted'])
                self.assertEqual(row['refused_instruction'],
                                 {'opcode': opcode, 'prefixes': prefixes})

    def test_exception_instruction_needs_a_bound_descriptor(self):
        row = self.report('1: rdmsr\n2: retq', 'declare i64 @body(i32)',
            '.section __ex_table,"a",@progbits\n.balign 4\n'
            '.long 1b-.\n.long 2b-.\n.long 9\n')
        self.assertFalse(row['lifted'])
        self.assertEqual(row['decode_failure'], '')
        self.assertIn('requires its image descriptor', row['failure'])
        self.assertEqual(row['refused_instruction'],
                         {'opcode': 'RDMSR', 'prefixes': 0})

    def test_proofs_abi_and_success_have_no_opcode(self):
        for body, declaration, lifted, reason in (
            ('movq %rdx,%rax\nretq', 'declare i64 @body(i64)', False,
             'unbound.register'),
            ('shlq $2,%rdi\nseto %al\nmovzbl %al,%eax\nretq',
             'declare i64 @body(i64)', False, 'undefined flags'),
            ('movq %rdi,%rax\ncli\nretq', 'declare i64 @body(i64,...)',
             False, 'unsupported declared ABI'),
            ('movq %rdi,%rax\nretq', 'declare i64 @body(i64)', True, '')):
            with self.subTest(reason=reason):
                row = self.report(body, declaration)
                self.assertEqual(row['lifted'], lifted)
                self.assertIn(reason, row['failure'])
                self.assertNotIn('refused_instruction', row)
