// SPDX-License-Identifier: GPL-2.0-only
// Complete qstr values refer to immutable, terminated16-byte name objects.
#pragma once
static const char nameIntStrings[32][16]={"","0","1","9","10","01","00","123","4294967279","4294967280","4294967295","4294967296","9999999999","-1","+1","12x3","123456789","987654321","1000000000","0000000001","2147483647","2147483648","42\0x","1 2","123456789012","999999999999999","8","15","4294967270","4294967279","429496728","429496727"};
static const unsigned nameIntLengths[32]={0,1,1,1,2,2,2,3,10,10,10,10,10,2,2,4,9,9,10,10,10,10,4,3,12,15,1,2,10,10,9,9};
static bool nameIntSignature(llvm::Function &function) {
 using namespace llvm;
 auto *type=StructType::getTypeByName(function.getContext(),"struct.qstr");
 if(function.getName()!="name_to_int" || function.arg_size()!=1 || !function.getReturnType()->isIntegerTy(32) || !function.getArg(0)->getType()->isPointerTy() || !type || type->isOpaque() || type->getNumElements()!=2)return false;
 auto *layout=function.getParent()->getDataLayout().getStructLayout(type);
 if(layout->getSizeInBytes()!=16 || layout->getElementOffset(1)!=8 || !type->getElementType(1)->isPointerTy())return false;
 for(auto &block:function)for(auto &instruction:block){
  if(auto *load=dyn_cast<LoadInst>(&instruction)){if(load->isAtomic() || load->isVolatile())return false;continue;}
  if(auto *call=dyn_cast<CallBase>(&instruction)){if(!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic())return false;continue;}
  if(instruction.mayReadOrWriteMemory())return false;
 }
 return true;
}
static std::map<unsigned,llvm::Value *> nameIntObjects(llvm::Module &module,const std::string &name){
 using namespace llvm;auto &context=module.getContext();
 auto *object=new GlobalVariable(module,StructType::getTypeByName(context,"struct.qstr"),false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(StructType::getTypeByName(context,"struct.qstr")),"wk_name_qstr_"+name);object->setAlignment(Align(64));
 auto *bytes=ArrayType::get(Type::getInt8Ty(context),16);std::vector<Constant *> strings,lengths;
 for(unsigned i=0;i<32;++i){strings.push_back(ConstantDataArray::get(context,llvm::ArrayRef<uint8_t>(reinterpret_cast<const uint8_t *>(nameIntStrings[i]),16)));lengths.push_back(ConstantInt::get(Type::getInt32Ty(context),nameIntLengths[i]));}
 auto *text=new GlobalVariable(module,ArrayType::get(bytes,32),true,GlobalValue::InternalLinkage,ConstantArray::get(ArrayType::get(bytes,32),strings),"wk_name_text_"+name);text->setAlignment(Align(64));
 auto *sizes=new GlobalVariable(module,ArrayType::get(Type::getInt32Ty(context),32),true,GlobalValue::InternalLinkage,ConstantArray::get(ArrayType::get(Type::getInt32Ty(context),32),lengths),"wk_name_lengths_"+name);sizes->setAlignment(Align(64));
 return {{0,object},{1,text},{2,sizes}};
}
static std::vector<llvm::Value *> nameIntArguments(llvm::IRBuilder<> &builder,llvm::Module &module,std::map<unsigned,llvm::Value *> &objects,llvm::Value *seed){
 using namespace llvm;auto *choice=builder.CreateAnd(seed,builder.getInt32(31));auto *array=ArrayType::get(ArrayType::get(builder.getInt8Ty(),16),32);auto *text=builder.CreateInBoundsGEP(array,objects[1],{builder.getInt32(0),choice,builder.getInt32(0)});auto *size=builder.CreateLoad(builder.getInt32Ty(),builder.CreateInBoundsGEP(ArrayType::get(builder.getInt32Ty(),32),objects[2],{builder.getInt32(0),choice}));
 builder.CreateStore(builder.CreateOr(builder.CreateShl(builder.CreateZExt(size,builder.getInt64Ty()),32),builder.CreateZExt(seed,builder.getInt64Ty())),objects[0]);
 builder.CreateStore(text,builder.CreateStructGEP(StructType::getTypeByName(module.getContext(),"struct.qstr"),objects[0],1));return {objects[0]};
}
