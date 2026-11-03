"""Actual verifier helper keeps ABI mappings and cached proof facts distinct."""
from pathlib import Path
import subprocess
from tests.toolchain import libbpf
from runtime.tests.test_verifier_stack_masks import definition
ROOT=Path(__file__).resolve().parents[2]









def test_native_named_word_width(tmp_path):
    """The actual native-width reader follows BTF, including qualifiers."""
    text=(ROOT/'kernel/kernel/bpf/verifier.c').read_text()
    header=(ROOT/'kernel/include/linux/bpf_native_abi.h').read_text()
    arg=header[header.index('struct bpf_native_arg {'):header.index('struct bpf_native_abi {')]
    scalar=definition((ROOT/'kernel/include/linux/btf.h').read_text(),'static inline bool btf_type_is_scalar(')
    helper=definition(text,'static u32 native_scalar_bits(')+definition(text,'static u32 native_named_input_bytes(')+definition(text,'static u32 native_scalar_result_bytes(')
    source=tmp_path/'named.c'
    source.write_text(r'''
#include <bpf/btf.h>
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
typedef uint32_t u32;typedef uint8_t u8;typedef int8_t s8;
#define btf_type_is_int btf_is_int
#define btf_type_is_enum btf_is_any_enum
#define btf_type_kflag btf_kflag
static const struct btf_type *btf_type_skip_modifiers(const struct btf *b,u32 id,void *unused) {
 int resolved=btf__resolve_type(b,id);return resolved>0?btf__type_by_id(b,resolved):0;
}
'''+arg+scalar+helper+r'''
int main(void) {
 struct btf *b=btf__new_empty();assert(b);
 int word=btf__add_int(b,"unsigned long",8,0);
 int integer=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 int tiny=btf__add_int(b,"short",2,BTF_INT_SIGNED);
 int byte=btf__add_int(b,"signed char",1,BTF_INT_SIGNED),boolean=btf__add_int(b,"_Bool",1,BTF_INT_BOOL);
 int packed_enum=btf__add_enum(b,"packed_tag",1);btf__add_enum_value(b,"one",1);
 int alias=btf__add_typedef(b,"alias",integer),qualified=btf__add_const(b,alias);
 int enumeration=btf__add_enum(b,"tag",4);btf__add_enum_value(b,"value",1);
 int bit7=btf__add_int(b,"bit7",1,BTF_INT_SIGNED);
 int pointer=btf__add_ptr(b,integer),record=btf__add_struct(b,"record",4);
 btf__add_field(b,"field",integer,0,0);
 struct bpf_native_arg arg={.type_id=integer};
 assert(native_named_input_bytes(b,&arg)==4);
 assert(native_scalar_result_bytes(btf__type_by_id(b,integer))==4);
 assert(native_scalar_result_bytes(btf_type_skip_modifiers(b,qualified,0))==4);
 assert(native_scalar_result_bytes(btf__type_by_id(b,enumeration))==4);
 assert(native_scalar_result_bytes(btf__type_by_id(b,word))==8);
 assert(native_scalar_result_bytes(btf__type_by_id(b,boolean))==1);
 assert(native_scalar_result_bytes(btf__type_by_id(b,byte))==1);
 assert(native_scalar_result_bytes(btf__type_by_id(b,tiny))==2);
 assert(native_scalar_result_bytes(btf__type_by_id(b,packed_enum))==1);
 assert(native_scalar_result_bytes(btf__type_by_id(b,pointer))==8);
 assert(native_scalar_result_bytes(btf__type_by_id(b,record))==8);
 arg.type_id=qualified;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=enumeration;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=word;assert(native_named_input_bytes(b,&arg)==8);
 arg.type_id=tiny;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=byte;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=boolean;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=packed_enum;assert(native_named_input_bytes(b,&arg)==4);
 bool sign;assert(native_scalar_bits(btf__type_by_id(b,byte),&sign)==8&&sign);
 assert(native_scalar_bits(btf__type_by_id(b,boolean),&sign)==1&&!sign);
 arg.type_id=pointer;assert(native_named_input_bytes(b,&arg)==8);
 arg.type_id=record;assert(native_named_input_bytes(b,&arg)==8);
 *(__u32 *)(btf__type_by_id(b,bit7)+1)=(BTF_INT_SIGNED<<24)|7;
 arg.type_id=bit7;assert(native_named_input_bytes(b,&arg)==8);
 assert(native_scalar_result_bytes(btf__type_by_id(b,bit7))==8);
 btf__free(b);return 0;
}
''')
    library=libbpf();binary=tmp_path/'named'
    subprocess.run(['clang-18','-O2','-Wall','-Werror','-I'+str(library.parent.parent/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'),source,library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_linked_values_preserve_native_input_permission(tmp_path):
    """Run actual value propagation; numeric-range helpers are inert here."""
    text=(ROOT/'kernel/kernel/bpf/verifier.c').read_text()
    helpers=definition(text,'static void copy_register_state(')
    helpers+=definition(text,'static void zext_32_to_64(')
    helpers+=definition(text,'static void sync_linked_regs(')
    source=tmp_path/'linked.c'
    source.write_text(r'''
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>
typedef uint8_t u8;typedef uint32_t u32;typedef int32_t s32;typedef int64_t s64;
#define SCALAR_VALUE 1
#define BPF_ADD_CONST64 (1U<<31)
#define BPF_ADD_CONST32 (1U<<30)
#define BPF_ADD_CONST (BPF_ADD_CONST64|BPF_ADD_CONST32)
struct tnum {uint64_t value,mask;};
struct bpf_reg_state {int type;u32 id;s32 delta,subreg_def;u8 native_input_bits;struct tnum var_off;};
struct bpf_stack_state {struct bpf_reg_state spilled_ptr;};
struct bpf_func_state {struct bpf_reg_state regs[16];struct bpf_stack_state stack[1];};
struct bpf_verifier_state {struct bpf_func_state *frame[1];};
struct bpf_verifier_env {};
struct linked_reg {unsigned frameno,regno,spi;bool is_reg;};
struct linked_regs {int cnt;struct linked_reg entries[1];};
static struct tnum tnum_subreg(struct tnum v){return v;}
static struct tnum tnum_add(struct tnum a,struct tnum b){return a;}
static void __reg_assign_32_into_64(struct bpf_reg_state *r){}
static void scalar32_min_max_add(struct bpf_reg_state *a,struct bpf_reg_state *b){}
static void scalar_min_max_add(struct bpf_reg_state *a,struct bpf_reg_state *b){}
static void reg_bounds_sync(struct bpf_reg_state *r){}
static void mark_reg_scratched(struct bpf_verifier_env *e,unsigned n){}
static void mark_stack_slot_scratched(struct bpf_verifier_env *e,unsigned n){}
static void __mark_reg_known(struct bpf_reg_state *r,s64 v){memset(r,0,sizeof(*r));r->var_off.value=v;}
'''+helpers+r'''
int main(void){
 struct bpf_verifier_env env={};struct bpf_func_state frame={};
 struct bpf_verifier_state state={.frame={&frame}};
 for(unsigned bits=8;bits<=32;bits*=2)for(unsigned stack=0;stack<2;stack++)for(unsigned delta=0;delta<2;delta++){
  struct bpf_reg_state known={.type=SCALAR_VALUE,.id=7};
  struct bpf_reg_state *target=stack?&frame.stack[0].spilled_ptr:&frame.regs[2];
  *target=(struct bpf_reg_state){.type=SCALAR_VALUE,.id=7|(delta?BPF_ADD_CONST32:0),
   .delta=delta,.subreg_def=23,.native_input_bits=bits};
  struct linked_regs linked={.cnt=1,.entries={{.is_reg=!stack,.regno=2}}};
  sync_linked_regs(&env,&state,&known,&linked);
  assert(target->native_input_bits==bits&&target->subreg_def==23);
 }
 struct bpf_reg_state known={.type=SCALAR_VALUE,.id=7,.native_input_bits=32};
 frame.regs[2]=(struct bpf_reg_state){.type=SCALAR_VALUE,.id=7};
 struct linked_regs linked={.cnt=1,.entries={{.is_reg=true,.regno=2}}};
 sync_linked_regs(&env,&state,&known,&linked);
 assert(!frame.regs[2].native_input_bits);
 return 0;
}
''')
    binary=tmp_path/'linked'
    subprocess.run(['clang-18','-O2','-Wall','-Werror',source,'-o',binary],check=True)
    subprocess.run([binary],check=True)
