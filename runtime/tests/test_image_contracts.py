"""The component scope reader retains every member's own assumptions."""
import json
import subprocess

from tests.toolchain import build
from runtime.link.image import compile_trusted


def test_component_scope_records(tmp_path):
    source = tmp_path/'component.c'
    source.write_text('long first(long x){return x+1;} long second(long x){return x+2;}')
    ir, obj, btf = (tmp_path/name for name in ('component.bc', 'component.o', 'image.btf'))
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-emit-llvm',
                    '-c', source, '-o', ir], check=True)
    subprocess.run(['llc-18', '-filetype=obj', ir, '-o', obj], check=True)
    subprocess.run(['llvm-objcopy-18', '--dump-section', '.BTF='+str(btf), obj], check=True)
    tool = build('scope/arguments.cpp')
    records = [json.loads(line) for line in subprocess.check_output(
        [tool, '--component-records', btf, ir], text=True).splitlines()]
    assert {r['function'] for r in records} == {'first', 'second'}
    assert all(r['scope_body_without_narrowing'] and not r['D_candidate'] for r in records)
    # An absent source-policy record stays absent; scalar body classification
    # does not manufacture a declared scope or a verifier admission.
    assert all(r['scope_record_status'] == 'absent' for r in records)


def test_component_loads_original_native_prototype(tmp_path):
    source = tmp_path/'slots.c'
    source.write_text('long slots(unsigned char a, unsigned short b, unsigned int c) {return a+b+c;}')
    ir = tmp_path/'slots.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', ir], check=True)
    compile_trusted([dict(ir=str(ir), function='slots', target='slots', tier='trusted')],
                    tmp_path/'load', driver=build('whole_kernel/batch_driver.cpp'), codegen='llc-18')
    text = subprocess.check_output(['llvm-dis-18', tmp_path/'load/component-0.load.bc', '-o', '-'], text=True)
    assert '__wk_load_test' not in text
    entry = next(line for line in text.splitlines() if line.startswith('define ') and '@slots(' in line)
    assert 'i8 noundef zeroext' in entry and 'i16 noundef zeroext' in entry and 'i32 noundef' in entry
    assert 'section "component/slots"' in entry
    assert 'component.entry/slots' in text
    assert 'load volatile' not in text


def test_callable_program_sections_relocate_from_original_code(tmp_path):
    """A previously relocated entry remains a pristine callee of later roots."""
    from tests.toolchain import ROOT, libbpf
    source = tmp_path/'calls.c'
    source.write_text(r'''
#define ENTRY(name) __attribute__((noinline,section("component/" name)))
__attribute__((noinline)) long helper(long x){return x+7;}
ENTRY("leaf") long leaf(long x){return helper(x)+13;}
ENTRY("caller") long caller(long x){return leaf(x)+17;}
ENTRY("again") long again(long x){return leaf(x)+leaf(x+1);}
ENTRY("address") void *address(void){return (void *)leaf;}
char _license[] __attribute__((section("license")))="GPL";
''')
    obj = tmp_path/'calls.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-fno-optimize-sibling-calls',
                    '-c', source, '-o', obj], check=True)
    check = tmp_path/'check.c'
    check.write_text('#include "'+str(ROOT/'kernel/tools/lib/bpf/libbpf.c')+'"\n'+r'''
#include <assert.h>
struct original {const char *name;struct bpf_insn *code;size_t count;};
static void check(struct bpf_object *obj,struct original *saved,
                  const char *root,const char *const *order,size_t count)
{
 struct bpf_program *p=bpf_object__find_program_by_name(obj,root);assert(p);
 size_t off=0;
 for(size_t part=0;part<count;part++) {
  struct original *original=NULL;
  for(size_t n=0;n<obj->nr_programs;n++)if(!strcmp(saved[n].name,order[part]))original=&saved[n];
  assert(original);
  for(size_t n=0;n<original->count;n++) {
   struct bpf_insn expected=original->code[n],actual=p->insns[off+n];
   if(insn_is_subprog_call(&actual)||insn_is_pseudo_func(&actual)) {
    assert((long)(off+n)+actual.imm+1>=0);
    assert((size_t)((long)(off+n)+actual.imm+1)<p->insns_cnt);
    expected.imm=actual.imm;expected.src_reg=actual.src_reg;
   }
   assert(!memcmp(&expected,&actual,sizeof(actual)));
  }
  off+=original->count;
 }
 assert(off==p->insns_cnt);
}
int main(int argc,char **argv)
{
 assert(argc==2);
 assert(libbpf_register_prog_handler("component/",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,NULL)>=0);
 struct bpf_object *obj=bpf_object__open_file(argv[1],NULL);assert(!libbpf_get_error(obj));
 struct original *saved=calloc(obj->nr_programs,sizeof(*saved));assert(saved);
 for(size_t n=0;n<obj->nr_programs;n++) {
  struct bpf_program *p=&obj->programs[n];saved[n].name=p->name;
  saved[n].count=p->sec_insn_cnt;saved[n].code=malloc(p->sec_insn_cnt*BPF_INSN_SZ);assert(saved[n].code);
  memcpy(saved[n].code,p->insns,p->sec_insn_cnt*BPF_INSN_SZ);
 }
 assert(!bpf_object__relocate(obj,NULL));
 const char *leaf[]={"leaf","helper"},*caller[]={"caller","leaf","helper"};
 const char *again[]={"again","leaf","helper"},*address[]={"address","leaf","helper"};
 check(obj,saved,"leaf",leaf,ARRAY_SIZE(leaf));check(obj,saved,"caller",caller,ARRAY_SIZE(caller));
 check(obj,saved,"again",again,ARRAY_SIZE(again));check(obj,saved,"address",address,ARRAY_SIZE(address));
 for(size_t n=0;n<obj->nr_programs;n++)free(saved[n].code);
 free(saved);bpf_object__close(obj);
}
''')
    library = libbpf()
    binary = tmp_path/'check'
    subprocess.run(['cc', '-O1', '-I'+str(library.parent.parent/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'), '-I'+str(ROOT/'kernel/tools/lib/bpf'),
                    '-I'+str(ROOT/'kernel/tools/include'), '-I'+str(ROOT/'kernel/tools/include/uapi'),
                    check, *[p for p in sorted((library.parent/'staticobjs').glob('*.o'))
                             if p.name not in ('libbpf.o', 'libbpf-in.o') and not p.name.startswith('fixdep')],
                    '-lelf', '-lz', '-lzstd', '-o', binary], check=True)
    subprocess.run([binary, obj], check=True)
