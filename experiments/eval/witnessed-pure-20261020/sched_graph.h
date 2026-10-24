// SPDX-License-Identifier: GPL-2.0-only
// A finite private scheduler graph for timing the unchanged Linux body.
#pragma once
static bool schedGraphSignature(llvm::Function &function) {
 using namespace llvm;
 auto *rq=StructType::getTypeByName(function.getContext(),"struct.cfs_rq");
 auto *se=StructType::getTypeByName(function.getContext(),"struct.sched_entity");
 if(function.getName()!="vruntime_eligible" || function.arg_size()!=2 ||
    !function.getReturnType()->isIntegerTy(32) || !function.getArg(0)->getType()->isPointerTy() ||
    !function.getArg(1)->getType()->isIntegerTy(64) || !rq || !se || rq->isOpaque() || se->isOpaque() ||
    rq->getNumElements()<=10 || se->getNumElements()<=14)return false;
 for(auto &block:function)for(auto &instruction:block) {
  if(auto *load=dyn_cast<LoadInst>(&instruction)) {if(load->isVolatile() || load->isAtomic())return false;continue;}
  if(auto *call=dyn_cast<CallBase>(&instruction)) {
   if(!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic())return false;
   continue;
  }
  if(instruction.mayReadOrWriteMemory())return false;
 }
 return true;
}
static std::vector<llvm::Value *> schedGraphArguments(llvm::IRBuilder<> &builder,
    llvm::Module &module,llvm::Value *rq,llvm::Value *se,llvm::Value *seed) {
 using namespace llvm;
 auto *rqType=StructType::getTypeByName(module.getContext(),"struct.cfs_rq");
 auto *seType=StructType::getTypeByName(module.getContext(),"struct.sched_entity");
 auto *word=builder.getInt64Ty();
 auto bits=[&](unsigned shift,unsigned mask) {return builder.CreateAnd(builder.CreateLShr(seed,shift),builder.getInt32(mask));};
 auto wide=[&](Value *value) {return builder.CreateZExt(value,word);};
 auto signedBits=[&](unsigned shift,unsigned mask,unsigned bias) {return builder.CreateSExt(builder.CreateSub(bits(shift,mask),builder.getInt32(bias)),word);};
 auto *zero=wide(bits(7,4095));
 builder.CreateStore(signedBits(4,8191,4096),builder.CreateStructGEP(rqType,rq,5));
 builder.CreateStore(wide(bits(17,1023)),builder.CreateStructGEP(rqType,rq,6));
 builder.CreateStore(zero,builder.CreateStructGEP(rqType,rq,7));
 builder.CreateStore(bits(2,3),builder.CreateStructGEP(rqType,rq,8));
 auto *current=builder.CreateSelect(builder.CreateICmpEQ(bits(0,1),builder.getInt32(0)),
     ConstantPointerNull::get(builder.getPtrTy()),se);
 builder.CreateStore(current,builder.CreateStructGEP(rqType,rq,10));
 auto *weightType=StructType::getTypeByName(module.getContext(),"struct.load_weight");
 builder.CreateStore(builder.CreateAdd(wide(bits(9,511)),builder.getInt64(1)),
     builder.CreateStructGEP(weightType,builder.CreateStructGEP(seType,se,0),0));
 builder.CreateStore(builder.CreateTrunc(bits(1,1),builder.getInt8Ty()),builder.CreateStructGEP(seType,se,7));
 builder.CreateStore(builder.CreateAdd(zero,signedBits(19,1023,512)),builder.CreateStructGEP(seType,se,14));
 const int64_t keys[]={-(int64_t(1)<<62),-4294967296LL,-1024,-1,0,1,1024,4294967296LL,
     int64_t(1)<<62,INT64_MIN,INT64_MAX,-17,17,-4096,4096,1048576};
 Value *key=builder.getInt64(keys[0]);auto *choice=bits(4,15);
 for(unsigned i=1;i<16;++i)key=builder.CreateSelect(builder.CreateICmpEQ(choice,builder.getInt32(i)),builder.getInt64(keys[i]),key);
 return {rq,builder.CreateAdd(zero,key)};
}
