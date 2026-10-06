// SPDX-License-Identifier: GPL-2.0-only
#include "native_pointer_reads.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
int main(int argc,char **argv) {
  if(argc==5 && StringRef(argv[1])=="--mutate") {
    ebpfos::BTF image(argv[2]);auto ids=image.find(BTF_KIND_FUNC,"read");
    if(ids.size()!=1)return 2;
    auto *function=image.type(ids[0]);int result=-1;
    if(StringRef(argv[4])=="contract")result=btf__add_decl_tag(image.data,"guarded",ids[0],0);
    if(StringRef(argv[4])=="ambiguous")result=btf__add_func(image.data,"read",static_cast<btf_func_linkage>(btf_vlen(function)),function->type);
    if(result<0)return 2;
    __u32 size;const void *data=btf__raw_data(image.data,&size);
    std::error_code ec;raw_fd_ostream output(argv[3],ec);
    if(ec || !data)return 2;output.write(static_cast<const char *>(data),size);return 0;
  }
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module)return 2;
  auto *old=module->getFunction("read");if(!old || old->isDeclaration())return 2;
  std::string mode=argv[3];std::string name=old->getName().str();old->setName(name+".source");
  SmallVector<Type *,4> args(old->getFunctionType()->params());
  auto *result=StructType::get(old->getReturnType(),Type::getInt32Ty(context));
  auto *copy=Function::Create(FunctionType::get(result,args,mode=="vararg"),old->getLinkage(),name,*module);
  ValueToValueMapTy values;auto destination=copy->arg_begin();
  for(Argument &argument:old->args())values[&argument]=&*destination++;
  SmallVector<ReturnInst *,4> returns;
  CloneFunctionInto(copy,old,values,CloneFunctionChangeType::LocalChangesOnly,returns);
  for(ReturnInst *ret:returns) {
    IRBuilder<> at(ret);Value *packed=at.CreateInsertValue(PoisonValue::get(result),ret->getReturnValue(),0);
    packed=at.CreateInsertValue(packed,at.getInt32(0),1);at.CreateRet(packed);ret->eraseFromParent();
  }
  old->eraseFromParent();
  if(mode=="adapter")copy->setName("read.adapter");
  if(mode=="missing")copy->setSubprogram(nullptr);
  if(mode=="declaration")copy->deleteBody();
  ImageTypes types(argv[2],module->getDataLayout());
  bool expect=mode=="positive";
  if(bool(nativeDefinitionParameters(types,*copy))!=expect)return 1;
  setenv("EBPFOS_TYPE_BTF",argv[2],1);ModuleAnalysisManager analysis;
  TypeRecovery().run(*module,analysis);
  auto attribute=copy->getAttributes().getParamAttr(0,"ebpfos.btf.pointee");
  if(expect && !attribute.isStringAttribute())return 1;
  NativePointerReads().run(*module,analysis);
  unsigned count=0;
  for(Instruction &instruction:instructions(copy))if(auto *call=dyn_cast<CallInst>(&instruction))
    if(call->getCalledFunction() && call->getCalledFunction()->getName()=="bpf_rdonly_cast")++count;
  if(count!=unsigned(expect) || verifyModule(*module,&errs()))return 1;
  if(expect) {
    bool guard=false;
    for(Instruction &instruction:instructions(copy))if(auto *cmp=dyn_cast<ICmpInst>(&instruction)) {
      if(isa<LoadInst>(cmp->getOperand(0)) && isa<ConstantPointerNull>(cmp->getOperand(1)))guard=true;
    }
    if(!guard)return 1;
    TypeRecovery().run(*module,analysis);NativePointerReads().run(*module,analysis);
    unsigned twice=0;
    for(Instruction &instruction:instructions(copy))if(auto *call=dyn_cast<CallInst>(&instruction))
      if(call->getCalledFunction() && call->getCalledFunction()->getName()=="bpf_rdonly_cast")++twice;
    if(twice!=count || !copy->getAttributes().getParamAttr(0,"ebpfos.btf.pointee").isStringAttribute())return 1;
  }
  outs()<<mode<<" PASS\n";
}
