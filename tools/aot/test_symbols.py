"""Native callers receive pointers after real census finite-result lowering."""
import subprocess
from tests.toolchain import build


def test_native_pointer_profile_preserves_arbitrary_observations_after_optimization(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
#include <stdint.h>
const unsigned long words[8]={17,23,31,47,61,73,89,97};
__attribute__((noinline)) const void *choose(unsigned n,const void *p) {
 switch(n&3) { case 0:return 0; case 1:return p; case 2:return words+1; default:return words+7; }
}
__attribute__((noinline)) char *cursor(char *p,unsigned n) { return p+(n&7); }
unsigned long observe(unsigned n,const void *p) {
 const void *r=choose(n,p);
 uintptr_t bits=(uintptr_t)r;
 unsigned long value=((bits>>3)^(bits*17))+((r==p)?7:11);
 switch(bits&15) { case 0:value+=19;break;case 8:value^=31;break;default:value*=3; }
 return value+(r ? *(const unsigned long *)r : 0);
}
unsigned long cursor_observe(unsigned n,char *p) {
 char *r=cursor(p,n);return (unsigned long)(r-p)^((uintptr_t)r&15);
}
''')
    before, encoded, profile, optimized, native = [tmp_path/(name+'.bc')
        for name in ('before', 'encoded', 'profile', 'optimized', 'native')]
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', before], check=True)
    driver = build('../aot/test_symbol_driver.cpp')
    subprocess.run([driver, before, encoded], check=True)
    assert 'ebpfos.symbol.results' in subprocess.check_output(
        ['llvm-dis-18', encoded, '-o', '-'], text=True)
    subprocess.run([driver, before, profile, '--native-pointer-results'], check=True)
    abi = build('abi/abi_debug_pass.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin='+str(abi),
                    '-passes=ebpfos-abi-debug,default<O2>,ebpfos-abi-debug',
                    profile, '-o', optimized], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), optimized, 'observe', native], check=True)
    text = subprocess.check_output(['llvm-dis-18', native, '-o', '-'], text=True)
    assert 'ebpfos.native.pointer-results' in text
    assert 'ebpfos.symbol.results' not in text and 'ebpfos.cursor.result' not in text
    assert 'define' in text and 'ptr @choose(' in text and 'ptr @cursor(' in text
    # Both copies observe the same real objects, including NULL argument
    # aliases. Compare complete results with independently compiled native C.
    oracle = tmp_path/'oracle.c'
    oracle.write_text(source.read_text().replace(
        'const unsigned long words[8]={17,23,31,47,61,73,89,97};',
        'extern const unsigned long words[8];'))
    subprocess.run(['clang-18', '-O2', '-c', oracle, '-Dchoose=oracle_choose',
                    '-Dcursor=oracle_cursor', '-Dobserve=oracle_observe',
                    '-Dcursor_observe=oracle_cursor_observe', '-o', tmp_path/'oracle.o'], check=True)
    main = tmp_path/'main.c'
    main.write_text('''
extern const unsigned long words[8];
extern unsigned long observe(unsigned,const void *),oracle_observe(unsigned,const void *);
extern unsigned long cursor_observe(unsigned,char *),oracle_cursor_observe(unsigned,char *);
int main(void) {
 unsigned long value=0x123456789abcdef0UL; char bytes[32]={0};
 for(unsigned n=0;n<4096;n++) {
  if(observe(n,0)!=oracle_observe(n,0) || observe(n,&value)!=oracle_observe(n,&value))return 1;
  if(observe(n,words+1)!=oracle_observe(n,words+1))return 2;
  if(cursor_observe(n,bytes)!=oracle_cursor_observe(n,bytes))return 3;
 }
 return 0;
}
''')
    subprocess.run(['clang-18', '-Wno-override-module', main, native,
                    tmp_path/'oracle.o', '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_recorded_argument_null_and_data_results_restore_native_calls(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
const unsigned long words[3]={17,31,63};
__attribute__((noinline)) const void *choose(unsigned n,const void *p) {
 if((n&3)==0)return 0;
 if((n&3)==1)return p;
 return words+1;
}
unsigned long caller(unsigned n,const void *p) {
 const void *r=choose(n,p);return r ? *(const unsigned long *)r : 0;
}
const void *fixed(void) {return words+1;}
''')
    before, encoded, native = [tmp_path/(name+'.bc') for name in ('before','encoded','native')]
    subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',before],check=True)
    subprocess.run([build('../aot/test_symbol_driver.cpp'),before,encoded],check=True)
    text=subprocess.check_output(['llvm-dis-18',encoded,'-o','-'],text=True)
    assert 'ebpfos.symbol.results' in text
    subprocess.run([build('../aot/census_unit.cpp'),encoded,'caller',native],check=True)
    text=subprocess.check_output(['llvm-dis-18',native,'-o','-'],text=True)
    assert 'ebpfos.symbol.results' not in text
    main=tmp_path/'main.c'
    main.write_text('''
extern const void *choose(unsigned,const void *),*fixed(void);
extern unsigned long caller(unsigned,const void *);
int main(void) {
 unsigned long a=0x123456789abcdef0UL;
 for(unsigned i=0;i<4096;i++)for(unsigned empty=0;empty<2;empty++) {
  const void *p=empty?0:&a;
  const void *r=(i&3)==0?0:(i&3)==1?p:fixed();
  if(choose(i,p)!=r || caller(i,p)!=(r?*(const unsigned long *)r:0))return 1;
 }
 return 0;
}
''')
    subprocess.run(['clang-18','-Wno-override-module',main,native,'-o',tmp_path/'check'],check=True)
    subprocess.run([tmp_path/'check'],check=True)


