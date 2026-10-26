// SPDX-License-Identifier: GPL-2.0-only
// Report the existing native manager's BTF name requirement before a batch.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 auto *types=btf__parse(argv[1],nullptr);
 if(libbpf_get_error(types))return 1;
 std::map<std::string,std::vector<unsigned>> ids;
 for(unsigned id=1;id<btf__type_cnt(types);++id) {
  auto *type=btf__type_by_id(types,id);
  if(BTF_INFO_KIND(type->info)==BTF_KIND_FUNC)
   ids[btf__name_by_offset(types,type->name_off)].push_back(id);
 }
 std::ifstream input(argv[2]);std::ofstream ready(argv[3]),report(argv[4]);
 if(!input||!ready||!report)return 2;
 report<<"function,source_records,first_records,second_records,status,source_prototype,first_prototype,second_prototype\n";
 std::string line;unsigned eligible=0,total=0;
 while(std::getline(input,line)) {
  std::istringstream row(line);std::string source,first,second,extra;
  if(!(row>>source>>first>>second)||(row>>extra))return 2;
  auto a=ids[source].size(),b=ids[first].size(),c=ids[second].size();
  const char *status=a!=1?(!a?"source_btf_absent":"source_btf_ambiguous"):
   b!=1||c!=1?(!b||!c?"version_btf_absent":"version_btf_ambiguous"):"names_ready";
  if(a==1&&b==1&&c==1){ready<<line<<'\n';++eligible;}
  auto prototype=[&](const std::string &name){return ids[name].size()==1?btf__type_by_id(types,ids[name][0])->type:0;};
  report<<source<<','<<a<<','<<b<<','<<c<<','<<status<<','<<prototype(source)<<','<<prototype(first)<<','<<prototype(second)<<'\n';++total;
 }
 std::cout<<"candidates,"<<total<<"\nnames_ready,"<<eligible<<'\n';
 btf__free(types);return 0;
}
