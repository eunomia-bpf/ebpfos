"""Native callers and compiled callers share the original aggregate result ABI."""
import subprocess

import pytest

from tests.toolchain import build


@pytest.mark.parametrize('declaration', [False, True])
def test_register_and_sret_results_survive_census_packaging(tmp_path, declaration):
    source = tmp_path/'source.c'
    source.write_text('''
typedef unsigned long word;
struct pair { word a,b; };
struct triple { word a,b,c; };
__attribute__((noinline)) struct pair pair(word a, word b) {
 return (struct pair){a^0xfedcba9876543210UL,b+17};
}
__attribute__((noinline)) struct triple triple(word a, word b, word c) {
 return (struct triple){a+5,b^0xabcdef0123456789UL,c-3};
}
word caller(word a,word b) { struct pair r=pair(a,b);return r.a^r.b; }
word big_caller(word a,word b,word c) {struct triple r=triple(a,b,c);return r.a^r.b^r.c;}
''')
    before, lowered, after = [tmp_path/(name+'.bc') for name in ['before', 'lowered', 'after']]
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', before], check=True)
    command = [build('../aot/test_result_driver.cpp'), before, lowered]
    if declaration:
        command.append('pair')
    subprocess.run(command, check=True)
    subprocess.run([build('../aot/census_unit.cpp'), lowered, 'caller', after], check=True)
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    assert 'ebpfos.integer.result' not in text
    assert 'sret(' in text
    assert '@pair(i64' in text and 'call { i64, i64 } @pair' in text
    subprocess.run(['clang-18', '-Wno-override-module', '-x', 'ir', '-c', after,
                    '-o', tmp_path/'after.o'], check=True)
    main = tmp_path/'main.c'
    main.write_text('''
typedef unsigned long word;
struct pair {word a,b;};struct triple {word a,b,c;};
extern struct pair pair(word,word);extern struct triple triple(word,word,word);
extern word caller(word,word),big_caller(word,word,word);
int main(void) {
 word state=0x123456789abcdef0UL;
 for(unsigned i=0;i<4096;i++) {
  state^=state<<13;state^=state>>7;state^=state<<17;
  word a=state,b=~state,c=state*7;
  struct pair p=pair(a,b);struct triple t=triple(a,b,c);
  if(p.a!=(a^0xfedcba9876543210UL)||p.b!=b+17) return 1;
  if(t.a!=a+5||t.b!=(b^0xabcdef0123456789UL)||t.c!=c-3) return 2;
  if(caller(a,b)!=(p.a^p.b)||big_caller(a,b,c)!=(t.a^t.b^t.c))return 3;
 }
 return 0;
}
''')
    extra = []
    if declaration:
        native = tmp_path/'native.c'
        native.write_text('typedef unsigned long word;struct pair {word a,b;};'
            'struct pair pair(word a,word b){return(struct pair){a^0xfedcba9876543210UL,b+17};}')
        extra.append(native)
    subprocess.run(['clang-18', main, tmp_path/'after.o', *extra, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
