#include "../componentizer/idioms/koperation_descriptors.h"

#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/IR/Verifier.h"
#include <cassert>

static void contractFixture(llvm::Module &module,llvm::StringRef target,
                            llvm::StringRef path) {
 ebpfos::BTF original(target.str().c_str());assert(original.data);
 int word=btf__add_int(original.data,"contract_word",8,0);assert(word>0);
 int proto=btf__add_func_proto(original.data,word);assert(proto>0);
 for(int i=0;i<3;++i)assert(!btf__add_func_param(original.data,"value",word));
 int model=btf__add_func(original.data,"bpf_ebpfos_kop_fixture",BTF_FUNC_GLOBAL,proto);
 assert(model>0);
 auto tzcnt=original.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_tzcnt64");assert(tzcnt.size()==1);
 assert(btf__add_decl_tag(original.data,"bpf_kop_preserved_regs:50",tzcnt[0],-1)>0);
 assert(btf__add_decl_tag(original.data,"bpf_kop_preserved_regs:62",tzcnt[0],-1)>0);
 assert(btf__add_decl_tag(original.data,"bpf_kop_preserved_regs:0",tzcnt[0],0)>0);
 assert(btf__add_decl_tag(original.data,"bpf_kop_preserved_regs:4",model,-1)>0);
 // This same source declaration is published by kernel a7f4337b71. It is
 // fixture data here; the installed Native and its proof remain unchanged.
 auto task=original.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_current_task");assert(task.size()==1);
 assert(btf__add_decl_tag(original.data,"bpf_kop_preserved_regs:62",task[0],-1)>0);
 __u32 size=0;auto *data=btf__raw_data(original.data,&size);assert(data);
 std::error_code error;llvm::raw_fd_ostream output(path,error);assert(!error);
 output.write(static_cast<const char *>(data),size);output.close();
 ebpfos::BTF image(path.str().c_str());assert(image.data);
 koperation_data::bindPreservedRegisters(module,image);
 // A mixed three-input contract retains r2 while r1/r3 remain tied defs.
 llvm::Module control("partial-register-contract",module.getContext());
 koperation_data::bindPreservedRegisters(control,image);
 auto &ctx=control.getContext();auto *wordType=llvm::Type::getInt64Ty(ctx);
 auto *f=llvm::Function::Create(llvm::FunctionType::get(wordType,
     {wordType,wordType,wordType},false),llvm::GlobalValue::ExternalLinkage,"model",control);
 llvm::IRBuilder<> b(llvm::BasicBlock::Create(ctx,"entry",f));
 control.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(
   llvm::MDNode::get(ctx,{llvm::MDString::get(ctx,"fixture"),llvm::ConstantAsMetadata::get(b.getInt32(1))}));
 llvm::SmallVector<llvm::Value *> args;for(auto &arg:f->args())args.push_back(&arg);
 auto *value=koperation_data::emitSourceMemoryFreeKoperation(b,1,1,args,64);
 auto *extract=llvm::cast<llvm::ExtractValueInst>(value);
 auto *call=llvm::cast<llvm::CallInst>(extract->getAggregateOperand());
 auto *assembly=llvm::cast<llvm::InlineAsm>(call->getCalledOperand());
 assert(assembly->getConstraintString()=="={r0},={r1},={r3},1,{r2},2,~{r4},~{r5},~{memory}");
 assert(llvm::cast<llvm::StructType>(call->getType())->getNumElements()==3);
 b.CreateRet(value);assert(!llvm::verifyModule(control,&llvm::errs()));
 // Rebinding an existing call can remove scratch defs without changing
 // any tied argument outputs, IR result type or encoded operation bytes.
 control.getNamedMetadata("ebpfos.koperation.preserved-regs")->clearOperands();
 b.SetInsertPoint(f->getEntryBlock().getTerminator());
 auto *old=koperation_data::emitKoperation(b,1,1,{},64);
 auto *scratch=llvm::cast<llvm::CallInst>(old);
 auto *before=llvm::cast<llvm::InlineAsm>(scratch->getCalledOperand());
 koperation_data::bindPreservedRegisters(control,image);
 auto *after=llvm::cast<llvm::InlineAsm>(scratch->getCalledOperand());
 assert(after->getConstraintString()=="={r0},~{r1},~{r3},~{r4},~{r5},~{memory}");
 assert(before->getAsmString()==after->getAsmString());
 assert(before->getFunctionType()==after->getFunctionType());
 scratch->eraseFromParent();
}

int main(int argc,char **argv){
 llvm::LLVMContext context;llvm::SMDiagnostic error;
 auto module=llvm::parseIRFile(argv[1],error,context);if(!module)return 1;
 module->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 unsigned index=0;llvm::StringRef mode(argv[3]);bool guest=mode.starts_with("guest");
 bool provider=mode=="guest-provider";
 if(mode=="guest-root") {assert(argc==5);contractFixture(*module,argv[4],std::string(argv[2])+".btf");}
 for(llvm::Function &f:*module){if(f.isDeclaration())continue;
  auto *scope=f.getSubprogram();f.deleteBody();f.setSubprogram(scope);
  f.removeFnAttr(llvm::Attribute::Memory);f.removeFnAttr(llvm::Attribute::NoSync);
  llvm::IRBuilder<> b(llvm::BasicBlock::Create(context,"entry",&f));
  if(scope)b.SetCurrentDebugLocation(llvm::DILocation::get(context,scope->getLine(),0,scope));
  unsigned id=32000+index;uint64_t payload=index==1?(uint64_t(id)<<8)|3:
    index==2?(uint64_t(id)<<24)|0xfedabc:id;
  if(guest)module->getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(
    llvm::MDNode::get(context,{llvm::MDString::get(context,provider?"sfence":"tzcnt64"),
      llvm::ConstantAsMetadata::get(b.getInt32(id))}));
  llvm::SmallVector<llvm::Value *> args;if(guest && !provider)args.push_back(f.getArg(0));
  auto *value=koperation_data::emitKoperation(b,id,payload,args,64);
  if(provider){b.CreateRet(b.getInt64(0));++index;continue;}
  if(mode.starts_with("guest-root")) {
   if(mode=="guest-root") {
    auto *call=llvm::cast<llvm::CallInst>(value);
    assert(llvm::cast<llvm::InlineAsm>(call->getCalledOperand())->getConstraintString()==
       "={r0},{r1},~{r2},~{r3},~{memory}");
   }
   value=b.CreateAdd(value,args[0]);
   value=b.CreateAdd(value,b.CreateCall(module->getOrInsertFunction(
      "bound_helper",llvm::FunctionType::get(b.getInt64Ty(),false))));
  }
  b.CreateRet(b.CreateAdd(value,b.getInt64(32000)));++index;
 }
 std::error_code ec;llvm::raw_fd_ostream output(argv[2],ec);if(ec)return 1;
 module->print(output,nullptr);return 0;
}
