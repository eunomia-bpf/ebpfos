// SPDX-License-Identifier: GPL-2.0-only
// Read-only old/new native image ABI comparison across BTF ID renumbering.
#include "../btf_image.h"
#include "../native_set/declarations.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdio>
using namespace ebpfos;
int main(int argc,char **argv) {
 if(argc!=4)return 2;BTF old(argv[1]),fresh(argv[2]);if(!old.data || !fresh.data)return 3;
 unsigned size;auto *raw=btf__raw_data(old.data,&size);auto *combined=btf__new(raw,size);
 if(libbpf_get_error(combined))return 4;int base=btf__add_btf(combined,fresh.data);if(base<0)return 5;
 raw=btf__raw_data(combined,&size);FILE *temp=tmpfile();if(!temp || fwrite(raw,1,size,temp)!=size || fflush(temp))return 6;
 std::string path="/proc/self/fd/"+std::to_string(fileno(temp));BTF both(path.c_str());if(!both.data)return 7;
 auto registry=native_set::read(argv[3],false);unsigned failed=0;
 llvm::outs()<<"symbol,prototype_graph,declaration_tags,parameter_contract_names\n";
 for(auto &[name,row]:registry.entries) {
  auto a=old.find(BTF_KIND_FUNC,name),z=fresh.find(BTF_KIND_FUNC,name);bool graph=false,tags=false,names=false;
  if(a.size()==1 && z.size()==1) {
   unsigned b=unsigned(base)+z[0]-1;auto *x=both.type(a[0]),*y=both.type(b);
   std::set<std::pair<unsigned,unsigned>> seen;graph=both.sameGraph(x->type,y->type,seen);
   tags=both.storageDeclTags[a[0]]==both.storageDeclTags[b];
   auto *p=both.type(x->type),*q=both.type(y->type);names=btf_is_func_proto(p) && btf_is_func_proto(q) && btf_vlen(p)==btf_vlen(q);
   if(names)for(unsigned i=0;i<btf_vlen(p);++i) {
    llvm::StringRef left=btf__name_by_offset(both.data,btf_params(p)[i].name_off),right=btf__name_by_offset(both.data,btf_params(q)[i].name_off);
    if((left.contains("__") || right.contains("__")) && left!=right)names=false;
   }
  }
  llvm::outs()<<name<<','<<graph<<','<<tags<<','<<names<<'\n';failed+=!graph || !tags || !names;
 }
 btf__free(combined);fclose(temp);return failed?1:0;
}
