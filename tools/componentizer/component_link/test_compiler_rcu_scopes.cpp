// SPDX-License-Identifier: GPL-2.0-only
#include "compiler_rcu_scopes.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main() {
  unsigned count=0;
  for(StringRef mode:{"active","outside","balanced","unmarked","source-scope",
      "nested","wrong-release","merge","diamond","loop","loop-conflict",
      "dead","unmarked-unlock","missing-owner","wrong-section","wrong-type",
      "wrong-direction","malformed-marker","independent-scope","two-scopes",
      "unconnected","unterminated","native-witness"}) {
    LLVMContext context;SMDiagnostic error;
    std::string lock="call void @bpf_rcu_read_lock()\n";
    std::string unlock="call void @bpf_rcu_read_unlock()\n";
    std::string body=lock+"br label %bad\n";
    if(mode=="outside")body="br label %bad\n";
    if(mode=="balanced")body=lock+unlock+"br label %bad\n";
    if(mode=="nested")body=lock+lock+"br label %bad\n";
    if(mode=="wrong-release" || mode=="unmarked-unlock")body=lock+unlock+"br label %bad\n";
    if(mode=="merge")body="br i1 %c,label %left,label %bad\nleft:\n"+lock+"br label %bad\n";
    if(mode=="diamond")body=lock+"br i1 %c,label %left,label %right\nleft:\nbr label %bad\nright:\nbr label %bad\n";
    if(mode=="loop")body=lock+"br label %again\nagain:\nbr i1 %c,label %again,label %bad\n";
    if(mode=="loop-conflict")body="br label %again\nagain:\n"+lock+"br i1 %c,label %again,label %bad\n";
    if(mode=="dead")body="ret void\ndead:\n"+lock+"br label %bad\n";
    if(mode=="unconnected")body=lock+"ret void\n";
    if(mode=="independent-scope")body="br i1 %c,label %left,label %right\nleft:\n"+lock+"br label %bad\nright:\n"+lock+"br label %bad\n";
    if(mode=="two-scopes")body=lock+unlock+lock+"br label %bad\n";
    if(mode=="source-scope")body=lock+lock+"br label %bad\n";
    std::string text="declare void @bpf_rcu_read_lock() section \".ksyms\"\n"
        "declare void @bpf_rcu_read_unlock() section \".ksyms\"\n"
        "define void @root(i1 %c) {\n"+body+"bad:\nunreachable\n}\n";
    auto module=parseAssemblyString(text,error,context);assert(module);
    auto *function=module->getFunction("root");
    if(mode!="missing-owner")function->addFnAttr("ebpfos.atomic.rcu.regions");
    if(mode=="wrong-section")module->getFunction("bpf_rcu_read_unlock")->setSection(".text");
    if(mode=="wrong-type")module->getFunction("bpf_rcu_read_unlock")->setCallingConv(CallingConv::Fast);
    if(mode=="native-witness") {
      auto *name=MDString::get(context,"bpf_rcu_read_unlock");
      module->getFunction("bpf_rcu_read_unlock")->setMetadata("ebpfos.native.entry",
          MDNode::get(context,{name,name,ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),123)),
              ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),124))}));
    }
    auto *scope=MDNode::getDistinct(context,{}),*other=MDNode::getDistinct(context,{});
    unsigned acquires=0;
    for(BasicBlock &block:*function)for(Instruction &instruction:block)
      if(auto *call=dyn_cast<CallInst>(&instruction)) {
        bool acquire=call->getCalledFunction()->getName()=="bpf_rcu_read_lock";
        if(acquire)++acquires;
        if(mode=="unmarked" || (mode=="source-scope" && acquires==2) ||
            (mode=="unmarked-unlock" && !acquire))continue;
        MDNode *identity=(mode=="wrong-release" && !acquire) ||
            (mode=="independent-scope" && acquires==2) ||
            (mode=="two-scopes" && acquires==2) ? other:scope;
        component_link::markCompilerRcu(*call,identity,mode=="wrong-direction" ? !acquire:acquire);
        if(mode=="malformed-marker")call->setMetadata("ebpfos.compiler.rcu",MDNode::get(context,{}));
      }
    auto *block=&function->back();auto *end=block->getTerminator();
    if(mode=="unterminated") {end->eraseFromParent();end=nullptr;}
    IRBuilder<> builder(block);if(end)builder.SetInsertPoint(end);
    unsigned original=function->getInstructionCount();
    bool changed=component_link::closeCompilerRcuBeforeTerminal(builder);
    bool expected=mode=="active" || mode=="diamond" || mode=="loop" ||
        mode=="two-scopes" || mode=="unterminated" || mode=="native-witness";
    assert(changed==expected);
    assert(function->getInstructionCount()==original+unsigned(expected));
    if(expected) {
      auto *call=dyn_cast<CallInst>(end ? end->getPrevNode() : &block->back());assert(call);
      assert(call->getCalledFunction()->getName()=="bpf_rcu_read_unlock");
      if(mode=="native-witness")assert(ebpfos::native_set::checkedNativeCall(*call));
      assert(!component_link::closeCompilerRcuBeforeTerminal(builder));
    }
    if(!end)builder.CreateUnreachable();
    assert(!verifyModule(*module,&errs()));
    outs()<<mode<<','<<changed<<'\n';++count;
  }
  assert(count==23);
}
