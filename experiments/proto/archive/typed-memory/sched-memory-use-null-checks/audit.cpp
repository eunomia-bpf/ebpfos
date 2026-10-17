// SPDX-License-Identifier: GPL-2.0-only
// Compare the source memory operations; new branches grant no new effects.
#include "tools/componentizer/idioms/atomic_memory_footprint.h"
#include "tools/componentizer/idioms/locked_bits_footprint.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <vector>
using namespace llvm;
static std::vector<std::string> operations(Module &m,const ebpfos::BTF &image,unsigned &stores,unsigned &atomics) {
 std::vector<std::string> result;stores=atomics=0;
 for(auto &f:m)for(auto &i:instructions(f)) {
  std::string s;raw_string_ostream text(s);
  if(auto *store=dyn_cast<StoreInst>(&i)) {
   text<<f.getName()<<" store ";store->getValueOperand()->getType()->print(text);
   text<<' '<<store->isVolatile()<<' '<<store->getAlign().value()<<' '<<int(store->getOrdering())<<' '<<store->getSyncScopeID();
   if(auto *metadata=store->getMetadata("ebpfos.btf.access"))for(auto &operand:metadata->operands()) {
    auto *value=mdconst::dyn_extract<ConstantInt>(operand);if(!value)report_fatal_error("unexpected access description");text<<' '<<value->getValue();
   }
   ++stores;result.push_back(s);
  }else if(auto *call=dyn_cast<CallInst>(&i);call&&(ebpfos::atomicMemoryFootprint(*call,image)||ebpfos::lockedBitsFootprint(*call,image))){
   auto *assembly=cast<InlineAsm>(call->getCalledOperand());text<<f.getName()<<' '<<assembly->getAsmString()<<' '<<assembly->getConstraintString()<<' ';call->getFunctionType()->print(text);
   for(Value *arg:call->args()){text<<' ';arg->getType()->print(text);if(auto *c=dyn_cast<ConstantInt>(arg))text<<' '<<c->getValue();}
   text<<' '<<ebpfos::koperationFunction(*call)<<' '<<*ebpfos::koperationPayload(*call);++atomics;result.push_back(s);
  }
 }return result;
}
int main(int argc,char **argv){if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;
 auto before=parseIRFile(argv[1],e,c),after=parseIRFile(argv[2],e,c);if(!before||!after)return 3;
 ebpfos::BTF image(argv[3]);unsigned stores,atomics,newStores,newAtomics;
 auto a=operations(*before,image,stores,atomics),b=operations(*after,image,newStores,newAtomics);
 if(a!=b||stores!=newStores||atomics!=newAtomics)return 4;
 outs()<<json::Value(json::Object{{"stores",int64_t(stores)},{"decoded_atomics",int64_t(atomics)},{"same_source_operations",true}})<<'\n';return 0;}
