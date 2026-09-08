import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import target_successor_image as image
import elf_audit
import source_component
import target_upstream_jit_request as request


class BackendSelectionTest(unittest.TestCase):
    def test_indirect_call_encodings_preserve_target(self):
        for register in range(10):
            for registers, immediate in ((0, register), (register, 0)):
                self.assertEqual(request.indirect_call_register(
                    struct.pack('<BBhi', 0x8d, registers, 0, immediate)), register)
        for opcode, registers, offset, immediate in (
                (0x85, 0, 0, 1), (0x8d, 16, 0, 0), (0x8d, 10, 0, 0),
                (0x8d, 0, 0, 10), (0x8d, 0, 1, 1), (0x8d, 1, 0, 1),
                (0x8d, 0, 0, -1)):
            with self.assertRaises(request.RequestError):
                request.indirect_call_register(struct.pack(
                    '<BBhi', opcode, registers, offset, immediate))

    def test_real_backends_preserve_indirect_call_target(self):
        backend = Path(os.environ.get('EBPFOS_TEST_BPF_CLANG',
                       ROOT / '.build/llvm19/usr/bin/clang-19'))
        if not backend.exists():
            self.skipTest('optional clang 19 BPF backend is not installed')
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'call.ll'
            source.write_text('''define i64 @indirect(ptr %fn, i64 %arg) {
  %result = call i64 %fn(i64 %arg)
  ret i64 %result
}
''')
            for compiler in (Path('/usr/bin/clang'), backend):
                output = Path(tmp) / 'call.o'
                image.compile_bpf_image(compiler.resolve(), source, output, 512)
                parsed = elf_audit.parse_elf(output, allow_duplicate_section_names=True)
                section = next(s for s in parsed['sections'] if s['name'] == '.text')
                code = output.read_bytes()[section['offset']:section['offset']+section['size']]
                calls = [code[i:i+8] for i in range(0, len(code), 8) if code[i] == 0x8d]
                self.assertEqual(len(calls), 1)
                # Both backends move the original function argument from r1
                # to r3 before moving the call's scalar argument into r1.
                self.assertEqual(code[:8], struct.pack('<BBhi', 0xbf, 0x13, 0, 0))
                self.assertEqual(request.indirect_call_register(calls[0]), 3)

    def test_reuse_keeps_actual_compiler_identity(self):
        frontend = source_component.tool('/usr/bin/clang')
        digest = source_component.sha256_file(frontend)
        image.validate_reused_bpf_compiler({'clang_sha256': digest},frontend)
        image.validate_reused_bpf_compiler({'clang_sha256': 'old',
                                          'clang_bpf_sha256': digest},frontend)
        with self.assertRaisesRegex(image.ImageError, 'different compiler'):
            image.validate_reused_bpf_compiler({'clang_sha256': digest,
                                               'clang_bpf_sha256': 'different'},frontend)

    def test_reuse_requires_same_bpf_isa(self):
        frontend = source_component.tool('/usr/bin/clang')
        digest = source_component.sha256_file(frontend)
        record = {'clang_bpf_sha256': digest, 'bpf_cpu': 'v3'}
        image.validate_reused_bpf_compiler(record, frontend, 'v3')
        for prior in (record, {'clang_bpf_sha256': digest}):
            target = 'generic' if prior is record else 'v3'
            with self.assertRaisesRegex(image.ImageError, 'different BPF CPU'):
                image.validate_reused_bpf_compiler(prior, frontend, target)

    def test_selected_backend_emits_typed_arena_cast(self):
        backend = Path(os.environ.get('EBPFOS_TEST_BPF_CLANG',
                       ROOT / '.build/llvm19/usr/bin/clang-19'))
        if not backend.exists():
            self.skipTest('optional clang 19 BPF backend is not installed')
        with tempfile.TemporaryDirectory() as tmp:
            source, output = Path(tmp)/'arena.ll', Path(tmp)/'arena.o'
            source.write_text('''target triple = "bpf"
define i64 @read_arena(ptr addrspace(1) %root) {
  %address = addrspacecast ptr addrspace(1) %root to ptr
  %value = load i64, ptr %address, align 8
  ret i64 %value
}
''')
            image.compile_bpf_image(backend.resolve(),source,output,512)
            parsed = elf_audit.parse_elf(output,allow_duplicate_section_names=True)
            sections = [v for v in parsed['sections'] if v['name'] == '.text']
            self.assertEqual(len(sections),1)
            section = sections[0]
            data = output.read_bytes()[section['offset']:section['offset']+section['size']]
            instructions = [struct.unpack_from('<BBhi',data,i) for i in range(0,len(data),8)]
            self.assertTrue(any(op == 0xbf and off == 1 and imm == 1
                                for op,regs,off,imm in instructions))
            self.assertTrue(any(op == 0x79 for op,regs,off,imm in instructions))

    def test_bitcode_upgrades_constant_comparisons_on_phi_edges(self):
        backend = Path(os.environ.get('EBPFOS_TEST_BPF_CLANG',
                       ROOT / '.build/llvm19/usr/bin/clang-19'))
        if not backend.exists():
            self.skipTest('optional clang 19 BPF backend is not installed')
        with tempfile.TemporaryDirectory() as tmp:
            source, output = Path(tmp)/'compare.ll', Path(tmp)/'compare.o'
            source.write_text('''target triple = "bpf"
@left = external global i8
@right = external global i8
define i1 @compare(i1 %choose) {
entry:
  br i1 %choose, label %a, label %b
a:
  br label %join
b:
  br label %join
join:
  %result = phi i1 [ icmp ult (ptr @left, ptr @right), %a ],
                   [ icmp ugt (ptr @left, ptr @right), %b ]
  ret i1 %result
}
''')
            with self.assertRaisesRegex(image.ImageError,'icmp constexprs'):
                image.run([str(backend.resolve()),'-target','bpf','-c',str(source),
                           '-o',str(output)],Path(tmp),'direct legacy text input')
            image.compile_bpf_image(backend.resolve(),source,output,512)
            self.assertEqual(output.with_suffix('.input.bc').read_bytes()[:4],b'BC\xc0\xde')
            parsed = elf_audit.parse_elf(output,allow_duplicate_section_names=True)
            self.assertTrue({'left','right'} <= {s['name'] for s in parsed['symbols']})
            section = next(s for s in parsed['sections'] if s['name'] == '.text')
            code = output.read_bytes()[section['offset']:section['offset']+section['size']]
            self.assertTrue(any(code[i] in (0x2d,0xad) for i in range(0,len(code),8)))
