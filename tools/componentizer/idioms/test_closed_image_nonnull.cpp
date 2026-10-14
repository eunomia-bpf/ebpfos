// SPDX-License-Identifier: GPL-2.0-only
#include "closed_image_nonnull.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdio>
using namespace llvm;
int main() {
  LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString(R"(
declare {i32,ptr} @producer()
declare void @consume(ptr)
define internal void @forward(ptr %p,i1 %use) {
 br i1 %use,label %live,label %done
live: call void @consume(ptr %p)
 br label %done
done: ret void
}
define void @caller(i1 %use) {
 %record=call {i32,ptr} @producer()
 %p=extractvalue {i32,ptr} %record,1
 %ok=icmp ne ptr %p,null
 br i1 %ok,label %live,label %done
live: call void @forward(ptr %p,i1 %use)
 br label %done
done: ret void
})",error,context);
  if(!module)return 1;
  module->setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *forward=module->getFunction("forward");
  auto marked=[&]{return forward->getAttributes().hasParamAttr(0,ebpfos::ClosedImageNonnullAttribute);};
  auto result=ebpfos::retainClosedImageNonnullArguments(*module);
  if(result.inferred!=1 || !marked() || forward->getArg(0)->hasNonNullAttr())return 2;
  // A new source NULL caller must invalidate the original-image inference.
  auto *caller=module->getFunction("caller");
  auto *extra=CallInst::Create(forward,{ConstantPointerNull::get(PointerType::getUnqual(context)),
      ConstantInt::getFalse(context)},"",caller->getEntryBlock().getTerminator());
  if(ebpfos::retainClosedImageNonnullArguments(*module).inferred || marked())return 3;
  extra->eraseFromParent();
  if(ebpfos::retainClosedImageNonnullArguments(*module).inferred!=1 || !marked())return 4;
  // Once the native boundary removes this caller, smaller-graph inference
  // cannot recreate the source proof, but must not erase its retained fact.
  caller->deleteBody();
  if(ebpfos::inferImageNonnullArguments(*module).inferred || !marked())return 5;
  if(forward->getAttributes().hasParamAttr(0,ebpfos::InferredNonnullAttribute) ||
      forward->getArg(0)->hasNonNullAttr() || verifyModule(*module,&errs()))return 6;
  std::puts("CLOSED_IMAGE_NONNULL controls=4 recomputed=1 retained_after_boundary=1 llvm_nonnull=0");
}
