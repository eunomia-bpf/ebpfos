"""Permanent result descriptions preserve the existing program-lifetime ABI."""
from tools import toolchain
import csv
import io
import json
import os
import subprocess

SOURCE=r'''
extern const char hex_asc[17] __attribute__((section(".ksyms")));
const char late_bytes[8]="1234567";
const char local_bytes[8]="abcdefg";
extern char mutable_bytes[8] __attribute__((section(".ksyms")));
const char *native_bytes(void);
const char *forward_bytes(void){return native_bytes()+10;}
const char *native_bytes(void){return hex_asc;}
const char *late_result(void){return late_bytes;}
const char *late_forward(void){return late_result()+2;}
const char *local_result(void){return local_bytes;}
const char *mixed_result(unsigned n){return n ? hex_asc : local_bytes;}
__attribute__((btf_decl_tag("ret:ro_mem:5")))
const char *explicit_short(void){return hex_asc;}
__attribute__((btf_decl_tag("ret:ro_mem:18")))
const char *explicit_oversize(void){return hex_asc;}
const char *mutable_result(void){return mutable_bytes;}
struct pointer_record { const char *value; };
extern const struct pointer_record typed __attribute__((section(".ksyms")));
const char *typed_result(void){return (const char *)&typed;}
const char *masked_offset(unsigned n){return hex_asc+(n&15);}
const char *guarded_offset(unsigned n){if(n>7)return hex_asc;return hex_asc+n;}
const char *masked_forward(unsigned n){return native_bytes()+(n&3);}
const char *scaled_offset(unsigned n){return hex_asc+2*(n&3);}
const char *backward_offset(unsigned n){return hex_asc+16-(n&3);}
const char *joined_offset(unsigned n){return (n&32 ? hex_asc : local_bytes)+(n&3);}
const char *unknown_offset(unsigned n){return hex_asc+n;}
const char *negative_offset(unsigned n){return hex_asc-(n&3);}
const char *one_past_offset(unsigned n){return hex_asc+(n%18);}
const char *overflow_offset(unsigned long n){return hex_asc+(n<<63);}
extern const unsigned long scalar_word __attribute__((section(".ksyms")));
const unsigned long *word_result(void){return &scalar_word;}
struct scalar_record {unsigned first; unsigned long second;};
extern const struct scalar_record scalar_object __attribute__((section(".ksyms")));
const struct scalar_record *record_result(void){return &scalar_object;}
extern const unsigned long scalar_array[4] __attribute__((section(".ksyms")));
const unsigned long *scalar_offset(unsigned n){return scalar_array+(n&3);}
__attribute__((btf_decl_tag("ret:ro_mem:1")))
const struct scalar_record *short_record(void){return &scalar_object;}
const struct scalar_record *late_short(void){return (const struct scalar_record *)(local_bytes+1);}
const void *erased_scalar(void){return &scalar_word;}
const char *identity(const char *p){return p;}
const char *erased_identity(const char *p){return p+5;}
const char *suffix(const char *p){return p+3;}
const char *prefix(const char *p){return p-2;}
const char *argument_choice(unsigned n,const char *a,const char *b){return n ? a : b;}
const char *nullable_argument(unsigned n,const char *p){return n ? p : 0;}
const char *nullable_wrong_origin(unsigned n,unsigned m,const char *a,const char *b){return n ? a : (m ? b : 0);}
const char *dynamic_argument(const char *p,unsigned n){return p+n;}
const char *loaded_argument(const char **p){return *p;}
const char *same_join(unsigned n,const char *p){
  if(n){__asm__ volatile(""::"r"(n));return p+3;}return p+3;
}
const char *different_offsets(unsigned n,const char *p){return p+(n ? 1 : 2);}
const char *stack_escape(void){char p[4];return p;}

'''

