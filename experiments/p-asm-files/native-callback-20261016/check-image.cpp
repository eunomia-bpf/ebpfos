// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic only: compare complete registered type graphs, including tags.
#include "../../../tools/componentizer/btf_image.h"
#include "../../../tools/componentizer/native_set/declarations.h"
#include <iostream>
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  ebpfos::BTF old(argv[1]),next(argv[2]);
  if(!old.data || !next.data)return 3;
  auto list=ebpfos::native_set::read(argv[3],false);
  unsigned delta=btf__type_cnt(old.data)-1;
  int start=btf__add_btf(old.data,next.data);
  if(start!=int(delta+1))return 4;
  for(auto &[id,tags]:next.storageDeclTags)old.storageDeclTags[id+delta]=tags;
  std::cout<<"function,same_prototype,same_contracts\n";
  bool valid=true;
  for(auto &[name,entry]:list.entries) {
    auto a=old.find(BTF_KIND_FUNC,name),b=next.find(BTF_KIND_FUNC,name);
    bool graph=false,tags=false;
    if(a.size()==1 && b.size()==1) {
      std::set<std::pair<unsigned,unsigned>> seen;
      graph=old.sameGraph(old.type(a[0])->type,delta+next.type(b[0])->type,seen);
      tags=old.storageDeclTags[a[0]]==next.storageDeclTags[b[0]];
    }
    std::cout<<name<<','<<graph<<','<<tags<<'\n';valid&=graph&&tags;
  }
  return valid?0:1;
}
