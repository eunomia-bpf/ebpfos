// SPDX-License-Identifier: GPL-2.0-only
// Qualified primitive/void pointees from actual canonical fields. All programs load only.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <cerrno>
#include <fstream>
#include <string>
#include <vector>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,int off=0,int imm=0) {
  bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=off;i.imm=imm;return i;
}
static int member(const btf *b,unsigned id,const char *name) {
  auto *t=btf__type_by_id(b,id);
  for(unsigned n=0;t&&n<btf_vlen(t);++n)
    if(!strcmp(btf__name_by_offset(b,btf_members(t)[n].name_off),name))
      return btf_member_bit_offset(t,n)/8;
  return -1;
}
static unsigned fieldType(const btf *b,unsigned id,const char *name) {
  auto *t=btf__type_by_id(b,id);
  for(unsigned n=0;t&&n<btf_vlen(t);++n)
    if(!strcmp(btf__name_by_offset(b,btf_members(t)[n].name_off),name))return btf_members(t)[n].type;
  return 0;
}
int main(int argc,char **argv) {
  bool component=true;
  bool strict=argc>1&&!strcmp(argv[1],"component");
  auto *b=btf__load_vmlinux_btf();if(libbpf_get_error(b))return 2;
  int task=btf__find_by_name_kind(b,"task_struct",BTF_KIND_STRUCT);if(task<1)return 2;
  unsigned failures=0;
  for(auto *field:{"set_child_tid","elem_count","stack"}) {
    const char *parent=strcmp(field,"elem_count")?"task_struct":"bpf_map";
    task=btf__find_by_name_kind(b,parent,BTF_KIND_STRUCT);if(task<1)return 3;
    unsigned ptr=fieldType(b,task,field);auto *p=btf__type_by_id(b,ptr);
    if(!p||!btf_is_ptr(p))return 3;
    auto *tag=btf__type_by_id(b,p->type);bool qualified=tag&&btf_is_type_tag(tag);
    const char *qualifier=qualified?btf__name_by_offset(b,tag->name_off):"absent";
    int record=btf__resolve_type(b,p->type),off=member(b,task,field);
    auto *t=btf__type_by_id(b,record);if(off<0)return 3;
    bool ordinary=!strcmp(field,"stack");
    unsigned width=!strcmp(field,"elem_count")?BPF_DW:BPF_W;
    int scalar=0;
    if(scalar<0)return 3;
    for(auto *trust:{"untrusted","trusted"})for(auto *operation:{"read","write","global"}) {
      if(!strcmp(parent,"bpf_map")&&!strcmp(trust,"trusted"))continue;
      auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
      int voidptr=btf__add_ptr(types,0),localTask=btf__add_struct(types,parent,btf__type_by_id(b,task)->size);
      int taskptr=btf__add_ptr(types,localTask);
      int recordptr=voidptr;
      int entryProto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",voidptr);
      int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,entryProto);
      int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"object",taskptr);
      int reader=btf__add_func(types,"reader",BTF_FUNC_GLOBAL,proto);
      btf__add_decl_tag(types,(std::string("arg:")+trust).c_str(),reader,0);
      int targetProto=btf__add_func_proto(types,integer);btf__add_func_param(types,"object",recordptr);
      int target=btf__add_func(types,"ordinary",BTF_FUNC_GLOBAL,targetProto);
      btf__add_decl_tag(types,"arg:untrusted",target,0);
      if(btf__load_into_kernel(types)<0)return 4;
      std::vector<bpf_insn> code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),
        I(BPF_ALU64|BPF_MOV|BPF_X,1,0),I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),I(BPF_JMP|BPF_EXIT),
        I(BPF_LDX|BPF_DW|BPF_MEM,1,1,off),I(BPF_JMP|BPF_JEQ|BPF_K,1,0,1,0)};
      bool global=!strcmp(operation,"global");
      if(global)code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));
      else if(!strcmp(operation,"write"))code.push_back(I(BPF_ST|width|BPF_MEM,1,0,scalar,7));
      else code.push_back(I(BPF_LDX|width|BPF_MEM,0,1,scalar));
      code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
      unsigned targetStart=code.size();
      if(global){code[6].imm=targetStart-7;code.push_back(I(BPF_LDX|width|BPF_MEM,0,1,scalar));code.push_back(I(BPF_JMP|BPF_EXIT));}
      bpf_func_info info[]={{0,(unsigned)entry},{4,(unsigned)reader},{targetStart,(unsigned)target}};
      bpf_ebpfos_field_access authority={};
      std::vector<char> log(4<<20);bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;
      a.prog_flags=BPF_F_SLEEPABLE|(component?BPF_F_EBPFOS_COMPONENT:0);
      a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
      a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)info;a.func_info_cnt=global?3:2;a.func_info_rec_size=sizeof(info[0]);

      a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
      int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));
      std::string name=std::string(field)+"-"+trust+"-"+operation;
      std::ofstream(name+".verifier")<<log.data();
      printf("QUALIFIED case=%s qualification=%s admitted=%d errno=%d executed=0\n",name.c_str(),qualifier,fd>=0,fd<0?errno:0);
      if(strict) {
        bool expected=ordinary&&strcmp(operation,"write");
        failures+=(fd>=0)!=expected || (!ordinary&&!qualified);
      }
      if(fd>=0)close(fd);btf__free(types);
    }
  }
  btf__free(b);return failures?1:0;
}
