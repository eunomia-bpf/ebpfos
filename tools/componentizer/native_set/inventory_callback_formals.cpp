// SPDX-License-Identifier: GPL-2.0-only
// Discover the complete fixed-callback boundary class in a selected module.
#include "compiler_imports.h"
#include "declarations.h"
#include "callback_formal_name.h"
#include "erased_callback_formals.h"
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
 using Request=std::tuple<std::string,unsigned,std::string>;
 std::set<Request> requests,available;json::Array calls;
 for(auto &name:members)if(auto *caller=m->getFunction(name))
  for(auto &block:*caller)for(auto &instruction:block)if(auto *call=dyn_cast<CallInst>(&instruction)) {
   auto *callee=call->getCalledFunction();
   if(!callee || members.count(callee->getName().str()) || call->arg_empty() || call->arg_size()>6 ||
       !list.entries.count(callee->getName().str()))continue;
   auto ids=types.image.find(BTF_KIND_FUNC,callee->getName());
   auto erased=ebpfos::native_set::erasedCallbackFormals(*callee);
   if(erased) {
    auto *value=erased->fixed;unsigned i=erased->index;
    auto cb=types.image.find(BTF_KIND_FUNC,value->getName());
    if(members.count(value->getName().str()) || ids.size()!=1 || cb.size()!=1 ||
        !ebpfos::native_set::erasedCallbackImage(types,*callee,*erased,types.image.type(ids[0])->type,types.image.type(cb[0])->type))continue;
    std::string target=ebpfos::native_set::callbackFormalName(callee->getName(),i,value->getName());
    auto entries=types.image.find(BTF_KIND_FUNC,target);
    bool present=list.entries.count(target) && entries.size()==1;
    auto *after=present?types.image.type(types.image.type(entries[0])->type):nullptr;
    // In this class the output order is the retained logical order, which
    // need not be the source's optimized physical register order.
    SmallVector<Type *,8> parameters;
    for(unsigned index:erased->arguments)parameters.push_back(callee->getArg(index)->getType());
    present=present && after && ebpfos::native_set::compilerImportABI(types,
        FunctionType::get(callee->getReturnType(),parameters,false),types.image.type(entries[0])->type);
    unsigned slot=0;
    for(unsigned j=0;present && j<btf_vlen(types.image.type(types.image.type(ids[0])->type));++j)if(j!=i) {
      auto *before=types.image.type(types.image.type(ids[0])->type);
      present=types.equivalent(btf_params(before)[j].type,btf_params(after)[slot].type) &&
          StringRef(btf__name_by_offset(types.image.data,btf_params(after)[slot].name_off))=="arg"+std::to_string(j);
      ++slot;
    }
    (present?available:requests).emplace(callee->getName().str(),i,value->getName().str());
    calls.push_back(json::Object{{"caller",name},{"callee",callee->getName()},{"index",i},
        {"arity",call->arg_size()},{"callback",value->getName()},{"status",present?"available":"requested"},{"erased_callback",true}});
    continue;
   }
   if(ids.size()!=1 || !ebpfos::native_set::compilerImportABI(types,callee->getFunctionType(),types.image.type(ids[0])->type))continue;
   auto *proto=types.image.type(types.image.type(ids[0])->type);
   for(unsigned i=0;i<call->arg_size();++i) {
    auto *value=dyn_cast<Function>(call->getArgOperand(i));
    if(!value || members.count(value->getName().str()))continue;
    auto callback=types.image.find(BTF_KIND_FUNC,value->getName());
    auto *formal=types.image.type(types.image.strip(btf_params(proto)[i].type));
    if(callback.size()!=1 || !formal || !btf_is_ptr(formal) ||
        !types.equivalent(formal->type,types.image.type(callback[0])->type))continue;
    std::string target=ebpfos::native_set::callbackFormalName(callee->getName(),i,value->getName());
    auto entries=types.image.find(BTF_KIND_FUNC,target);
    bool present=list.entries.count(target) && entries.size()==1;
    auto *after=present?types.image.type(types.image.type(entries[0])->type):nullptr;
    present=present && after && btf_is_func_proto(after) &&
        btf_vlen(after)+1==btf_vlen(proto) && types.equivalent(proto->type,after->type) &&
        !types.functionSignatureTags.count(ids[0]) && !types.functionSignatureTags.count(entries[0]);
    unsigned slot=0;
    for(unsigned j=0;present && j<call->arg_size();++j)if(j!=i) {
      present=types.equivalent(btf_params(proto)[j].type,btf_params(after)[slot].type) &&
          StringRef(btf__name_by_offset(types.image.data,btf_params(proto)[j].name_off))==
          StringRef(btf__name_by_offset(types.image.data,btf_params(after)[slot].name_off));
      ++slot;
    }
    (present?available:requests).emplace(callee->getName().str(),i,value->getName().str());
    calls.push_back(json::Object{{"caller",name},{"callee",callee->getName()},{"index",i},
        {"arity",call->arg_size()},{"callback",value->getName()},{"status",present?"available":"requested"}});
   }
  }
 for(auto &[name,index,callback]:requests)out<<name<<' '<<index<<' '<<callback<<'\n';
 outs()<<formatv("{0:2}\n",json::Value(json::Object{{"requests",requests.size()},
     {"available",available.size()},{"calls",std::move(calls)}}));
}
