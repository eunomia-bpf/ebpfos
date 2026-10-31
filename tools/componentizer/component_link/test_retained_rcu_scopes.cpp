// SPDX-License-Identifier: GPL-2.0-only
#include "retained_rcu_scopes.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
using namespace component_link;
int main() {
  unsigned controls=0;
  for(StringRef mode:{"active","fork","loop","sequential","source","nested","mixed",
      "missing-acquire","missing-release","wrong-lock","nonadjacent","wrong-section",
      "wrong-convention","wrong-prototype","merge","different-acquires","ordinary-return",
      "not-noreturn","no-unreachable","balanced","dead","native-nested","early-unlock"}) {
    LLVMContext context;SMDiagnostic error;
    std::string a="call void @acquire(ptr %p)\n",z="call void @release(ptr %p)\n";
    std::string lock="call void @bpf_rcu_read_lock()\n",unlock="call void @bpf_rcu_read_unlock()\n";
    std::string body=a+lock+"br i1 %c,label %bad,label %done\ndone:\n"+unlock+z+"ret void\n";
    if(mode=="fork")body=a+lock+"br i1 %c,label %left,label %right\nleft:\nbr label %bad\nright:\nbr label %bad\n";
    if(mode=="loop")body=a+lock+"br label %again\nagain:\nbr i1 %c,label %again,label %bad\n";
    if(mode=="sequential")body=a+lock+unlock+z+a+lock+"br label %bad\n";
    if(mode=="nested")body=a+lock+lock+"br label %bad\n";
    if(mode=="missing-acquire")body=lock+"br label %bad\n";
    if(mode=="missing-release")body=a+lock+"br i1 %c,label %bad,label %done\ndone:\n"+unlock+"ret void\n";
    if(mode=="wrong-lock")body=a+lock+"br i1 %c,label %bad,label %done\ndone:\n"+unlock+"call void @release(ptr %q)\nret void\n";
    if(mode=="nonadjacent")body=a+"call void @ordinary()\n"+lock+"br label %bad\n";
    if(mode=="merge")body="br i1 %c,label %left,label %bad\nleft:\n"+a+lock+"br label %bad\n";
    if(mode=="different-acquires")body="br i1 %c,label %left,label %right\nleft:\n"+a+lock+"br label %bad\nright:\n"+a+lock+"br label %bad\n";
    if(mode=="ordinary-return")body=a+lock+"ret void\n";
    if(mode=="balanced")body=a+lock+unlock+z+"br label %bad\n";
    if(mode=="dead")body="ret void\ndead:\n"+a+lock+"br label %bad\n";
    if(mode=="native-nested")body=a+lock+a+"br label %bad\n";
    if(mode=="early-unlock")body=a+lock+unlock+"br label %bad\n";
    std::string text="declare void @acquire(ptr)\ndeclare void @release(ptr)\ndeclare void @ordinary()\n"
        "declare void @bpf_rcu_read_lock() section \".ksyms\"\n"
        "declare void @bpf_rcu_read_unlock() section \".ksyms\"\n"
        "declare void @fatal()"+std::string(mode=="not-noreturn" ? "":" noreturn")+"\n"
        "define void @root(ptr %p,ptr %q,i1 %c) {\n"+body+"bad:\ncall void @fatal()\n"+
        std::string(mode=="no-unreachable" ? "ret void":"unreachable")+"\n}\n";
    if(mode=="wrong-prototype") {
      auto replace=[&](StringRef from,StringRef to) {
        size_t at=0;while((at=text.find(from.str(),at))!=std::string::npos) {
          text.replace(at,from.size(),to.str());at+=to.size();
        }
      };
      replace("declare void @bpf_rcu_read_unlock()","declare void @bpf_rcu_read_unlock(...)");
      replace("call void @bpf_rcu_read_unlock()","call void (...) @bpf_rcu_read_unlock()");
    }
    auto module=parseAssemblyString(text,error,context);assert(module);
    auto *function=module->getFunction("root");
    if(mode!="source")function->addFnAttr("ebpfos.atomic.rcu.regions");
    if(mode=="wrong-section")module->getFunction("bpf_rcu_read_unlock")->setSection(".text");
    if(mode=="wrong-convention")module->getFunction("bpf_rcu_read_unlock")->setCallingConv(CallingConv::Fast);
    for(auto &instruction:instructions(*function))if(auto *call=dyn_cast<CallInst>(&instruction)) {
      if(mode=="mixed" && call->getCalledFunction()->getName()=="bpf_rcu_read_lock")
        markCompilerRcu(*call,MDNode::getDistinct(context,{}),true);
    }
    struct Effect {bool acquire;Value *lock;bool shared=false;};
    auto effect=[](CallInst &call)->std::optional<Effect> {
      auto *f=call.getCalledFunction();
      if(!f || (f->getName()!="acquire" && f->getName()!="release"))return {};
      return Effect{f->getName()=="acquire",call.getArgOperand(0)};
    };
    unsigned original=function->getInstructionCount();
    unsigned markers=recoverRetainedRcuScopes(*function,effect);
    bool eligible=mode=="active" || mode=="fork" || mode=="loop" || mode=="sequential" || mode=="balanced";
    assert(bool(markers)==eligible);
    unsigned exits=closeRetainedRcuTerminals(*function);
    bool cleanup=eligible && mode!="balanced";
    // A mixed input already has an exact compiler identity on its lock.
    // Recovery refuses it; the ordinary identity checker can still close it.
    if(mode=="mixed")cleanup=true;
    assert(exits==unsigned(cleanup));
    assert(function->getInstructionCount()==original+unsigned(cleanup));
    assert(!recoverRetainedRcuScopes(*function,effect));
    assert(!closeRetainedRcuTerminals(*function));
    assert(!verifyModule(*module,&errs()));
    outs()<<mode<<','<<markers<<','<<exits<<'\n';++controls;
  }
  assert(controls==23);
}