def test_existing_null_branch_restores_native_pointer_comparison(tmp_path):
    source=tmp_path/'source.c'
    source.write_text('''
const unsigned long data[3]={17,31,63};
__attribute__((noinline)) const unsigned long *maybe_data(unsigned n) {
 return n&1 ? data+1 : 0;
}
unsigned long caller(unsigned n) {
 const unsigned long *p=maybe_data(n);return p ? *p : 0;
}
''')
    before,encoded,optimized,native=[tmp_path/(name+'.bc')
        for name in ('before','encoded','optimized','native')]
    subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',before],check=True)
    subprocess.run([build('../aot/test_symbol_driver.cpp'),before,encoded],check=True)
    subprocess.run(['opt-18','-passes=instcombine,simplifycfg,correlated-propagation,instcombine',
                    encoded,'-o',optimized],check=True)
    subprocess.run([build('../aot/census_unit.cpp'),optimized,'caller',native],check=True)
    main=tmp_path/'main.c'
    main.write_text('''
extern const unsigned long data[3],*maybe_data(unsigned);
extern unsigned long caller(unsigned);
int main(void) {
 for(unsigned i=0;i<4096;i++)
  if(maybe_data(i)!=((i&1)?data+1:0)||caller(i)!=((i&1)?31:0))return 1;
 return 0;
}
''')
    subprocess.run(['clang-18','-Wno-override-module',main,native,'-o',tmp_path/'check'],check=True)
    subprocess.run([tmp_path/'check'],check=True)


