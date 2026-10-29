"""Missing native imports use their compiled census bodies and original calls."""
import json
import subprocess

from tests.toolchain import build


def test_missing_native_callees_link_their_actual_census_definitions(tmp_path):
    root = tmp_path/'root.ll'
    root.write_text('''
target triple = "x86_64-pc-linux-gnu"
define i64 @root(i64 %x) {
 %v=call i64 @helper(i64 %x)
 ret i64 %v
}
declare i64 @helper(i64) section ".ksyms"
''')
    helper = tmp_path/'helper.ll'
    helper.write_text('''
target triple = "x86_64-pc-linux-gnu"
define i64 @helper(i64 %x) {
 %v=call i64 @second(i64 %x)
 %r=xor i64 %v, 12345
 ret i64 %r
}
declare i64 @second(i64) section ".ksyms"
define i32 @__wk_load_test(ptr %ctx) {ret i32 0}
@__wk_license=constant [4 x i8] c"GPL\\00", section "license"
''')
    second = tmp_path/'second.ll'
    second.write_text('define i64 @second(i64 %x) { %v=mul i64 %x, 13\nret i64 %v }\n')
    providers = tmp_path/'providers.json'
    providers.write_text(json.dumps({'helper':str(helper),'second':str(second)}))
    native = tmp_path/'native.txt'
    native.write_text('')
    output = tmp_path/'resolved.bc'
    tool = build('../aot/source_imports.cpp')
    subprocess.run([tool, root, output, providers, native], check=True)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    assert 'define i64 @helper' in text and 'define i64 @second' in text
    assert '__wk_load_test' not in text and '__wk_license' not in text
    main = tmp_path/'main.c'
    main.write_text('''
extern unsigned long root(unsigned long);
int main(void) {
 unsigned long state=0x123456789abcdef0UL;
 for(unsigned i=0;i<4096;i++) {
  state^=state<<13;state^=state>>7;state^=state<<17;
  if(root(state)!=((state*13)^12345))return 1;
 }
 return 0;
}
''')
    subprocess.run(['clang-18', main, output, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
    native.write_text('helper\n')
    subprocess.run([tool, root, tmp_path/'native.bc', providers, native], check=True)
    text = subprocess.check_output(['llvm-dis-18', tmp_path/'native.bc', '-o', '-'], text=True)
    assert 'declare i64 @helper' in text and 'define i64 @helper' not in text
    native.write_text('')
    helper.write_text('define i32 @helper(i32 %x) {ret i32 %x}\n')
    subprocess.run([tool, root, tmp_path/'incompatible.bc', providers, native], check=True)
    text = subprocess.check_output(['llvm-dis-18', tmp_path/'incompatible.bc', '-o', '-'], text=True)
    assert 'declare i64 @helper' in text and 'define i32 @helper' not in text
