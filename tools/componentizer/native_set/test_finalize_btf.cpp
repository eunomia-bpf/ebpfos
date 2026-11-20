// SPDX-License-Identifier: GPL-2.0-only
// Metadata controls, not an execution fixture or an alternative type checker.
#include "finalize_btf.h"
#include <bpf/libbpf.h>
#include "../../../kernel/kernel/ebpfos/function_layout.h"
#include "../../../kernel/tools/lib/bpf/native_types.h"
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <string>
static unsigned checks;
static void check(bool value,unsigned line) {
  ++checks;
  if(!value) {std::fprintf(stderr,"FINALIZE_BTF failed control %u at line %u\n",checks,line);std::abort();}
}
#define require(value) check(value,__LINE__)
static unsigned find(btf *b,unsigned kind,const char *spelling) {
  unsigned result=0;
  for(unsigned i=1;i<btf__type_cnt(b);++i) {
    auto *t=btf__type_by_id(b,i);
    if(btf_kind(t)==kind && !std::strcmp(btf__name_by_offset(b,t->name_off),spelling)) {
      if(result)return 0;result=i;
    }
  }
  return result;
}
static unsigned prototype(btf *b,const char *symbol) {
  return btf__type_by_id(b,find(b,BTF_KIND_FUNC,symbol))->type;
}
static void controls() {
  auto *b=btf__new_empty();require(b && !libbpf_get_error(b));
  require(!btf__set_pointer_size(b,8));
  int word=btf__add_int(b,"long",8,BTF_INT_SIGNED),integer=btf__add_int(b,"int",4,BTF_INT_SIGNED);
  auto node=[&](const char *spelling,const char *field,unsigned value)->unsigned {
    int id=btf__add_struct(b,spelling,16);require(id>0);
    require(!btf__add_field(b,field,value,0,0));
    require(!btf__add_field(b,"next",0,64,0));
    int ptr=btf__add_ptr(b,id);require(ptr>0);
    auto *record=const_cast<btf_type *>(btf__type_by_id(b,id));
    const_cast<btf_member *>(btf_members(record))[1].type=ptr;
    return ptr;
  };
  auto a=node("node","value",word),duplicate=node("node","value",word),
    other=node("other","value",word),field=node("node","different",word),
    width=node("node","value",integer);
  int qualified=btf__add_ptr(b,btf__add_const(b,btf__type_by_id(b,a)->type));
  int tagged=btf__add_ptr(b,btf__add_type_tag(b,"user",btf__type_by_id(b,a)->type));
  auto function=[&](const char *symbol,unsigned arg,const char *parameter,unsigned result)->unsigned {
    int p=btf__add_func_proto(b,result);require(p>0);
    require(!btf__add_func_param(b,parameter,arg));
    int f=btf__add_func(b,symbol,BTF_FUNC_GLOBAL,p);require(f>0);return f;
  };
  function("original",a,"object",word);function("duplicate",duplicate,"object",word);
  function("other",other,"object",word);function("field",field,"object",word);
  function("width",width,"object",word);function("qualified",qualified,"object",word);
  function("tagged",tagged,"object",word);function("contract",a,"object__nullable",word);
  function("result",a,"object",integer);
  auto special=function("special",a,"object",word);
  require(btf__add_decl_tag(b,"bpf_kfunc",special,-1)>0);
  // Conflicting same-name definitions must remain distinguishable. Exact
  // duplicate FUNC descriptions, like duplicate records, can be canonicalized.
  function("ambiguous",a,"object",word);function("ambiguous",other,"object",word);
  int variable=btf__add_var(b,"stored",BTF_VAR_GLOBAL_ALLOCATED,a);require(variable>0);
  require(btf__add_datasec(b,".data",8)>0);
  require(!btf__add_datasec_var_info(b,variable,0,8));
  require(!(prototype(b,"original")==prototype(b,"duplicate")));
  // Real BTF metadata walks continue past the removed project cutoffs.
  int aligned=btf__add_struct(b,"deep_aligned",64);
  require(aligned>0 && !btf__add_field(b,"value",word,0,0));
  require(btf__add_decl_tag(b,"bpf:abi-align:64",aligned,-1)>0);
  int left=aligned,right=aligned;
  for(unsigned i=0;i<96;++i) {
    left=btf__add_typedef(b,("deep_left_"+std::to_string(i)).c_str(),left);
    right=btf__add_typedef(b,("deep_right_"+std::to_string(i)).c_str(),right);
    require(left>0 && right>0);
  }
  require(cell_abi_record_value(b,left));
  require(cell_abi_type_alignment(b,left)==64);
  require(cell_layout(b,left,b,right,0,false));
  int arrays=word,wrapper=word;
  for(unsigned i=0;i<40;++i) {
    arrays=btf__add_array(b,integer,arrays,1);require(arrays>0);
  }
  __u64 elements=0;__u32 element=0;
  require(btf_native_array_elements(b,arrays,&elements,&element));
  require(elements==1 && element==unsigned(word));
  for(unsigned i=0;i<24;++i) {
    int next=btf__add_struct(b,("deep_scalar_"+std::to_string(i)).c_str(),8);
    require(next>0 && !btf__add_field(b,"value",wrapper,0,0));wrapper=next;
  }
  require(btf_native_scalar_type(b,wrapper)==word);
  require(!ebpfos::native_set::finalizeBtf(b));
  require((prototype(b,"original")==prototype(b,"duplicate")));
  for(auto symbol:{"other","field","width","qualified","tagged","contract","result"})
    require(!(prototype(b,"original")==prototype(b,symbol)));
  require(!find(b,BTF_KIND_FUNC,"ambiguous"));
  unsigned ambiguous=0,tags=0;
  for(unsigned i=1;i<btf__type_cnt(b);++i) {
    auto *t=btf__type_by_id(b,i);const char *n=btf__name_by_offset(b,t->name_off);
    ambiguous+=btf_is_func(t) && !std::strcmp(n,"ambiguous");
    tags+=btf_is_decl_tag(t) && !std::strcmp(n,"bpf_kfunc") &&
      t->type==find(b,BTF_KIND_FUNC,"special") && btf_decl_tag(t)->component_idx==-1;
  }
  require(ambiguous==2 && tags==1);
  auto *section=btf__type_by_id(b,find(b,BTF_KIND_DATASEC,".data"));
  require(section->size==8 && btf_vlen(section)==1);
  auto cell=btf_var_secinfos(section)[0];
  require(cell.type==find(b,BTF_KIND_VAR,"stored") && !cell.offset && cell.size==8);
  require(btf__resolve_size(b,btf__type_by_id(b,cell.type)->type)==8);
  unsigned bytes;auto *raw=static_cast<const char *>(btf__raw_data(b,&bytes));
  std::vector<char> first(raw,raw+bytes);
  require(!ebpfos::native_set::finalizeBtf(b));raw=static_cast<const char *>(btf__raw_data(b,&bytes));
  require(first==std::vector<char>(raw,raw+bytes));
  btf__free(b);std::printf("FINALIZE_BTF controls=%u\n",checks);
}
int main(int argc,char **argv) {
  if(argc!=1 && argc!=3)return 2;
  controls();
  if(argc==1)return 0;
  auto *b=btf__parse(argv[1],nullptr);if(!b || libbpf_get_error(b))return 3;
  unsigned before=btf__type_cnt(b);if(ebpfos::native_set::finalizeBtf(b))return 4;
  unsigned bytes;const void *raw=btf__raw_data(b,&bytes);
  FILE *output=std::fopen(argv[2],"wb");if(!output || !raw)return 5;
  bool written=std::fwrite(raw,1,bytes,output)==bytes && !std::fclose(output);
  std::printf("FINALIZE_BTF types_before=%u types_after=%u bytes=%u\n",before,btf__type_cnt(b),bytes);
  btf__free(b);return written ? 0 : 6;
}
