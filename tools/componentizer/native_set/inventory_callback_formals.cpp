// SPDX-License-Identifier: GPL-2.0-only
// Discover the complete fixed-callback boundary class in a selected module.
#include "compiler_imports.h"
#include "declarations.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=6){errs()<<"usage: inventory-callback-formals SOURCE_IR IMAGE_BTF CATALOG MEMBERS REQUESTS\n";return 2;}
 LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);
 if(!m){error.print(argv[0],errs());return 1;}
 ebpfos::ImageTypes types(argv[2],m->getDataLayout());if(!types.image.data)return 1;
 auto list=ebpfos::native_set::read(argv[3],false);std::ifstream input(argv[4]);std::ofstream out(argv[5]);
 std::set<std::string> members;std::string name;while(std::getline(input,name))if(!name.empty())members.insert(name);
 if(!input.eof() || !out || members.empty())return 1;
 std::set<std::tuple<std::string,unsigned,std::string>> requests;json::Array calls;
 for(auto &name:members)if(auto *caller=m->getFunction(name))
  for(auto &block:*caller)for(auto &instruction:block)if(auto *call=dyn_cast<CallInst>(&instruction)) {
   auto *callee=call->getCalledFunction();
   if(!callee || members.count(callee->getName().str()) || call->arg_size()!=6 ||
       !list.entries.count(callee->getName().str()))continue;
   auto ids=types.image.find(BTF_KIND_FUNC,callee->getName());
   if(ids.size()!=1 || !ebpfos::native_set::compilerImportABI(types,callee->getFunctionType(),types.image.type(ids[0])->type))continue;
   auto *proto=types.image.type(types.image.type(ids[0])->type);
   for(unsigned i=0;i<6;++i) {
    auto *value=dyn_cast<Function>(call->getArgOperand(i));
    if(!value || members.count(value->getName().str()))continue;
    auto callback=types.image.find(BTF_KIND_FUNC,value->getName());
    auto *formal=types.image.type(types.image.strip(btf_params(proto)[i].type));
    if(callback.size()!=1 || !formal || !btf_is_ptr(formal) ||
        !types.equivalent(formal->type,types.image.type(callback[0])->type))continue;
    requests.emplace(callee->getName().str(),i,value->getName().str());
    calls.push_back(json::Object{{"caller",name},{"callee",callee->getName()},{"index",i},{"callback",value->getName()}});
   }
  }
 for(auto &[name,index,callback]:requests)out<<name<<' '<<index<<' '<<callback<<'\n';
 outs()<<formatv("{0:2}\n",json::Value(json::Object{{"requests",requests.size()},{"calls",std::move(calls)}}));
}
