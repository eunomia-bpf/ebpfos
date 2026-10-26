// SPDX-License-Identifier: GPL-2.0-only
// Preserve a source function's completed BTF prototype on identical native IR.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/JSON.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Transforms/Utils/FunctionComparator.h>
#include <fstream>
#include <map>
#include <sstream>
#include <vector>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=6){errs()<<"native-version-btf VERSIONS_IR IMAGE MANIFEST OUTPUT_BTF REPORT\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 auto *types=btf__parse(argv[2],nullptr);
 if(libbpf_get_error(types))return 1;
 std::map<std::string,std::vector<unsigned>> ids;
 for(unsigned id=1;id<btf__type_cnt(types);++id){auto *type=btf__type_by_id(types,id);
  if(BTF_INFO_KIND(type->info)==BTF_KIND_FUNC)ids[btf__name_by_offset(types,type->name_off)].push_back(id);}
 unsigned size=0;auto *data=static_cast<const char *>(btf__raw_data(types,&size));
 std::vector<char> output(data,data+size);auto *header=reinterpret_cast<const btf_header *>(output.data());
 if(header->magic!=BTF_MAGIC)return 1;
 auto *first=reinterpret_cast<const char *>(btf__type_by_id(types,1));
 std::ifstream manifest(argv[3]);if(!manifest)return 2;
 std::string line;json::Array records;unsigned changed=0,missing=0;
 while(std::getline(manifest,line)){
  std::istringstream row(line);std::string source,names[2],extra;
  if(!(row>>source>>names[0]>>names[1])||(row>>extra))return 2;
  if(ids[source].size()!=1||ids[names[0]].size()!=1||ids[names[1]].size()!=1){++missing;continue;}
  auto *original=btf__type_by_id(types,ids[source][0]);
  for(auto &name:names){
   auto *target=btf__type_by_id(types,ids[name][0]);
   if(original->type==target->type)continue;
   auto *a=module->getFunction(source),*b=module->getFunction(name);
   if(!a||!b||a->isDeclaration()||b->isDeclaration()||a->getFunctionType()!=b->getFunctionType()||
      a->getCallingConv()!=b->getCallingConv())return 1;
   // Compare two diagnostic copies, so both retain the same references to
   // the original kernel entries, including self-address callback operands.
   ValueToValueMapTy am,bm;auto *ac=CloneFunction(a,am),*bc=CloneFunction(b,bm);
   GlobalNumberState numbers;bool identical=FunctionComparator(ac,bc,&numbers).compare()==0;
   ac->eraseFromParent();bc->eraseFromParent();
   if(!identical){errs()<<"native source body differs: "<<source<<" -> "<<name<<'\n';return 1;}
   auto offset=header->hdr_len+header->type_off+
    (reinterpret_cast<const char *>(target)-first)+offsetof(btf_type,type);
   if(offset+sizeof(__u32)>output.size())return 1;
   memcpy(output.data()+offset,&original->type,sizeof(__u32));
   records.push_back(json::Object{{"source",source},{"version",name},
    {"before",target->type},{"after",original->type}});++changed;
  }
 }
 std::ofstream result(argv[4],std::ios::binary);if(!result)return 2;
 result.write(output.data(),output.size());
 std::ofstream report(argv[5]);if(!report)return 2;
 report<<formatv("{0:2}\n",json::Value(json::Object{{"updated_functions",changed},
  {"missing_name_rows",missing},{"type_ids_preserved",true},{"records",std::move(records)}})).str();
 btf__free(types);return manifest.eof()?0:2;
}
