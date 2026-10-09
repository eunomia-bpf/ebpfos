// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic only: test the original per-CPU DATASEC as a pointer pointee.
// No program is executed and no native storage binding is a product export.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <map>
#include <set>
#include <string>
#include <vector>

static void references(btf_type *t, void (*visit)(__u32 &, void *), void *ctx) {
  switch (btf_kind(t)) {
  case BTF_KIND_PTR: case BTF_KIND_TYPEDEF: case BTF_KIND_VOLATILE:
  case BTF_KIND_CONST: case BTF_KIND_RESTRICT: case BTF_KIND_FUNC:
  case BTF_KIND_VAR: case BTF_KIND_DECL_TAG: case BTF_KIND_TYPE_TAG:
    visit(t->type,ctx); break;
  case BTF_KIND_ARRAY: {
    auto *a=const_cast<struct btf_array *>(btf_array(t));
    visit(a->type,ctx); visit(a->index_type,ctx); break;
  }
  case BTF_KIND_STRUCT: case BTF_KIND_UNION:
    for(unsigned i=0;i<btf_vlen(t);++i)
      visit(const_cast<btf_member *>(btf_members(t))[i].type,ctx);
    break;
  case BTF_KIND_FUNC_PROTO:
    visit(t->type,ctx);
    for(unsigned i=0;i<btf_vlen(t);++i)
      visit(const_cast<btf_param *>(btf_params(t))[i].type,ctx);
    break;
  case BTF_KIND_DATASEC:
    for(unsigned i=0;i<btf_vlen(t);++i)
      visit(const_cast<btf_var_secinfo *>(btf_var_secinfos(t))[i].type,ctx);
    break;
  }
}
static void save(btf *types,const char *path) {
  __u32 size=0; auto *raw=btf__raw_data(types,&size);
  std::ofstream out(path,std::ios::binary); out.write(static_cast<const char *>(raw),size);
  if(!out)std::exit(2);
}
static int prepare(const char *path) {
  auto *source=btf__parse(path,nullptr); if(libbpf_get_error(source))return 2;
  int section=btf__find_by_name_kind(source,".data..percpu",BTF_KIND_DATASEC);
  int slot=btf__find_by_name_kind(source,"this_cpu_off",BTF_KIND_VAR);
  if(section<=0 || slot<=0)return 2;
  // Extract the actual section and all its reachable types. No synthetic
  // aggregate, per-variable array, map, or copy of the canonical BTF file.
  struct Work {std::set<unsigned> ids;std::vector<unsigned> queue;} work;
  work.ids.insert(section);work.queue.push_back(section);
  auto collect=[](__u32 &id,void *opaque) {
    auto &w=*static_cast<Work *>(opaque);
    if(id && w.ids.insert(id).second)w.queue.push_back(id);
  };
  for(size_t n=0;n<work.queue.size();++n) {
    auto *t=btf__type_by_id(source,work.queue[n]);if(!t)return 2;
    references(const_cast<btf_type *>(t),collect,&work);
  }
  auto *types=btf__new_empty();std::map<unsigned,unsigned> ids;
  for(unsigned id:work.ids) {
    int next=btf__add_type(types,source,btf__type_by_id(source,id));
    if(next<=0)return 2; ids[id]=next;
  }
  auto remap=[](__u32 &id,void *opaque) {
    if(id)id=static_cast<std::map<unsigned,unsigned> *>(opaque)->at(id);
  };
  for(unsigned id=1;id<btf__type_cnt(types);++id)
    references(const_cast<btf_type *>(btf__type_by_id(types,id)),remap,&ids);
  save(types,"section.btf");
  int pointer=btf__add_ptr(types,ids.at(section));
  int producer=btf__add_func_proto(types,pointer);
  if(pointer<=0 || producer<=0 ||
      btf__add_func(types,"__u_gs_section_base",BTF_FUNC_GLOBAL,producer)<=0)return 2;
  save(types,"section-pointer.btf");
  const auto *s=btf__type_by_id(source,section);
  printf("DATASEC source_id=%d derived_id=%u size=%u variables=%u types=%u\n",
      section,ids.at(section),s->size,btf_vlen(s),btf__type_cnt(types)-1);
  printf("BASE_PRODUCER return=PTR_TO_DATASEC pointer_id=%d prototype_id=%d\n",pointer,producer);
  std::ofstream manifest("slot-id");manifest << slot << '\n';
  btf__free(types);btf__free(source);return 0;
}
static char log_buffer[1<<20];
static int call(int command,bpf_attr &attr) {
  return syscall(__NR_bpf,command,&attr,sizeof(attr));
}
static int load_btf(const char *name) {
  std::ifstream input(name,std::ios::binary);
  std::vector<char> bytes((std::istreambuf_iterator<char>(input)),{});
  bpf_attr attr={};attr.btf=(__u64)bytes.data();attr.btf_size=bytes.size();
  attr.btf_log_buf=(__u64)log_buffer;attr.btf_log_size=sizeof(log_buffer);attr.btf_log_level=1;
  log_buffer[0]=0;int fd=call(BPF_BTF_LOAD,attr);int error=errno;
  // Preserve the complete kernel log as a guest artifact; avoid serializing
  // thousands of successful type descriptions ahead of the actual failure.
  std::ofstream log(std::string(name)+".log");log << log_buffer;
  printf("BTF %s admitted=%d errno=%d\n",name,fd>=0,fd<0?error:0);
  return fd;
}
static bpf_insn insn(unsigned char code,unsigned dst,unsigned src,short offset,int imm) {
  bpf_insn i={};i.code=code;i.dst_reg=dst;i.src_reg=src;i.off=offset;i.imm=imm;return i;
}
static int load_slot(unsigned slot,int mode) {
  std::vector<bpf_insn> code={
    insn(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,slot),insn(0,0,0,0,0),
    insn(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr),
    insn(BPF_ALU64|BPF_MOV|BPF_X,6,0,0,0),
    insn(BPF_LDX|BPF_DW|BPF_MEM,7,6,0,0)};
  if(mode==1)code.push_back(insn(BPF_ST|BPF_DW|BPF_MEM,6,0,0,0));
  if(mode==2) {
    // Linux's actual section start; retain the relocation-delta arithmetic.
    code.push_back(insn(BPF_ALU64|BPF_MOV|BPF_X,1,7,0,0));
    code.push_back(insn(BPF_LD|BPF_DW|BPF_IMM,2,0,0,0x81bc7000));
    code.push_back(insn(0,0,0,0,int(0xffffffff)));
    code.push_back(insn(BPF_ALU64|BPF_ADD|BPF_X,1,2,0,0));
    code.push_back(insn(BPF_LDX|BPF_DW|BPF_MEM,7,1,0,0));
    code.push_back(insn(BPF_STX|BPF_DW|BPF_MEM,1,7,0,0));
  }
  code.push_back(insn(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0));
  code.push_back(insn(BPF_JMP|BPF_EXIT,0,0,0,0));
  bpf_attr attr={};attr.prog_type=BPF_PROG_TYPE_SYSCALL;attr.prog_flags=BPF_F_SLEEPABLE;
  attr.insns=(__u64)code.data();attr.insn_cnt=code.size();attr.license=(__u64)"GPL";
  attr.log_buf=(__u64)log_buffer;attr.log_size=sizeof(log_buffer);attr.log_level=2;
  log_buffer[0]=0;int fd=call(BPF_PROG_LOAD,attr);int error=errno;
  printf("SLOT mode=%d admitted=%d errno=%d\n%s\n",mode,fd>=0,fd<0?error:0,log_buffer);
  if(fd>=0)close(fd);return fd>=0;
}
int main(int argc,char **argv) {
  if(argc==3 && std::string(argv[1])=="prepare")return prepare(argv[2]);
  if(argc!=1)return 2;
  int plain=load_btf("section.btf");int pointer=load_btf("section-pointer.btf");
  unsigned slot=0;std::ifstream("slot-id")>>slot;if(!slot)return 2;
  int read=load_slot(slot,0),write=load_slot(slot,1),base=load_slot(slot,2);
  printf("CONTROL_COMPLETE section=%d typed_base=%d slot_read=%d slot_write=%d scalar_base_read_write=%d executed=0\n",
      plain>=0,pointer>=0,read,write,base);
  if(plain>=0)close(plain);if(pointer>=0)close(pointer);
  return plain<0 || !read ? 2 : 0;
}
