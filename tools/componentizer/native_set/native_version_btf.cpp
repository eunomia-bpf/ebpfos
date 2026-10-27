// SPDX-License-Identifier: GPL-2.0-only
// Preserve a source function's completed BTF prototype on identical native IR.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/Object/ObjectFile.h>
#include <llvm/Object/ELFObjectFile.h>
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
 if(argc!=6 && !(argc==8&&StringRef(argv[6])=="--native-image")){
  errs()<<"native-version-btf VERSIONS_IR BTF MANIFEST OUTPUT_BTF REPORT [--native-image ELF]\n";return 2;
 }
 std::map<std::string,unsigned> live,globals;
 if(argc==8){
  auto object=object::ObjectFile::createObjectFile(argv[7]);
  if(!object){errs()<<toString(object.takeError());return 1;}
  for(auto symbol:object->getBinary()->symbols()){
   auto name=symbol.getName();auto type=symbol.getType();auto section=symbol.getSection();
   if(!name||!type||!section){
    if(!name)consumeError(name.takeError());if(!type)consumeError(type.takeError());
    if(!section)consumeError(section.takeError());continue;
   }
   if(*type==object::SymbolRef::ST_Function&&*section!=object->getBinary()->section_end()&&
       (*section)->isText()&&object::ELFSymbolRef(symbol).getSize()) {
    ++live[name->str()];
    auto flags=symbol.getFlags();if(!flags){consumeError(flags.takeError());return 1;}
    if(*flags&object::SymbolRef::SF_Global)++globals[name->str()];
   }
  }
 }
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
 std::map<std::string,unsigned> additions;
 while(std::getline(manifest,line)){
  std::istringstream row(line);std::string source,names[2],extra;
  if(!(row>>source>>names[0]>>names[1])||(row>>extra))return 2;
  if(ids[source].size()!=1||ids[names[0]].size()>1||ids[names[1]].size()>1||
      (argc==6&&(ids[names[0]].empty()||ids[names[1]].empty()))){++missing;continue;}
  auto *original=btf__type_by_id(types,ids[source][0]);
  for(auto &name:names){
   auto *target=ids[name].empty()?nullptr:btf__type_by_id(types,ids[name][0]);
   bool exported=live[name]==1&&globals[name]==1;
   bool globalize=target&&exported&&BTF_INFO_VLEN(target->info)!=BTF_FUNC_GLOBAL;
   if(target&&original->type==target->type&&!globalize)continue;
   if(!target&&live[name]!=1){errs()<<"missing native version code: "<<name<<'\n';return 1;}
   auto *a=module->getFunction(source),*b=module->getFunction(name);
   if(!a||!b||a->isDeclaration()||b->isDeclaration()||a->getFunctionType()!=b->getFunctionType()||
      a->getCallingConv()!=b->getCallingConv()||
      a->getAttributes().getRetAttrs()!=b->getAttributes().getRetAttrs())return 1;
   for(unsigned i=0;i<a->arg_size();++i)
    if(a->getAttributes().getParamAttrs(i)!=b->getAttributes().getParamAttrs(i))return 1;
   // Compare two diagnostic copies, so both retain the same references to
   // the original kernel entries, including self-address callback operands.
   ValueToValueMapTy am,bm;auto *ac=CloneFunction(a,am),*bc=CloneFunction(b,bm);
   GlobalNumberState numbers;bool identical=FunctionComparator(ac,bc,&numbers).compare()==0;
   ac->eraseFromParent();bc->eraseFromParent();
   if(!identical){errs()<<"native source body differs: "<<source<<" -> "<<name<<'\n';return 1;}
   if(target){
    auto offset=header->hdr_len+header->type_off+
     (reinterpret_cast<const char *>(target)-first)+offsetof(btf_type,type);
    if(offset+sizeof(__u32)>output.size())return 1;
    memcpy(output.data()+offset,&original->type,sizeof(__u32));
    // pahole can encode an exported native function with static linkage.
    // Match its actual ELF binding, after checking its source body and ABI.
    if(globalize) {
     auto info_offset=header->hdr_len+header->type_off+
      (reinterpret_cast<const char *>(target)-first)+offsetof(btf_type,info);
     __u32 info=(target->info&~0xffffU)|BTF_FUNC_GLOBAL;
     memcpy(output.data()+info_offset,&info,sizeof(info));
    }
   }else{
    auto [where,inserted]=additions.emplace(name,original->type);
    if(!inserted&&where->second!=original->type)return 1;
   }
   records.push_back(json::Object{{"source",source},{"version",name},
    {"before",target?target->type:0},{"after",original->type},
    {"added",target==nullptr},{"linkage_updated",globalize}});++changed;
  }
 }
 if(!additions.empty()){
  auto *completed=btf__new(output.data(),output.size());if(libbpf_get_error(completed))return 1;
  for(auto &[name,prototype]:additions)
   if(btf__add_func(completed,name.c_str(),BTF_FUNC_GLOBAL,prototype)<0){btf__free(completed);return 1;}
  unsigned bytes=0;auto *raw=static_cast<const char *>(btf__raw_data(completed,&bytes));
  output.assign(raw,raw+bytes);btf__free(completed);
 }
 std::ofstream result(argv[4],std::ios::binary);if(!result)return 2;
 result.write(output.data(),output.size());
 std::ofstream report(argv[5]);if(!report)return 2;
 report<<formatv("{0:2}\n",json::Value(json::Object{{"updated_functions",changed},
  {"added_functions",additions.size()},
  {"missing_name_rows",missing},{"type_ids_preserved",true},{"records",std::move(records)}})).str();
 btf__free(types);return manifest.eof()?0:2;
}
