// SPDX-License-Identifier: GPL-2.0-only
// Select a real zero-argument status interface and its catalogued no-op type
// witness for a bounded transport load. No Linux callback body is substituted.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;
 auto *table=m->getNamedGlobal("ebpfos_checked_native_functions");
 auto *storage=table && table->hasInitializer()?dyn_cast<GlobalVariable>(table->getInitializer()->stripPointerCasts()):nullptr;
 auto *array=storage && storage->hasInitializer()?dyn_cast<ArrayType>(storage->getValueType()):nullptr;if(!array)return 4;
 std::set<Function *> callable;
 for(unsigned i=0;i<array->getNumElements();++i)if(auto *constant=dyn_cast<ConstantExpr>(storage->getInitializer()->getAggregateElement(i)))
  if(constant->getOpcode()==Instruction::PtrToInt)if(auto *f=dyn_cast<Function>(constant->getOperand(0)))callable.insert(f);
 for(auto &f:*m) {
  StringRef suffix=f.getName();if(!suffix.consume_front("__ebpfos_checked_destructive_status_p") || suffix.ends_with("_type") || suffix.contains("_null"))continue;
  auto *witness=m->getFunction((f.getName()+"_type").str());auto *target=m->getFunction("__ebpfos_checked_status_p"+suffix.str()+"_type");
  if(!witness || !target || !callable.count(target) || !witness->arg_empty() || !witness->getReturnType()->isVoidTy() ||
     target->getFunctionType()!=witness->getFunctionType() || target->isDeclaration() || target->size()!=1 ||
     target->front().size()!=1 || !isa<ReturnInst>(target->front().front()) ||
     !f.getReturnType()->isVoidTy() || f.arg_size()!=2 || !f.getArg(0)->getType()->isPointerTy() || !f.getArg(1)->getType()->isIntegerTy(32))continue;
  std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 5;
  out<<"// Generated diagnostic: only a catalogued no-op witness is invoked.\n"
       "extern void "<<f.getName()<<"(unsigned long long *, unsigned int) __attribute__((section(\".ksyms\")));\n"
       "__attribute__((section(\"syscall\"),used)) int checked_probe(void *context) {\n"
       " unsigned long long packet[2]={*(unsigned long long *)context,2};\n "<<f.getName()<<"(packet,16);\n return packet[1];\n}\n"
       "char LICENSE[] __attribute__((section(\"license\"),used))=\"GPL\";\n";
  raw_fd_ostream metadata(argv[3],ec);if(ec)return 6;
  metadata<<json::Value(json::Object{{"entry",f.getName().str()},{"target",target->getName().str()},
      {"target_body","ret void"},{"catalogued",true},{"packet_bytes",16}})<<'\n';return 0;
 }
 return 7;
}
