"""Missing native imports use their compiled census bodies and original calls."""
import json
import re
import subprocess

import pytest

from tests.toolchain import build


def prepare_source_constant_import(tmp_path):
    source, provider = tmp_path/'root.ll', tmp_path/'constants.ll'
    source.write_text('''target triple = "bpf"
@literal = external constant [4 x i8], section ".ksyms"
@another = external constant i64, section ".ksyms"
@shared = external constant i64, section ".ksyms"
define i64 @root(i64 %x) {
 %v = load i8, ptr getelementptr ([4 x i8], ptr @literal, i64 0, i64 2)
 %n = zext i8 %v to i64
 %a = load i64, ptr @another
 %s = load i64, ptr @shared
 %p = add i64 %x, %n
 %q = add i64 %p, %a
 %r = add i64 %q, %s
 ret i64 %r
}
!llvm.module.flags = !{!0}
!0 = !{i32 2, !"Debug Info Version", i32 3}
''')
    provider.write_text('''target triple = "x86_64-pc-linux-gnu"
module asm "ret"
@literal = internal unnamed_addr constant [4 x i8] c"abcd"
@another = private unnamed_addr constant i64 0
@shared = internal constant i64 91
!llvm.module.flags = !{!0}
!0 = !{i32 1, !"Code Model", i32 2}
''')
    providers = tmp_path/'providers.json'
    providers.write_text(json.dumps({'literal':str(provider), 'shared':str(provider)}))
    native = tmp_path/'native.txt'; native.write_text('')
    output = tmp_path/'resolved.bc'
    subprocess.run([build('../aot/source_imports.cpp'), source, output, providers, native], check=True)
    return source, provider, providers, native, output


def test_missing_guest_constant_uses_original_llvm_copy_permission(tmp_path):
    source, provider, providers, native, output = prepare_source_constant_import(tmp_path)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    assert '@literal = internal unnamed_addr constant [4 x i8] c"abcd"' in text
    assert '@another = internal unnamed_addr constant i64 0' in text
    assert 'Code Model' not in text
    assert 'module asm' not in text
    assert '@shared = external constant i64' in text
    # The original copy permission survives even when the guest happens to
    # retain a symbol with the same spelling in another native build.
    native.write_text('literal\n')
    subprocess.run([build('../aot/source_imports.cpp'), source, output, providers, native], check=True)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    assert '@literal = internal unnamed_addr constant [4 x i8] c"abcd"' in text
    # An address-significant source definition must stay a native import.
    native.write_text('')
    provider.write_text(provider.read_text().replace('internal unnamed_addr', 'internal'))
    subprocess.run([build('../aot/source_imports.cpp'), source, output, providers, native], check=True)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    assert '@literal = external constant [4 x i8], section ".ksyms"' in text


