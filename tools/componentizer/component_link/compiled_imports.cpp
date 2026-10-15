// SPDX-License-Identifier: GPL-2.0-only
// Describe compiled imports with their provider's physical BPF prototype,
// after checking the original source ABI. An erased implementation result may
// be bound only when every direct caller discards the original C result.
#include "import_abi.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <memory>
#include <vector>
using namespace llvm;
using namespace component_link::compiled_import;

int main(int argc,char **argv)
{
 if(argc<4){errs()<<"usage: compiled-imports CALLER.bc OUTPUT.bc PROVIDER.bc ...\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto caller=parseIRFile(argv[1],diagnostic,context);
 if(!caller){diagnostic.print(argv[0],errs());return 1;}
 std::vector<std::unique_ptr<Module>> providers;
 std::map<std::string,Function *> definitions;
 for(int i=3;i<argc;++i){
  auto provider=parseIRFile(argv[i],diagnostic,context);
  if(!provider){diagnostic.print(argv[0],errs());return 1;}
  if(provider->getDataLayout()!=caller->getDataLayout() || provider->getTargetTriple()!=caller->getTargetTriple()){
   errs()<<"incompatible compiled target\n";return 1;}
  for(Function &function:*provider){
   if(function.isDeclaration() || function.hasLocalLinkage())continue;
   if(!definitions.emplace(function.getName().str(),&function).second){errs()<<"ambiguous compiled provider: "<<function.getName()<<'\n';return 1;}
  }providers.push_back(std::move(provider));
 }
 std::vector<std::pair<Function *,Function *>> imports;
 std::vector<bool> erased,unused;
 for(Function &function:*caller){
  if(!function.isDeclaration() || function.use_empty() || function.getSection()==".ksyms")continue;
  auto found=definitions.find(function.getName().str());if(found==definitions.end())continue;
  auto &provider=*found->second;
  bool discard=discardedResult(function,provider);
  bool unobserved=unusedPointerArguments(function,provider);
  if((function.getFunctionType()!=provider.getFunctionType() && !discard && !unobserved) || function.getCallingConv()!=provider.getCallingConv() ||
     function.getAddressSpace()!=provider.getAddressSpace() || !function.getSubprogram() || !provider.getSubprogram() ||
     !sameRegisterABI(function,provider,discard) || !completeArgumentRecords(function) || !completeArgumentRecords(provider) ||
     !component_link::sameUnitSourceTypes(function,provider)){
   errs()<<"incompatible logical source prototype: "<<function.getName()<<" physical="<<(function.getFunctionType()==provider.getFunctionType())<<" discarded="<<discard<<" registers="<<sameRegisterABI(function,provider,discard)<<" complete="<<(completeArgumentRecords(function)&&completeArgumentRecords(provider))<<" source="<<component_link::sameUnitSourceTypes(function,provider)<<'\n';return 1;
  }
  imports.emplace_back(&function,&provider);
  erased.push_back(discard);
  unused.push_back(unobserved);
 }
 for(unsigned index=0;index<imports.size();++index){
  auto [function,provider]=imports[index];
  if(erased[index])function=bindDiscardedResult(*function,*provider);
  if(unused[index])function=bindUnusedPointerArguments(*function,*provider);
  auto *source=provider->getSubprogram();auto flags=source->getSPFlags()&~DISubprogram::SPFlagDefinition&~DISubprogram::SPFlagLocalToUnit;
  function->setSubprogram(DISubprogram::get(context,source->getScope(),function->getName(),function->getName(),source->getFile(),
   source->getLine(),source->getType(),source->getScopeLine(),source->getContainingType(),source->getVirtualIndex(),source->getThisAdjustment(),
   source->getFlags()&~DINode::FlagAllCallsDescribed,flags,nullptr,source->getTemplateParams(),source->getDeclaration()));
  // Preserve the logical signature for another compilation/publication step.
  if(auto *original=provider->getMetadata("ebpfos.source.value-abi"))function->setMetadata("ebpfos.source.value-abi",original);
  outs()<<"compiled_import "<<function->getName()<<'\n';
 }
 if(verifyModule(*caller,&errs()))return 1;
 std::error_code error;raw_fd_ostream output(argv[2],error,sys::fs::OF_None);
 if(error){errs()<<error.message()<<'\n';return 1;}
 WriteBitcodeToFile(*caller,output);return 0;
}
