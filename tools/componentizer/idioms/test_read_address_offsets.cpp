// SPDX-License-Identifier: GPL-2.0-only
#include "read_address_offsets.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 3;}
  DIBuilder debug(*module,true);auto *file=debug.createFile("read-controls",".");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"controls",true,"",0);
  auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
  auto *pointer=debug.createPointerType(nullptr,64);
  auto tags=debug.getOrCreateArray({MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:untrusted")})});
  for(Function &function:*module)if(function.getName().starts_with("read_")) {
    auto *scope=debug.createFunction(file,function.getName(),function.getName(),file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray({word,pointer})),1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    scope->replaceUnit(unit);function.setSubprogram(scope);
    debug.createParameterVariable(scope,"base",1,file,1,pointer,true,DINode::FlagArtificial,tags);
  }
  if(auto *bound=module->getFunction("bound_address"))bound->addParamAttr(0,Attribute::get(context,"ebpfos.address.word"));
  debug.finalize();
  unsigned changed=StringRef(argv[3])=="after" ? ebpfos::outlineReadAddressOffsets(*module):0;
  if(StringRef(argv[3])=="after" && ebpfos::outlineReadAddressOffsets(*module))return 4;
  for(Function &function:*module)if(function.getName().starts_with("__ebpfos_read_relative_") && !ebpfos::checkedReadBody(function))return 5;
  if(verifyModule(*module,&errs()))return 6;
  std::error_code ec;raw_fd_ostream out(argv[2],ec,sys::fs::OF_Text);
  if(ec)return 7;module->print(out,nullptr);outs()<<changed<<'\n';return 0;
}
