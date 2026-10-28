// SPDX-License-Identifier: GPL-2.0-only
// Load-only harness: no generated program is attached or executed.
#include "../debug_linkage.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdlib>
#include <set>
#include <linux/bpf.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 2;}
 auto *writer=module->getFunction("writer");if(!writer || writer->arg_size()!=2)return 2;
 writer->setLinkage(GlobalValue::InternalLinkage);writer->setSection("");
 auto *scope=writer->getSubprogram();if(!scope)return 2;
 auto flags=DISubprogram::DISPFlags(scope->getSPFlags()|DISubprogram::SPFlagLocalToUnit);
 auto *local=DISubprogram::getDistinct(context,scope->getScope(),scope->getName(),scope->getLinkageName(),
  scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),scope->getContainingType(),
  scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags(),flags,scope->getUnit(),
  scope->getTemplateParams(),scope->getDeclaration(),nullptr,scope->getThrownTypes(),scope->getAnnotations());
 ebpfos::rebaseDebugSubprogram(*writer,local);
 if(!std::atoi(argv[3]))if(auto *facts=module->getNamedMetadata("ebpfos.owned.types"))module->eraseNamedMetadata(facts);
 DIBuilder debug(*module,true);auto *file=debug.createFile("owned-native-test",".");
 if(std::atoi(argv[3])==2) {
  // Keep a tag but deliberately give its local declaration a different
  // scalar partition. The actual kernel object's layout must win.
  DebugInfoFinder finder;finder.processModule(*module);std::set<DICompositeType *> records;
  for(auto *type:finder.types())if(auto *record=dyn_cast<DICompositeType>(type))
   if(record->getName()=="task_struct")records.insert(record);
  if(auto *facts=module->getNamedMetadata("ebpfos.owned.types"))
   for(auto *fact:facts->operands())if(auto *record=dyn_cast<DICompositeType>(fact->getOperand(2)))records.insert(record);
  for(auto *record:records) {
   SmallVector<Metadata *,32> members;
   for(auto *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(member && member->getName()=="comm")node=debug.createMemberType(record,member->getName(),
     member->getFile(),member->getLine(),member->getSizeInBits(),member->getAlignInBits(),
     member->getOffsetInBits()+8,member->getFlags(),member->getBaseType(),member->getAnnotations());
    members.push_back(node);
   }
   debug.replaceArrays(record,debug.getOrCreateArray(members));
  }
 }
 auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"owned native verifier test",false,"",0);
 auto *integer=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
 auto *pointer=PointerType::getUnqual(context);
 auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(context),{pointer},false),
  GlobalValue::ExternalLinkage,"entry",*module);entry->setSection("syscall");
 auto *entryScope=debug.createFunction(file,"entry","entry",file,1,
  debug.createSubroutineType(debug.getOrCreateTypeArray({integer,debug.createPointerType(nullptr,64)})),
  1,DINode::FlagZero,DISubprogram::SPFlagDefinition);entryScope->replaceUnit(unit);entry->setSubprogram(entryScope);
 debug.createParameterVariable(entryScope,"ctx",1,file,1,debug.createPointerType(nullptr,64),true);
 IRBuilder<> builder(BasicBlock::Create(context,"entry",entry));
 builder.SetCurrentDebugLocation(DILocation::get(context,1,1,entryScope));
 auto *task=builder.CreateCall(FunctionType::get(pointer,false),
  ConstantExpr::getIntToPtr(builder.getInt64(BPF_FUNC_get_current_task_btf),pointer),{});
 auto *index=builder.CreateCall(FunctionType::get(builder.getInt32Ty(),false),
  ConstantExpr::getIntToPtr(builder.getInt64(BPF_FUNC_get_prandom_u32),pointer),{});
 auto *result=builder.CreateCall(writer,{task,builder.CreateZExt(index,builder.getInt64Ty())});
 builder.CreateRet(result);
 auto *bytes=ConstantDataArray::getString(context,"GPL");
 auto *license=new GlobalVariable(*module,bytes->getType(),true,GlobalValue::ExternalLinkage,bytes,"LICENSE");
 license->setSection("license");debug.finalize();
 if(verifyModule(*module,&errs()))return 2;
 std::error_code error;raw_fd_ostream output(argv[2],error);if(error)return 2;
 WriteBitcodeToFile(*module,output);return 0;
}
