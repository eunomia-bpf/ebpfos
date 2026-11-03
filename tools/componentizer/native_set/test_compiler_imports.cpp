// SPDX-License-Identifier: GPL-2.0-only
#include "compiler_imports.h"
#include "call_witness.h"
#include "../btf/btf_debug_types.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include <fstream>
#include <iostream>
using namespace llvm;
using namespace ebpfos;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  auto *native=btf__new_empty();
  btf__set_pointer_size(native,8);
  int word=btf__add_int(native,"unsigned long",8,0);
  int record=btf__add_struct(native,"cell",8);
  btf__add_field(native,"data",word,0,0);
  int pointer=btf__add_ptr(native,record);
  int proto=btf__add_func_proto(native,word);
  btf__add_func_param(native,"cell",pointer);
  btf__add_func(native,"stock",BTF_FUNC_GLOBAL,proto);
  unsigned size=0;const void *bytes=btf__raw_data(native,&size);
  std::ofstream(argv[1],std::ios::binary).write(static_cast<const char *>(bytes),size);
  btf__free(native);setenv("EBPFOS_TYPE_BTF",argv[1],1);
  unsigned errors=0;
  for(StringRef test:{"exact","flavored","wrong_section","definition","varargs",
      "wrong_convention","wrong_width","missing_debug","wrong_pointee",
      "missing_native","existing_record","inconsistent_call"}) {
    LLVMContext context;Module module(test,context);
    module.setDataLayout("e-p:64:64-i64:64-n32:64");module.setTargetTriple("bpf");
    ImageTypes image(argv[1],module.getDataLayout());DIBuilder debug(module);
    auto *file=debug.createFile("controls.c",".");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"compiler imports",false,"",0);
    DebugTypes types(image,debug,file,true);
    auto *physical=FunctionType::get(test=="wrong_width" ? Type::getInt32Ty(context):Type::getInt64Ty(context),
        {PointerType::getUnqual(context)},test=="varargs");
    StringRef name=test=="flavored" ? "stock___compiler" : test=="missing_native" ? "absent":"stock";
    auto *function=Function::Create(physical,GlobalValue::ExternalLinkage,name,module);
    function->setSection(test=="wrong_section" ? ".text":".ksyms");
    auto *signature=cast<DISubroutineType>(types.get(proto));
    if(test=="wrong_pointee") {
      auto *wrong=debug.createForwardDecl(dwarf::DW_TAG_structure_type,"other",unit,file,1);
      signature=debug.createSubroutineType(debug.getOrCreateTypeArray({types.get(word),debug.createPointerType(wrong,64)}));
    }
    if(test!="missing_debug")function->setSubprogram(debug.createFunction(unit,name,name,file,1,
        signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
    if(test=="wrong_convention")function->setCallingConv(CallingConv::Fast);
    if(test=="definition") {
      function->setSubprogram(nullptr);IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
      builder.CreateRet(ConstantInt::get(physical->getReturnType(),0));
    }
    auto *owner=Function::Create(FunctionType::get(physical->getReturnType(),false),
        GlobalValue::ExternalLinkage,"owner",module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
    auto *call=builder.CreateCall(function,{ConstantPointerNull::get(PointerType::getUnqual(context))});
    call->setCallingConv(function->getCallingConv());builder.CreateRet(call);
    if(test=="existing_record")function->setMetadata("ebpfos.native.entry",MDNode::get(context,{}));
    auto *inconsistent=MDNode::get(context,{MDString::get(context,"inconsistent")});
    if(test=="inconsistent_call")call->setMetadata("ebpfos.native.entry",inconsistent);
    debug.finalize();
    bool expected=test=="exact" || test=="flavored";
    unsigned count=native_set::bindCompilerImports(module);
    bool pass=count==unsigned(expected) &&
        (!expected || (call->getMetadata("ebpfos.native.entry")==function->getMetadata("ebpfos.native.entry") &&
          call->getFnAttr("ebpfos.native.call").isStringAttribute() &&
          call->getFnAttr("ebpfos.native.call").getValueAsString()==*native_set::nativeCallKey(function->getMetadata("ebpfos.native.entry")))) &&
        (test!="inconsistent_call" || call->getMetadata("ebpfos.native.entry")==inconsistent);
    errors+=!pass;std::cout<<test.str()<<','<<count<<','<<pass<<'\n';
  }
  std::cout<<"COMPLETED,12,errors,"<<errors<<'\n';return errors ? 1:0;
}
