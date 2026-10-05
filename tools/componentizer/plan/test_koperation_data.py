#!/usr/bin/env python3
"""Orchestrate tests of the C++ MC encoder; Python produces no product data."""
import argparse
import csv
import ctypes
import json
import mmap
import os
from pathlib import Path
import random
import resource
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]


def generate(plugin, out, candidates=None):
    env = dict(os.environ, P_X86_KOP_DATA_OUT=str(out))
    env.pop('P_X86_KOP_CANDIDATES', None)
    if candidates:
        env['P_X86_KOP_CANDIDATES'] = str(candidates)
    return subprocess.run(['opt', '-load-pass-plugin=' + str(plugin),
                           '-passes=p-x86-koperation-data', '-disable-output', '/dev/null'],
                          env=env, capture_output=True, text=True)


class DataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='kop-cxx-')
        cls.out = Path(cls.temp.name)
        result = generate(PLUGIN, cls.out, ROOT/'experiments/p-planner/kop-opcodes/candidates.json')
        if result.returncode:
            raise RuntimeError(result.stderr)
        with (cls.out/'opcode-manifest.tsv').open() as stream:
            cls.opcodes = {r['recipe_id']: r for r in csv.DictReader(stream, delimiter='\t')}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_pinned_descriptor_compatibility(self):
        headers = list(self.out.glob('*.h'))
        self.assertEqual(len(headers), 11)
        for header in headers:
            with self.subTest(header=header.name):
                # The generated-by comment changed; all C data must remain exact.
                expected = (ROOT/'kernel/kernel/ebpfos'/header.name).read_text().splitlines()
                actual = header.read_text().splitlines()
                self.assertEqual(actual[:1]+actual[2:], expected[:1]+expected[2:])

    def test_encoding_binds_control_register_and_scope(self):
        self.assertEqual(len(self.opcodes), 20)
        expected = {'MOV64rc': '0f20d8', 'READ_CR0': '0f20c0',
                    'READ_CR2': '0f20d0', 'READ_CR4': '0f20e0'}
        for name, encoding in expected.items():
            self.assertEqual(self.opcodes[name]['instruction_hex'], encoding)
        with (self.out/'candidate-opcodes.tsv').open() as stream:
            rows = {r['bound_assembly']:r for r in csv.DictReader(stream, delimiter='\t')}
        self.assertEqual(rows['mov %rax, %cr3']['source_requirement'], 'adjacent_CR3_read_value_only')
        self.assertEqual(rows['mov %rax, %cr3']['descriptor_status'], 'source_proof_required')
        for assembly in ['mov %rax, %cr4', 'invpcid (%rdi), %rax', 'invlpgb', 'tlbsync', 'rdpkru', 'wrpkru']:
            self.assertEqual(rows[assembly]['descriptor_status'], 'semantic_proof_needed')
        for assembly in ['cli', 'sti', 'pushfq', 'popfq']:
            self.assertEqual(rows[assembly]['descriptor_status'], 'source_proof_required')
        for row in rows.values():
            if row['source_kind'] == 'intrinsic':
                self.assertEqual(row['mc_opcode'], 'MOV64rr')
                self.assertEqual(row['descriptor_status'], 'semantic_proof_needed')
                self.assertEqual(row['source_requirement'], 'stack_ownership_and_continuation_proof')

    def test_source_bytes_and_fixups_cannot_borrow_a_descriptor(self):
        invalid = [
            {'source_form': '.byte 0x0f,0x01,0xff', 'bound_assembly': 'invlpgb'},
            {'source_form': '.byte 0x0f,0x01,0xfe,0x90', 'bound_assembly': 'invlpgb'},
            {'bound_assembly': 'movq target(%rip), %rax'},
            {'bound_assembly': 'cli; sti'},
        ]
        for row in invalid:
            with self.subTest(candidate=row):
                with tempfile.TemporaryDirectory(prefix='kop-invalid-') as temp:
                    out = Path(temp)
                    candidates = out/'candidates.json'
                    candidates.write_text(json.dumps([dict(family='test', **row)]))
                    self.assertNotEqual(generate(PLUGIN, out, candidates).returncode, 0)

    def test_pointer_pair_native_semantics(self):
        rows = json.loads((self.out/'pointer-tag-manifest.json').read_text())
        self.assertEqual(rows, json.loads((ROOT/'experiments/p-planner/kop-pointer-tags/recipes.json').read_text()))
        randomizer = random.Random(913)
        for row in rows:
            mask = row['mask']
            self.assertEqual(row['instructions'][2]['opcode'], 'AND64ri8')
            page = mmap.mmap(-1, mmap.PAGESIZE, prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC)
            page.write(bytes.fromhex(row['native'])+b'\xc3')
            address = ctypes.addressof(ctypes.c_char.from_buffer(page))
            function = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
                                       ctypes.POINTER(ctypes.c_uint64))(address)
            for pointer in [0,1,3,7,0x1234,address,address+1]:
                for flags in [0,(1<<64)-1,*[randomizer.getrandbits(64) for _ in range(16)]]:
                    output = ctypes.c_uint64(0xfeed)
                    self.assertEqual(function(pointer,flags,ctypes.byref(output)),pointer)
                    self.assertEqual(output.value,flags&mask)
            del function
            page.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', required=True, type=Path)
    args, remaining = parser.parse_known_args()
    PLUGIN = args.plugin.resolve()
    # Expected LLVM_FATAL_ERROR cases must not consume shared disk with cores.
    resource.setrlimit(resource.RLIMIT_CORE, (0,0))
    unittest.main(argv=[str(Path(__file__)), *remaining])
