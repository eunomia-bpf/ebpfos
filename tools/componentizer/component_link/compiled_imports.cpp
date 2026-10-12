// SPDX-License-Identifier: GPL-2.0-only
// Describe compiled imports with their provider's physical BPF prototype,
// after checking the original source ABI. No calls or values are rewritten.
#include "unit_types.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <memory>
#include <vector>
using namespace llvm;
static DISubroutineType *logicalSignature(const Function &function)
{
 if(auto *original=function.getMetadata("ebpfos.source.value-abi"))
  if(original->getNumOperands()==1)return dyn_cast_or_null<DISubroutineType>(original->getOperand(0));
 auto *scope=function.getSubprogram();return scope?scope->getType():nullptr;
}
static bool completeArgumentRecords(const Function &function)
{
 auto *signature=logicalSignature(function);if(!signature)return false;
 auto types=signature->getTypeArray();
 auto unqualified=[](DIType *type){
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)){
   auto tag=derived->getTag();
   if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type && tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
   type=derived->getBaseType();
  }return type;
 };
 for(unsigned i=1;i<types.size();++i){
  auto *type=unqualified(dyn_cast_or_null<DIType>(types[i]));
  if(auto *pointer=dyn_cast_or_null<DIDerivedType>(type))
   if(pointer->getTag()==dwarf::DW_TAG_pointer_type)type=unqualified(pointer->getBaseType());
  if(auto *record=dyn_cast_or_null<DICompositeType>(type))if(record->isForwardDecl())return false;
 }return true;
}
static bool sameRegisterABI(const Function &left,const Function &right)
{
 // These attributes affect the physical argument/result convention. Source
 // layout matching cannot repair an incompatible call instruction.
 for(unsigned index=0;index<=left.arg_size();++index){
  auto a=index?left.getAttributes().getParamAttrs(index-1):left.getAttributes().getRetAttrs();
  auto b=index?right.getAttributes().getParamAttrs(index-1):right.getAttributes().getRetAttrs();
  for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::ByVal,Attribute::StructRet,Attribute::InReg,
                Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError})
   if(a.getAttribute(kind)!=b.getAttribute(kind))return false;
 }return true;
}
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
 for(Function &function:*caller){
  if(!function.isDeclaration() || function.use_empty() || function.getSection()==".ksyms")continue;
  auto found=definitions.find(function.getName().str());if(found==definitions.end())continue;
  auto &provider=*found->second;
  if(function.getFunctionType()!=provider.getFunctionType() || function.getCallingConv()!=provider.getCallingConv() ||
     function.getAddressSpace()!=provider.getAddressSpace() || !function.getSubprogram() || !provider.getSubprogram() ||
     !sameRegisterABI(function,provider) || !completeArgumentRecords(function) || !completeArgumentRecords(provider) ||
     !component_link::sameUnitSourceTypes(function,provider)){
   errs()<<"incompatible logical source prototype: "<<function.getName()<<'\n';return 1;
  }
  imports.emplace_back(&function,&provider);
 }
 for(auto [function,provider]:imports){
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
