// SPDX-License-Identifier: GPL-2.0-only
// One NULL-formal dispatch family; host diagnostics, never admission evidence.
#include "checked_exports.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Support/FileSystem.h"
#include <bpf/btf.h>
#include <cassert>
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  auto *btf=btf__new_empty();assert(btf);assert(!btf__set_pointer_size(btf,8));
  int word=btf__add_int(btf,"unsigned long",8,0),pointer=btf__add_ptr(btf,word);
  auto proto=[&](ArrayRef<unsigned> types,bool contract=false) {
    int id=btf__add_func_proto(btf,word);assert(id>0);
    for(unsigned i=0;i<types.size();++i)assert(!btf__add_func_param(btf,
      (contract && i==0 ? "argument__trusted" : "argument"+std::to_string(i)).c_str(),types[i]));
    return unsigned(id);
  };
  unsigned five=proto({unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(word)});
  unsigned six=proto({unsigned(pointer),unsigned(word),unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(pointer)});
  unsigned contracted=proto({unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(word)},true);
  unsigned tagged=proto({unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(pointer),unsigned(word)});
  int taggedFunction=btf__add_func(btf,"contracted_target",BTF_FUNC_GLOBAL,tagged);assert(taggedFunction>0);
  assert(btf__add_decl_tag(btf,"arg:trusted",taggedFunction,0)>0);
  __u32 bytes=0;auto *data=btf__raw_data(btf,&bytes);std::ofstream(argv[1],std::ios::binary).write(static_cast<const char *>(data),bytes);btf__free(btf);
  LLVMContext c;Module native("null-dispatch",c),caller("null-callers",c);
  native.setTargetTriple("x86_64-pc-linux-gnu");native.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  caller.setTargetTriple(native.getTargetTriple());caller.setDataLayout(native.getDataLayout());
  Type *ptr=PointerType::getUnqual(c),*wordType=Type::getInt64Ty(c);
  auto *f5=FunctionType::get(wordType,{ptr,ptr,ptr,ptr,ptr,wordType},false);
  auto *f6=FunctionType::get(wordType,{ptr,wordType,ptr,ptr,ptr,ptr,ptr},false);
  ebpfos::ImageTypes types(argv[1],native.getDataLayout());unsigned checks=0;
  auto require=[&](bool value){++checks;assert(value);};
  json::Object requests;SmallVector<std::string> names;
  {
    ebpfos::CheckedDispatch dispatch(native,types,true);
    require(!dispatch.entry(f5,five));require(!dispatch.entry(f6,six));
    auto *entry5=dispatch.entry(f5,five,2),*entry6=dispatch.entry(f6,six,20);
    require(entry5 && entry6 && entry5->arg_size()==5 && entry6->arg_size()==5);
    require(dispatch.entry(f5,five,2)==entry5);
    require(!dispatch.entry(f5,five,32));require(!dispatch.entry(f5,five,64));
    require(!dispatch.entry(f6,six,4));require(!dispatch.entry(f5,contracted,2));
    require(!dispatch.entry(f5,tagged,2));
    require(ebpfos::CheckedDispatch::entryNullMask("p3_null0")==~0U);
    require(ebpfos::CheckedDispatch::entryNullMask("p3_null2_bad")==~0U);
    names={entry5->getName().str(),entry6->getName().str()};
    for(auto *entry:{entry5,entry6}) {
      unsigned mask=ebpfos::CheckedDispatch::entryNullMask(entry->getName());
      auto *physical=entry==entry5 ? f5 : f6;
      auto *owner=Function::Create(FunctionType::get(wordType,{ptr,ptr,ptr,ptr,ptr},false),GlobalValue::ExternalLinkage,
        entry==entry5 ? "five_call" : "six_call",caller);
      IRBuilder<> b(BasicBlock::Create(c,"entry",owner));SmallVector<Value *> args;unsigned pointerIndex=0;
      for(unsigned i=0;i<physical->getNumParams();++i)
        args.push_back(mask&(1u<<i) ? Constant::getNullValue(physical->getParamType(i)) :
          physical->getParamType(i)->isPointerTy() ? static_cast<Value *>(owner->getArg(pointerIndex++)) : b.getInt64(29));
      auto *old=b.CreateCall(physical,owner->getArg(4),args);b.CreateRet(old);
      require(ebpfos::CheckedDispatch::literalNullMask(*old,true)==mask);
      require(ebpfos::CheckedDispatch::canReplace(*old,true,mask));
      unsigned omitted=mask==2 ? 1 : 2;auto *saved=old->getArgOperand(omitted);
      old->setArgOperand(omitted,owner->getArg(omitted));require(!ebpfos::CheckedDispatch::canReplace(*old,true,mask));
      old->setArgOperand(omitted,PoisonValue::get(ptr));require(!ebpfos::CheckedDispatch::canReplace(*old,true,mask));
      old->setArgOperand(omitted,UndefValue::get(ptr));require(!ebpfos::CheckedDispatch::canReplace(*old,true,mask));
      auto *freeze=new FreezeInst(saved,"frozen",old);old->setArgOperand(omitted,freeze);
      require(!ebpfos::CheckedDispatch::canReplace(*old,true,mask));old->setArgOperand(omitted,saved);freeze->eraseFromParent();
      old->addParamAttr(omitted,Attribute::NonNull);require(!ebpfos::CheckedDispatch::canReplace(*old,true,mask));old->removeParamAttr(omitted,Attribute::NonNull);
      old->addParamAttr(omitted,Attribute::getWithDereferenceableBytes(c,8));
      require(!ebpfos::CheckedDispatch::canReplace(*old,true,mask));old->removeParamAttr(omitted,Attribute::Dereferenceable);
      auto *import=Function::Create(entry->getFunctionType(),GlobalValue::ExternalLinkage,entry->getName(),caller);import->setSection(".ksyms");
      auto *abort=caller.getFunction("bpf_throw");if(!abort) {
        abort=Function::Create(FunctionType::get(Type::getVoidTy(c),{wordType},false),GlobalValue::ExternalLinkage,"bpf_throw",caller);abort->setSection(".ksyms");
      }
      auto *replacement=ebpfos::CheckedDispatch::replace(*old,*import,abort);require(replacement && replacement->arg_size()==5);
      unsigned pointerStores=0;
      for(auto &i:instructions(owner))if(auto *store=dyn_cast<StoreInst>(&i))pointerStores+=store->getValueOperand()->getType()->isPointerTy();
      require(!pointerStores);require(!verifyFunction(*owner,&errs()));
      auto *witness=native.getFunction((entry->getName()+"_type").str());require(witness && witness->getFunctionType()==physical);
      std::set<std::pair<unsigned,DIType *>> matched;
      require(types.describes(entry==entry5 ? five:six,witness->getSubprogram()->getType(),matched,true,true));
      CallInst *guard=nullptr,*target=nullptr;
      for(auto &i:instructions(entry))if(auto *call=dyn_cast<CallInst>(&i)) {
        if(call->getCalledFunction() && call->getCalledFunction()->getName()=="ebpfos_checked_function")guard=call;
        else if(!call->getCalledFunction())target=call;
      }
      require(guard && target && target->getFunctionType()==physical);
      DominatorTree dominance(*entry);require(dominance.dominates(guard,target));
      auto *branch=dyn_cast<BranchInst>(guard->getParent()->getTerminator());
      require(branch && branch->isConditional() && branch->getCondition()==guard && branch->getSuccessor(0)==target->getParent());
      for(unsigned i=0;i<physical->getNumParams();++i)if(mask&(1u<<i))require(isa<ConstantPointerNull>(target->getArgOperand(i)));
    }
    requests=dispatch.requests();require(requests.getArray("dispatch")->size()==2);
  }
  require(!verifyModule(native,&errs()));require(!verifyModule(caller,&errs()));
  // The same requests must reach the actual P exporter, with no guessed ABI.
  Module exported("exported",c);exported.setDataLayout(native.getDataLayout());exported.setTargetTriple(native.getTargetTriple());
  {
    std::string definitions;raw_string_ostream out(definitions);
    auto result=ebpfos::checkedExports(exported,types,requests,out);
    require(result.getInteger("dispatch_entries")==2);
    for(auto &name:names)require(definitions.find(name)!=std::string::npos && exported.getFunction(name));
  }
  require(!verifyModule(exported,&errs()));
  std::error_code ec;raw_fd_ostream output(argv[2],ec);if(ec)return 3;WriteBitcodeToFile(native,output);output.close();
  raw_fd_ostream callers(argv[3],ec);if(ec)return 3;WriteBitcodeToFile(caller,callers);callers.close();
  outs()<<json::Value(json::Object{{"controls",checks},{"five_entry",names[0]},{"six_entry",names[1]},
    {"five_prototype",five},{"six_prototype",six},{"requests",std::move(requests)}})<<'\n';
}
