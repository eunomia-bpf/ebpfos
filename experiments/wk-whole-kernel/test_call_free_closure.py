"""Read actual LLVM ELF; reject outgoing edges without running fixture code."""
from pathlib import Path
import subprocess,tempfile,unittest
from call_free_closure import elf_root,complete_loaded,llvm_view,dependency_leaf

class RootShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();path=Path(cls.tmp.name)/'fixture.o'
        code=b'''__attribute__((noinline)) long body(long x){return x+1;}
long caller(long x){return body(x);}
void *function_value(void){return (void *)body;}
struct ops { long (*callback)(long); } table={body};
struct ops *ops_data(void){return &table;}
long wide_literal(void){return 0x8500000000ULL;}
long branch(long x,long y){if(x>y)return x;return y;}
'''
        subprocess.run(['clang-18','-target','bpf','-O2','-x','c','-c','-o',str(path),'-'],input=code,capture_output=True,check=True)
        cls.obj=path.read_bytes()
        cls.path=path
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_real_leaf_has_no_outgoing_instruction_or_function_reference(self):
        row=elf_root(self.obj,'body')
        self.assertEqual([row[k]for k in ['call_instructions','function_values','function_relocations','exception_bytes']],[0,0,0,0])
    def test_actual_call_is_not_a_singleton_closure(self):
        self.assertEqual(elf_root(self.obj,'caller')['call_instructions'],1)
    def test_returned_function_address_retains_its_obligation(self):
        row=elf_root(self.obj,'function_value')
        self.assertGreater(row['function_values']+row['function_relocations'],0)
    def test_high_immediate_data_is_not_an_instruction(self):
        self.assertEqual(elf_root(self.obj,'wide_literal')['call_instructions'],0)
    def test_call_free_body_cannot_discharge_function_values_in_global_data(self):
        # The actual root-only ELF audit misses the callback relocation in
        # .data: this is precisely why the source graph is also required.
        row=elf_root(self.obj,'ops_data')
        self.assertEqual([row[k]for k in ['call_instructions','function_values','function_relocations']],[0,0,0])
        view=llvm_view(self.path,'ops_data')
        self.assertFalse(any(r['function']or r['executable']for r in view['root_relocations']))
        self.assertFalse(dependency_leaf(dict(callees='callback_in_ops_table',indirect='0',assembly='0')))
        self.assertFalse(dependency_leaf(None))
        self.assertFalse(dependency_leaf(dict(callees='',indirect='1',assembly='0')))
        self.assertTrue(dependency_leaf(dict(callees='',indirect='0',assembly='0')))
    def test_unknown_root_cannot_borrow_another_function(self):
        with self.assertRaisesRegex(ValueError,'missing or ambiguous'):elf_root(self.obj,'missing')
    def test_own_body_admission_does_not_turn_a_rejected_load_into_success(self):
        self.assertFalse(complete_loaded(dict(admitted=True,verification='admitted',own_body_verdict='admitted',rc=-22,load_verification='verifier_failure')))
        self.assertFalse(complete_loaded(dict(admitted=True,verification='admitted')))
        self.assertTrue(complete_loaded(dict(admitted=True,rc=0,load_verification='admitted')))
    def test_independent_llvm_symbol_and_relocation_reader(self):
        leaf=llvm_view(self.path,'body');shape=elf_root(self.obj,'body')
        self.assertEqual(leaf['root']['Size'],shape['root_bytes'])
        self.assertFalse(any(r['function']or r['executable']for r in leaf['root_relocations']))
        pointer=llvm_view(self.path,'function_value')
        self.assertTrue(any(r['function']or r['executable']for r in pointer['root_relocations']))
    def test_disassembly_covers_full_symbol_across_local_block_labels(self):
        import re
        view=llvm_view(self.path,'branch');code=bytearray()
        for line in view['disassembly'].splitlines():
            fields=line.split('\t')
            if len(fields)>=3 and re.fullmatch(r'\s*[0-9a-f]+:',fields[0]):code.extend(bytes.fromhex(fields[1].strip()))
        self.assertEqual(code.hex(),elf_root(self.obj,'branch')['code_hex'])

if __name__=='__main__':unittest.main()
