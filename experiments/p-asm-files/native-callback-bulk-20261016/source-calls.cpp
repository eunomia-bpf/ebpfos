// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic receipt of original calls and their existing checked imports.
#include "../../../tools/componentizer/native_set/call_witness.h"
#include "../../../tools/componentizer/native_set/callback_formal_name.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;
 std::ifstream roots(argv[2]),requests(argv[3]);std::set<std::string> members,natives;std::string n,callback;unsigned index;
 while(roots>>n)members.insert(n);
 while(requests>>n>>index>>callback) {natives.insert(n);natives.insert(ebpfos::native_set::callbackFormalName(n,index,callback));}
 if(!roots.eof()||!requests.eof())return 4;
 outs()<<"caller,native,arguments,checked,function_address_arguments\n";
 for(auto &name:members)if(auto *f=m->getFunction(name))for(auto &block:*f)for(auto &i:block)if(auto *call=dyn_cast<CallBase>(&i)) {
  auto *target=call->getCalledFunction();if(!target)continue;
  auto *entry=ebpfos::native_set::checkedNativeCall(*call);std::string native=entry?cast<MDString>(entry->getOperand(1))->getString().str():target->getName().str();
  if(!natives.count(native))continue;unsigned addresses=0;for(Value *v:call->args())addresses+=isa<Function>(v->stripPointerCasts());
  outs()<<name<<','<<native<<','<<call->arg_size()<<','<<bool(entry)<<','<<addresses<<'\n';
 }
}
