// SPDX-License-Identifier: GPL-2.0-only
// Read dependencies from actual nominal alternatives; preserve refusal boundaries.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
static void checkIndexedLocals(const char *btfPath) {
  for(StringRef mode:{"ult","uge","ne","masked","initial-overrun","wide-store",
      "inclusive-end","zero-end","step-two","wrong-edge","capture","code-store","negative-mask"}) {
    LLVMContext context;Module module("indexed_local_control",context);
    module.setDataLayout("e-m:e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> builder(context);
    auto *owner=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false),
      GlobalValue::ExternalLinkage,"indexed_local_owner",module);
    auto *entry=BasicBlock::Create(context,"entry",owner);
    auto *loop=BasicBlock::Create(context,"loop",owner);
    auto *exit=BasicBlock::Create(context,"exit",owner);
    builder.SetInsertPoint(entry);
    auto *local=builder.CreateAlloca(ArrayType::get(builder.getInt8Ty(),32));
    auto *initial=builder.CreateStore(builder.getInt8(0),local);
    builder.CreateBr(loop);builder.SetInsertPoint(loop);
    auto *index=builder.CreatePHI(builder.getInt64Ty(),2);
    uint64_t seed=mode=="initial-overrun" ? 33 : mode=="step-two" ? 1 :
      (mode=="zero-end" || mode=="wrong-edge") ? 32 : 0;
    index->addIncoming(builder.getInt64(seed),entry);
    Value *selected=index;
    if(mode=="masked" || mode=="negative-mask") {
      selected=builder.CreateAnd(owner->getArg(0),builder.getInt64(31));
      if(mode=="negative-mask")selected=builder.CreateSub(builder.getInt64(0),selected);
    }
    auto *address=builder.CreateGEP(builder.getInt8Ty(),local,selected);
    auto *write=builder.CreateStore(mode=="wide-store" ? static_cast<Value *>(builder.getInt32(1)) : builder.getInt8(1),address);
    if(mode=="capture") {
      auto *saved=new GlobalVariable(module,builder.getPtrTy(),false,GlobalValue::ExternalLinkage,
        ConstantPointerNull::get(builder.getPtrTy()),"saved_indexed_address");
      builder.CreateStore(address,saved);
    }
    if(mode=="code-store")builder.CreateStore(ConstantExpr::getPtrToInt(owner,builder.getInt64Ty()),local);
    auto *next=builder.CreateAdd(index,builder.getInt64(mode=="step-two" ? 2 : 1));
    index->addIncoming(next,loop);
    auto predicate=mode=="uge" ? ICmpInst::ICMP_UGE : (mode=="ne" || mode=="step-two") ? ICmpInst::ICMP_NE :
      mode=="inclusive-end" ? ICmpInst::ICMP_ULE : ICmpInst::ICMP_ULT;
    auto *condition=builder.CreateICmp(predicate,next,builder.getInt64(mode=="zero-end" ? 0 : 32));
    bool reversed=mode=="uge" || mode=="wrong-edge";
    builder.CreateCondBr(condition,reversed ? exit : loop,reversed ? loop : exit);
    builder.SetInsertPoint(exit);builder.CreateRetVoid();
    Analysis analysis(module,btfPath,false);IndirectAnalysis effects(analysis);
    bool expected=mode=="ult" || mode=="uge" || mode=="ne" || mode=="masked";
    uint64_t extent=0;
    bool confined=effects.localDataStorage(local,extent);
    if(confined!=expected)errs()<<"indexed local control: "<<mode<<" expected="<<expected<<" actual="<<confined<<'\n';
    assert(confined==expected && extent==32);
    assert(effects.privateDataAccess(local,initial->getValueOperand()->getType())==expected);
    assert(effects.nonCodeAccess(address,write->getValueOperand()->getType(),write)==expected);
    assert(!verifyModule(module,&errs()));
  }
}
static void checkLocalWriters(const char *btfPath) {
  // Existing compiler controls, not source closure fixtures. The positive
  // case has a fixed private packet; each negative changes one real use.
  for(StringRef mode:{"writer","overrun","read-overrun","capture","return-address",
      "code-bits","pointer-store","variable-index","opaque","public","observer","integer-input",
      "offset-writer","offset-overrun","byval"}) {
    LLVMContext context;Module module("local_writer_control",context);
    module.setDataLayout("e-m:e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> builder(context);auto *pointer=builder.getPtrTy();
    auto *signature=FunctionType::get(mode=="return-address" ? pointer : builder.getVoidTy(),
      {pointer,builder.getInt64Ty()},false);
    auto *helper=Function::Create(signature,mode=="public" ? GlobalValue::ExternalLinkage :
      GlobalValue::PrivateLinkage,"packet_writer",module);
    auto *packet=helper->getArg(0);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",helper));
    auto *source=builder.CreateGEP(builder.getInt8Ty(),packet,
      builder.getInt64(mode=="read-overrun" ? 40 : mode=="offset-writer" ? 32 : 36));
    auto *word=builder.CreateLoad(builder.getInt32Ty(),source);
    Value *value=builder.CreateAdd(word,builder.getInt32(1));
    if(mode=="integer-input")value=builder.CreateTrunc(helper->getArg(1),builder.getInt32Ty());
    if(mode=="code-bits")value=ConstantExpr::getPtrToInt(helper,builder.getInt64Ty());
    if(mode=="pointer-store")value=helper;
    Value *destination=packet;
    if(mode=="overrun")destination=builder.CreateGEP(builder.getInt8Ty(),packet,builder.getInt64(40));
    if(mode=="variable-index")destination=builder.CreateGEP(builder.getInt8Ty(),packet,helper->getArg(1));
    builder.CreateStore(value,destination);
    if(mode=="capture") {
      auto *saved=new GlobalVariable(module,pointer,false,GlobalValue::ExternalLinkage,
        ConstantPointerNull::get(pointer),"saved");
      builder.CreateStore(packet,saved);
    }
    if(mode=="opaque")builder.CreateCall(module.getOrInsertFunction("unknown_writer",
      FunctionType::get(builder.getVoidTy(),{pointer},false)),{packet});
    if(mode=="return-address")builder.CreateRet(packet);else builder.CreateRetVoid();
    auto *caller=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt1Ty()},false),
      GlobalValue::ExternalLinkage,"local_owner",module);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",caller));
    auto *local=builder.CreateAlloca(ArrayType::get(builder.getInt32Ty(),10));
    auto *initial=builder.CreateStore(builder.getInt32(0),local);
    Value *actual=local;
    if(mode=="offset-writer" || mode=="offset-overrun")
      actual=builder.CreateGEP(builder.getInt8Ty(),local,builder.getInt64(4));
    if(mode=="observer") {
      auto *foreign=new GlobalVariable(module,ArrayType::get(builder.getInt32Ty(),10),false,
        GlobalValue::ExternalLinkage,ConstantAggregateZero::get(ArrayType::get(builder.getInt32Ty(),10)),"foreign");
      actual=builder.CreateSelect(caller->getArg(0),local,foreign);
    }
    auto *call=builder.CreateCall(helper,{actual,builder.getInt64(0)});
    if(mode=="byval") {
      auto attribute=Attribute::getWithByValType(context,ArrayType::get(builder.getInt32Ty(),10));
      helper->addParamAttr(0,attribute);call->addParamAttr(0,attribute);
    }
    builder.CreateRetVoid();
    Analysis analysis(module,btfPath,false);IndirectAnalysis effects(analysis);
    uint64_t extent=0;bool data=effects.localDataStorage(local,extent);
    assert(extent==40 && data==(mode=="writer" || mode=="offset-writer"));
    assert(effects.privateDataAccess(local,initial->getValueOperand()->getType())==data);
    assert(!verifyModule(module,&errs()));
  }
}
int main(int argc,char **argv) {
  if(argc<4)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
  Analysis a(*module,argv[2],false);IndirectAnalysis effects(a);
  // Reuse two existing source controls. These are compiler diagnostics,
  // not a new closure fixture or a KVM execution claim.
  StringRef mode(argv[3]);
  bool mismatch=mode=="mismatch",observer=mode=="observer";
  auto *left=module->getNamedGlobal(mismatch ? "source" : "add_operations");
  auto *right=module->getNamedGlobal(mismatch ? "destination" : "unrelated");
  if(!left || !right)return 2;
  auto *f=Function::Create(FunctionType::get(Type::getVoidTy(context),{Type::getInt1Ty(context)},false),
    GlobalValue::InternalLinkage,"read_alternatives_control",*module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",f));
  auto *merged=builder.CreateSelect(f->getArg(0),left,right);
  auto *load=builder.CreateLoad(PointerType::get(context,0),merged);
  auto *unknown=builder.CreateSelect(f->getArg(0),left,ConstantPointerNull::get(PointerType::get(context,0)));
  auto *unknownLoad=builder.CreateLoad(PointerType::get(context,0),unknown);
  auto *overrun=builder.CreateGEP(builder.getInt8Ty(),merged,builder.getInt64(8));
  auto *overrunLoad=builder.CreateLoad(PointerType::get(context,0),overrun);
  Type *argument=mismatch ? static_cast<Type *>(PointerType::get(context,0)) : builder.getInt64Ty();
  auto *call=builder.CreateCall(FunctionType::get(builder.getInt64Ty(),{argument},false),load,
    {Constant::getNullValue(argument)});
  builder.CreateRetVoid();
  assert(!a.objectType(merged)); // No new nominal pointer authority.
  assert(!effects.residence(merged,load).first);
  auto alternatives=effects.readResidences(merged,load);
  assert(alternatives.size()==2);
  assert(effects.readResidences(unknown,unknownLoad).empty());
  assert(effects.readResidences(overrun,overrunLoad).empty());
  // The two unsupported addresses test discovery above. Remove their unused
  // loads so this lowering control has exactly the supported source readers.
  overrunLoad->eraseFromParent();cast<Instruction>(overrun)->eraseFromParent();
  unknownLoad->eraseFromParent();cast<Instruction>(unknown)->eraseFromParent();
  if(observer) {
    builder.SetInsertPoint(call);
    auto *observed=builder.CreateLoad(PointerType::get(context,0),left);
    builder.CreateICmpUGT(observed,ConstantPointerNull::get(PointerType::get(context,0)),"raw.address.order");
  }
  effects.discover();
  auto values=effects.sourceFlow(load);
  auto site=llvm::find_if(effects.sites,[&](auto &site){return site.call==call;});
  assert(site!=effects.sites.end() && site->fields.size()==2 && site->closed!=mismatch);
  if(mismatch) {
    assert(values.unknown.count("btf_prototype_mismatch"));
  } else {
    std::set<std::string> names;
    for(auto *target:values.targets)names.insert(target->getName().str());
    assert((names==std::set<std::string>{"target_add","target_xor","unrelated_target"}));
    assert(values.unknown.empty());
  }
  assert(!verifyModule(*module,&errs()));
  checkLocalWriters(argv[2]);
  checkIndexedLocals(argv[2]);
  // Compatible fields share the encoding and dispatch. A raw address observer
  // on either input or an incompatible contract blocks the complete channel.
  setenv("EBPFOS_STATIC_CALL_BTF",argv[2],1);ModuleAnalysisManager manager;
  IndirectLower lower;lower.run(*module,manager);
  bool refused=mismatch || observer || mode=="baseline";
  if(refused) {
    assert(call->getMetadata("ebpfos.unresolved.call"));
    for(auto field:alternatives)assert(!lower.encodedFields.count(field));
  }
  else {
    unsigned dispatchCalls=0;Function *mergedEntry=nullptr;
    for(auto &instruction:instructions(*f))if(auto *lowered=dyn_cast<CallBase>(&instruction))
      if(auto *entry=function(lowered->getCalledOperand());entry && entry->hasFnAttribute("ebpfos.generated")) {
        ++dispatchCalls;mergedEntry=entry;assert(lowered->getMetadata("ebpfos.binding"));
        unsigned directTargets=0;
        for(auto &body:instructions(*entry))if(auto *direct=dyn_cast<CallBase>(&body);direct && !isa<IntrinsicInst>(direct)) {
          assert(function(direct->getCalledOperand()));++directTargets;
        }
        assert(directTargets==3);
        assert(cast<SwitchInst>(entry->getEntryBlock().getTerminator())->getNumCases()==3);
      }
    assert(dispatchCalls==1);
    assert(lower.encodedFields.size()>=2);
    unsigned published=0;
    for(auto *row:module->getNamedMetadata("ebpfos.field.bindings")->operands()) {
      auto *readers=cast<MDNode>(row->getOperand(3));
      bool reader=false;for(auto &value:readers->operands())
        reader |= cast<ValueAsMetadata>(value)->getValue()==f;
      if(reader) {
        ++published;bool registered=false;
        for(auto &value:cast<MDNode>(row->getOperand(4))->operands())
          registered |= cast<ValueAsMetadata>(value)->getValue()==mergedEntry;
        assert(registered);
      }
    }
    assert(published==2);
  }
  assert(!verifyModule(*module,&errs()));
  if(argc>4) {
    std::error_code error;raw_fd_ostream output(argv[4],error);
    if(error)return 2;
    module->print(output,nullptr);
  }
  outs()<<json::Value(json::Object{{"mode",argv[3]},{"fields",2},{"targets",int64_t(values.targets.size())},
    {"prototype_refused",bool(values.unknown.count("btf_prototype_mismatch"))},
    {"unknown_input_refused",true},{"overrun_refused",true},{"nominal_authority_unchanged",true},
    {"dispatch_lowered",!refused},{"raw_observer_refused",observer && refused},
    {"bounded_private_writer_variants",15},{"indexed_private_storage_variants",13}})<<'\n';
}
