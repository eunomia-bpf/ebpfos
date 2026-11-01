"""Real BPF entry-link transactions; consumes source-built inputs in place."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest

from tools.kvm_guest import guest


@pytest.mark.guest
def test_entry_link_transactions(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    supplied = os.environ.get('EBPFOS_ENTRY_LINK_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_ENTRY_LINK_INPUTS to the prepared entry-link module and tools')
    inputs = Path(supplied)
    assert image and image.is_file() and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / source for name, source in {
        'controller': 'controller', 'bpftool': 'bpftool', 'versions.o': 'versions.o',
        'fixture.ko': 'module/entry_link_fixture.ko'}.items()}
    # Record the actual memory check immediately before the shared launcher.
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory-kvm.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    trusted = os.environ.get('EBPFOS_ENTRY_LINK_TRUSTED') == '1'
    if trusted:
        files['pointer.o'] = inputs / 'pointer.o'
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
module_rc=$?
echo "$module_rc" > /output/insmod.rc
if [ "$module_rc" != 0 ]; then exit "$module_rc"; fi
/controller @OPTION@ > /output/controller.stdout 2> /output/controller.stderr
controller_rc=$?
echo "$controller_rc" > /output/controller.rc
if [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi
/bin/busybox rmmod entry_link_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
'''.replace('@OPTION@', '--trusted' if trusted else '')
    config = dict(image=str(image), files={k: str(v) for k, v in files.items()},
                  launch=launch.splitlines(), memory_mib=2048, cpus=4,
                  scope='native staged module fixtures; no Linux-source BPF admission')
    (output / 'config.json').write_text(json.dumps(config, indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'entry', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'entry' / (name + '.gz')).read_bytes()).decode()

    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('entry-link.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    if trusted:
        assert {'trusted_load_and_jit', 'trusted_has_no_proof', 'pointer_link', 'pointer_identity'} <= {row['check'] for row in rows}
    for name in ('bad_final_create', 'bad_final_update', 'partial_update',
                 'stale_update', 'owner_conflict', 'old_frame_ready',
                 'old_program_retained', 'old_program_retired', 'mixed_update', 'bpf_update',
                 'native_info', 'empty_name_info'):
        assert any(row['check'] == name for row in rows), name
    frame = next(csv.DictReader(io.StringIO(read('old-frame.csv'))))
    assert frame['old_a'] == frame['expected_old_a'] == '108'
    assert frame['original_b'] == frame['expected_original_b'] == '11'
    programs = json.loads(read('bpftool-prog.json'))
    native = [p for p in programs if p['type'] == 'native']
    assert len(native) == 5 and all(p['staged'] for p in native)
    assert all(p['native_btf_id'] and p['native_btf_obj_id'] for p in native)
    links = json.loads(read('bpftool-link.json'))
    entries = [link for link in links if link['type'] == 'entry']
    assert len(entries) == 1
    assert entries[0]['count'] == len(entries[0]['members']) == 2
    assert all(m['prog_id'] and m['target_btf_id'] for m in entries[0]['members'])
    assert len({m['prog_id'] for m in entries[0]['members']}) == 2
    assert 'target_btf_id' in read('bpftool-link.txt')
    assert not read('rmmod.stderr').strip()
    (output / 'readback.json').write_text(json.dumps(dict(
        assertions=len(rows), staged_native_programs=len(native), links=len(entries),
        targets=2, kvm_runs=1, trusted=trusted, complete=True), indent=2) + '\n')


def test_module_function_lookup_keeps_weak_definitions(tmp_path):
    """Weak public definitions retain their ABI; ambiguous/private targets do not."""
    root = Path(__file__).resolve().parents[2]
    source = (root/'kernel/kernel/ebpfos/function_native.h').read_text()
    start = source.index('static inline unsigned long ebpfos_module_function(')
    implementation = source[start:source.index('\n}', start)+3]
    harness = r'''
#include <assert.h>
#include <elf.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#define CONFIG_MODULES 1
#define CONFIG_KALLSYMS 1
#define ELF_ST_BIND ELF64_ST_BIND
#define ELF_ST_TYPE ELF64_ST_TYPE
#define rcu_read_lock() ((void)0)
#define rcu_read_unlock() ((void)0)
#define rcu_dereference(value) (value)
#define MOD_TEXT 0
typedef Elf64_Sym Elf_Sym;
struct mod_kallsyms {unsigned num_symtab;Elf_Sym *symtab;const char *strtab;};
struct module {struct mod_kallsyms *kallsyms;};
static unsigned long kallsyms_symbol_value(const Elf_Sym *symbol) {return symbol->st_value;}
static bool within_module_mem_type(unsigned long ip,struct module *module,int kind)
{(void)module;(void)kind;return ip>=0x1000&&ip<0x2000;}
''' + implementation + r'''
int main(void)
{
 Elf_Sym symbols[2]={{.st_name=1,.st_info=ELF64_ST_INFO(STB_GLOBAL,STT_FUNC),.st_shndx=1,.st_value=0x1010}};
 struct mod_kallsyms names={1,symbols,"\0method\0"};struct module module={&names};
 assert(ebpfos_module_function(&module,"method")==0x1010);
 symbols[0].st_info=ELF64_ST_INFO(STB_LOCAL,STT_FUNC);
 assert(!ebpfos_module_function(&module,"method"));
 symbols[0].st_info=ELF64_ST_INFO(STB_WEAK,STT_FUNC);
 assert(ebpfos_module_function(&module,"method")==0x1010);
 symbols[1]=symbols[0];symbols[1].st_value=0x1100;names.num_symtab=2;
 assert(!ebpfos_module_function(&module,"method"));names.num_symtab=1;
 symbols[0].st_shndx=SHN_UNDEF;assert(!ebpfos_module_function(&module,"method"));symbols[0].st_shndx=1;
 symbols[0].st_info=ELF64_ST_INFO(STB_LOCAL,STT_OBJECT);assert(!ebpfos_module_function(&module,"method"));
 symbols[0].st_info=ELF64_ST_INFO(STB_LOCAL,STT_FUNC);symbols[0].st_value=0x2010;
 assert(!ebpfos_module_function(&module,"method"));
 assert(!ebpfos_module_function(&module,"absent"));
 return 0;
}
'''
    path = tmp_path/'module-function.c'
    path.write_text(harness)
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',path,
                    '-o',tmp_path/'module-function'],check=True)
    subprocess.run([tmp_path/'module-function'],check=True)

    # The same cold namespace includes JIT symbols. Exercise the actual
    # reader and removal code, including seeks and a busy writer lock.
    core = (root/'kernel/kernel/bpf/core.c').read_text()
    def body(signature):
        at = core.index(signature)
        return core[at:core.index('\n}', at)+3]
    reader = tmp_path/'jit-symbols.c'
    reader.write_text(r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <linux/list.h>
#define KSYM_NAME_LEN 128
#define BPF_SYM_ELF_TYPE 't'
struct bpf_ksym { struct list_head lnode; unsigned long start; char name[128]; int tnode; };
static LIST_HEAD(bpf_kallsyms);
static struct bpf_ksym *bpf_kallsyms_cursor;
static unsigned int bpf_kallsyms_position;
static int bpf_lock, bpf_tree, bpf_tree_ops;
static bool busy, enabled = true, held;
static unsigned visits;
static bool bpf_jit_kallsyms_enabled(void) {return enabled;}
#define rcu_read_lock() ((void)0)
#define rcu_read_unlock() ((void)0)
#define spin_trylock_irqsave(lock, flags) ((void)(lock), (flags)=0, busy ? false : (held=true))
#define spin_unlock_irqrestore(lock, flags) do {(void)(lock);(void)(flags);assert(held);held=false;}while(0)
#define list_entry_rcu(ptr,type,member) list_entry(ptr,type,member)
#define list_for_each_entry_from_rcu(pos,head,member) \
 for (; &pos->member != (head) && (++visits); pos=list_entry(pos->member.next,typeof(*pos),member))
#define list_del_rcu(node) list_del(node)
#define latch_tree_erase(node,tree,ops) ((void)(node),(void)(tree),(void)(ops))
static void strscpy(char *out,const char *in,size_t size) {snprintf(out,size,"%s",in);}
''' + body('static void __bpf_ksym_del(') + body('int bpf_get_kallsym(') + r'''
static struct bpf_ksym *append(unsigned long value) {
 struct bpf_ksym *node=calloc(1,sizeof(*node));assert(node);
 node->start=value;snprintf(node->name,sizeof(node->name),"symbol_%lu",value);
 list_add_tail(&node->lnode,&bpf_kallsyms);return node;
}
static void expect(unsigned index,unsigned long expected) {
 unsigned long value=0;char type=0,name[128],wanted[128];
 assert(!bpf_get_kallsym(index,&value,&type,name));
 snprintf(wanted,sizeof(wanted),"symbol_%lu",expected);
 assert(value==expected && type=='t' && !strcmp(name,wanted));
}
int main(void) {
 struct bpf_ksym *nodes[512];
 unsigned long value=0;char type=0,name[128];
 assert(bpf_get_kallsym(0,&value,&type,name)==-ERANGE);
 for(unsigned i=0;i<512;++i)nodes[i]=append(i+1000);
 visits=0;for(unsigned i=0;i<512;++i)expect(i,i+1000);
 assert(visits<=1024); /* A sequential read must not restart each search. */
 expect(7,1007);expect(7,1007);expect(511,1511);
 struct bpf_ksym *saved=bpf_kallsyms_cursor;
 busy=true;expect(1,1001);assert(bpf_kallsyms_cursor==saved);busy=false;
 __bpf_ksym_del(nodes[0]);free(nodes[0]);nodes[0]=NULL;
 assert(!bpf_kallsyms_cursor);expect(0,1001);expect(510,1511);
 __bpf_ksym_del(nodes[511]);free(nodes[511]);nodes[511]=NULL;
 assert(!bpf_kallsyms_cursor);expect(509,1510);
 struct bpf_ksym *tail=append(9000);expect(510,9000);
 enabled=false;assert(bpf_get_kallsym(0,&value,&type,name)==-ERANGE);enabled=true;
 for(unsigned i=1;i<511;++i){__bpf_ksym_del(nodes[i]);free(nodes[i]);}
 __bpf_ksym_del(tail);free(tail);
 assert(bpf_get_kallsym(0,&value,&type,name)==-ERANGE);
 return 0;
}
''')
    subprocess.run(['cc','-O1','-g','-fsanitize=address,undefined',
                    '-Wall','-Wextra','-Werror','-I'+str(root/'kernel/tools/include'),
                    reader,'-o',tmp_path/'jit-symbols'],check=True)
    subprocess.run([tmp_path/'jit-symbols'],check=True)


def test_view_text_updates(tmp_path):
    """Exercise the actual mirror loop across page edges and selected regions."""
    root = Path(__file__).resolve().parents[2]
    source = (root/'kernel/kernel/ebpfos/ptview.c').read_text()
    start = source.index('static void notrace copy_text_view(')
    implementation = source[start:source.index('struct ptview_table', start)]
    harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <linux/list.h>
#define raw_spin_lock_irqsave(lock,flags) ((void)(lock),(flags)=0)
#define raw_spin_unlock_irqrestore(lock,flags) ((void)(lock),(void)(flags))
static int text_views_lock;
static unsigned long text_stop_sequence;
#define notrace
#define PAGE_SIZE 32
#define test_bit(bit,map) (((map)[(bit)/8]>>((bit)%8))&1)
#define page_address(page) ((void *)(page))
struct ptview_page {unsigned long address;unsigned char *copy;unsigned char changed[4];};
struct ebpfos_ptview {struct list_head text;unsigned int count;struct ptview_page pages[2];};
static LIST_HEAD(text_views);
typedef uintptr_t pte_t;
static unsigned char native_pages[2][PAGE_SIZE];
static pte_t native_ptes[2];
#define pte_pfn(pte) (pte)
#define pfn_to_page(pfn) ((void *)(pfn))
static pte_t *lookup_address(unsigned long address,unsigned int *level)
{*level=0;assert(address==64||address==96);return native_ptes+(address-64)/32;}
static void copy(void *dst,const void *src,size_t size) {memcpy(dst,src,size);}
''' + implementation + r'''
static bool interrupt_copy;
static void interrupted_copy(void *dst,const void *src,size_t size)
{
 unsigned char saved[32];
 memcpy(saved,src,size);
 if(interrupt_copy){
  interrupt_copy=false;
  memset((void *)src,0x55,size);
  ebpfos_ptview_text_poke(64,src,size,copy,true);
 }
 memcpy(dst,saved,size);
}
int main(void)
{
 unsigned char a[32],b[32],c[32],input[48];
 memset(a,0,sizeof(a));memset(b,0,sizeof(b));memset(c,0,sizeof(c));
 for(unsigned i=0;i<sizeof(input);++i)input[i]=i+1;
 struct ebpfos_ptview first={.count=2,.pages={{64,a,{0}},{96,b,{0}}}};
 struct ebpfos_ptview second={.count=1,.pages={{64,c,{0}}}};
 ebpfos_ptview_text_poke(60,input,48,copy,false);
 assert(!a[0]);
 first.pages[0].changed[1]=0x3c; /* bytes 10..13 are selected. */
 second.pages[0].changed[2]=0xff; /* an independent selected region. */
 list_add_tail(&first.text,&text_views);list_add_tail(&second.text,&text_views);
 ebpfos_ptview_text_poke(60,input,48,copy,false);
 for(unsigned i=0;i<32;++i){
  assert(a[i]==(i>=10&&i<=13?0:input[i+4]));
  assert(c[i]==(i>=16&&i<=23?0:input[i+4]));
  assert(b[i]==(i<12?input[i+36]:0));
 }
 memset(input,0xab,12);
 ebpfos_ptview_text_poke(92,input,12,copy,false);
 for(unsigned i=28;i<32;++i)assert(a[i]==0xab&&c[i]==0xab);
 for(unsigned i=0;i<8;++i)assert(b[i]==0xab);
 assert(b[8]==45);
 list_del(&first.text);
 ebpfos_ptview_text_poke(64,input,4,copy,false);
 assert(a[0]==5&&c[0]==input[0]);
 interrupt_copy=true;
 ebpfos_ptview_text_poke(64,input,4,interrupted_copy,false);
 assert(text_stop_sequence==1);
 for(unsigned i=0;i<4;++i)assert(c[i]==0x55);
 ebpfos_ptview_text_poke(1024,input,4,copy,false);
 list_del(&second.text);
 memset(native_pages,0x66,sizeof(native_pages));
 for(unsigned i=0;i<2;++i)native_ptes[i]=(uintptr_t)native_pages[i];
 refresh_text_view(&first);
 for(unsigned i=0;i<32;++i){assert(a[i]==(i>=10&&i<=13?0:0x66));assert(b[i]==0x66);}
 return 0;
}
'''
    path = tmp_path/'text-updates.c'
    path.write_text(harness)
    subprocess.run(['clang-18', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-I'+str(root/'kernel/tools/include'), path, '-o', tmp_path/'text-updates'], check=True)
    subprocess.run([tmp_path/'text-updates'], check=True)


def test_shared_cold_text_ownership(tmp_path):
    """Shared views retain original text; patch owners remain exclusive."""
    root=Path(__file__).resolve().parents[2]
    probes=(root/'kernel/kernel/kprobes.c').read_text()
    tracing=(root/'kernel/kernel/trace/ftrace.c').read_text()
    def body(source, signature):
        start=source.index(signature)
        return source[start:source.index('\n}',start)+3]
    probe_start=probes.index('struct kprobe_text_reservation {')
    probe_end=probes.index('\n}',probes.index('void kprobe_text_release('))+3
    trace_start=tracing.index('struct ftrace_text_reservation {')
    trace_end=tracing.index('static bool ftrace_reserved_filter(',trace_start)
    harness=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <errno.h>
#include <linux/list.h>
#define DEFINE_MUTEX(name) int name
#define mutex_lock(lock) ((void)(lock))
#define mutex_unlock(lock) ((void)(lock))
#define lockdep_assert_held(lock) ((void)(lock))
#define GFP_KERNEL 0
#define kvzalloc(size,flags) calloc(1,size)
#define kzalloc(size,flags) calloc(1,size)
#define kvcalloc(n,size,flags) calloc(n,size)
#define kvfree free
#define kfree free
#define struct_size(p,member,n) (sizeof(*(p))+(n)*sizeof((p)->member[0]))
#define ERR_PTR(error) ((void *)(intptr_t)(error))
#define PTR_ERR(pointer) ((intptr_t)(pointer))
#define IS_ERR(pointer) ((uintptr_t)(pointer) >= (uintptr_t)-4095)
#define KPROBE_TABLE_SIZE 1
#define MCOUNT_INSN_SIZE 5
#define FTRACE_REF_MAX 255
#define FTRACE_FL_ENABLED 256
#define FTRACE_FL_DISABLED 512
struct kprobe {void *addr;struct hlist_node hlist;};
static struct hlist_head kprobe_table[KPROBE_TABLE_SIZE];
static DEFINE_MUTEX(kprobe_mutex);
static DEFINE_MUTEX(ftrace_lock);
struct dyn_ftrace {unsigned long ip,flags;};
static struct dyn_ftrace records[]={{0x1004,0},{0x2004,0}};
static struct dyn_ftrace *lookup_rec(unsigned long first,unsigned long last)
{
 (void)last;
 for(unsigned i=0;i<2;++i)if(records[i].ip==first)return records+i;
 return NULL;
}
static bool kallsyms_lookup_size_offset(unsigned long ip,unsigned long *size,unsigned long *offset)
{
 if(ip<0x1000||ip>=0x2100)return false;
 *size=256;*offset=ip&255;return true;
}
'''+probes[probe_start:probe_end]+tracing[trace_start:trace_end]+body(tracing,'struct ftrace_text_reservation *ftrace_text_reserve(')+body(tracing,'void ftrace_text_release(')+r'''
int main(void)
{
 unsigned long ips[]={0x1004,0x2004};
 struct ftrace_text_reservation *a,*b,*c,*writer;
 a=ftrace_text_reserve(ips,2,true);assert(a&&!IS_ERR(a));
 b=ftrace_text_reserve(ips+1,1,true);assert(b&&!IS_ERR(b));
 c=ftrace_text_reserve(ips,1,true);assert(c&&!IS_ERR(c));
 assert(PTR_ERR(ftrace_text_reserve(ips,2,false))==-EBUSY);
 assert(kprobe_text_owned(0x1006)&&kprobe_text_owned(0x2006));
 ftrace_text_release(a);
 assert(records[0].flags==FTRACE_FL_DISABLED&&records[1].flags==FTRACE_FL_DISABLED);
 assert(PTR_ERR(ftrace_text_reserve(ips,2,false))==-EBUSY);
 ftrace_text_release(c);
 assert(!records[0].flags&&records[1].flags==FTRACE_FL_DISABLED);
 assert(!kprobe_text_owned(0x1006)&&kprobe_text_owned(0x2006));
 writer=ftrace_text_reserve(ips,1,false);assert(writer&&!IS_ERR(writer));
 assert(PTR_ERR(ftrace_text_reserve(ips,1,true))==-EBUSY);
 assert(PTR_ERR(ftrace_text_reserve(ips,1,false))==-EBUSY);
 ftrace_text_release(b);
 assert(!records[1].flags&&records[0].flags==FTRACE_FL_DISABLED);
 ftrace_text_release(writer);assert(!records[0].flags);
 a=ftrace_text_reserve(ips,1,true);assert(a&&!IS_ERR(a));
 records[1].flags=FTRACE_FL_ENABLED;
 assert(PTR_ERR(ftrace_text_reserve(ips,2,true))==-EBUSY);
 assert(records[0].flags==FTRACE_FL_DISABLED&&kprobe_text_owned(0x1006));
 assert(!kprobe_text_owned(0x2006));
 records[1].flags=0;ftrace_text_release(a);
 records[0].flags=FTRACE_FL_DISABLED;
 assert(PTR_ERR(ftrace_text_reserve(ips,1,true))==-EBUSY);
 assert(records[0].flags==FTRACE_FL_DISABLED&&!kprobe_text_owned(0x1006));
 records[0].flags=0;
 struct kprobe probe={.addr=(void *)0x1006};hlist_add_head(&probe.hlist,kprobe_table);
 assert(PTR_ERR(ftrace_text_reserve(ips,1,true))==-EBUSY);
 assert(!records[0].flags&&!kprobe_text_owned(0x1006));
 hlist_del(&probe.hlist);
 assert(!ftrace_text_reserve(NULL,0,true));ftrace_text_release(NULL);
 return 0;
}
'''
    source=tmp_path/'text-ownership.c';source.write_text(harness)
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',
                    '-I'+str(root/'kernel/tools/include'),source,'-o',tmp_path/'text-ownership'],check=True)
    subprocess.run([tmp_path/'text-ownership'],check=True)


def test_native_code_results_outlive_the_returning_frame(tmp_path):
    root=Path(__file__).resolve().parents[2]
    lifetime=(root/'kernel/kernel/ebpfos/function_lifetime.h').read_text()
    start=lifetime.index('static inline bool ebpfos_program_addresses(')
    implementation=lifetime[start:lifetime.index('static inline int ebpfos_code_quiescent(',start)]
    btf=(root/'kernel/kernel/bpf/btf.c').read_text()
    start=btf.index('const struct btf_type *btf_type_skip_modifiers(')
    helpers=btf[start:btf.index('/* Types that act only as a source',start)]
    source=r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
typedef unsigned u32;
enum {VOID,FUNC,PROTO,PTR,TYPEDEF,CONST,INT};
struct btf_type {unsigned kind,type;};
struct btf {struct btf_type types[9];};
static const struct btf_type *btf_type_by_id(const struct btf *b,u32 id)
{return id<9?&b->types[id]:NULL;}
static bool btf_type_is_modifier(const struct btf_type *t)
{return t&&(t->kind==TYPEDEF||t->kind==CONST);}
static bool btf_type_is_func(const struct btf_type *t) {return t&&t->kind==FUNC;}
static bool btf_type_is_func_proto(const struct btf_type *t) {return t&&t->kind==PROTO;}
static bool btf_type_is_ptr(const struct btf_type *t) {return t&&t->kind==PTR;}
#define BPF_PROG_TYPE_NATIVE 1
struct bpf_insn {bool pseudo;};
struct bpf_prog;
struct bpf_prog_aux {void *mod;struct btf *attach_btf;u32 attach_btf_id,func_cnt;struct bpf_prog **func;};
struct bpf_prog {unsigned type,len;struct bpf_prog_aux *aux;struct bpf_insn insnsi[2];};
static bool bpf_pseudo_func(const struct bpf_insn *i) {return i->pseudo;}
'''+helpers+implementation+r'''
int main(void)
{
 struct btf b={.types={{VOID,0},{FUNC,2},{PROTO,3},{TYPEDEF,4},
  {CONST,5},{PTR,6},{PROTO,7},{INT,0},{PTR,7}}};
 struct bpf_prog_aux aux={.mod=&b,.attach_btf=&b,.attach_btf_id=1};
 struct bpf_prog p={.type=BPF_PROG_TYPE_NATIVE,.aux=&aux};
 assert(ebpfos_program_addresses(&p));
 b.types[2].type=7;assert(!ebpfos_program_addresses(&p));
 b.types[2].type=8;assert(!ebpfos_program_addresses(&p));
 b.types[2].type=0;assert(!ebpfos_program_addresses(&p));
 b.types[2].type=3;aux.mod=NULL;assert(!ebpfos_program_addresses(&p));
 aux.mod=&b;p.type=2;assert(!ebpfos_program_addresses(&p));
 p.len=1;p.insnsi[0].pseudo=true;assert(ebpfos_program_addresses(&p));
 p.len=0;struct bpf_prog child={.aux=&aux,.len=1,.insnsi={{true}}};
 struct bpf_prog *functions[]={&child};aux.func=functions;aux.func_cnt=1;
 assert(ebpfos_program_addresses(&p));
 assert(!ebpfos_program_addresses(NULL));
}
'''
    control=tmp_path/'code-results.c';control.write_text(source)
    subprocess.run(['clang-18','-O2','-std=gnu11','-Wall','-Wextra','-Werror',control,'-o',tmp_path/'code-results'],check=True)
    subprocess.run([tmp_path/'code-results'],check=True)
