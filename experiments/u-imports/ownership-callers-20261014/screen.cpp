// SPDX-License-Identifier: GPL-2.0-only
#include "idioms/closed_image_nonnull.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
using namespace llvm;
static std::string text(Value *v) {std::string s;raw_string_ostream o(s);v->print(o);return s;}
int main(int c,char**v) {
 if(c!=3)return 1;LLVMContext x;SMDiagnostic d;auto m=parseIRFile(v[1],d,x);if(!m)return 2;
 auto b=MemoryBuffer::getFile(v[2]);if(!b)return 3;auto j=json::parse(b.get()->getBuffer());if(!j||!j->getAsArray())return 4;
 auto facts=ebpfos::retainClosedImageNonnullArguments(*m);SmallPtrSet<const Argument*,32> inferred;
 for(auto&r:facts.arguments)if(r.inferred)inferred.insert(r.function->getArg(r.argument));
 ebpfos::ImageGlobalCellOptions cellOptions;cellOptions.completeImage=true;
 auto cells=ebpfos::collectImageGlobalPointerCells(*m,cellOptions);
 ebpfos::ImageNonnullOptions options;options.completeImage=true;
 options.nonnullGlobalLoad=[&](const LoadInst&load){return ebpfos::globalCellNonnullAt(load,cells);};
 DenseMap<Function*,SmallVector<CallBase*,8>> direct;
 for(Function&caller:*m)for(Instruction&i:instructions(caller))
  if(auto*call=dyn_cast<CallBase>(&i))
   if(auto*target=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()))direct[target].push_back(call);
 DenseMap<Function*,std::unique_ptr<DominatorTree>> dominators;
 json::Array out;
 for(auto&entry:*j->getAsArray()) {
  auto name=entry.getAsObject()->getString("function");if(!name)return 5;Function*f=m->getFunction(*name);if(!f)return 6;
  json::Array args;
  for(auto&r:facts.arguments)if(r.function==f) {
   json::Array calls;
   for(CallBase*call:direct[f])if(r.argument<call->arg_size()) {
      auto&tree=dominators[call->getFunction()];if(!tree)tree=std::make_unique<DominatorTree>(*call->getFunction());
      auto&caller=*call->getFunction();auto&dom=*tree;
      Value*p=call->getArgOperand(r.argument);SmallPtrSet<Value*,16> path;
      calls.push_back(json::Object{{"caller",caller.getName().str()},{"operand",text(p)},
       {"nonnull",ebpfos::sourceNonnullAt(p,*call,dom,inferred,options)},
       {"source_origin",ebpfos::image_nonnull_detail::sourceOrigin(p,path)},
       {"source_guard",ebpfos::image_nonnull_detail::sourceNonnullByBranch(p,*call,dom)}});
   }
   args.push_back(json::Object{{"index",r.argument},{"inferred",r.inferred},{"reason",r.reason},{"calls",std::move(calls)}});
  }
  out.push_back(json::Object{{"function",name->str()},{"arguments",std::move(args)}});
 }
 if(auto*f=m->getFunction("vfs_fstatat")) {
  std::string body;raw_string_ostream stream(body);f->print(stream);
  outs()<<json::Value(json::Object{{"source_caller",stream.str()}})<<'\n';
 }
 outs()<<json::Value(json::Object{{"inferred",facts.inferred},{"rounds",facts.rounds},{"functions",std::move(out)}})<<'\n';
}