def test_original_null_branch_keeps_native_result_comparison(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
__attribute__((noinline)) const void *maybe(unsigned n,const void *p) {
 return n&1 ? p : 0;
}
int caller(unsigned n,const void *p) {
 if(!p)return 0;
 return maybe(n,p)!=0;
}
''')
    before, encoded, optimized, native = [tmp_path/(name+'.bc')
        for name in ('before', 'encoded', 'optimized', 'native')]
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                    '-o', before], check=True)
    subprocess.run([build('../aot/test_symbol_driver.cpp'), before, encoded], check=True)
    subprocess.run(['opt-18', '-passes=instcombine,simplifycfg,correlated-propagation,instcombine',
                    encoded, '-o', optimized], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), optimized, 'caller', native], check=True)
    main = tmp_path/'main.c'
    main.write_text('''
extern int caller(unsigned,const void *);
int main(void) {
 unsigned value=17;
 for(unsigned n=0;n<4096;n++)
  if(caller(n,0)!=0 || caller(n,&value)!=(int)(n&1))return 1;
 return 0;
}
''')
    subprocess.run(['clang-18', '-Wno-override-module', main, native,
                    '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_pointer_result_comparisons_keep_nullable_aliases(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
__attribute__((noinline)) const void *maybe(unsigned n,const void *p) {
 return n&1 ? p : 0;
}
int caller(unsigned n,const void *p) { return maybe(n,p)==p; }
''')
    before, encoded, optimized, native = [tmp_path/(name+'.bc')
        for name in ('before', 'encoded', 'optimized', 'native')]
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                    '-o', before], check=True)
    subprocess.run([build('../aot/test_symbol_driver.cpp'), before, encoded], check=True)
    subprocess.run(['opt-18', '-passes=instcombine,simplifycfg,correlated-propagation,instcombine',
                    encoded, '-o', optimized], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), optimized, 'caller', native], check=True)
    main = tmp_path/'main.c'
    main.write_text('''
extern int caller(unsigned,const void *);
int main(void) {
 unsigned value=17;
 for(unsigned n=0;n<4096;n++)
  if(caller(n,0)!=1 || caller(n,&value)!=(int)(n&1))return 1;
 return 0;
}
''')
    subprocess.run(['clang-18', '-Wno-override-module', main, native,
                    '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_switch_edge_constants_restore_pointer_result_phi(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
const unsigned data[9]={17,23,31,47,61,73,89,97,101};
__attribute__((noinline)) const unsigned *choose(unsigned n) {
 switch(n) {
 case 1:return data+8;case 3:return data+7;case 4:return data+6;
 case 5:return data+5;case 12:return data+4;case 7:return data+3;
 case 2:return data+2;case 0xefffffff:return data+1;default:return data;
 }
}
''')
    before, encoded, optimized, native = [tmp_path/(name+'.bc')
        for name in ('before', 'encoded', 'optimized', 'native')]
    subprocess.run(['clang-18', '-O1', '-g', '-fno-jump-tables', '-emit-llvm',
                    '-c', source, '-o', before], check=True)
    subprocess.run([build('../aot/test_symbol_driver.cpp'), before, encoded], check=True)
    subprocess.run(['opt-18', '-passes=instcombine,simplifycfg,correlated-propagation,instcombine',
                    encoded, '-o', optimized], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), optimized, 'choose', native], check=True)
    main = tmp_path/'main.c'
    main.write_text('''
extern const unsigned data[9],*choose(unsigned);
int main(void) {
 for(unsigned n=0;n<4096;n++) {
  unsigned i=n==1?8:n==3?7:n==4?6:n==5?5:n==12?4:n==7?3:n==2?2:0;
  if(choose(n)!=data+i)return 1;
 }
 return choose(0xefffffff)!=data+1;
}
''')
    subprocess.run(['clang-18', '-Wno-override-module', main, native,
                    '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_outlined_scalar_index_keeps_native_array_address(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
const unsigned data[6]={17,23,31,47,61,73};
__attribute__((noinline)) const unsigned *choose(unsigned n) { return data+(n%6); }
''')
    before, encoded, native = [tmp_path/(name+'.bc')
        for name in ('before', 'encoded', 'native')]
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                    '-o', before], check=True)
    subprocess.run([build('../aot/test_symbol_driver.cpp'), before, encoded, '--outline'], check=True)
    text = subprocess.check_output(['llvm-dis-18', encoded, '-o', '-'], text=True)
    assert '__ebpfos_scalar_computation.' in text
    subprocess.run([build('../aot/census_unit.cpp'), encoded, 'choose', native], check=True)
    main = tmp_path/'main.c'
    main.write_text('''
extern const unsigned data[6],*choose(unsigned);
int main(void) {
 for(unsigned n=0;n<4096;n++)if(choose(n)!=data+(n%6))return 1;
 return choose(~0u)!=data+((~0u)%6);
}
''')
    subprocess.run(['clang-18', '-Wno-override-module', main, native,
                    '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_system_map_keeps_device_table_storage_names(tmp_path):
    from pathlib import Path
    source = tmp_path/'table.c'
    source.write_text('const unsigned long __mod_device_table__fixture__ids[2]={17,29};\n')
    obj = tmp_path/'table.o'
    subprocess.run(['clang-18','-c',source,'-o',obj],check=True)
    names = subprocess.check_output(['llvm-nm-18','-n',obj])
    script = Path(__file__).resolve().parents[2]/'kernel/scripts/mksysmap'
    mapped = subprocess.check_output(['sed','-f',script],input=names)
    assert b'__mod_device_table__fixture__ids' in mapped