@pytest.mark.parametrize('symbol,target,recorded', [
    ('native.123', 'native.123', False),
    ('native___flavor', 'native', False),
    ('native___literal___compiler', 'native___literal', True),
])
def test_native_import_debug_name_matches_elf(tmp_path, symbol, target, recorded):
    source = tmp_path/'source.c'
    source.write_text('extern long logical(long) __asm__("'+symbol+'");\n'
                      'extern void *saved;\nlong root(long n){saved=(void*)&logical;return logical(n)+1;}\n')
    original, packaged, obj = (tmp_path/n for n in ('source.bc', 'load.bc', 'program.o'))
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm',
                    '-c', source, '-o', original], check=True)
    if recorded:
        text = subprocess.check_output(['llvm-dis-18', original, '-o', '-'], text=True)
        index = max(map(int, re.findall(r'^!(\d+) =', text, re.M)))+1
        declaration = next(l for l in text.splitlines() if l.startswith('declare ') and '@'+symbol+'(' in l)
        text = text.replace(declaration, declaration.replace('declare ',
            f'declare !ebpfos.native.entry !{index} ', 1))
        text += f'\n!{index} = !{{!"logical", !"{target}", i32 0, i32 0}}\n'
        annotated = tmp_path/'source.ll'; annotated.write_text(text)
        subprocess.run(['llvm-as-18', annotated, '-o', original], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), original, 'root', packaged], check=True)
    text = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
    declaration = next(l for l in text.splitlines() if l.startswith('declare ') and 'section ".ksyms"' in l)
    name = re.search(r'@([\w.]+)\(', declaration).group(1)
    assert f'!DISubprogram(name: "{name}", linkageName: "{name}"' in text
    assert f'!"ksym:name:{target}"' in text
    assert re.search(r'@__ebpfos_native_address[^ ]* = external', text)
    assert f'call i64 @{name}(' in text
    subprocess.run(['llc-18', '-mtriple=bpf', '-filetype=obj', packaged, '-o', obj], check=True)
    names = subprocess.check_output([build('../aot/native_functions.c'), obj], text=True).splitlines()
    assert name in names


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
    # A native spelling is insufficient for a compiler-private call ABI.
    # Exercise both the declaration's ordinary and already-packaged spelling.
    ordinary_root, ordinary_helper = root.read_text(), helper.read_text()
    for section in (' section ".ksyms"', ''):
        root.write_text(ordinary_root.replace('call i64 @helper', 'call fastcc i64 @helper')
                        .replace('declare i64 @helper', 'declare fastcc i64 @helper')
                        .replace(' section ".ksyms"', section))
        helper.write_text(ordinary_helper.replace('define i64 @helper', 'define fastcc i64 @helper'))
        subprocess.run([tool, root, tmp_path/'private.bc', providers, native], check=True)
        text = subprocess.check_output(['llvm-dis-18', tmp_path/'private.bc', '-o', '-'], text=True)
        assert 'define fastcc i64 @helper' in text and 'define i64 @second' in text
        subprocess.run(['clang-18', main, tmp_path/'private.bc', '-o', tmp_path/'private-check'], check=True)
        subprocess.run([tmp_path/'private-check'], check=True)
    root.write_text(ordinary_root)
    helper.write_text(ordinary_helper)
    native.write_text('')
    # Several declarations can be resolved by the first imported module.
    helper.write_text(helper.read_text().replace(
        'declare i64 @second(i64) section ".ksyms"', second.read_text()))
    providers.write_text(json.dumps({'helper':str(helper),'second':str(helper)}))
    subprocess.run([tool, root, tmp_path/'shared-provider.bc', providers, native], check=True)
    subprocess.run(['clang-18', main, tmp_path/'shared-provider.bc',
                    '-o', tmp_path/'shared-check'], check=True)
    subprocess.run([tmp_path/'shared-check'], check=True)
    helper.write_text('define i32 @helper(i32 %x) {ret i32 %x}\n')
    result = subprocess.run([tool, root, tmp_path/'incompatible.bc', providers, native],
                            capture_output=True, text=True)
    assert result.returncode and 'AOT pipeline bug: source import ABI differs' in result.stderr
    assert not (tmp_path/'incompatible.bc').exists()


