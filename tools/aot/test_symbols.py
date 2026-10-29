"""Native callers receive pointers after real census finite-result lowering."""
import subprocess
from tests.toolchain import build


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
