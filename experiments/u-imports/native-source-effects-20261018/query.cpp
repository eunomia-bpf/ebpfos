// SPDX-License-Identifier: GPL-2.0-only
// Read source effect evidence only; emit no transformed IR or read contract.
#include "native_set/memory_effects.h"
#include "llvm/Support/JSON.h"
#include <fstream>
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  if(StringRef(argv[1])=="--provider") {
    LLVMContext context;
    ebpfos::native_set::NativeMemoryEffects provider(argv[2]);
    auto *type=FunctionType::get(Type::getVoidTy(context),{},false);
    outs()<<json::Value(json::Object{{"function","operation"},
      {"memory_free",provider.addressableMemoryFree("operation",type)},
      {"read_only",provider.addressableMemoryReadOnly("operation",type)},
      {"scalar_accesses_known",provider.scalarMemory("operation",type).has_value()},
      {"bpf_executed",false}})<<'\n';return 0;
  }
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print("native source effects",errs());return 1;}
  std::set<std::string> selected;std::ifstream names(argv[2]);std::string name;
  while(std::getline(names,name))if(!name.empty())selected.insert(name);
  for(auto &name:selected) {
    auto *function=module->getFunction(name);std::optional<bool> result;
    if(function)result=ebpfos::native_set::originalAddressableMemoryReads(*function);
    outs()<<json::Value(json::Object{{"function",name},{"found",bool(function)},
      {"defined",function && !function->isDeclaration()},
      {"effect",result ? (*result ? "read_only":"no_addressable_access"):"unresolved"},
      {"read_promotions",0}})<<'\n';
  }
}
