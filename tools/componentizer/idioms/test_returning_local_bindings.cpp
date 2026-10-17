// SPDX-License-Identifier: GPL-2.0-only
#include "returning_call_steps.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main() {
  const char *source=R"IR(
    define internal void @forward(ptr nocapture %p) {
      store i64 7,ptr %p,align 8
      ret void
    }
    define void @use(ptr %p) {
      call void @forward(ptr %p)
      ret void
    }
  )IR";
  for(unsigned test=0;test<8;++test) {
    LLVMContext context;SMDiagnostic error;
    auto module=parseAssemblyString(source,error,context);
    if(!module){error.print("local-binding",errs());return 2;}
    auto &callee=*module->getFunction("forward");
    auto &owner=*module->getFunction("use");
    auto *call=cast<CallInst>(&owner.getEntryBlock().front());
    switch(test) {
      case 1:callee.setLinkage(GlobalValue::WeakAnyLinkage);break;
      case 2:callee.setLinkage(GlobalValue::AvailableExternallyLinkage);break;
      case 3:callee.deleteBody();break;
      case 4:callee.addFnAttr(Attribute::Naked);break;
      case 5:call->setCallingConv(CallingConv::Fast);break;
      case 6:{
        IRBuilder<> builder(call);
        auto *type=FunctionType::get(builder.getVoidTy(),{builder.getPtrTy(),builder.getInt64Ty()},false);
        builder.CreateCall(type,&callee,{owner.getArg(0),builder.getInt64(0)});
        call->eraseFromParent();break;
      }
      case 7:callee.setLinkage(GlobalValue::WeakODRLinkage);break;
    }
    if(verifyModule(*module,&errs()))return 3;
    SmallPtrSet<Value *,16> active;
    bool proved=ebpfos::returning_steps::localMemoryUses(*owner.getArg(0),active);
    bool expected=test==0 || test==7;
    if(proved!=expected){errs()<<"bad local binding case "<<test<<'\n';return 4;}
    outs()<<"case="<<test<<" relocated_local="<<proved<<'\n';
  }
}
