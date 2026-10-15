// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include <fstream>
#include <set>
#include <functional>
using namespace llvm;
static void describe(Function &f){
 auto &m=*f.getParent();auto &c=m.getContext();DIBuilder d(m);auto *file=d.createFile("sched-body-cost",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM scalar body adapter",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);SmallVector<Metadata*,8> ts(5,u64);auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray(ts)),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);f.setSubprogram(sp);unsigned n=1;for(auto &a:f.args()){a.setName("arg"+Twine(n));d.createParameterVariable(sp,a.getName(),n++,file,1,u64,true);}d.finalize();for(auto &b:f)for(auto &i:b)i.setDebugLoc(DILocation::get(c,1,1,sp));
}
int main(int argc,char **argv){
 if(argc!=7)return 2;LLVMContext c;SMDiagnostic e;auto source=parseIRFile(argv[1],e,c);if(!source){e.print(argv[0],errs());return 3;}auto *src=source->getFunction(argv[2]);if(!src||src->isDeclaration())return 4;
 bool native=StringRef(argv[3])=="native";StringRef variant=argv[4];auto m=std::make_unique<Module>("sched_scalar",c);m->setDataLayout(source->getDataLayout());m->setTargetTriple(native?"x86_64-linux-gnu":"bpf");
 ValueToValueMapTy map;std::set<GlobalVariable*> used;std::set<Value*> visited;
 std::function<void(Value*)> visit=[&](Value *v){if(!visited.insert(v).second)return;if(auto *g=dyn_cast<GlobalVariable>(v)){if(g->hasInitializer()&&g->isConstant()){used.insert(g);visit(g->getInitializer());}return;}if(auto *constant=dyn_cast<Constant>(v))for(Value *op:constant->operands())visit(op);};
 for(auto &bb:*src)for(auto &i:bb)for(Value *v:i.operands())visit(v);
 for(auto *g:used){auto *copy=new GlobalVariable(*m,g->getValueType(),true,GlobalValue::InternalLinkage,nullptr,g->getName());copy->setAlignment(g->getAlign());map[g]=copy;}
 for(auto *g:used)cast<GlobalVariable>(map[g])->setInitializer(cast<Constant>(MapValue(g->getInitializer(),map)));
 auto *ty=FunctionType::get(Type::getInt64Ty(c),SmallVector<Type*,4>(4,Type::getInt64Ty(c)),false);auto *f=Function::Create(ty,GlobalValue::ExternalLinkage,argv[6],*m);IRBuilder<> b(BasicBlock::Create(c,"arguments",f));
 unsigned n=0;for(auto &arg:src->args()){
  if(arg.getType()->isPointerTy()){if(!arg.use_empty())return 5;map[&arg]=ConstantPointerNull::get(cast<PointerType>(arg.getType()));}
  else {if(!arg.getType()->isIntegerTy())return 5;if(arg.use_empty())map[&arg]=ConstantInt::get(arg.getType(),0);else {if(n>=4)return 5;map[&arg]=b.CreateTruncOrBitCast(f->getArg(n),arg.getType());}}n++;
 }
 // Clone intrinsic declarations and retain their exact semantics.
 for(auto &callee:*source)if(callee.isIntrinsic())map[&callee]=m->getOrInsertFunction(callee.getName(),callee.getFunctionType()).getCallee();
 SmallVector<ReturnInst*,8> returns;CloneFunctionInto(f,src,map,CloneFunctionChangeType::DifferentModule,returns);b.CreateBr(cast<BasicBlock>(map[&src->getEntryBlock()]));
 for(auto *r:returns){b.SetInsertPoint(r);auto *v=r->getReturnValue();auto *value=v?b.CreateZExtOrTrunc(v,b.getInt64Ty()):b.getInt64(0);b.CreateRet(value);r->eraseFromParent();}
 StripDebugInfo(*m);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);f->addFnAttr(Attribute::NoInline);f->addFnAttr(Attribute::NoRedZone);f->addFnAttr("no-jump-tables","true");if(variant=="base")f->addFnAttr(Attribute::OptimizeForSize);describe(*f);
 if(native){
  // Retain the source's frame policy and the execution kernel's configured
  // return/branch hardening. Omitting the native return thunk would charge
  // its security work only to the stock BPF JIT.
  if(src->hasFnAttribute("frame-pointer"))f->addFnAttr(src->getFnAttribute("frame-pointer"));
  f->addFnAttr(Attribute::FnRetThunkExtern);
  m->addModuleFlag(Module::Override,"function_return_thunk_extern",1);
  m->addModuleFlag(Module::Override,"cf-protection-branch",1);
 }
 if(!native){auto *root=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"root",*m);root->setSection("raw_tp/sched_scalar");b.SetInsertPoint(BasicBlock::Create(c,"entry",root));SmallVector<Value*,4> args;for(unsigned i=0;i<4;i++)args.push_back(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),root->getArg(0),i)));b.CreateRet(b.CreateTrunc(b.CreateCall(f,args),b.getInt32Ty()));
  // The root is an ordinary context entry, never called under the scalar ABI.
  DIBuilder d(*m);auto *file=d.createFile("sched-root",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM admission root",false,"",0);auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);auto *u32=d.createBasicType("unsigned",32,dwarf::DW_ATE_unsigned);auto *ptr=d.createPointerType(u64,64);auto *sp=d.createFunction(file,"root","root",file,1,d.createSubroutineType(d.getOrCreateTypeArray({u32,ptr})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);root->setSubprogram(sp);d.createParameterVariable(sp,"ctx",1,file,1,ptr,true);d.finalize();for(auto &bb:*root)for(auto &i:bb)i.setDebugLoc(DILocation::get(c,1,1,sp));
  auto *license=ConstantDataArray::getString(c,"GPL");auto *g=new GlobalVariable(*m,license->getType(),false,GlobalValue::ExternalLinkage,license,"sched_license");g->setSection("license");appendToUsed(*m,{root,g});
 }
 m->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);m->addModuleFlag(Module::Warning,"Dwarf Version",5);
 if(verifyModule(*m,&errs()))return 6;std::error_code ec;raw_fd_ostream out(argv[5],ec);if(ec)return 7;WriteBitcodeToFile(*m,out);return 0;
}
