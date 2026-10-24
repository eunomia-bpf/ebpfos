// SPDX-License-Identifier: GPL-2.0-only
// Private source-layout VMA objects, circular lists and opaque anon identities.
#pragma once
static bool anonMergeSignature(llvm::Function &function) {
 using namespace llvm;
 auto &module=*function.getParent();auto *merge=StructType::getTypeByName(function.getContext(),"struct.vma_merge_struct");
 auto *vma=StructType::getTypeByName(function.getContext(),"struct.vm_area_struct");
 auto *list=StructType::getTypeByName(function.getContext(),"struct.list_head");
 if(function.getName()!="is_mergeable_anon_vma" || function.arg_size()!=2 ||
    !function.getReturnType()->isIntegerTy(1) || !function.getArg(0)->getType()->isPointerTy() ||
    !function.getArg(1)->getType()->isIntegerTy(1) || !merge || !vma || !list ||
    merge->isOpaque() || vma->isOpaque() || list->isOpaque())return false;
 if(module.getDataLayout().getTypeAllocSize(merge)!=136 || module.getDataLayout().getTypeAllocSize(vma)!=192 ||
    module.getDataLayout().getTypeAllocSize(list)!=16 || vma->getElementType(5)!=list)return false;
 auto *body=ownedForwarder(function);if(!body)body=&function;
 for(auto &block:*body)for(auto &instruction:block){
  if(auto *load=dyn_cast<LoadInst>(&instruction)){if(load->isAtomic())return false;continue;}
  if(auto *call=dyn_cast<CallBase>(&instruction)){if(!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic())return false;continue;}
  if(instruction.mayReadOrWriteMemory())return false;
 }
 return true;
}
static std::map<unsigned,llvm::Value *> anonMergeObjects(llvm::Module &module,const std::string &name) {
 using namespace llvm;std::map<unsigned,Value *> objects;
 for(unsigned index=0;index<15;++index){
  Type *type=index==0?static_cast<Type *>(StructType::getTypeByName(module.getContext(),"struct.vma_merge_struct")):
      index<=4?static_cast<Type *>(StructType::getTypeByName(module.getContext(),"struct.vm_area_struct")):
      index<=6?static_cast<Type *>(ArrayType::get(Type::getInt8Ty(module.getContext()),88)):
      static_cast<Type *>(StructType::getTypeByName(module.getContext(),"struct.list_head"));
  auto *object=new GlobalVariable(module,type,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(type),"wk_owned_anon_"+std::to_string(index)+"_"+name);object->setAlignment(Align(64));objects[index]=object;
 }
 return objects;
}
static std::vector<llvm::Value *> anonMergeArguments(llvm::IRBuilder<> &builder,
    llvm::Module &module,std::map<unsigned,llvm::Value *> &objects,llvm::Value *seed) {
 using namespace llvm;
 auto *merge=StructType::getTypeByName(module.getContext(),"struct.vma_merge_struct");
 auto *vma=StructType::getTypeByName(module.getContext(),"struct.vm_area_struct");
 auto *list=StructType::getTypeByName(module.getContext(),"struct.list_head");
 auto bits=[&](unsigned shift,unsigned mask){return builder.CreateAnd(builder.CreateLShr(seed,shift),builder.getInt32(mask));};
 auto identity=[&](Value *code){return builder.CreateSelect(builder.CreateICmpEQ(code,builder.getInt32(0)),ConstantPointerNull::get(builder.getPtrTy()),builder.CreateSelect(builder.CreateICmpEQ(code,builder.getInt32(1)),objects[5],objects[6]));};
 auto *target=builder.CreateURem(bits(1,3),builder.getInt32(3));
 auto *source=builder.CreateURem(bits(3,3),builder.getInt32(3));
 auto *copied=builder.CreateURem(bits(9,3),builder.getInt32(3));
 Value *codes[]={target,builder.CreateURem(builder.CreateAdd(target,builder.getInt32(1)),builder.getInt32(3)),source,copied};
 const unsigned sharedBits[]={7,7,8,11};
 for(unsigned index=0;index<4;++index){
  auto *object=objects[index+1];auto *head=builder.CreateStructGEP(vma,object,5);
  auto *first=objects[7+2*index],*second=objects[8+2*index];
  auto *empty=builder.CreateICmpEQ(codes[index],builder.getInt32(0));
  auto *single=builder.CreateICmpEQ(bits(sharedBits[index],1),builder.getInt32(0));
  builder.CreateStore(identity(codes[index]),builder.CreateStructGEP(vma,object,6));
  builder.CreateStore(builder.CreateSelect(empty,head,first),builder.CreateStructGEP(list,head,0));
  builder.CreateStore(builder.CreateSelect(empty,head,builder.CreateSelect(single,first,second)),builder.CreateStructGEP(list,head,1));
  builder.CreateStore(builder.CreateSelect(single,head,second),builder.CreateStructGEP(list,first,0));
  builder.CreateStore(head,builder.CreateStructGEP(list,first,1));
  builder.CreateStore(head,builder.CreateStructGEP(list,second,0));
  builder.CreateStore(first,builder.CreateStructGEP(list,second,1));
 }
 auto *root=objects[0];
 builder.CreateStore(objects[1],builder.CreateStructGEP(merge,root,2));
 builder.CreateStore(builder.CreateSelect(builder.CreateICmpNE(bits(5,1),builder.getInt32(0)),objects[3],ConstantPointerNull::get(builder.getPtrTy())),builder.CreateStructGEP(merge,root,3));
 builder.CreateStore(objects[2],builder.CreateStructGEP(merge,root,4));
 builder.CreateStore(identity(source),builder.CreateStructGEP(merge,root,11));
 builder.CreateStore(builder.CreateSelect(builder.CreateICmpNE(bits(6,1),builder.getInt32(0)),objects[4],ConstantPointerNull::get(builder.getPtrTy())),builder.CreateStructGEP(merge,root,16));
 return {root,builder.CreateTrunc(bits(0,1),builder.getInt1Ty())};
}
