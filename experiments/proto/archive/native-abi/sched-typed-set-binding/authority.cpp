// SPDX-License-Identifier: GPL-2.0-only
// Translate retained source writer rows between exact BTF type graphs.
#include "tools/componentizer/btf_image.h"
#include <fstream>
#include <sstream>
#include <iostream>
#include <map>
int main(int argc,char **argv){if(argc==3){ebpfos::BTF image(argv[1]);if(!image.data)return 3;for(unsigned id=1;id<btf__type_cnt(image.data);id++){auto name=image.name(id);if(name==argv[2]){auto *t=image.type(id);std::cout<<id<<','<<btf_kind(t)<<','<<name<<','<<t->type<<','<<image.strip(id)<<'\n';}}return 0;}if(argc!=6)return 2;ebpfos::BTF old(argv[1]),next(argv[2]);if(!old.data||!next.data)return 3;
 int first=btf__add_btf(old.data,next.data);if(first<1)return 4;unsigned delta=first-1;
 for(auto &[id,tags]:next.storageDeclTags)old.storageDeclTags[id+delta]=tags;
 std::ifstream input(argv[3]);std::ofstream output(argv[4]),mapping(argv[5]);std::string line;std::getline(input,line);output<<line<<'\n';mapping<<"old_id,new_id,name\n";std::map<unsigned,unsigned> translated;
 while(std::getline(input,line)) {std::istringstream fields(line);std::string function;unsigned id,offset,size;if(!(fields>>function>>id>>offset>>size))return 5;
  if(!translated.count(id)) {auto *type=old.type(id);if(!type || !id)return 6;auto candidates=next.find(btf_kind(type),old.name(id));unsigned found=0;
   for(unsigned candidate:candidates) {std::set<std::pair<unsigned,unsigned>> visited;if(!old.sameGraph(id,delta+candidate,visited))continue;if(found){std::cerr<<"ambiguous type "<<id<<'\n';return 7;}found=candidate;}
   if(!found){std::cerr<<"no equal complete graph for "<<id<<' '<<old.name(id)<<'\n';return 8;}translated[id]=found;mapping<<id<<','<<found<<','<<old.name(id)<<'\n';
  }
  unsigned target=translated[id];auto bytes=btf__resolve_size(next.data,target);if(bytes<0 || uint64_t(offset)+size>uint64_t(bytes))return 9;
  output<<function<<'\t'<<target<<'\t'<<offset<<'\t'<<size<<'\n';
 }
 return 0;
}
