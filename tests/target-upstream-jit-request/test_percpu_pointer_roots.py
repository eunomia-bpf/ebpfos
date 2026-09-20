import copy
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import percpu_pointer_roots as roots
import target_upstream_jit_request as request
import target_successor_runtime as runtime


def provider(volatile=False):
    template = 'movq %gs:${1:a}, $0'
    return dict(symbol='read_cpu', provider_kind='verified-koperation-leaf',
        semantic_descriptor=dict(template=template, abi='direct', signature='i64(ptr)',
        constraints='=r,i,~{dirflag},~{fpsr},~{flags}', qualifiers='sideeffect' if volatile else '',
        template_sha256='sha256:' + hashlib.sha256(template.encode()).hexdigest(),
        arguments=[dict(type='ptr', value_kind='dynamic')]))


def store_provider(volatile=False):
    result = provider(volatile)
    result['symbol'] = 'write_cpu'
    d = result['semantic_descriptor']
    d.update(template='movq $1, %gs:$0', signature='void(ptr,i64)',
             constraints='=*m,re,~{dirflag},~{fpsr},~{flags}',
             arguments=[dict(type='ptr',llvm_prefix='ptr elementtype(ptr)',value_kind='dynamic'),
                        dict(type='i64',value_kind='dynamic')])
    d['template_sha256'] = 'sha256:' + hashlib.sha256(d['template'].encode()).hexdigest()
    return result


class PerCpuPointerRootsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.temp.name)
        harness = ROOT / 'tests/percpu-pointer-storage/transform.cpp'
        flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags'],text=True).split()
        cls.tool = cls.directory / 'lower'
        subprocess.run(['clang++', '-std=c++17', '-I'+str(ROOT / 'tools/component-gen'),
                        str(harness), *flags, '-l:libLLVM.so.18.1', '-o', str(cls.tool)],check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def transform(self, text, descriptor=None):
        source, output = self.directory/'input.ll', self.directory/'output.ll'
        source.write_text(roots.annotate_accesses(text, descriptor if isinstance(descriptor,list) else [descriptor or provider()]))
        result = subprocess.run([str(self.tool),str(source),str(output)],text=True,
                                capture_output=True,check=True)
        subprocess.run(['opt-18','-passes=verify','-disable-output',str(output)],check=True)
        return output.read_text(),json.loads(result.stdout)['percpu_pointer_roots']

    def test_real_llvm_preserves_pointer_load_bits_and_volatility(self):
        text = '''target datalayout = "e-p:64:64-i64:64-n32:64-S128"
@object = global i64 41
@slot = global ptr @object, section ".data..percpu", align 8
@scalar = global i64 7, section ".data..percpu", align 8
declare i64 @read_cpu(ptr)
define i64 @entry() {
  %p = call i64 @read_cpu(ptr @slot)
  %q = call i64 @read_cpu(ptr @scalar)
  %v = xor i64 %p, %q
  ret i64 %v
}
'''
        for volatile in (False, True):
            output, records = self.transform(text, provider(volatile))
            self.assertEqual(len(records),1)
            self.assertEqual(records[0]['percpu_source_symbol'],'slot')
            self.assertEqual(records[0]['pointer_value_authority'],'unproved')
            self.assertIn('load '+('volatile ' if volatile else '')+'ptr, ptr @__ebpfos_percpu_pointer_root_slot, align 8',output)
            self.assertIn('ptrtoint ptr %ebpfos.percpu.pointer to i64',output)
            self.assertIn('call i64 @read_cpu(ptr @scalar)',output)
            self.assertNotIn('call i64 @read_cpu(ptr @slot)',output)
            roots.validate(records)
            symbol = dict(name='slot',symbol_type=1,section='.data..percpu',bytes=8,donor_resource=False)
            self.assertEqual(roots.storage_offset(records[0],[symbol],lambda s,a: 64,4096,65536),4160)
            for changes in ({'donor_resource':True},{'bytes':16},{'bytes':8.0},{'section':'.data'}):
                with self.assertRaises(ValueError):
                    roots.storage_offset(records[0],[dict(symbol,**changes)],lambda s,a:64,4096,65536)
            for delta in (-1,1,65536):
                with self.assertRaises(ValueError):
                    roots.storage_offset(records[0],[symbol],lambda s,a:64,delta,65536)
            bad = dict(records[0],pointer_value_authority='trusted')
            with self.assertRaises(ValueError): roots.validate([bad])

    def test_unproved_sources_retain_original_calls(self):
        text = '''target datalayout = "e-p:64:64-i64:64-n32:64-S128"
@slot = global ptr null, section ".data", align 8
@weak = global ptr null, section ".data..percpu", align 1
declare i64 @read_cpu(ptr)
define i64 @entry(ptr %unknown) {
  %a = call i64 @read_cpu(ptr @slot)
  %b = call i64 @read_cpu(ptr @weak)
  %c = call i64 @read_cpu(ptr %unknown)
  %x = xor i64 %a, %b
  %y = xor i64 %x, %c
  ret i64 %y
}
'''
        output, records = self.transform(text)
        self.assertEqual(records,[])
        self.assertEqual(output.count('call i64 @read_cpu'),3)
        bad = provider();bad['semantic_descriptor']['template_sha256']='wrong'
        self.assertNotIn(roots.ATTRIBUTE,roots.annotate_accesses(text,[bad]))
        with self.assertRaises(ValueError):
            roots.annotate_accesses(roots.annotate_accesses(text,[provider()]),[provider()])

    def test_request_binds_exact_cpu_storage_without_retagging_loaded_value(self):
        record = dict(identity='llvm-percpu-pointer-root:cpu_slot', arena_root_symbol='cpu_slot',
            percpu_source_symbol='slot', percpu_source_section='.data..percpu', minimum_bytes=8,
            storage_alignment=8, runtime_virtual_base=0x100000, runtime_arena_bytes=65536,
            mutability='successor-owned-writable-arena', object_lifetime='percpu-storage-instance',
            pointer_value_authority='unproved', lowering_count_policy='canonical-bpf-relocation-closure')
        code = (struct.pack('<BBhi',0x18,1,0,0) + bytes(8) +
                struct.pack('<BBhi',0x79,0x10,0,0) + struct.pack('<BBhi',0x95,0,0,0))
        function = dict(id='function',name='entry',arena='successor-code',arena_offset=0,
                        bytes=len(code),symbol_type=2,bind=1,donor_resource=False)
        source = dict(id='source',name='slot',arena='successor-state',section='.data..percpu',
                      section_id='cpu-section',section_offset=0,bytes=8,symbol_type=1,donor_resource=False)
        relocation = dict(record,id='relocation',provider_id=record['identity'],symbol='cpu_slot',
            target_arena='successor-code',target_arena_offset=0,relocation='R_BPF_64_64',addend=0,
            donor_resource=False,native_fallback=0,provenance='llvm-mutable-arena-root-provenance')
        provenance = {key: [] for key in (
            'bounded_scalar_address_offsets','constant_countdown_loops','koperation_induction_loops',
            'masked_pointer_indices','pointer_traversal_loops','quiescent_retry_chunks',
            'read_consistency_retry_loops','read_only_pointer_returns','records','scalar_pointer_offsets',
            'terminal_effect_calls','terminal_sink_loops','typed_aggregate_copies','typed_aggregate_call_outputs')}
        provenance.update(llvm_sha256='sha256:'+'3'*64,sidecar_sha256='sha256:'+'4'*64,
                          mutable_root_relations=[record])
        layout = [dict(load_section_id='cpu-section',virtual_offset=64)]
        args = [code,[function,source],[relocation],[],{},{},[],[],[],[],layout,
                bytes(8192),0x100000,65536,set(),set(),{},set(),[],[],[],provenance,1,4096,'entry']
        program, metadata = request.pack_program(*args)
        address = metadata['address_relocations'][0]
        start = address['instruction']*8
        low = struct.unpack_from('<I',program,start+4)[0]
        high = struct.unpack_from('<I',program,start+12)[0]
        self.assertEqual(program[start+1] >> 4, 0)
        self.assertEqual(low | high << 32,
                         runtime.RUNTIME_LAYOUT_ARENA_USER_BASE + 4160)
        self.assertEqual(address['binding_kind'],
                         'llvm-successor-mutable-arena-address')
        self.assertEqual(address['arena_offset'],4160)
        self.assertEqual(metadata['slot1_arena_pointer_casts'],1)
        with self.assertRaisesRegex(runtime.RuntimeError, 'object-specific'):
            runtime.successor_mutable_arena_root_address(code,0,0x100000,relocation)
        bad = copy.deepcopy(relocation);bad['percpu_source_symbol']='other'
        args[2] = [bad]
        with self.assertRaisesRegex(request.RequestError,'differs from its source'):
            request.pack_program(*args)

    def test_store_uses_original_pointer_and_shares_cpu_root_with_load(self):
        text = '''target datalayout = "e-p:64:64-i64:64-n32:64-S128"
@slot = global ptr null, section ".data..percpu", align 8
@object = global i64 0
declare i64 @read_cpu(ptr)
declare void @write_cpu(ptr, i64)
define i64 @entry(ptr %next, i64 %unknown) memory(none) {
  %bits = ptrtoint ptr %next to i64
  call void @write_cpu(ptr @slot, i64 %bits)
  %value = call i64 @read_cpu(ptr @slot)
  call void @write_cpu(ptr @slot, i64 %unknown)
  call void @write_cpu(ptr @slot, i64 ptrtoint (ptr @object to i64))
  ret i64 %value
}
define i64 @caller(ptr %p) memory(none) {
  %result = call i64 @entry(ptr %p, i64 0) memory(none)
  ret i64 %result
}
'''
        for volatile in (False,True):
            read = provider(volatile)
            read['semantic_descriptor']['constraints'] = '=r,*m,~{dirflag},~{fpsr},~{flags}'
            read['semantic_descriptor']['arguments'][0]['llvm_prefix'] = 'ptr elementtype(ptr)'
            output, records = self.transform(text,[read,store_provider(volatile)])
            self.assertEqual(len(records),1)
            prefix = 'store '+('volatile ' if volatile else '')+'ptr '
            self.assertIn(prefix+'%next, ptr @__ebpfos_percpu_pointer_root_slot, align 8',output)
            self.assertIn(prefix+'@object, ptr @__ebpfos_percpu_pointer_root_slot, align 8',output)
            self.assertIn('call void @write_cpu(ptr @slot, i64 %unknown)',output)
            self.assertNotIn('call void @write_cpu(ptr @slot, i64 %bits)',output)
            self.assertNotIn('inttoptr',output)
            self.assertNotIn('memory(none)',output)
            self.assertEqual(records[0]['pointer_value_authority'],'unproved')
        bad = store_provider();bad['semantic_descriptor']['arguments'][0]['llvm_prefix']='ptr elementtype(i64)'
        output, records = self.transform(text,[bad])
        self.assertEqual(records,[])
        self.assertEqual(output.count('call void @write_cpu'),3)
