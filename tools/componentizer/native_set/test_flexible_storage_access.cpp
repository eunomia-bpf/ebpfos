// SPDX-License-Identifier: GPL-2.0-only
// Bounds diagnostics over a retained original flexible allocation.
#include "typed_kernel_globals.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=7)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
 auto *object=module->getGlobalVariable(argv[2],true);if(!object)return 4;
 unsigned long long offset=std::strtoull(argv[3],nullptr,0);
 unsigned width=std::strtoul(argv[4],nullptr,0);if(width!=1 && width!=8)return 4;
 StringRef name(argv[5]);
 auto *function=Function::Create(FunctionType::get(Type::getInt64Ty(context),false),GlobalValue::ExternalLinkage,name,*module);
 DIBuilder debug(*module,true);auto *file=debug.createFile("flexible-storage-diagnostic.c","/");
 auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"diagnostic only",true,"",0);
 auto *word=debug.createBasicType("long unsigned int",64,dwarf::DW_ATE_unsigned);
 auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word}));
 auto *sp=debug.createFunction(file,name,name,file,1,signature,1,DINode::FlagZero,DISubprogram::SPFlagDefinition);sp->replaceUnit(unit);function->setSubprogram(sp);
 auto *entry=BasicBlock::Create(context,"entry",function);IRBuilder<> builder(entry);
 auto *address=builder.CreateGEP(builder.getInt8Ty(),object,builder.getInt64(offset));
 auto *read=builder.CreateLoad(builder.getIntNTy(width*8),address);read->setVolatile(true);read->setAlignment(Align(1));
 builder.CreateRet(builder.CreateZExtOrTrunc(read,builder.getInt64Ty()));debug.finalize();
 std::error_code ec;raw_fd_ostream out(argv[6],ec,sys::fs::OF_None);if(ec)return 5;WriteBitcodeToFile(*module,out);return 0;
}
