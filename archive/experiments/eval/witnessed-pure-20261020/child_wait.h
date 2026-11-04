// SPDX-License-Identifier: GPL-2.0-only
// Complete private wait options, tasks, signal and PID objects.
#pragma once
static bool childWaitSignature(llvm::Function &function) {
 using namespace llvm;auto &module=*function.getParent();auto &context=module.getContext();
 auto *wait=StructType::getTypeByName(context,"struct.wait_opts"),*task=StructType::getTypeByName(context,"struct.task_struct");
 auto *signal=StructType::getTypeByName(context,"struct.signal_struct"),*pid=StructType::getTypeByName(context,"struct.pid");
 if(function.getName()!="pid_child_should_wake" || function.arg_size()!=2 || !function.getReturnType()->isIntegerTy(1) ||
    !function.getArg(0)->getType()->isPointerTy() || !function.getArg(1)->getType()->isPointerTy() ||
    !wait || !task || !signal || !pid || wait->isOpaque() || task->isOpaque() || signal->isOpaque() || pid->isOpaque())return false;
 auto &layout=module.getDataLayout();
 if(layout.getTypeAllocSize(wait)!=88 || layout.getTypeAllocSize(task)!=2368 || layout.getTypeAllocSize(signal)!=720 ||
    layout.getTypeAllocSize(pid)!=128 || wait->getNumElements()!=8 || task->getNumElements()!=170 || signal->getNumElements()!=52 ||
    layout.getStructLayout(wait)->getElementOffset(6)!=40 || layout.getStructLayout(task)->getElementOffset(64)!=1120 ||
    layout.getStructLayout(task)->getElementOffset(70)!=1200 || layout.getStructLayout(task)->getElementOffset(96)!=1488 ||
    layout.getStructLayout(signal)->getElementOffset(17)!=136)return false;
 auto *body=ownedForwarder(function);if(!body)body=&function;
 for(auto &block:*body)for(auto &instruction:block){
  if(auto *load=dyn_cast<LoadInst>(&instruction)){if(load->isAtomic() || load->isVolatile())return false;continue;}
  if(auto *call=dyn_cast<CallBase>(&instruction)){if(!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic())return false;continue;}
  if(instruction.mayReadOrWriteMemory())return false;
 }
 return true;
}
static std::map<unsigned,llvm::Value *> childWaitObjects(llvm::Module &module,const std::string &name) {
 using namespace llvm;std::map<unsigned,Value *> objects;const char *types[]={"struct.wait_opts","struct.task_struct","struct.task_struct","struct.signal_struct","struct.pid","struct.pid"};
 for(unsigned index=0;index<6;++index){auto *type=StructType::getTypeByName(module.getContext(),types[index]);auto *object=new GlobalVariable(module,type,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(type),"wk_owned_child_wait_"+std::to_string(index)+"_"+name);object->setAlignment(Align(64));objects[index]=object;}
 return objects;
}
static std::vector<llvm::Value *> childWaitArguments(llvm::IRBuilder<> &b,llvm::Module &module,std::map<unsigned,llvm::Value *> &o,llvm::Value *seed) {
 using namespace llvm;auto &c=module.getContext();auto *wait=StructType::getTypeByName(c,"struct.wait_opts"),*task=StructType::getTypeByName(c,"struct.task_struct"),*signal=StructType::getTypeByName(c,"struct.signal_struct");
 auto *type=b.CreateURem(seed,b.getInt32(5));auto flag=[&](unsigned divisor){return b.CreateICmpNE(b.CreateAnd(b.CreateUDiv(seed,b.getInt32(divisor)),b.getInt32(1)),b.getInt32(0));};
 b.CreateStore(type,b.CreateStructGEP(wait,o[0],0));b.CreateStore(b.CreateSelect(flag(10),b.getInt32(0x20000000),b.getInt32(0)),b.CreateStructGEP(wait,o[0],1));
 b.CreateStore(b.CreateSelect(flag(5),o[5],o[4]),b.CreateStructGEP(wait,o[0],2));
 auto *privateField=b.CreateInBoundsGEP(wait,o[0],{b.getInt32(0),b.getInt32(6),b.getInt32(1)});b.CreateStore(b.CreateSelect(flag(20),o[1],o[2]),privateField);
 b.CreateStore(o[2],b.CreateStructGEP(task,o[1],64));b.CreateStore(o[4],b.CreateStructGEP(task,o[1],70));b.CreateStore(o[3],b.CreateStructGEP(task,o[1],96));
 for(unsigned index=0;index<4;++index)b.CreateStore(o[4],b.CreateInBoundsGEP(signal,o[3],{b.getInt32(0),b.getInt32(17),b.getInt32(index)}));
 return {o[0],o[1]};
}
