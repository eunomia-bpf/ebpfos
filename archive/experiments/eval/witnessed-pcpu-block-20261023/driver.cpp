// SPDX-License-Identifier: GPL-2.0-only
// A test-driver generator. Original Linux bodies are compiled unchanged.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/ModRef.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/IPO/Internalize.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "owned_memory.h"
#include <fstream>
static bool ownedMemory=false,ownedWrites=false,signalInputs=false,pureVoid=false,sparseInputs=false,tnumInputs=false,outerClock=false,tableInputs=false,mapInputs=false,sparseWrites=false;
static bool normalizedTime=false,pcpu_block=false,dentryOps=false,procDentry=false,childWait=false,nofaultAddrs=false;
static unsigned maxCount=1024;
#include <set>
#include <string>
#include <vector>
using namespace llvm;
#include "sched_graph.h"
#include "inode_flags.h"
#include "vm_stat.h"
#include "anon_merge.h"
#include "name_to_int.h"
#include "pcpu_block.h"
#include "dentry_ops.h"
#include "proc_dentry.h"
#include "child_wait.h"
#include "nofault_addrs.h"
static bool schedGraph=false;
static bool inodeFlags=false;
static bool vmStat=false;
static bool anonMerge=false;
static bool nameInt=false;
static bool write(Module &module,const std::string &path) {
 std::error_code error;raw_fd_ostream out(path,error,sys::fs::OF_None);
 if(error)return false;WriteBitcodeToFile(module,out);return true;
}
static void retain(Module &module,const std::set<std::string> &roots) {
 internalizeModule(module,[&](const GlobalValue &value){return roots.count(value.getName().str());});
 ModuleAnalysisManager analyses;GlobalDCEPass().run(module,analyses);
}
static std::string closureError(Module &module) {
 for(auto &f:module)if(f.isDeclaration() && !f.use_empty() && !f.isIntrinsic() && f.getName()!="wk_native_clock")return "unavailable callee: "+f.getName().str();
 for(auto &g:module.globals())if(g.isDeclaration() && !g.use_empty())return "unavailable storage: "+g.getName().str();
 return "";
}
static Value *argument(IRBuilder<> &b,Function &f,unsigned index,Value *seed) {
 if(f.getFunctionType()->getParamType(index)->isPointerTy())return ConstantPointerNull::get(cast<PointerType>(f.getFunctionType()->getParamType(index)));
 auto name=f.getName();
 if(name=="fault_in_kernel_space") {
  const uint64_t addresses[]={0,1,4095,4096,0x7fffffffefffULL,0x7ffffffff000ULL,0x7fffffffffffULL,0x800000000000ULL,0xffffffffff5fffffULL,0xffffffffff600000ULL,0xffffffffff600001ULL,0xffffffffff600fffULL,0xffffffffff601000ULL,0xffff800000000000ULL,0xffffffff81000000ULL,~uint64_t(0)};
  auto *which=b.CreateAnd(seed,b.getInt32(15));Value *value=b.getInt64(addresses[0]);
  for(unsigned i=1;i<16;++i)value=b.CreateSelect(b.CreateICmpEQ(which,b.getInt32(i)),b.getInt64(addresses[i]),value);
  return value;
 }
 if(normalizedTime && index==1)return b.CreateSExt(b.CreateSub(b.CreateAnd(seed,b.getInt32(8191)),b.getInt32(4096)),b.getInt64Ty());
 if(normalizedTime && index==2) {
  const int64_t samples[]={-3000000001LL,-3000000000LL,-1000000001LL,-1000000000LL,-999999999LL,-1,0,1,999999999LL,1000000000LL,1000000001LL,1999999999LL,2000000000LL,2000000001LL,3000000000LL,3000000001LL};
  Value *value=b.getInt64(samples[0]);auto *which=b.CreateAnd(seed,b.getInt32(15));
  for(unsigned i=1;i<16;++i)value=b.CreateSelect(b.CreateICmpEQ(which,b.getInt32(i)),b.getInt64(samples[i]),value);
  return value;
 }
 if(signalInputs && name=="siginfo_layout") {
  auto *input=b.CreateSub(seed,b.getInt32(index*1013904223U));
  auto *value=index==0?b.CreateURem(input,b.getInt32(36)):b.CreateSub(b.CreateURem(b.CreateUDiv(input,b.getInt32(36)),b.getInt32(144)),b.getInt32(8));
  return b.CreateZExtOrTrunc(value,f.getFunctionType()->getParamType(index));
 }
 auto *i64=b.getInt64Ty();
 Value *wide=b.CreateZExt(seed,i64);
 wide=b.CreateOr(b.CreateShl(wide,32),b.CreateXor(wide,b.getInt64(0x9e3779b9)));
 if(name.starts_with("__clz") || name.starts_with("__ctz")){
  auto bits=f.getFunctionType()->getParamType(index)->getIntegerBitWidth();
  wide=b.CreateShl(b.getInt64(1),b.CreateZExt(b.CreateAnd(seed,b.getInt32(bits-1)),i64));
 }else if(name=="int_pow" && index==1)wide=b.CreateZExt(b.CreateAnd(seed,7),i64);
 else if(name=="rtc_month_days")wide=b.CreateZExt(index==0?b.CreateURem(seed,b.getInt32(12)):b.CreateAdd(b.CreateURem(seed,b.getInt32(64)),b.getInt32(2000)),i64);
 else if(name=="rtc_year_days")wide=b.CreateZExt(index==0?b.CreateAdd(b.CreateURem(seed,b.getInt32(28)),b.getInt32(1)):index==1?b.CreateURem(seed,b.getInt32(12)):b.CreateAdd(b.CreateURem(seed,b.getInt32(64)),b.getInt32(2000)),i64);
 else if(name=="__msecs_to_jiffies" || name=="__usecs_to_jiffies")wide=b.CreateZExt(b.CreateURem(seed,b.getInt32(1000000)),i64);
 else if(name=="_bin2bcd")wide=b.CreateZExt(b.CreateURem(seed,b.getInt32(100)),i64);
 else if(name=="intlog2" || name=="intlog10")wide=b.CreateOr(wide,b.getInt64(1));
 wide=b.CreateAdd(wide,b.getInt64((name=="gcd" || name.starts_with("lcm"))?index:0));
 return b.CreateZExtOrTrunc(wide,f.getFunctionType()->getParamType(index));
}
static void opaqueDeclaration(Function &function) {
 SmallVector<std::pair<unsigned,MDNode *>,8> metadata;function.getAllMetadata(metadata);
 auto *subprogram=function.getSubprogram();function.deleteBody();
 for(auto &item:metadata)if(item.first!=LLVMContext::MD_dbg)function.setMetadata(item.first,item.second);
 if(subprogram) {
  DIBuilder debug(*function.getParent());
  function.setSubprogram(debug.createFunction(subprogram->getScope(),subprogram->getName(),subprogram->getLinkageName(),subprogram->getFile(),subprogram->getLine(),subprogram->getType(),subprogram->getScopeLine(),DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  debug.finalize();
 }
 function.setMemoryEffects(MemoryEffects::unknown());
 for(unsigned index=0;index<function.arg_size();++index)function.removeParamAttr(index,Attribute::Returned);
 function.setLinkage(GlobalValue::ExternalLinkage);
}
static Function *driver(Module &module,Function &source,const std::string &name,bool native) {
 auto &c=module.getContext();IRBuilder<> b(c);
 auto *record=StructType::get(b.getInt32Ty(),b.getInt32Ty(),b.getInt64Ty(),b.getInt64Ty());
 auto *root=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,name,module);
 root->setSection("syscall");auto *entry=BasicBlock::Create(c,"entry",root);
 auto *loop=BasicBlock::Create(c,"loop",root),*done=BasicBlock::Create(c,"done",root),*bad=BasicBlock::Create(c,"invalid",root);
 b.SetInsertPoint(entry);auto *request=root->getArg(0);
 std::map<unsigned,OwnedInput> footprints;std::map<unsigned,Value *> buffers;
 if(childWait)buffers=childWaitObjects(module,name);
 if(procDentry)buffers=procDentryObjects(module,name);
 if(nameInt)buffers=nameIntObjects(module,name);
 if(anonMerge)buffers=anonMergeObjects(module,name);
 if(vmStat){auto *type=StructType::getTypeByName(c,"struct.anon.9");auto *object=new GlobalVariable(module,type,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(type),"wk_owned_mm_"+name);object->setAlignment(Align(64));buffers[0]=object;}
 if(inodeFlags){
  for(auto item:std::vector<std::pair<unsigned,const char *>>{{0,"struct.inode"},{1,"struct.inode_operations"}}){
   auto *type=StructType::getTypeByName(c,item.second);
   auto *object=new GlobalVariable(module,type,item.first==1,GlobalValue::InternalLinkage,ConstantAggregateZero::get(type),"wk_owned_inode_"+std::to_string(item.first)+"_"+name);
   object->setAlignment(Align(64));buffers[item.first]=object;
  }
 }
 if(schedGraph){
  auto *rq=StructType::getTypeByName(c,"struct.cfs_rq"),*se=StructType::getTypeByName(c,"struct.sched_entity");
  auto *rootObject=b.CreateAlloca(rq);rootObject->setAlignment(Align(64));buffers[0]=rootObject;
  auto *currentObject=new GlobalVariable(module,se,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(se),"wk_owned_current_"+name);currentObject->setAlignment(Align(64));buffers[1]=currentObject;
 }
 if(dentryOps){auto *type=StructType::getTypeByName(c,"struct.dentry_operations");auto *object=new GlobalVariable(module,type,true,GlobalValue::InternalLinkage,ConstantAggregateZero::get(type),"wk_empty_dentry_operations");object->setAlignment(Align(64));buffers[0]=object;}
 if(pcpu_block){auto *state=b.CreateAlloca(ArrayType::get(b.getInt32Ty(),8));state->setAlignment(Align(16));buffers[0]=state;}
 if(ownedMemory){
  if(!ownedInputs(source,footprints,ownedWrites,nullptr,sparseInputs,tableInputs,false,mapInputs,sparseWrites,normalizedTime).empty())return nullptr;
  if(sparseInputs){
   unsigned bytes=0,alignment=1;for(auto &item:footprints){bytes=std::max(bytes,item.second.bytes);alignment=std::max(alignment,item.second.alignment);}
   Value *buffer=nullptr;
   if(mapInputs){auto *type=ArrayType::get(b.getInt8Ty(),16384);auto *global=new GlobalVariable(module,type,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(type),"wk_owned_"+name);global->setAlignment(Align(alignment));buffer=global;}
   else{Type *allocation=ArrayType::get(b.getInt8Ty(),bytes);if(sparseWrites && source.getName()=="bprm_stack_limits")allocation=StructType::getTypeByName(c,"struct.linux_binprm");auto *stack=b.CreateAlloca(allocation);stack->setAlignment(Align(alignment));buffer=stack;}
   for(auto &item:footprints)buffers[item.first]=buffer;
  }else for(auto &item:footprints){Type *type=ArrayType::get(b.getInt8Ty(),item.second.bytes);if(normalizedTime)type=StructType::getTypeByName(c,"struct.timespec64");auto *buffer=b.CreateAlloca(type);buffer->setAlignment(Align(item.second.alignment));buffers[item.first]=buffer;}
  if(sparseWrites)for(auto &item:footprints)b.CreateMemSet(buffers[item.first],b.getInt8(0),item.second.bytes,Align(item.second.alignment));
 }
 auto field=[&](unsigned i){return b.CreateStructGEP(record,request,i);};
 auto *count=b.CreateLoad(b.getInt32Ty(),field(0)),*seed=b.CreateLoad(b.getInt32Ty(),field(1));
 Value *clock=native?module.getOrInsertFunction("wk_native_clock",FunctionType::get(b.getInt64Ty(),false)).getCallee():ConstantExpr::getIntToPtr(b.getInt64(5),b.getPtrTy());
 auto *clockType=FunctionType::get(b.getInt64Ty(),false);
 Value *begin=outerClock?static_cast<Value *>(b.getInt64(0)):b.CreateCall(clockType,clock);
 auto *check=BasicBlock::Create(c,"check",root);
 b.CreateCondBr(b.CreateICmpUGT(count,b.getInt32(maxCount)),bad,check);
 b.SetInsertPoint(bad);b.CreateRet(b.getInt32(-22));
 b.SetInsertPoint(check);b.CreateCondBr(b.CreateICmpEQ(count,b.getInt32(0)),done,loop);
 b.SetInsertPoint(loop);auto *index=b.CreatePHI(b.getInt32Ty(),2);index->addIncoming(b.getInt32(0),check);
 auto *sum=b.CreatePHI(b.getInt64Ty(),2);sum->addIncoming(b.getInt64(0),check);
 auto *mixed=b.CreateAdd(seed,b.CreateMul(index,b.getInt32(1664525)));
 if(sparseInputs){
  std::set<unsigned> bytes;for(auto &item:footprints)bytes.insert(item.second.readBytes.begin(),item.second.readBytes.end());
  // Read-only arguments may alias. Initialize exactly the bytes read by the
  // unchanged body, including a zero-input branch, in one owned stack object.
  auto *value=b.CreateSelect(b.CreateICmpEQ(b.CreateAnd(mixed,b.getInt32(3)),b.getInt32(0)),b.getInt32(0),mixed);
  if(mapInputs && source.getName()=="get_rr_interval_rt")value=b.CreateAnd(mixed,b.getInt32(3));
  for(unsigned byte:bytes)b.CreateStore(b.CreateTrunc(b.CreateLShr(value,b.getInt32((byte%4)*8)),b.getInt8Ty()),b.CreateGEP(b.getInt8Ty(),buffers.begin()->second,b.getInt32(byte)));
  if(sparseWrites && source.getName()=="bprm_stack_limits") {
   auto *type=StructType::getTypeByName(c,"struct.linux_binprm");
   if(!type || type->isOpaque() || type->getNumElements()<=20)return nullptr;
   auto *layout=module.getDataLayout().getStructLayout(type);auto *buffer=buffers.at(0);auto *choice=b.CreateAnd(mixed,b.getInt32(7));
   auto store=[&](unsigned field,Value *value){b.CreateStore(value,b.CreateGEP(b.getInt8Ty(),buffer,b.getInt64(layout->getElementOffset(field))));};
   auto *argc=b.CreateSelect(b.CreateICmpEQ(choice,b.getInt32(6)),b.getInt32(-1),b.CreateAnd(mixed,b.getInt32(2047)));
   auto *envc=b.CreateSelect(b.CreateICmpEQ(choice,b.getInt32(7)),b.getInt32(-1),b.CreateAnd(b.CreateLShr(mixed,11),b.getInt32(2047)));
   auto *top=b.CreateSelect(b.CreateICmpEQ(choice,b.getInt32(0)),b.getInt64(0),b.CreateAdd(b.getInt64(8388608),b.CreateZExt(b.CreateAnd(mixed,b.getInt32(4095)),b.getInt64Ty())));
   const uint64_t limits[]={0,131072,524288,4194304,8388608,~uint64_t(0),33554432,1048576};Value *limit=b.getInt64(limits[0]);
   for(unsigned i=1;i<8;++i)limit=b.CreateSelect(b.CreateICmpEQ(choice,b.getInt32(i)),b.getInt64(limits[i]),limit);
   store(4,top);store(12,argc);store(13,envc);store(20,limit);
   b.CreateStore(limit,b.CreateGEP(b.getInt8Ty(),buffer,b.getInt64(layout->getElementOffset(20)+8)));
  }
 }
 std::vector<Value *> args;
 if(nofaultAddrs)args=nofaultArguments(b,module,mixed);
 if(childWait)args=childWaitArguments(b,module,buffers,mixed);
 if(procDentry)args=procDentryArguments(b,module,buffers,mixed);
 if(dentryOps)args=dentryOpsArguments(b,buffers[0],mixed);
 if(pcpu_block)args=pcpu_blockArguments(b,buffers[0],mixed);
 if(nameInt)args=nameIntArguments(b,module,buffers,mixed);
 if(anonMerge)args=anonMergeArguments(b,module,buffers,mixed);
 if(schedGraph)args=schedGraphArguments(b,module,buffers[0],buffers[1],mixed);
 if(vmStat)args=vmStatArguments(b,module,buffers[0],mixed);
 if(inodeFlags)args=inodeFlagsArguments(b,module,buffers[0],buffers[1],mixed);
 for(unsigned i=0;!schedGraph && !inodeFlags && !vmStat && !anonMerge && !nameInt && !pcpu_block && !dentryOps && !procDentry && !childWait && !nofaultAddrs && i<source.arg_size();++i) {
  if(normalizedTime && i>0){args.push_back(argument(b,source,i,mixed));continue;}
  if(tnumInputs){
   auto *wide=b.CreateZExt(mixed,b.getInt64Ty());
   auto *mask=b.CreateAnd(b.CreateLShr(wide,8),b.getInt64(65535));
   auto *value=b.CreateAnd(b.CreateOr(wide,b.getInt64(65536)),b.CreateNot(mask));
   auto *choice=b.CreateAnd(mixed,b.getInt32(3));
   auto *bound=b.CreateSelect(b.CreateICmpEQ(choice,b.getInt32(0)),b.CreateOr(value,mask),
    b.CreateSelect(b.CreateICmpEQ(choice,b.getInt32(1)),b.CreateSub(value,b.getInt64(1)),
     b.CreateSelect(b.CreateICmpEQ(choice,b.getInt32(2)),b.CreateAdd(value,b.CreateLShr(mask,1)),value)));
   args.push_back(i==0?value:i==1?mask:bound);continue;
  }
  auto *word=b.CreateAdd(mixed,b.getInt32(i*1013904223U));
  if(buffers.count(i)) {
   if(sparseInputs){args.push_back(buffers[i]);continue;}
   // Repeat seed-derived bytes; unsigned comparisons include equal inputs
   // when the seed's low two bits are zero. No native kernel pointers.
   auto *value=b.CreateSelect(b.CreateICmpEQ(b.CreateAnd(mixed,b.getInt32(3)),b.getInt32(0)),mixed,word);
   if(source.getName()=="__x64_sys_sched_get_priority_max" || source.getName()=="__x64_sys_sched_get_priority_min")value=b.CreateURem(mixed,b.getInt32(9));
   if(tableInputs && source.getName()=="build_open_flags" && i==0) {
    // open_how: bounded flag/mode/resolve combinations, including errors.
    const uint64_t flags[]={0,1,2,3,64,65,65536,2097152,4259840,2147483648ULL,1024,512,524288,1052672,131072,2048};
    Value *flag=b.getInt64(flags[0]);auto *which=b.CreateAnd(mixed,b.getInt32(15));
    for(unsigned k=1;k<16;++k)flag=b.CreateSelect(b.CreateICmpEQ(which,b.getInt32(k)),b.getInt64(flags[k]),flag);
    auto *mode=b.CreateSelect(b.CreateICmpNE(b.CreateAnd(flag,b.getInt64(4194368)),b.getInt64(0)),b.CreateZExt(b.CreateAnd(b.CreateLShr(mixed,4),b.getInt32(511)),b.getInt64Ty()),b.getInt64(0));
    auto *resolve=b.CreateZExt(b.CreateAnd(b.CreateLShr(mixed,13),b.getInt32(127)),b.getInt64Ty());
    for(unsigned byte=0;byte<footprints[i].bytes;++byte){auto *field=byte<8?flag:byte<16?mode:resolve;b.CreateStore(b.CreateTrunc(b.CreateLShr(field,b.getInt64((byte%8)*8)),b.getInt8Ty()),b.CreateGEP(b.getInt8Ty(),buffers[i],b.getInt32(byte)));}
    args.push_back(buffers[i]);continue;
   }
   for(unsigned byte=0;byte<footprints[i].bytes;++byte)b.CreateStore(b.CreateTrunc(b.CreateLShr(value,b.getInt32((byte%4)*8)),b.getInt8Ty()),b.CreateGEP(b.getInt8Ty(),buffers[i],b.getInt32(byte)));
   args.push_back(buffers[i]);
  }else {
   if(tableInputs && source.getName()=="tty_termios_encode_baud_rate") {
    const unsigned rates[]={0,50,75,110,300,1200,2400,4800,9600,19200,38400,57600,115200,230400,4000000,12345};
    Value *rate=b.getInt32(rates[0]);auto *which=b.CreateAnd(b.CreateAdd(mixed,b.getInt32(i*3)),b.getInt32(15));
    for(unsigned k=1;k<16;++k)rate=b.CreateSelect(b.CreateICmpEQ(which,b.getInt32(k)),b.getInt32(rates[k]),rate);
    word=rate;
   }
   args.push_back(argument(b,source,i,word));
  }
 }
 auto *call=b.CreateCall(&source,args);call->setCallingConv(source.getCallingConv());
 Value *observed=source.getReturnType()->isVoidTy()?static_cast<Value *>(b.getInt64(0)):b.CreateZExtOrTrunc(call,b.getInt64Ty());
 if(pcpu_block)observed=pcpu_blockObserved(b,buffers[0]);
 if(inodeFlags){
  auto *type=StructType::getTypeByName(c,"struct.inode");
  auto *flags=b.CreateZExt(b.CreateLoad(b.getInt16Ty(),b.CreateStructGEP(type,buffers[0],1)),b.getInt64Ty());
  observed=b.CreateOr(observed,b.CreateShl(flags,32));
 }
 if(vmStat){auto *type=StructType::getTypeByName(c,"struct.anon.9");for(unsigned index:vmStatFields)observed=b.CreateXor(b.CreateMul(observed,b.getInt64(1099511628211ULL)),b.CreateLoad(b.getInt64Ty(),b.CreateStructGEP(type,buffers[0],index)));}
 if(ownedWrites)for(auto &item:footprints)for(unsigned byte=0;byte<item.second.bytes;++byte) {
  if(sparseWrites && !item.second.writtenBytes.count(byte))continue;
  auto *value=b.CreateZExt(b.CreateLoad(b.getInt8Ty(),b.CreateGEP(b.getInt8Ty(),buffers[item.first],b.getInt32(byte))),b.getInt64Ty());
  observed=b.CreateXor(b.CreateMul(observed,b.getInt64(1099511628211ULL)),value);
 }
 auto *nextSum=b.CreateAdd(sum,observed);auto *next=b.CreateAdd(index,b.getInt32(1));
 index->addIncoming(next,loop);sum->addIncoming(nextSum,loop);
 b.CreateCondBr(b.CreateICmpULT(next,count),loop,done);
 b.SetInsertPoint(done);auto *result=b.CreatePHI(b.getInt64Ty(),2);result->addIncoming(b.getInt64(0),check);result->addIncoming(nextSum,loop);
 b.CreateStore(result,field(2));Value *elapsed=outerClock?static_cast<Value *>(b.getInt64(0)):b.CreateSub(b.CreateCall(clockType,clock),begin);b.CreateStore(elapsed,field(3));b.CreateRet(b.getInt32(0));
 DIBuilder debug(module);auto *file=debug.createFile("driver.cpp","archive/experiments/eval/witnessed-pure-20261020");
 debug.createCompileUnit(dwarf::DW_LANG_C,file,"WK test driver",true,"",0);
 auto *u32=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned),*u64=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 auto *requestType=debug.createStructType(file,"wk_scalar_request",file,1,192,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({
  debug.createMemberType(file,"count",file,1,32,32,0,DINode::FlagZero,u32),
  debug.createMemberType(file,"seed",file,1,32,32,32,DINode::FlagZero,u32),
  debug.createMemberType(file,"result",file,1,64,64,64,DINode::FlagZero,u64),
  debug.createMemberType(file,"elapsed",file,1,64,64,128,DINode::FlagZero,u64)}));
 auto *pointer=debug.createPointerType(requestType,64);
 auto *prototype=debug.createSubroutineType(debug.getOrCreateTypeArray({u32,pointer}));
 auto *subprogram=debug.createFunction(file,name,name,file,1,prototype,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 root->setSubprogram(subprogram);auto *location=DILocation::get(c,1,1,subprogram);
 for(auto &block:*root)for(auto &instruction:block)instruction.setDebugLoc(location);
 auto *parameter=debug.createParameterVariable(subprogram,"request",1,file,1,pointer,true);
 debug.insertDbgValueIntrinsic(request,parameter,debug.createExpression(),location,entry->getFirstNonPHI());debug.finalize();
 return root;
}
int main(int argc,char **argv) {
 while(argc>4){auto flag=std::string(argv[argc-1]);if(flag=="--short-counts")maxCount=64;else if(flag=="--scale-counts")maxCount=16384;else if(flag=="--outer-clock")outerClock=true;else break;--argc;}
 schedGraph=argc==5 && std::string(argv[4])=="--sched-graph";
 inodeFlags=argc==5 && std::string(argv[4])=="--inode-flags";
 vmStat=argc==5 && std::string(argv[4])=="--vm-stat";
 anonMerge=argc==5 && std::string(argv[4])=="--anon-merge";
 nameInt=argc==5 && std::string(argv[4])=="--name-to-int";
 pureVoid=argc==5 && std::string(argv[4])=="--pure-void";
 tnumInputs=argc==5 && std::string(argv[4])=="--tnum-inputs";
 tableInputs=argc==5 && std::string(argv[4])=="--owned-tables";
 sparseWrites=argc==5 && std::string(argv[4])=="--owned-sparse-writes";
 normalizedTime=argc==5 && std::string(argv[4])=="--normalized-time";
 pcpu_block=argc==5 && std::string(argv[4])=="--pcpu_block";
 dentryOps=argc==5 && std::string(argv[4])=="--dentry-ops";
 nofaultAddrs=argc==5 && std::string(argv[4])=="--nofault-addrs";
 childWait=argc==5 && std::string(argv[4])=="--child-wait";
 procDentry=argc==5 && std::string(argv[4])=="--pid-dentry";
 ownedWrites=tableInputs || sparseWrites || normalizedTime || argc==5 && std::string(argv[4])=="--owned-writes";
 mapInputs=argc==5 && std::string(argv[4])=="--owned-map";
 sparseInputs=mapInputs || sparseWrites || (argc==5 && std::string(argv[4])=="--owned-sparse");
 ownedMemory=ownedWrites || sparseInputs || (argc==5 && std::string(argv[4])=="--owned-memory");
 signalInputs=argc==5 && std::string(argv[4])=="--signal-inputs";
 if(argc!=4 && !ownedMemory && !signalInputs && !pureVoid && !tnumInputs && !schedGraph && !inodeFlags && !vmStat && !anonMerge && !nameInt && !vmStat && !pcpu_block && !dentryOps && !procDentry && !childWait && !nofaultAddrs)return 2;LLVMContext c;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,c);
 if(!module){diagnostic.print(argv[0],errs());return 3;}
 std::ifstream names(argv[2]);std::ofstream manifest(std::string(argv[3])+"/manifest.csv");
 manifest<<"id,function,entry,status,reason\n";std::string name;unsigned id=0;
 auto native=CloneModule(*module);std::vector<std::pair<unsigned,std::string>> kept;std::set<std::string> sourceNames;
 while(std::getline(names,name)) {
  auto *source=module->getFunction(name);std::string error;
  if(!source || source->isDeclaration())error="no source body";
  else if(nofaultAddrs && !nofaultSignature(*source))error="nofault address recipe requires original pointer-comparison body and zero boot CPU initializer";
  else if(childWait && !childWaitSignature(*source))error="child wait requires complete private wait_opts/task/signal/PID layouts and original read-only predicate";
  else if(procDentry && !procDentrySignature(*source))error="proc dentry requires complete private dentry/proc_inode/PID layouts and original read-only predicate";
  else if(dentryOps && !dentryOpsSignature(*source))error="dentry operations require i32(pointer) and complete source operations layout";
  else if(pcpu_block && !pcpu_blockSignature(*source))error="ChaCha recipe requires void(pointer,i32) and64-byte private state";
  else if(schedGraph && !schedGraphSignature(*source))error="scheduler graph requires original read-only vruntime_eligible and complete source objects";
  else if(nameInt && !nameIntSignature(*source))error="name parser requires complete16-byte qstr and immutable names";
  else if(anonMerge && !anonMergeSignature(*source))error="anon merge requires original read-only body and complete private VMA/list objects";
  else if(vmStat && !vmStatSignature(*source))error="VM accounting requires complete1216-byte source layout and four scalar counter fields";
  else if(inodeFlags && !inodeFlagsSignature(*source))error="inode flags require complete private inode/operation objects and only i_opflags writes";
  else if(tnumInputs && name!="tnum_step")error="tnum recipe requires tnum_step";
  else if(normalizedTime && (!normalizedTimeSignature(*source) || !StructType::getTypeByName(c,"struct.timespec64")))error="normalization recipe requires void(timespec64*,i64,i64) and its source layout";
  else if(ownedMemory){std::map<unsigned,OwnedInput> inputs;error=ownedInputs(*source,inputs,ownedWrites,nullptr,sparseInputs,tableInputs,false,mapInputs,sparseWrites,normalizedTime);}
  else if(!schedGraph && !inodeFlags && !vmStat && !anonMerge && !nameInt && !pcpu_block && !dentryOps && !procDentry && !childWait && !nofaultAddrs && !pureFixtureBody(*source))error="needs owned memory or execution context; outside this pure-body protocol";
  if(pureVoid && source && error.empty() && !source->getReturnType()->isVoidTy())error="non-void body; measured by separate protocol";
  if(source && error.empty() && ((!(source->getReturnType()->isIntegerTy() && source->getReturnType()->getIntegerBitWidth()<=64) && !((ownedWrites || pureVoid || vmStat || pcpu_block) && source->getReturnType()->isVoidTy())) || source->isVarArg() || source->arg_size()>5))error="unsupported scalar signature";
  if(!ownedMemory && !schedGraph && !inodeFlags && !vmStat && !anonMerge && !nameInt && !pcpu_block && !dentryOps && !procDentry && !childWait && !nofaultAddrs && source && error.empty())for(auto &arg:source->args())if(arg.getType()->isPointerTy() &&
    (arg.hasNonNullAttr() || arg.getDereferenceableBytes() || arg.hasAttribute(Attribute::ByVal) || arg.hasAttribute(Attribute::StructRet) || arg.hasAttribute(Attribute::InAlloca) || arg.hasAttribute(Attribute::ByRef) || arg.hasAttribute(Attribute::Preallocated))) error="unused pointer requires allocated object; outside NULL-word protocol";
  if(source && error.empty())for(auto &arg:source->args())if(!arg.getType()->isPointerTy() && (!arg.getType()->isIntegerTy() || arg.getType()->getIntegerBitWidth()>64))error="unsupported value argument";
  if(tnumInputs && source && error.empty() && (source->arg_size()!=3 || !source->getReturnType()->isIntegerTy(64)))error="tnum recipe requires three scalar words and scalar result";
  if(tnumInputs && source && error.empty())for(auto &arg:source->args())if(!arg.getType()->isIntegerTy(64))error="tnum recipe requires i64 words";
  if(error.empty())for(auto &block:*source)for(auto &instruction:block)if(auto *call=dyn_cast<CallBase>(&instruction))if(call->isInlineAsm() && !nofaultAddrs && !(pcpu_block && pcpu_blockAssembly(*call)) && !(tnumInputs && tnumRegisterAssembly(*call)) && !(normalizedTime && ownedLocalAssembly(*call)))error="assembly needs a separate execution-context protocol";
  auto entry="wk_cost_"+std::to_string(id);
  if(error.empty()) {
   auto copy=CloneModule(*module);auto *f=copy->getFunction(name);
   f->removeFnAttr(Attribute::AlwaysInline);f->addFnAttr(Attribute::NoInline);
   auto *license=new GlobalVariable(*copy,ArrayType::get(Type::getInt8Ty(c),4),false,GlobalValue::PrivateLinkage,ConstantDataArray::getString(c,"GPL"),"wk_cost_license");license->setSection("license");appendToCompilerUsed(*copy,{license});
   driver(*copy,*f,entry,false);
   retain(*copy,{entry,name,"wk_cost_license"});error=closureError(*copy);
   if(error.empty()) {
    auto body=CloneModule(*copy);retain(*body,{name,"wk_cost_license"});
    if(!write(*body,std::string(argv[3])+"/"+std::to_string(id)+"-body.bc"))return 4;
    for(auto &function:*copy)if(function.getName()!=entry && !function.isDeclaration())opaqueDeclaration(function);
    auto *declaration=copy->getFunction(name);declaration->setLinkage(GlobalValue::ExternalLinkage);
    if(auto *used=copy->getGlobalVariable("llvm.compiler.used"))used->eraseFromParent();
    if(auto *license=copy->getGlobalVariable("wk_cost_license",true))license->eraseFromParent();
    retain(*copy,{entry,name});
    if(!write(*copy,std::string(argv[3])+"/"+std::to_string(id)+".bc"))return 4;
    sourceNames.insert(name);
    auto *nf=native->getFunction(name);nf->removeFnAttr(Attribute::AlwaysInline);nf->addFnAttr(Attribute::NoInline);driver(*native,*nf,entry,true);kept.push_back({id,entry});
   }
  }
  manifest<<id<<','<<name<<','<<entry<<','<<(error.empty()?"ready":"harness_stop")<<','<<error<<'\n';++id;
 }
 auto nativeBodies=CloneModule(*native);retain(*nativeBodies,sourceNames);
 for(auto &name:sourceNames){auto *function=native->getFunction(name);opaqueDeclaration(*function);}
 IRBuilder<> b(c);auto *invoke=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getInt32Ty(),b.getPtrTy()},false),GlobalValue::ExternalLinkage,"wk_scalar_native_invoke",*native);
 auto *entry=BasicBlock::Create(c,"entry",invoke),*missing=BasicBlock::Create(c,"missing",invoke);b.SetInsertPoint(entry);auto *dispatch=b.CreateSwitch(invoke->getArg(0),missing,kept.size());
 for(auto &item:kept){auto *block=BasicBlock::Create(c,"case",invoke);dispatch->addCase(b.getInt32(item.first),block);b.SetInsertPoint(block);b.CreateRet(b.CreateCall(native->getFunction(item.second),{invoke->getArg(1)}));}
 b.SetInsertPoint(missing);b.CreateRet(b.getInt32(-22));retain(*native,{"wk_scalar_native_invoke"});
 // Source modules request the kernel's 8-byte stack boundary. This native
 // userspace oracle calls a libc clock and must obey its 16-byte SysV ABI.
 for(auto &function:*native)function.removeFnAttr("fentry-call");
 for(auto &function:*nativeBodies)function.removeFnAttr("fentry-call");
 native->setModuleFlag(Module::Error,"override-stack-alignment",ConstantAsMetadata::get(b.getInt32(16)));
 nativeBodies->setModuleFlag(Module::Error,"override-stack-alignment",ConstantAsMetadata::get(b.getInt32(16)));
 return write(*native,std::string(argv[3])+"/native.bc") && write(*nativeBodies,std::string(argv[3])+"/native-source.bc")?0:5;
}
