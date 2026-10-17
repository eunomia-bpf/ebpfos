// SPDX-License-Identifier: GPL-2.0-only
// Refresh existing generated scalar-tail and register ABI entries without changing their ABI,
// registration, original bodies, or any caller. New exports use the same rule.
#include "declarations.h"
#include "inline_packet_body.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4){errs()<<"usage: inline-packet-entries NATIVE_IR NATIVE_DEF OUTPUT_IR\n";return 2;}
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  // A registration list can retain the original symbol and several checked
  // exports for one source. This refresh selects entries, not compiler source
  // bindings; duplicate exported symbols and malformed contracts still refuse.
  auto list=ebpfos::native_set::read(argv[2],false);json::Array rows;unsigned changed=0;
  for(auto &[name,registration]:list.entries) {
    StringRef original(name);bool registers=original.consume_front("__ebpfos_native_abi_");
    if(!registers && !original.consume_front("__ebpfos_native_packet_"))continue;
    json::Object row{{"entry",name},{"native_body",original.str()}};
    auto *entry=module->getFunction(name),*body=module->getFunction(original);
    CallInst *site=nullptr;unsigned calls=0;
    if(entry && !entry->isDeclaration())for(auto &instruction:instructions(entry))
      if(auto *call=dyn_cast<CallInst>(&instruction);call && !call->isDebugOrPseudoInst() &&
          !(call->getCalledFunction() && call->getCalledFunction()->isIntrinsic())) {
        ++calls;if(call->getCalledFunction()==body)site=call;
      }
    if(!entry || entry->isDeclaration() || !body || body->isDeclaration())row["status"]="missing body";
    else if(!site)row["status"]="already direct body";
    else if(calls!=1)row["status"]="not an unpacking forwarder";
    // The helper accounts for the callee and scalar-tail reads. Register ABI
    // bridges must carry no additional memory effects that summary could lose.
    else if(registers && (entry->size()!=1 || llvm::any_of(instructions(entry),[&](Instruction &i){
      return &i!=site && !isa<DbgInfoIntrinsic>(i) && !isa<ReturnInst>(i);
    })))row["status"]="not a direct register forwarder";
    else {
      auto result=ebpfos::native_set::inlinePacketBody(*site);
      if(!result.isSuccess()){row["status"]="refused";row["reason"]=result.getFailureReason();}
      else {row["status"]="inlined";++changed;}
    }
    rows.push_back(std::move(row));
  }
  if(verifyModule(*module,&errs()))return 1;
  std::error_code ec;raw_fd_ostream output(argv[3],ec);if(ec)return 1;
  WriteBitcodeToFile(*module,output);
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"changed",changed},{"entries",std::move(rows)}}));
}
