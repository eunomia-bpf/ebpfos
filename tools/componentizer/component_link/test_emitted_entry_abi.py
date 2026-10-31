#!/usr/bin/env python3
"""Compare emitted-type planning with the actual L1 cold type comparator."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def main():
    source = (ROOT / 'kernel/kernel/ebpfos/function_contract.h').read_text()
    def definition(name):
        start = source.index('static bool ' + name + '(')
        return source[start:source.index('\n}\n', start) + 3]
    comparator = '#include \"function_layout.h\"\n' + definition('cell_register_type')
    # The comparator now calls the common aggregate-return classifier. Compile
    # its real implementation and size resolver rather than stub the result.
    btf_source = (ROOT / 'kernel/kernel/bpf/btf.c').read_text()
    start = btf_source.index('static const struct btf_type *\n__btf_resolve_size(')
    sizes = btf_source[start:btf_source.index('\nstatic u32 btf_resolved_type_id(', start)]
    start = btf_source.index('static u32 btf_integer_return_mask(')
    returns = btf_source[start:btf_source.index('\nint btf_distill_func_proto(', start)]
    depth = next(line for line in btf_source.splitlines() if line.startswith('#define MAX_RESOLVE_DEPTH '))
    native = r'''
#include <stdbool.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <bpf/btf.h>
typedef __u32 u32;
#define U32_MAX ((__u32)-1)
#define IS_ENABLED(x) 1
#define btf_type_by_id btf__type_by_id
#define btf_name_by_offset btf__name_by_offset
#define btf_type_vlen btf_vlen
#define btf_type_kflag btf_kflag
#define btf_type_is_ptr btf_is_ptr
#define btf_type_is_int btf_is_int
#define btf_type_is_array btf_is_array
#define btf_type_is_struct btf_is_struct
#define btf_type_array btf_array
#define btf_type_member btf_members
#define __btf_member_bit_offset(t,m) btf_member_bit_offset(t,(m)-btf_members(t))
#define __btf_member_bitfield_size(t,m) btf_member_bitfield_size(t,(m)-btf_members(t))
#define is_power_of_2(x) ((x) && !((x) & ((x)-1)))
#define GENMASK(high,low) ((~0UL << (low)) & (~0UL >> (63-(high))))
#define hweight32(x) __builtin_popcount(x)
#define ERR_PTR(error) ((void *)(intptr_t)(error))
#define IS_ERR(pointer) ((uintptr_t)(pointer) >= (uintptr_t)-4095)
#define btf_is_any_enum(t) (btf_is_enum(t) || btf_is_enum64(t))
static const struct btf_type *skip(struct btf *b, u32 id, u32 *unused) {
 const struct btf_type *t = btf__type_by_id(b, id);
 while (t && (btf_is_mod(t) || btf_is_typedef(t))) t = btf__type_by_id(b, t->type);
 return t;
}
#define btf_type_skip_modifiers skip
'''
    native += depth + '\n' + sizes + returns
    native += '#include "function_scalar_record_abi.h"\n#include "function_scalar_span.h"\n'
    native += comparator
    native += r'''
int kernel_register_type(struct btf *a, unsigned ai, struct btf *b, unsigned bi, int input) {
 return cell_register_type(a, ai, b, bi, input);
}
'''
    harness = r'''
#include "native_entry_abi.h"
#include <bpf/libbpf.h>
#include <cstdio>
extern "C" int kernel_register_type(btf *, unsigned, btf *, unsigned, int);
struct Description { btf *types; unsigned function; };
Description make(unsigned variant) {
 btf *b = btf__new_empty();
 int word = btf__add_int(b, "unsigned long", 8, 0);
 int signedWord = btf__add_int(b, "long", 8, BTF_INT_SIGNED);
 int i32 = btf__add_int(b, "int", 4, BTF_INT_SIGNED);
 int byte = btf__add_int(b, "unsigned char", 1, 0);
 int ptr = btf__add_ptr(b, 0), arg = variant == 3 ? word : ptr;
 if (variant == 4) arg = btf__add_ptr(b, btf__add_const(b, 0));
 if (variant == 8) arg = btf__add_ptr(b, btf__add_volatile(b, 0));
 if (variant == 9) arg = btf__add_ptr(b, btf__add_type_tag(b, "rcu", 0));
 int callback = btf__add_func_proto(b, variant == 1 ? word : i32);
 btf__add_func_param(b, variant == 10 ? "renamed" : "object", arg);
 if (variant == 2) btf__add_func_param(b, "extra", i32);
 if (variant == 11) btf__add_func_param(b, "", 0);
 ptr = btf__add_ptr(b, callback);
 int record = btf__add_struct(b, "holder", variant == 5 ? 24 : 16);
 btf__add_field(b, "value", variant == 7 ? signedWord : word, 0, 0);
 btf__add_field(b, "callback", ptr, variant == 6 ? 72 : 64, 0);
 if (variant == 18) record = btf__add_typedef(b, "holder_alias", record);
 int object = btf__add_ptr(b, record), input = object;
 if (variant == 12) input = btf__add_ptr(b, btf__add_array(b, word, byte, 16));
 if (variant == 13) input = word;
 if (variant == 17) input = btf__add_ptr(b, btf__add_const(b, record));
 int result = variant == 14 ? word : variant == 16 ? btf__add_ptr(b, 0) : variant == 19 ? object : i32;
 int proto = btf__add_func_proto(b, result);
 btf__add_func_param(b, "object", input);
 btf__add_func_param(b, "count", variant == 15 ? i32 : word);
 int function = btf__add_func(b, "target", BTF_FUNC_GLOBAL, proto);
 return {b, unsigned(function)};
}
int main() {
 const char *names[] = {"equal", "callback_result", "callback_arity", "callback_argument",
  "const", "record_size", "field_offset", "field_signedness", "volatile", "type_tag",
  "parameter_name", "callback_varargs", "byte_window", "erased_scalar_input",
  "result_width", "scalar_width", "unknown_pointer_result", "root_const", "typedef"};
 auto a = make(0);
 for (unsigned i = 0; i < sizeof(names)/sizeof(names[0]); ++i) {
  auto b = make(i);
  const auto *x = btf__type_by_id(a.types, btf__type_by_id(a.types,a.function)->type);
  const auto *y = btf__type_by_id(b.types, btf__type_by_id(b.types,b.function)->type);
  bool kernel = kernel_register_type(a.types,x->type,b.types,y->type,false);
  for (unsigned j = 0; j < btf_vlen(x); ++j)
   kernel &= kernel_register_type(a.types,btf_params(x)[j].type,b.types,btf_params(y)[j].type,true);
  bool emitted = ebpfos::component_link::entryTypeRefusal(a.types,a.function,b.types,b.function).empty();
  bool expected = i == 0 || i == 10 || i == 13 || i == 18;
  std::printf("%s,%u,%u,%u\n",names[i],emitted,kernel,expected);
  if (emitted != expected || emitted != kernel) return 1;
  btf__free(b.types);
 }
 // Equal pointer declarations are not a verifier-proven return capability.
 for (unsigned variant : {16u, 19u}) {
  auto p = make(variant), q = make(variant);
  auto *x = btf__type_by_id(p.types,btf__type_by_id(p.types,p.function)->type);
  auto *y = btf__type_by_id(q.types,btf__type_by_id(q.types,q.function)->type);
  bool kernel = kernel_register_type(p.types,x->type,q.types,y->type,false);
  bool emitted = ebpfos::component_link::entryTypeRefusal(p.types,p.function,q.types,q.function).empty();
  std::printf("equal_pointer_result_%u,%u,%u,0\n",variant,emitted,kernel);
  if (kernel || emitted) return 1;
  btf__free(p.types);btf__free(q.types);
 }
 auto variadic=[](bool tail,bool guarantee,bool namedMarker=false) {
  btf *b=btf__new_empty();int word=btf__add_int(b,"long",8,BTF_INT_SIGNED);
  int proto=btf__add_func_proto(b,word);btf__add_func_param(b,"x",word);
  if(tail)btf__add_func_param(b,namedMarker?"invalid":"",0);
  int function=btf__add_func(b,"tail_target",BTF_FUNC_GLOBAL,proto);
  if(guarantee)btf__add_decl_tag(b,"native:variadic_tail_unused",function,-1);
  return Description{b,unsigned(function)};
 };
 for(unsigned mode=0;mode<5;++mode) {
  auto p=variadic(mode!=3,mode!=2&&mode!=3);
  auto q=variadic(true,mode!=1,mode==4);
  auto refusal=ebpfos::component_link::entryTypeRefusal(p.types,p.function,q.types,q.function);
  bool expected=mode==0||mode==2;
  if(refusal.empty()!=expected)return 2;
  btf__free(p.types);btf__free(q.types);
 }
 btf__free(a.types);
}
'''
    with tempfile.TemporaryDirectory(prefix='emitted-entry-abi-') as directory:
        folder = Path(directory)
        (folder / 'kernel.c').write_text(native)
        (folder / 'test.cpp').write_text(harness)
        includes = ['-I', str(ROOT / 'kernel/tools/lib'),
                    '-I', str(ROOT / 'kernel/tools/include'),
                    '-I', str(ROOT / 'tools/componentizer/component_link'),
                    '-I', str(ROOT / 'kernel/kernel/ebpfos')]
        subprocess.run(['clang-18', '-O2', *includes, '-c', folder / 'kernel.c',
                        '-o', folder / 'kernel.o'], check=True)
        subprocess.run(['clang++-18', '-O2', '-std=c++17', *includes,
                        folder / 'test.cpp', folder / 'kernel.o', '-l:libbpf.so.1',
                        '-lelf', '-lz', '-o', folder / 'test'], check=True)
        subprocess.run([folder / 'test'], check=True)