def test_generated_callee_closure_precedes_native_import_spelling(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
extern unsigned long generated___helper_(unsigned long);
unsigned long root(unsigned long n) { return generated___helper_(n)^31; }
''')
    helper = tmp_path/'helper.c'
    helper.write_text('''
extern unsigned long generated___second_(unsigned long);
unsigned long generated___helper_(unsigned long n) { return generated___second_(n)+17; }
''')
    second = tmp_path/'second.c'
    second.write_text('unsigned long generated___second_(unsigned long n) { return n*13; }\n')
    for path in (source, helper, second):
        subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm',
                        '-c', path, '-o', path.with_suffix('.bc')], check=True)
    providers = tmp_path/'providers.json'
    providers.write_text(json.dumps({'generated___helper_':str(helper.with_suffix('.bc')),
                                    'generated___second_':str(second.with_suffix('.bc'))}))
    native = tmp_path/'native.txt'
    native.write_text('')
    packaged = tmp_path/'packaged.bc'
    subprocess.run([build('../aot/census_unit.cpp'), '--imports', providers, native,
                    source.with_suffix('.bc'), 'root', packaged], check=True)
    text = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
    assert 'define' in text and '@generated___helper_(' in text and '@generated___second_(' in text
    assert 'declare i64 @generated' not in text
    main = tmp_path/'main.c'
    main.write_text('''
extern unsigned long root(unsigned long);
int main(void) {
 for(unsigned long n=0;n<4096;n++)if(root(n)!=((n*13+17)^31))return 1;
 return 0;
}
''')
    subprocess.run(['clang-18', '-Wno-override-module', main, packaged, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_native_function_address_needs_no_callable_debug_prototype(tmp_path):
    source, packaged, obj = (tmp_path/n for n in ('source.ll', 'load.bc', 'program.o'))
    source.write_text('''target triple = "bpf"
@pointer = external global ptr
; Deliberately no debug prototype: the operand is an address, not a call.
declare void @assembly_target(i64, ptr) section ".ksyms"
@references = constant [2 x ptr] [ptr @assembly_target, ptr @assembly_target]
@encoded_references = constant [2 x i64] [i64 ptrtoint (ptr @assembly_target to i64), i64 add (i64 ptrtoint (ptr @assembly_target to i64), i64 4096)]
@self_alias = internal alias void(i64), ptr @root
define void @root(i64 %n) {
 store ptr @assembly_target, ptr @pointer
 %address_bits = add i64 ptrtoint (ptr @assembly_target to i64), add (i64 ptrtoint (ptr @assembly_target to i64), i64 4096)
 store i64 %address_bits, ptr @pointer
 store ptr @root, ptr @pointer
 store ptr @self_alias, ptr @pointer
 call void @private_helper()
 %done = icmp eq i64 %n, 0
 br i1 %done, label %end, label %recurse
recurse:
 %next = sub i64 %n, 1
 call void @root(i64 %next)
 call void @self_alias(i64 %next)
 br label %end
end:
 ret void
}
define internal void @private_helper() {
 store ptr @private_helper, ptr @pointer
 ret void
}
''')
    for native_entry in (False, True):
        subprocess.run([build('../aot/census_unit.cpp'),
                        *(['--native-entry', '.text'] if native_entry else []),
                        source, 'root', packaged], check=True)
        text = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
        assert re.search(r'@__ebpfos_native_address[^ ]* = external', text)
        assert '!"ksym:name:assembly_target"' in text
        assert 'declare void @assembly_target(' not in text
        assert ('!"ksym:name:root"' in text) == native_entry
        assert ('store ptr @root,' in text) != native_entry
        assert ('store ptr @self_alias,' in text) != native_entry
        assert 'store ptr @private_helper,' in text
        assert '!"ksym:name:private_helper"' not in text
        assert 'call void @root(i64 %next)' in text
        assert 'call void @self_alias(i64 %next)' in text
        assert '@self_alias = internal alias void (i64), ptr @root' in text
        subprocess.run(['llc-18', '-mtriple=bpf', '-filetype=obj', packaged, '-o', obj], check=True)
        symbols = subprocess.check_output(['llvm-nm-18', obj], text=True)
        assert 'U __ebpfos_native_address' in symbols
    # A block address names a location inside the translated body, not the
    # original entry. Preserve its structural Function operand and leave
    # actual block-address emission to the backend.
    source.write_text(source.read_text().replace('store ptr @root,',
        'store ptr blockaddress(@root, %end),'))
    subprocess.run([build('../aot/census_unit.cpp'), '--native-entry', '.text',
                    source, 'root', packaged], check=True)
    text = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
    assert 'blockaddress(@root, %end)' in text
    # An ifunc resolver is also a structural function operand. Its selected
    # private target keeps its local identity; this is IR validation only.
    source.write_text('''target triple = "bpf"
@indirect = ifunc void(), ptr @root
define ptr @root() { ret ptr @private_target }
define internal void @private_target() { ret void }
''')
    subprocess.run([build('../aot/census_unit.cpp'), '--native-entry', '.text',
                    source, 'root', packaged], check=True)
    text = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
    assert '@indirect = ifunc void (), ptr @root' in text
    assert 'ret ptr @private_target' in text
    # --native-entry already identifies an original ELF symbol. Literal
    # triple underscores in that definition are not a CO-RE flavor suffix.
    source.write_text('target triple = "bpf"\n'
        'define ptr @root___literal() { ret ptr @root___literal }\n')
    subprocess.run([build('../aot/census_unit.cpp'), '--native-entry', '.text',
                    source, 'root___literal', packaged], check=True)
    text = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
    assert '!"ksym:name:root___literal"' in text
    assert '!"ksym:name:root"' not in text


def test_native_address_aliases_resolve_every_operand(tmp_path):
    from pathlib import Path
    from tests.toolchain import libbpf
    root=Path(__file__).resolve().parents[2]
    library=libbpf()
    source=tmp_path/'aliases.c'
    source.write_text(r'''
#include <stdio.h>
#include <string.h>
static FILE *symbol_fopen(const char *, const char *);
static int counted_strcmp(const char *, const char *);
#define fopen symbol_fopen
#define strcmp counted_strcmp
'''+'#include "'+str(root/'kernel/tools/lib/bpf/libbpf.c')+'"\n'+r'''
#undef fopen
#undef strcmp
#include <assert.h>
static const char *symbol_rows;
static unsigned long comparisons;
static FILE *symbol_fopen(const char *path, const char *mode)
{
 if (!strcmp(path,"/proc/kallsyms"))
  return fmemopen((void *)symbol_rows,strlen(symbol_rows),"r");
 return fopen(path,mode);
}
static int counted_strcmp(const char *left,const char *right)
{
 ++comparisons;return strcmp(left,right);
}
int main(void)
{
 struct btf *btf=btf__new_empty();
 assert(!libbpf_get_error(btf));
 int type=btf__add_const(btf,0);
 int first=btf__add_var(btf,"first_address",BTF_VAR_GLOBAL_EXTERN,type);
 int second=btf__add_var(btf,"second_address",BTF_VAR_GLOBAL_EXTERN,type);
 int literal=btf__add_var(btf,"literal___native",BTF_VAR_GLOBAL_EXTERN,type);
 assert(type>0&&first>0&&second>0&&literal>0);
 struct extern_desc ext[]={
  {.type=EXT_KSYM,.name="first_address",.essent_name="native_target",.btf_id=first},
  {.type=EXT_KSYM,.name="second_address",.essent_name="native_target",.btf_id=second},
  {.type=EXT_KSYM,.name="literal___native",.btf_id=literal},
 };
 struct bpf_object object={.btf=btf,.externs=ext,.nr_extern=3};
 symbol_rows="111 T native_target\n111 T native_target\n";
 assert(!bpf_object__read_kallsyms_file(&object));
 assert(ext[0].is_set&&ext[1].is_set&&!ext[2].is_set);
 assert(ext[0].ksym.addr==0x111&&ext[1].ksym.addr==0x111);
 symbol_rows="222 D literal\n";assert(!bpf_object__read_kallsyms_file(&object));
 assert(!ext[2].is_set);
 symbol_rows="333 D literal___native\n";assert(!bpf_object__read_kallsyms_file(&object));
 assert(ext[2].is_set&&ext[2].ksym.addr==0x333);
 symbol_rows="444 T native_target\n";
 assert(bpf_object__read_kallsyms_file(&object)==-EINVAL);
 int proto=btf__add_func_proto(btf,0);
 int function=btf__add_func(btf,"ignored_function",BTF_FUNC_GLOBAL,proto);
 assert(proto>0&&function>0);
 struct extern_desc ignored[]={
  {.type=EXT_KSYM,.name="function",.essent_name="native_target",.btf_id=function},
  {.type=EXT_KCFG,.name="config",.essent_name="native_target",.btf_id=first},
  {.type=EXT_KSYM,.name="absent",.btf_id=first,.is_weak=true},
 };
 object.externs=ignored;object.nr_extern=3;symbol_rows="111 T native_target\n";
 assert(!bpf_object__read_kallsyms_file(&object));
 assert(!ignored[0].is_set&&!ignored[1].is_set&&!ignored[2].is_set);
 /* Unrelated symbols must not scan every operand; exercise the actual
  * index builder, parser and callback without a timing threshold. */
 enum { size=1024 };
 struct extern_desc *many=calloc(size,sizeof(*many));
 char (*names)[32]=calloc(size,sizeof(*names));char *rows=NULL;size_t bytes=0;
 FILE *stream=open_memstream(&rows,&bytes);assert(many&&names&&stream);
 for(unsigned i=0;i<size;++i) {
  snprintf(names[i],sizeof(names[i]),"needed_%04u",size-i);
  many[i]=(struct extern_desc){.type=EXT_KSYM,.name=names[i],.btf_id=first};
  fprintf(stream,"%x D unrelated_%04u\n",i+1,i);
 }
 assert(!fclose(stream));symbol_rows=rows;object.externs=many;object.nr_extern=size;
 comparisons=0;assert(!bpf_object__read_kallsyms_file(&object));
 assert(comparisons < size*size/4);
 for(unsigned i=0;i<size;++i)assert(!many[i].is_set);
 object.nr_extern=0;assert(!bpf_object__read_kallsyms_file(&object));
 object.nr_extern=-1;assert(bpf_object__read_kallsyms_file(&object)==-ENOMEM);
 free(rows);free(names);free(many);btf__free(btf);return 0;
}
''')
    objects=[p for p in sorted((library.parent/'staticobjs').glob('*.o'))
             if p.name!='libbpf.o' and (root/'kernel/tools/lib/bpf'/(p.stem+'.c')).is_file()]
    assert objects
    subprocess.run(['gcc','-D_GNU_SOURCE','-O2','-Werror=alloc-size-larger-than=9223372036854775807',source,
        '-I'+str(library.parent.parent/'uapi'),'-I'+str(root/'kernel/tools/include'),
        '-I'+str(root/'kernel/tools/include/uapi'),'-I'+str(root/'kernel/tools/lib'),
        *objects,'-lelf','-lz','-lzstd','-o',tmp_path/'aliases'],check=True)
    subprocess.run([tmp_path/'aliases'],check=True)


@pytest.mark.parametrize('prototype,arguments', [
    ('void', ''),
    ('i64', 'ptr %p, i64 %n'),
    ('{i64, i64}', '[2 x i64] %v'),
])
def test_native_direct_declaration_reaches_backend_without_source_di(tmp_path, prototype, arguments):
    source, load, obj = (tmp_path/n for n in ('source.ll', 'load.bc', 'program.o'))
    types = ', '.join(part.strip().rsplit(' ', 1)[0] for part in arguments.split(', '))
    values = ', '.join(part.strip().rsplit(' ', 1)[0]+' zeroinitializer' for part in arguments.split(', ')) if arguments else ''
    source.write_text('target triple = "bpf"\n'
        f'declare {prototype} @native_assembly({types}) section ".ksyms"\n'
        f'define void @root() {{ call {prototype} @native_assembly({values})\nret void }}\n')
    subprocess.run([build('../aot/census_unit.cpp'), source, 'root', load], check=True)
    text = subprocess.check_output(['llvm-dis-18', load, '-o', '-'], text=True)
    assert '!DISubprogram(name: "native_assembly", linkageName: "native_assembly"' in text
    assert '!DISubprogram(name: "root", linkageName: "root"' in text
    assert '!"ksym:name:native_assembly"' in text
    result = subprocess.run(['llc-18', '-mtriple=bpf', '-filetype=obj', load, '-o', obj], capture_output=True)
    if prototype.startswith('{'):
        assert result.returncode and b'only small returns supported' in result.stderr
    else:
        result.check_returncode()
        names = subprocess.check_output([build('../aot/native_functions.c'), obj], text=True).splitlines()
        assert 'native_assembly' in names
        assert 'root' in names


@pytest.mark.parametrize('kind', ['address', 'typed', 'function'])
def test_extern_bookkeeping_without_a_source_int_type(tmp_path, kind):
    from pathlib import Path
    from tests.toolchain import ROOT, libbpf
    from tools.componentizer.tests.test_abi_frame_types import btf_types
    source, obj = tmp_path/'source.c', tmp_path/'source.o'
    declarations = {
        'address': ('extern const void native_symbol __attribute__((section(".ksyms")));'
                    'extern const void optional_symbol __attribute__((section(".ksyms"),weak));',
                    '(unsigned long)&native_symbol + (unsigned long)&optional_symbol'),
        'typed': ('extern unsigned long native_symbol __attribute__((section(".ksyms")));',
                  'native_symbol'),
        'function': ('extern unsigned long native_symbol(unsigned long) __attribute__((section(".ksyms")));',
                     'native_symbol(9UL)'),
    }
    declaration, expression = declarations[kind]
    source.write_text(declaration+'\n__attribute__((section("component/root"))) '
        'unsigned long root(void){return '+expression+';}\n')
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',source,'-o',obj],check=True)
    assert not any(t['kind']==1 and t['target']==4 for t in btf_types(obj).values())
    check = tmp_path/'check.c'
    check.write_text(r'''#include <assert.h>
#include <string.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
int main(int argc,char **argv) {
 struct bpf_object *object=bpf_object__open_file(argv[1],NULL);
 assert(!libbpf_get_error(object));
 const struct btf *types=bpf_object__btf(object);
 int function=!strcmp(argv[2],"function"), scalar=0, weak=0;
 int optional=btf__find_by_name_kind(types,"optional_symbol",BTF_KIND_VAR);
 int id=btf__find_by_name_kind(types,function?"dummy_ksym":"native_symbol",BTF_KIND_VAR);
 assert(id>0);
 const struct btf_type *variable=btf__type_by_id(types,id);
 assert(variable->type);
 const struct btf_type *type=btf__type_by_id(types,variable->type);
 assert(btf_is_int(type) && type->size==4 && btf_int_bits(type)==32);
 int symbol=btf__find_by_name_kind(types,"native_symbol",function?BTF_KIND_FUNC:BTF_KIND_VAR);
 assert(symbol>0);
 for(unsigned i=1;i<btf__type_cnt(types);++i) {
  const struct btf_type *tag=btf__type_by_id(types,i);
  if(btf_is_decl_tag(tag) && tag->type==(unsigned)symbol &&
     !strcmp(btf__name_by_offset(types,tag->name_off),"ksym:scalar"))scalar=1;
  if(btf_is_decl_tag(tag) && tag->type==(unsigned)optional &&
     !strcmp(btf__name_by_offset(types,tag->name_off),"ksym:weak"))weak=1;
  if(btf_is_decl_tag(tag) && tag->type==(unsigned)symbol)
   assert(strcmp(btf__name_by_offset(types,tag->name_off),"ksym:weak"));
 }
 assert(scalar==!strcmp(argv[2],"address"));
 assert(weak==!strcmp(argv[2],"address"));
 bpf_object__close(object);return 0;
}
''')
    library=libbpf();binary=tmp_path/'check'
    subprocess.run(['clang-18','-O2','-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(ROOT/'kernel/tools/include/uapi'),check,library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary,obj,kind],check=True)


@pytest.mark.parametrize('retained_definition', [False, True])
@pytest.mark.parametrize('readonly', [False, True])
def test_imported_native_storage_overrides_unused_source_witness(tmp_path, retained_definition, readonly):
    root, helper = tmp_path/'root.ll', tmp_path/'helper.ll'
    root.write_text("""target triple = "x86_64-pc-linux-gnu"
@slot = weak_odr dso_local global i64 0, section ".init.data"
define i64 @root(i64 %x) {
 %v = call fastcc i64 @helper(i64 %x)
 ret i64 %v
}
declare fastcc i64 @helper(i64)
""")
    helper.write_text("""target triple = "x86_64-pc-linux-gnu"
@slot = external global i64, section ".ksyms"
define fastcc i64 @helper(i64 %x) {
 %old = load i64, ptr @slot
 store i64 %x, ptr @slot
 %result = add i64 %old, %x
 ret i64 %result
}
""")
    if retained_definition:
        # An older composed provider can retain the caller witness instead
        # of its callee declaration. Composition order must not copy Linux
        # storage when this provider is consumed before its refresh.
        helper.write_text(helper.read_text().replace(
            '@slot = external global i64, section ".ksyms"',
            '@slot = weak_odr global i64 0, section ".ref.data"'))
    if readonly:
        root.write_text(root.read_text().replace('global i64', 'constant i64'))
        helper.write_text(helper.read_text().replace('global i64', 'constant i64')
                          .replace(' store i64 %x, ptr @slot'+chr(10), ''))
    providers, native = tmp_path/'providers.json', tmp_path/'native.txt'
    providers.write_text(json.dumps({'helper':str(helper)}))
    native.write_text('helper'+chr(10))
    output = tmp_path/'resolved.bc'
    subprocess.run([build('../aot/source_imports.cpp'), root, output, providers, native], check=True)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    kind = 'constant' if readonly else 'global'
    assert '@slot = external '+kind+' i64, section ".ksyms"' in text
    assert '.init.data' not in text and '.ref.data' not in text
    main = tmp_path/'main.c'
    main.write_text('unsigned long slot=19; extern unsigned long root(unsigned long); '
                    'int main(void){return root(7)!=26 || slot!='+('19' if readonly else '7')+';}')
    subprocess.run(['clang-18', main, output, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)

@pytest.mark.parametrize("right_target", ["native_right", "native_left"])
def test_composed_native_function_addresses_keep_distinct_identities(tmp_path, right_target):
    tool = build('../aot/census_unit.cpp')
    providers = {}
    for name in ('left', 'right'):
        target = 'native_left' if name == 'left' else right_target
        source, packaged = tmp_path/(name+'.ll'), tmp_path/(name+'.bc')
        source.write_text(chr(10).join(['target triple = "bpf"',
            'declare void @'+target+'()',
            'define ptr @'+name+'() { ret ptr @'+target+' }', '']))
        subprocess.run([tool, source, name, packaged], check=True)
        providers[name] = str(packaged)
    paths = tmp_path/'providers.json'
    paths.write_text(json.dumps(providers))
    native = tmp_path/'native.txt'
    native.write_text('')
    source, output = tmp_path/'root.ll', tmp_path/'root.bc'
    source.write_text(chr(10).join(['target triple = "bpf"',
        'declare ptr @left()', 'declare ptr @right()', 'define i32 @root() {',
        ' %a = call ptr @left()', ' %b = call ptr @right()',
        ' %same = icmp eq ptr %a, %b', ' %r = zext i1 %same to i32',
        ' ret i32 %r', '}', '']))
    subprocess.run([tool, '--imports', paths, native, source, 'root', output],
                   check=True)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    symbols = re.findall(r'^@([^ ]+) = external global i8, section ".ksyms"', text, re.M)
    # Bind distinct native address relocations, then execute the composed body.
    main = tmp_path/'main.c'
    main.write_text(chr(10).join(
        ['extern int root(void); int main(void) { return root() != '+
         str(int(right_target == 'native_left'))+'; }']+
        ['char address'+str(i)+' __asm__("'+symbol+'");'
         for i, symbol in enumerate(symbols)]+['']))
    subprocess.run(['clang-18', '-Wno-override-module', main, output,
                    '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
