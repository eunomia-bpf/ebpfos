// SPDX-License-Identifier: GPL-2.0-only
#include "../compiler_functions.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include <cassert>
#include <fstream>
using namespace llvm;
struct Fixture {
 LLVMContext context;Module module;Function *helper;DISubprogram *scope;MDTuple *retained;
 Fixture(StringRef mode,unsigned number=1):module("compiler-functions",context){
  module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64");module.setTargetTriple("bpf");
  module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  DIBuilder debug(module,true);auto *file=debug.createFile(mode=="wrong-file"?"source.c":"cpu-native-calls.c","/");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,mode=="ordinary"||mode=="wrong-producer"?"clang":"CPU storage calls",true,"",0);
  auto *integer=debug.createBasicType("long",64,dwarf::DW_ATE_signed);
  auto *object=debug.createStructType(file,"record",file,1,64,64,DINode::FlagZero,nullptr,{});
  auto *pointer=debug.createPointerType(object,64);
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({integer,pointer}));
  auto *type=FunctionType::get(Type::getInt64Ty(context),{PointerType::get(context,0)},false);
  helper=Function::Create(type,GlobalValue::ExternalLinkage,"forwarder",module);helper->addFnAttr(Attribute::NoInline);
  if(mode!="legacy"&&mode!="ordinary"&&mode!="wrong-file"&&mode!="wrong-producer")helper->addFnAttr(ebpfos::UnitLocalFunction);
  if(mode=="local")helper->setLinkage(GlobalValue::InternalLinkage);
  if(mode!="declaration"){
   scope=debug.createFunction(file,"forwarder","forwarder",file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);scope->replaceUnit(unit);helper->setSubprogram(scope);
   auto tags=debug.getOrCreateArray({MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,mode=="untrusted"?"arg:untrusted":"arg:trusted")})});
   debug.createParameterVariable(scope,"object",1,file,1,pointer,true,DINode::FlagZero,tags);
   auto *native=Function::Create(FunctionType::get(Type::getInt64Ty(context),{PointerType::get(context,0),Type::getInt64Ty(context)},false),GlobalValue::ExternalLinkage,"consume",module);native->setSection(".ksyms");
   IRBuilder<> b(BasicBlock::Create(context,"entry",helper));b.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));auto *call=b.CreateCall(native,{helper->getArg(0),b.getInt64(number)});call->addParamAttr(0,Attribute::getWithAlignment(context,Align(8)));b.CreateRet(call);
   auto *root=Function::Create(type,GlobalValue::ExternalLinkage,number==1?"root_a":"root_b",module);
   auto *rootScope=debug.createFunction(file,root->getName(),root->getName(),file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);rootScope->replaceUnit(unit);root->setSubprogram(rootScope);debug.createParameterVariable(rootScope,"object",1,file,1,pointer,true,DINode::FlagZero,tags);
   IRBuilder<> c(BasicBlock::Create(context,"entry",root));c.SetCurrentDebugLocation(DILocation::get(context,1,0,rootScope));c.CreateRet(c.CreateCall(helper,{root->getArg(0)}));
   if(mode=="address-taken")new GlobalVariable(module,helper->getType(),true,GlobalValue::PrivateLinkage,helper,"address");
   if(mode=="collision")new GlobalVariable(module,Type::getInt64Ty(context),true,GlobalValue::PrivateLinkage,ConstantInt::get(Type::getInt64Ty(context),0),"forwarder.unit.6F776E6572");
  }else scope=nullptr;
  debug.finalize();retained=scope?scope->getRetainedNodes().get():nullptr;
  assert(!verifyModule(module,&errs()));
 }
 void write(StringRef path){std::error_code ec;raw_fd_ostream out(path,ec);assert(!ec);WriteBitcodeToFile(module,out);}
};
int main(int argc,char **argv){assert(argc==2);std::string out=argv[1];
 const char *cases[]={"marked","legacy","ordinary","wrong-producer","wrong-file","declaration","local","export","repeat-owner","repeat-other-owner","collision","address-taken"};
 std::puts("case,expected,scoped");
 for(auto name:cases){StringRef mode=name;Fixture fixture(mode);auto *f=fixture.helper;auto linkage=f->getLinkage();auto attrs=f->getAttributes();SmallVector<Instruction*,4> instructions;SmallVector<Value*,8> operands;for(auto &block:*f)for(auto &instruction:block){instructions.push_back(&instruction);for(Value *v:instruction.operands())operands.push_back(v);}
  std::set<std::string> exports{"root_a","root_b"};if(mode=="export")exports.insert("forwarder");
  unsigned expected=mode=="ordinary"||mode=="wrong-producer"||mode=="wrong-file"||mode=="declaration"||mode=="local"||mode=="export"?0:1;
  unsigned n=ebpfos::scopeCompilerFunctions(fixture.module,"owner",exports);assert(n==expected);assert(f->getLinkage()==linkage);assert(f->getAttributes().removeFnAttribute(fixture.context,ebpfos::UnitLocalFunction)==attrs.removeFnAttribute(fixture.context,ebpfos::UnitLocalFunction));
  if(fixture.scope){assert(fixture.scope->getRetainedNodes().get()==fixture.retained);assert(fixture.scope->getLinkageName()==f->getName());}
  unsigned at=0,op=0;for(auto &block:*f)for(auto &instruction:block){assert(&instruction==instructions[at++]);for(Value *v:instruction.operands())assert(v==operands[op++]);}assert(at==instructions.size()&&op==operands.size());
  assert(!verifyModule(fixture.module,&errs()));assert(ebpfos::scopeCompilerFunctions(fixture.module,mode=="repeat-other-owner"?"other":"owner",exports)==0);
  if(expected)assert(!f->hasLocalLinkage());std::printf("%s,%u,%u\n",name,expected,n);
 }
 Fixture first("legacy",1),second("legacy",7);first.write(out+"/a.bc");second.write(out+"/b.bc");
 Fixture varied("untrusted",7);varied.write(out+"/untrusted.bc");
}
