// SPDX-License-Identifier: GPL-2.0-only
// Load-only control: change diagnostic caller range and verification linkage.
// The Linux function's instructions, effects, loop edges and helpers stay intact.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
using namespace llvm;
int main(int argc, char **argv) {
 if (argc != 5) return 2;
 LLVMContext c; SMDiagnostic error;
 auto m = parseIRFile(argv[1], error, c);
 if (!m) { error.print(argv[0], errs()); return 3; }
 auto *root=m->getFunction("memcmp");
 auto *entry=m->getFunction("__wk_load_test");
 if (!root || !entry || root->isDeclaration()) return 4;
 StringRef mode(argv[2]), range(argv[3]);
 uint64_t bound=0;
 if(range != "unbounded" && (range.getAsInteger(10,bound) || !bound))return 6;
 if (mode != "global" && mode != "static") return 5;

 if (mode == "static") {
  root->setLinkage(GlobalValue::InternalLinkage);
  auto *sp=root->getSubprogram(); if (!sp) return 7;
  // DISubprogram flags are immutable; clone with local-to-unit linkage only.
  auto *local=DISubprogram::getDistinct(c,sp->getScope(),sp->getName(),sp->getLinkageName(),
   sp->getFile(),sp->getLine(),sp->getType(),sp->getScopeLine(),sp->getContainingType(),
   sp->getVirtualIndex(),sp->getThisAdjustment(),sp->getFlags(),
   sp->getSPFlags() | DISubprogram::SPFlagLocalToUnit,sp->getUnit(),sp->getTemplateParams(),
   sp->getDeclaration(),nullptr,sp->getThrownTypes(),sp->getAnnotations(),sp->getTargetFuncName());
  ValueToValueMapTy map; map.MD()[sp].reset(local);
  // Keep existing compile units registered; remap the function's local scopes.
  for (auto *unit:m->getNamedMetadata("llvm.dbg.cu")->operands()) map.MD()[unit].reset(unit);
  local->replaceRetainedNodes(cast<MDTuple>(MapMetadata(sp->getRetainedNodes().get(),map,RF_IgnoreMissingLocals)));
  RemapFunction(*root,map,RF_IgnoreMissingLocals); root->setSubprogram(local);
 }
 unsigned calls=0;
 for (auto &bb:*entry) for (auto &inst:bb)
  if (auto *call=dyn_cast<CallInst>(&inst); call && call->getCalledFunction()==root) {
   ++calls;
   if (range!="unbounded") {
    IRBuilder<> b(call); b.SetCurrentDebugLocation(call->getDebugLoc());
    call->setArgOperand(0,b.CreateURem(call->getArgOperand(0),b.getInt64(bound+1),"caller.length"));
   }
  }
 if (calls!=1 || verifyModule(*m,&errs())) return 8;
 unsigned instructions=0;
 for (auto &bb:*root) instructions+=bb.size();
 outs()<<"linkage,caller_length,root_ir_instructions\n"<<mode<<','<<range<<','<<instructions<<'\n';
 std::error_code ec; raw_fd_ostream out(argv[4],ec);
 if(ec)return 9; WriteBitcodeToFile(*m,out);
}
