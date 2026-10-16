// SPDX-License-Identifier: GPL-2.0-only
// Exercise the same cold contract matcher with libbpf-owned metadata.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
using u32=__u32;
#define btf_nr_types btf__type_cnt
#define btf_type_by_id btf__type_by_id
#define btf_name_by_offset btf__name_by_offset
#define btf_type_is_decl_tag btf_is_decl_tag
#define btf_type_is_func btf_is_func
#define btf_type_is_func_proto btf_is_func_proto
#define btf_type_vlen btf_vlen
#include "../../kernel/kernel/ebpfos/function_arguments.h"
struct Fixture {
 btf *types=btf__new_empty();unsigned function;
 Fixture(const char *parameter="vma") {
  int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int word=btf__add_int(types,"unsigned long",8,0);
  int record=btf__add_struct(types,"vm_area_struct",8);btf__add_field(types,"flags",word,0,0);
  int pointer=btf__add_ptr(types,record),proto=btf__add_func_proto(types,integer);
  btf__add_func_param(types,parameter,pointer);btf__add_func_param(types,"address",word);
  function=btf__add_func(types,"policy",BTF_FUNC_GLOBAL,proto);
 }
 void tag(const char *text,int argument){assert(btf__add_decl_tag(types,text,function,argument)>0);}
 ~Fixture(){btf__free(types);}
};
static int tests()
{
 unsigned count=0;
 auto check=[&](const char *name,const std::vector<std::pair<const char *,int>> &native,
               const std::vector<std::pair<const char *,int>> &compiled,bool expected,const char *parameter="vma") {
  Fixture n(parameter),c;
  for(auto &[tag,arg]:native)n.tag(tag,arg);
  for(auto &[tag,arg]:compiled)c.tag(tag,arg);
  bool result=cell_argument_requirements(n.types,btf__type_by_id(n.types,n.function),c.types,c.function);
  printf("%s,%u,%u\n",name,result,expected);assert(result==expected);++count;
 };
 puts("host_case,accepted,expected");
 check("unrestricted",{},{},true);
 check("typed nullable",{},{{"arg:trusted",0},{"arg:nullable",0}},true);
 check("untrusted",{},{{"arg:untrusted",0}},true);
 check("readonly",{},{{"arg:readonly",0}},true);
 check("unmatched scalar maximum",{},{{"arg:max:0",1}},false);
 check("matched scalar maximum",{{"arg:max:0",1}},{{"arg:max:0",1}},true);
 check("different scalar maximum",{{"arg:max:7",1}},{{"arg:max:0",1}},false);
 check("different argument",{{"arg:max:0",0}},{{"arg:max:0",1}},false);
 check("unmatched byte count",{},{{"arg:sz:1",0}},false);
 check("matched byte count",{{"arg:sz:1",0}},{{"arg:sz:1",0}},true);
 check("unmatched interior offset",{},{{"arg:trusted",0},{"arg:offset:8",0}},false);
 check("matched interior offset",{{"arg:offset:8",0}},{{"arg:trusted",0},{"arg:offset:8",0}},true);
 check("context unavailable",{{"arg:ctx",0}},{{"arg:ctx",0}},false);
 check("arena unavailable",{{"arg:arena",0}},{{"arg:arena",0}},false);
 check("native nullable trusted narrowing",{{"arg:nullable",0}},{{"arg:trusted",0}},false);
 check("native nullable nonnull narrowing",{{"arg:nullable",0}},{{"arg:nonnull",0}},false);
 check("native nullable preserved",{{"arg:nullable",0}},{{"arg:trusted",0},{"arg:nullable",0}},true);
 check("native nullable suffix",{},{{"arg:trusted",0}},false,"vma__nullable");
 check("native nullable suffix preserved",{},{{"arg:trusted",0},{"arg:nullable",0}},true,"vma__nullable");
 check("untrusted cannot become trusted",{{"arg:untrusted",0}},{{"arg:trusted",0},{"arg:nullable",0}},false);
 check("unknown requirement",{},{{"arg:future",1}},false);
 check("unrelated annotation",{},{{"source:fields",-1}},true);
 check("function tag is not argument tag",{},{{"arg:max:0",-1}},true);
 fprintf(stderr,"%u host cases pass\n",count);return 0;
}
int main(int argc,char **argv)
{
 if(argc==2&&!strcmp(argv[1],"--test"))return tests();
 if(argc!=3)return 2;
 btf *native=btf__parse(argv[1],nullptr);if(libbpf_get_error(native))return 3;
 std::ifstream input(argv[2]);if(!input)return 4;
 puts("function,argument_requirements_match,native_tags,compiled_tags");std::string line;int refused=0;
 while(std::getline(input,line)){
  size_t tab=line.find('\t');if(tab==std::string::npos)return 5;
  std::string name=line.substr(0,tab),path=line.substr(tab+1);
  btf *compiled=btf__parse(path.c_str(),nullptr);if(libbpf_get_error(compiled))return 6;
  int n=btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC);
  int c=btf__find_by_name_kind(compiled,name.c_str(),BTF_KIND_FUNC);if(n<0||c<0)return 7;
  bool accepted=cell_argument_requirements(native,btf__type_by_id(native,n),compiled,c);
  auto tags=[](btf *types,unsigned function){
   std::string text;
   for(unsigned id=1;id<btf__type_cnt(types);id++){
    auto *type=btf__type_by_id(types,id);
    if(!btf_is_decl_tag(type)||type->type!=function)continue;
    const char *tag=btf__name_by_offset(types,type->name_off);if(strncmp(tag,"arg:",4))continue;
    if(!text.empty())text+=';';text+=std::to_string(btf_decl_tag(type)->component_idx)+":"+tag;
   }
   return text;
  };
  printf("%s,%u,%s,%s\n",name.c_str(),accepted,tags(native,n).c_str(),tags(compiled,c).c_str());refused+=!accepted;btf__free(compiled);
 }
 btf__free(native);return refused?8:0;
}
