// SPDX-License-Identifier: GPL-2.0-only
#include "native_pointer_reads.cpp"
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;Module module("percpu-storage",context);
  module.setDataLayout("e-p:64:64-i64:64-n32:64-S128");
  ImageTypes types(argv[1],module.getDataLayout());
  auto ids=types.image.find(BTF_KIND_VAR,"native_pointer");
  if(ids.size()!=1)return 2;
  DIBuilder debug(module);auto *file=debug.createFile("fixture.c",".");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"fixture",true,"",0);
  DebugTypes imported(types,debug,file);auto *description=imported.get(types.image.type(ids[0])->type);
  if(!description || !imported.supported)return 2;
  auto *pointer=PointerType::get(context,0);auto *word=Type::getInt64Ty(context);
  auto *global=new GlobalVariable(module,pointer,false,GlobalValue::ExternalLinkage,nullptr,"native_pointer");
  global->setSection(".ksyms");global->setAlignment(Align(8));
  global->setMetadata("ebpfos.percpu_ksym",MDNode::get(context,{}));
  global->addDebugInfo(debug.createGlobalVariableExpression(unit,"native_pointer","native_pointer",file,1,description,false,false));
  std::string mode=argv[2];
  if(mode=="marker")global->setMetadata("ebpfos.percpu_ksym",nullptr);
  if(mode=="section")global->setSection(".data");
  if(mode=="defined")global->setInitializer(ConstantPointerNull::get(pointer));
  auto *function=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,"percpu_read",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
  auto *helper=ConstantExpr::getIntToPtr(ConstantInt::get(word,mode=="helper" ? 153 : 154),pointer);
  auto *result=mode=="returnspace" ? PointerType::get(context,1) : pointer;
  auto *slot=builder.CreateCall(FunctionType::get(result,{pointer},mode=="vararg"),helper,{global});
  Value *load=builder.CreateLoad(mode=="narrow" ? Type::getInt32Ty(context) : word,slot,"raw.pointer");
  cast<LoadInst>(load)->setAlignment(Align(1));cast<LoadInst>(load)->setVolatile(true);
  auto *test=builder.CreateICmpEQ(load,ConstantInt::get(load->getType(),0));
  auto *yes=BasicBlock::Create(context,"read",function),*no=BasicBlock::Create(context,"null",function);
  builder.CreateCondBr(test,no,yes);builder.SetInsertPoint(no);builder.CreateRet(builder.getInt64(123));
  builder.SetInsertPoint(yes);
  Value *address=load;if(mode=="narrow")address=builder.CreateZExt(load,word);
  auto *converted=builder.CreateIntToPtr(address,pointer);
  auto *read=builder.CreateLoad(word,converted);builder.CreateRet(read);
  debug.finalize();ModuleAnalysisManager analysis;
  setenv("EBPFOS_TYPE_BTF",argv[1],1);
  TypeRecovery().run(module,analysis);
  bool expect=mode=="positive";
  bool typed=bool(cast<Instruction>(converted)->getMetadata("ebpfos.btf.pointee"));
  if(typed!=expect)return 1;
  NativePointerReads().run(module,analysis);
  unsigned casts=0;
  for(Instruction &instruction:instructions(function))if(auto *call=dyn_cast<CallInst>(&instruction))
    if(call->getCalledFunction() && call->getCalledFunction()->getName()=="bpf_rdonly_cast")++casts;
  if(casts!=unsigned(expect) || cast<Instruction>(test)->getOperand(0)!=load || !cast<LoadInst>(load)->isVolatile() ||
      cast<LoadInst>(load)->getAlign()!=Align(1) || verifyModule(module,&errs()))return 1;
  NativePointerReads().run(module,analysis);
  unsigned twice=0;
  for(Instruction &instruction:instructions(function))if(auto *call=dyn_cast<CallInst>(&instruction))
    if(call->getCalledFunction() && call->getCalledFunction()->getName()=="bpf_rdonly_cast")++twice;
  if(twice!=casts || cast<Instruction>(test)->getOperand(0)!=load)return 1;
  outs()<<mode<<" PASS\n";return 0;
}