def test_readonly_kernel_results(tmp_path):
    source=tmp_path/'source.c';source.write_text(SOURCE)
    bc=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-fno-inline','-emit-llvm','-c',source,'-o',bc],check=True)
    result=subprocess.run([toolchain.path('test-whole_kernel-test_readonly_kernel_results'),bc],check=True,capture_output=True,text=True)
    rows=list(csv.reader(io.StringIO(result.stdout)))
    phases=[{name:tag for phase,name,tag in rows if phase==str(index)}for index in range(2)]
    for tags in phases:
        assert tags['native_bytes']=='ret:ro_kernel_mem:17'
        assert tags['forward_bytes']=='ret:ro_kernel_mem:7'
        assert tags['explicit_short']=='ret:ro_kernel_mem:5'
        assert tags['explicit_oversize']=='ret:ro_mem:18'
        assert tags['local_result']==tags['mixed_result']=='ret:ro_mem:8'
        assert 'mutable_result'not in tags and 'typed_result'not in tags
        assert tags['masked_offset']=='ret:ro_kernel_mem:2'
        assert tags['guarded_offset']=='ret:ro_kernel_mem:10'
        assert tags['masked_forward']=='ret:ro_kernel_mem:14'
        assert tags['scaled_offset']=='ret:ro_kernel_mem:11'
        assert tags['backward_offset']=='ret:ro_kernel_mem:1'
        assert tags['joined_offset']=='ret:ro_mem:5'
        for name in ('unknown_offset','negative_offset','one_past_offset','overflow_offset'):
            assert name not in tags
        assert tags['word_result']=='ret:ro_kernel_mem:8'
        assert tags['record_result']=='ret:ro_kernel_mem:16'
        assert tags['scalar_offset']=='ret:ro_kernel_mem:8'
        assert tags['short_record']=='ret:ro_mem:1'
        assert 'late_short'not in tags and 'erased_scalar'not in tags
        assert tags['identity']=='ret:arg:0:0'
        assert tags['erased_identity']=='ret:arg:0:5'
        assert tags['suffix']=='ret:arg:0:3'
        assert tags['prefix']=='ret:arg:0:-2'
        assert tags['same_join']=='ret:arg:1:3'
        assert tags['nullable_argument']=='ret:arg_or_null:1:0'
        for name in ('argument_choice','nullable_wrong_origin','dynamic_argument','loaded_argument',
                     'different_offsets','stack_escape'):
            assert name not in tags
    assert phases[0]['late_result']=='ret:ro_mem:8'
    assert phases[0]['late_forward']=='ret:ro_mem:6'
    assert phases[1]['late_result']=='ret:ro_kernel_mem:8'
    assert phases[1]['late_forward']=='ret:ro_kernel_mem:6'

    # A retained reference can outlive its local ELF spelling. The native
    # declaration must still identify the same complete constant.
    source = tmp_path/'literal.c'
    source.write_text('static const char label[] asm("label.1") = "abc";\n'
                      'const char *read_label(void) { return label; }\nint main(void) { return 0; }\n')
    flags = ['clang-18', '-g', '-gdwarf-4', str(source)]
    image = tmp_path/'image'
    subprocess.run([*flags, '-no-pie', '-o', image], check=True)
    subprocess.run(['llvm-objcopy-18', '--redefine-sym', 'label.1=label.2', image], check=True)
    ir = subprocess.check_output([*flags, '-S', '-emit-llvm', '-o', '-'], text=True)
    ir = ir.replace('internal constant [4 x i8] c"abc\\00"', 'external constant [4 x i8], section ".ksyms"')
    plugin = toolchain.path('kernel-globals.so')
    def check(candidate, name, origins=None):
        out = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(plugin),
            '-passes=ebpfos-native-kernel-globals,verify', '-S', '-o', '-', '-'],
            input=candidate, text=True, env={**os.environ, 'EBPFOS_NATIVE_IMAGE':str(image),
                                            'EBPFOS_RETAINED_ADDRESSES':json.dumps(origins or {})})
        assert '@'+name+' = external ' in out and 'ret ptr @'+name in out
        return out

    check(ir, 'label.2')
    check(ir.replace('[4 x i8]', '[5 x i8]'), 'label.1')
    check(ir.replace('isLocal: true', 'isLocal: false'), 'label.1')
    check(ir.replace('external constant', 'external global'), 'label.1')
    subprocess.run(['llvm-objcopy-18', '--rename-section', '.rodata=.init.rodata', image], check=True)
    check(ir, 'label.1')

    source.write_text('static unsigned counter asm("counter.2") = 7;\n'
                      'struct cell { unsigned low, high; };\n'
                      'static struct cell item asm("item.2") = {1, 2};\n'
                      'struct cell *cell_address(void) { return &item; }\n'
                      'static const unsigned short flag asm("flag.2") = 9;\n'
                      'const unsigned short *flag_address(void) { return &flag; }\n'
                      'unsigned *address(void) { return &counter; }\nint main(void) { return 0; }\n')
    subprocess.run([*flags, '-no-pie', '-o', image], check=True)
    ir = subprocess.check_output([*flags, '-S', '-emit-llvm', '-o', '-'], text=True)
    ir = ir.replace('counter.2', 'counter.1').replace(
        'internal global i32 7', 'external global i32, section ".ksyms"')
    ir = ir.replace('item.2', 'item.1').replace('internal global %struct.cell { i32 1, i32 2 }',
        'external global %struct.cell, section ".ksyms"')
    ir = ir.replace('flag.2', 'flag.1').replace('internal constant i16 9',
        'external constant i16, section ".ksyms"')
    check(ir, 'counter.1')
    check(ir, 'item.1')
    check(ir, 'flag.1')
    transport, btf = tmp_path/'storage.o', tmp_path/'storage.btf'
    subprocess.run([*flags, '-target', 'bpf', '-c', '-o', transport], check=True)
    subprocess.run(['llvm-objcopy-18', '--dump-section', '.BTF='+str(btf), transport], check=True)
    subprocess.run(['llvm-objcopy-18', '--add-section', '.BTF='+str(btf), image], check=True)
    check(ir, 'counter.2')
    check(ir, 'item.2')
    check(ir, 'flag.2')
    check(ir.replace('name: "high"', 'name: "other"'), 'item.1')
    check(ir.replace('type { i32, i32 }', 'type { i64 }'), 'item.1')
    check(ir.replace('external constant i16', 'external global i16'), 'flag.1')
    check(ir.replace('external global i32', 'external global i64'), 'counter.1')
    check(ir.replace('DW_ATE_unsigned', 'DW_ATE_signed'), 'counter.1')
    subprocess.run(['llvm-objcopy-18', '--rename-section', '.data=.init.data', image], check=True)
    check(ir, 'counter.1')
    check(ir, 'item.1')
    subprocess.run(['llvm-objcopy-18', '--rename-section', '.init.data=.rodata', image], check=True)
    check(ir, 'counter.1')
    symbols = subprocess.check_output(['llvm-nm-18', image], text=True)
    address = next(int(row.split()[0], 16) for row in symbols.splitlines() if row.endswith(' counter.2'))
    subprocess.run(['llvm-objcopy-18', '--add-symbol', f'__start_ro_after_init={address:#x}',
                    '--add-symbol', f'__end_ro_after_init={address+4:#x}', image], check=True)
    check(ir, 'counter.2')
    # A direct use is inlined while the address escapes to a separate caller.
    source.write_text('static int callback(int) asm("callback.2");\n'
                      'static int callback(int n) { return n + 1; }\n'
                      'int (*handler)(int) = callback;\n'
                      'int main(int n, char **v) { return callback(n); }\n')
    subprocess.run([*flags, '-O2', '-no-pie', '-o', image], check=True)
    debug = subprocess.check_output(['llvm-dwarfdump-18', '--name=callback', image], text=True)
    assert 'DW_AT_inline' in debug
    def symbol(target):
        return '__ebpfos_native_address_' + target.encode().hex().upper()
    old = symbol('callback.1')
    ir = subprocess.check_output(['clang-18', '-target', 'bpf', '-g', '-x', 'c', '-',
                                  '-S', '-emit-llvm', '-o', '-'], text=True,
        input=f'char {old} __attribute__((section(".ksyms"),btf_decl_tag("ksym:name:callback.1")));\n'
              f'char *address(void) {{ return &{old}; }}\n')
    ir = ir.replace('dso_local global i8 0', 'external global i8').replace('isDefinition: true', 'isDefinition: false')
    origin = dict(unit=str(source), file=str(source), line=2, name='callback')
    assert '!"ksym:name:callback.2"' in check(ir, symbol('callback.2'), {old:origin})
    for wrong in [dict(origin, line=1), dict(origin, unit='/other.c'), dict(origin, name='other')]:
        assert '!"ksym:name:callback.1"' in check(ir, old, {old:wrong})
    check(ir, old, {old:dict(origin, file='/other.c')})
    symbols = subprocess.check_output(['llvm-nm-18', image], text=True)
    pc = next(row.split()[0] for row in symbols.splitlines() if row.endswith(' callback.2'))
    subprocess.run(['llvm-objcopy-18', '--add-symbol', f'alias=0x{pc},local,function', image], check=True)
    check(ir, old, {old:origin})
