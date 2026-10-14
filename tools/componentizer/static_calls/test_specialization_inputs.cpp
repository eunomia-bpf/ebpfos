// SPDX-License-Identifier: GPL-2.0-only
// Source argument reconstruction is independent of physical export ABI.
#include "pass.cpp"
#include "../idioms/constant_pointer_arguments.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include <cassert>
static MDNode *number(LLVMContext &context,unsigned value) {
  return MDNode::get(context,{ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),value))});
}
int main(int argc,char **argv) {
  assert(argc==2);auto *native=btf__new_empty();assert(native && !libbpf_get_error(native));
  assert(btf__add_int(native,"unsigned long",8,0)>0);__u32 size;auto *raw=btf__raw_data(native,&size);
  std::error_code error;raw_fd_ostream output(argv[1],error,sys::fs::OF_None);assert(!error);
  output.write(static_cast<const char *>(raw),size);output.close();btf__free(native);
  unsigned passed=0;
  for(StringRef mode:{"first","middle","last","three","nested","stale","wrong-type","arity","cycle","invalid-flag","invalid-node","bad-parameters","creator"}) {
    LLVMContext context;Module module("source-inputs",context);module.setDataLayout("e-p:64:64");module.setTargetTriple("x86_64-pc-linux-gnu");
    IRBuilder<> builder(context);auto *ptr=builder.getPtrTy();auto *voidType=builder.getVoidTy();
    auto make=[&](StringRef name,unsigned count) {SmallVector<Type *> args(count,ptr);auto*f=Function::Create(FunctionType::get(voidType,args,false),GlobalValue::InternalLinkage,name,module);IRBuilder<> body(BasicBlock::Create(context,"entry",f));body.CreateRetVoid();return f;};
    auto *source=make("source",7),*first=make("first",6),*target=make("target",0);
    auto integer=[&](unsigned value)->Metadata*{return ConstantAsMetadata::get(builder.getInt32(value));};
    SmallVector<Metadata *> mapping,parameters;unsigned retained=0;
    for(unsigned index=0;index<7;++index) {
      mapping.push_back(index==3 ? MDNode::get(context,{integer(1),ValueAsMetadata::get(target)}) : MDNode::get(context,{integer(0),integer(retained++)}));
      if(index!=3)parameters.push_back(integer(index));
    }
    first->setMetadata("ebpfos.source.parameters",MDNode::get(context,parameters));
    first->setMetadata("ebpfos.specialization.inputs",MDNode::get(context,{ValueAsMetadata::get(source),MDNode::get(context,mapping)}));
    auto *constant=new GlobalVariable(module,builder.getInt64Ty(),true,GlobalValue::InternalLinkage,builder.getInt64(1),"constant");
    std::map<unsigned,Constant *> bound;
    if(mode=="first")bound[0]=constant;
    else if(mode=="middle")bound[2]=constant;
    else if(mode=="last")bound[5]=constant;
    else {bound[2]=constant;bound[3]=ConstantPointerNull::get(ptr);bound[5]=target;}
    if(mode=="creator") {
      DIBuilder debug(module);auto *file=debug.createFile("inputs.c",".");debug.createCompileUnit(dwarf::DW_LANG_C,file,"source-map-control",false,"",0);
      auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);auto *pointer=debug.createPointerType(word,64);
      SmallVector<Metadata *> signature{nullptr};for(unsigned i=0;i<6;++i)signature.push_back(pointer);
      auto *type=debug.createSubroutineType(debug.getOrCreateTypeArray(signature));first->setSubprogram(debug.createFunction(file,"first","first",file,1,type,1,DINode::FlagZero,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit));debug.finalize();module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
      auto *caller=make("caller",3);caller->getEntryBlock().getTerminator()->eraseFromParent();builder.SetInsertPoint(&caller->getEntryBlock());builder.CreateCall(first,{caller->getArg(0),caller->getArg(1),constant,ConstantPointerNull::get(ptr),caller->getArg(2),target});builder.CreateRetVoid();
      assert(ebpfos::specializeConstantPointerArguments(module)==1);assert(first->arg_size()==6);assert(!verifyModule(module,&errs()));
      auto *call=cast<CallInst>(&caller->getEntryBlock().front());assert(call->arg_size()==3 && call->getArgOperand(0)==caller->getArg(0) && call->getArgOperand(1)==caller->getArg(1) && call->getArgOperand(2)==caller->getArg(2));
      auto *copy=call->getCalledFunction();assert(copy && copy!=first && copy->arg_size()==3 && copy->getMetadata("ebpfos.source.parameters")->getNumOperands()==3);Analysis analysis(module,argv[1],false);
      Value *expected[]={caller->getArg(0),caller->getArg(1),constant,target,ConstantPointerNull::get(ptr),caller->getArg(2),target};for(unsigned i=0;i<7;++i)assert(analysis.actualArgument(call,source->getArg(i))==expected[i]);assert(analysis.incompleteSourceInputs.empty());++passed;continue;
    }
    auto *copy=make("copy",6-bound.size());copy->setMetadata("ebpfos.source.parameters",first->getMetadata("ebpfos.source.parameters"));copy->setMetadata("ebpfos.specialization.inputs",first->getMetadata("ebpfos.specialization.inputs"));
    if(mode=="bad-parameters") {
      first->setMetadata("ebpfos.source.parameters",number(context,0));
      assert(!ebpfos::specializeSourceInputMetadata(*first,*copy,bound));++passed;continue;
    }
    bool valid=mode!="stale" && mode!="wrong-type" && mode!="arity" && mode!="cycle" && mode!="invalid-flag" && mode!="invalid-node";
    if(mode!="stale")assert(ebpfos::specializeSourceInputMetadata(*first,*copy,bound));
    if(mode=="wrong-type" || mode=="invalid-flag" || mode=="invalid-node" || mode=="arity") {
      auto *meta=copy->getMetadata("ebpfos.specialization.inputs");auto *entries=cast<MDNode>(meta->getOperand(1));SmallVector<Metadata *> edited(entries->operands());
      if(mode=="wrong-type")edited[0]=MDNode::get(context,{integer(1),ValueAsMetadata::get(builder.getInt64(1))});
      if(mode=="invalid-flag")edited[0]=MDNode::get(context,{integer(2),integer(0)});
      if(mode=="invalid-node")edited[0]=MDString::get(context,"not a source input");
      if(mode=="arity")edited.pop_back();
      copy->setMetadata("ebpfos.specialization.inputs",MDNode::get(context,{meta->getOperand(0),MDNode::get(context,edited)}));
    }
    if(mode=="cycle") {
      SmallVector<Metadata *> cycle;for(unsigned i=0;i<copy->arg_size();++i)cycle.push_back(MDNode::get(context,{integer(0),integer(i)}));
      copy->setMetadata("ebpfos.specialization.inputs",MDNode::get(context,{ValueAsMetadata::get(copy),MDNode::get(context,cycle)}));
    }
    SmallVector<Value *> actuals;for(unsigned i=0;i<copy->arg_size();++i)actuals.push_back(ConstantPointerNull::get(ptr));
    Function *callee=copy;
    if(mode=="nested") {
      std::map<unsigned,Constant *> another{{0,target}};auto *next=make("next",copy->arg_size()-1);
      assert(ebpfos::specializeSourceInputMetadata(*copy,*next,another));callee=next;actuals.erase(actuals.begin());
    }
    auto *caller=make("caller",0);caller->getEntryBlock().getTerminator()->eraseFromParent();builder.SetInsertPoint(&caller->getEntryBlock());auto *call=builder.CreateCall(callee,actuals);builder.CreateRetVoid();
    assert(!verifyModule(module,&errs()));Analysis analysis(module,argv[1],false);
    if(valid) {
      assert(!analysis.incompleteSourceInputs.count(source));
      unsigned physical=0;
      for(unsigned i=0;i<7;++i) {
        Value *expected=nullptr;
        if(i==3)expected=target;
        else {auto fixed=bound.find(physical++);expected=fixed!=bound.end()?fixed->second:ConstantPointerNull::get(ptr);if(mode=="nested" && i==0)expected=target;}
        assert(analysis.actualArgument(call,source->getArg(i))==expected);
      }
      assert(callee->getMetadata("ebpfos.source.parameters")->getNumOperands()==callee->arg_size());
    } else {
      assert(analysis.incompleteSourceInputs.count(mode=="cycle" ? copy : source));
      if(mode!="cycle")for(auto &argument:source->args())assert(!analysis.actualArgument(call,&argument));
      assert(!analysis.closedInputs(mode=="cycle" ? copy : source));
      if(mode!="cycle") {Flow flow;std::set<Value *> active;analysis.flow(source->getArg(0),flow,active);assert(flow.unknown.count("parameter_flow"));}
    }
    ++passed;
  }
  outs()<<passed<<" specialization source-input controls passed\n";
}
