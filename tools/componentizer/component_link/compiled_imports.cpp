// SPDX-License-Identifier: GPL-2.0-only
// Describe compiled imports with their provider's physical BPF prototype,
// after checking the original source ABI. An erased implementation result may
// be bound only when every direct caller discards the original C result.
#include "../debug_linkage.h"
#include "import_abi.h"
#include "constant_imports.h"
#include "opaque_source_identity.h"
#include "register_results.h"
#include "compiler_functions.h"
#include "projected_record_arguments.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Linker/Linker.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <memory>
#include <set>
#include <vector>
using namespace llvm;
using namespace component_link::compiled_import;

// Independently checked BPF definitions normalize narrow scalar inputs. Reuse
// the packet import's one-way input-extension rule for ordinary C imports;
// result attributes, native ABIs and every other register distinction stay exact.
static bool sourceCRegisterABI(const Function &declaration,const Function &provider) {
 for(unsigned index=0;index<=declaration.arg_size();++index)
  for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg,Attribute::ByVal,Attribute::ByRef,
      Attribute::StructRet,Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,
      Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync}) {
   auto left=declaration.getAttributes().getAttributeAtIndex(index,kind);
   auto right=provider.getAttributes().getAttributeAtIndex(index,kind);
   if(left==right)continue;
   if(!index || (kind!=Attribute::SExt && kind!=Attribute::ZExt) ||
       !compiledInputExtensionABI(declaration,provider,declaration.getArg(index-1)->getType(),
       kind,left.isValid(),right.isValid()))return false;
  }
 return true;
}

// An opaque C pointee needs no layout when the actual source definition only
// compares its pointer identity, or ignores it. This is source composition
// before ordinary lowering and complete verification, not a native or already
// compiled pointer import.
// Keep source type equality, register contracts and argument producers checked
// by the surrounding import path. Do not use declaration memory attributes as
// evidence of a layout-free use.
static bool completeSourceArgumentRecords(const Function &declaration,
                                         const Function &provider,
                                         bool sourceClosure) {
 if(completeArgumentRecords(declaration) && completeArgumentRecords(provider))return true;
 if(sourceClosure && completeProjectedArgumentRecords(declaration,provider))return true;
 if(!sourceClosure || provider.isDeclaration() ||
    Triple(declaration.getParent()->getTargetTriple()).isBPF() ||
    Triple(provider.getParent()->getTargetTriple()).isBPF() ||
    declaration.getFunctionType()!=provider.getFunctionType())return false;
 auto unqualified=[](DIType *type){
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(type)) {
   auto tag=alias->getTag();
   if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
      tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
   type=alias->getBaseType();
  }
  return type;
 };
 for(const Function *function:{&declaration,&provider}) {
  auto *signature=logicalSignature(*function);
  if(!signature || signature->getTypeArray().size()!=function->arg_size()+1)return false;
  auto types=signature->getTypeArray();
  for(unsigned i=1;i<types.size();++i) {
   auto *type=unqualified(dyn_cast_or_null<DIType>(types[i]));
   auto *pointer=dyn_cast_or_null<DIDerivedType>(type);
   bool indirect=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type;
   if(indirect)type=unqualified(pointer->getBaseType());
   auto *record=dyn_cast_or_null<DICompositeType>(type);
   if(!record || !record->isForwardDecl())continue;
   auto *argument=provider.getArg(i-1);
   if(!indirect || !argument->getType()->isPointerTy() ||
      argument->getType()->getPointerAddressSpace()!=0)return false;
   if(!component_link::opaqueSourceIdentity(*argument))return false;
  }
 }
 return true;
}

// Fast is an optimizer-selected transport for the retained ordinary C source
// signature. Resolve direct calls before LLVM coalesces the symbols.
// Nothing executes between the caller and provider; no ABI facts are invented.
static bool directSourceCImport(Function &declaration,const Function &provider,
                                bool sourceClosure,bool replaceNative) {
 // A direct C declaration can also meet a Fast definition when the
 // provider becomes private in this very link. No address may escape.
 bool privateFast=sourceClosure && replaceNative &&
    declaration.getCallingConv()==CallingConv::C && provider.getCallingConv()==CallingConv::Fast &&
    provider.isDSOLocal() && !provider.hasAddressTaken() && !provider.isInterposable() &&
    provider.getSection()!=".ksyms" && Triple(provider.getParent()->getTargetTriple()).isBPF();
 if((!privateFast && (declaration.getCallingConv()!=CallingConv::Fast ||
    provider.getCallingConv()!=CallingConv::C)) || declaration.isVarArg() ||
    provider.isVarArg() || declaration.getFunctionType()!=provider.getFunctionType() ||
    declaration.getAddressSpace()!=provider.getAddressSpace() ||
    (!privateFast && !sourceCRegisterABI(declaration,provider)) ||
    !completeSourceArgumentRecords(declaration,provider,sourceClosure))return false;
 auto *projected=privateFast?nullptr:constantSourceCImport(declaration,provider);
 for(const Function *function:{static_cast<const Function *>(&declaration),&provider}) {
  auto *record=function->getMetadata("ebpfos.source.value-abi");
  auto *signature=record&&record->getNumOperands()==1?
    dyn_cast_or_null<DISubroutineType>(record->getOperand(0)):nullptr;
  if(!signature || (!projected &&
     (signature->getCC()!=0 || signature->getTypeArray().size()!=function->arg_size()+1)))return false;
 }
 auto *original=declaration.getMetadata("ebpfos.source.value-abi");
 if(projected)declaration.setMetadata("ebpfos.source.value-abi",projected);
 bool sourceMatches=component_link::sameUnitSourceTypes(declaration,provider);
 declaration.setMetadata("ebpfos.source.value-abi",original);
 if(!sourceMatches)return false;
 SmallVector<CallInst *,8> calls;
 for(auto &use:declaration.uses()) {
  auto *call=dyn_cast<CallInst>(use.getUser());
  if(!call || !call->isCallee(&use) || call->getFunctionType()!=declaration.getFunctionType() ||
     call->getCallingConv()!=declaration.getCallingConv() || call->isMustTailCall() || call->hasOperandBundles())return false;
  for(unsigned index=0;index<=declaration.arg_size();++index)
   for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg,Attribute::ByVal,Attribute::ByRef,
       Attribute::StructRet,Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,
       Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
    if(call->getAttributes().getAttributeAtIndex(index,kind)!=declaration.getAttributes().getAttributeAtIndex(index,kind))return false;
  calls.push_back(call);
 }
 if(calls.empty())return false;
 if(projected)declaration.setMetadata("ebpfos.source.value-abi",projected);
 // Do this only after all source and callsite proofs succeed. Retain the
 // actual caller's stronger extension attributes and its argument producers.
 if(!sameRegisterABI(declaration,provider) && !normalizeArgumentExtensions(declaration,provider,privateFast)) {
  declaration.setMetadata("ebpfos.source.value-abi",original);return false;
 }
 declaration.setCallingConv(provider.getCallingConv());
 for(auto *call:calls)call->setCallingConv(provider.getCallingConv());
 outs()<<"compiled_c_import "<<declaration.getName()<<" calls="<<calls.size()<<'\n';
 return true;
}

int main(int argc,char **argv)
{
 if(argc==3 && StringRef(argv[1])=="--list-unbound") {
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[2],diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 1;}
  for(Function &function:*module)
   if(function.isDeclaration() && !function.use_empty() && !function.isIntrinsic() &&
      function.getSection()!=".ksyms")outs()<<function.getName()<<'\n';
  return 0;
 }
 unsigned first=1;bool replaceNative=false,join=false,sourceClosure=false;
 while(first<unsigned(argc)) {
  if(StringRef(argv[first])=="--replace-native")replaceNative=true;
  else if(StringRef(argv[first])=="--link")join=true;
  else if(StringRef(argv[first])=="--source-closure"){sourceClosure=true;join=true;}
  else break;
  ++first;
 }
 if(unsigned(argc)<first+3){errs()<<"usage: compiled-imports --list-unbound CALLER.bc | [--replace-native] [--link] [--source-closure] CALLER.bc OUTPUT.bc PROVIDER.bc ...\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto caller=parseIRFile(argv[first],diagnostic,context);
 if(!caller){diagnostic.print(argv[0],errs());return 1;}
 std::set<std::string> needed;
 std::vector<std::pair<Function *,Function *>> imports;
 std::vector<std::unique_ptr<Module>> providers;
 for(unsigned i=first+2;i<unsigned(argc);++i){
  auto provider=parseIRFile(argv[i],diagnostic,context);
  if(!provider){diagnostic.print(argv[0],errs());return 1;}
  if(provider->getDataLayout()!=caller->getDataLayout() || provider->getTargetTriple()!=caller->getTargetTriple()){
   errs()<<"incompatible compiled target\n";return 1;}
  providers.push_back(std::move(provider));
 }
 // LinkOnlyNeeded consumes a module once. In a source closure each user
 // must introduce its declarations before the corresponding body is linked.
 // Check the intermediate imports with the same ABI rules as the root.
 std::map<std::string,unsigned> owner;
 const unsigned root=providers.size();
 for(unsigned i=0;i<root;++i)
  for(Function &fn:*providers[i])
   if(!fn.isDeclaration() && !fn.hasLocalLinkage()){
    auto [it,unique]=owner.emplace(fn.getName().str(),i);
    if(!unique)it->second=root;
   }
 std::vector<unsigned> order{root},incoming(root);
 std::vector<std::vector<unsigned>> edges(root+1);
 for(unsigned pos=0;pos<order.size();++pos){
  unsigned i=order[pos];
  Module &unit=i==root?*caller:*providers[i];
  for(Function &fn:unit){
   if(!fn.isDeclaration() || fn.use_empty())continue;
   std::string name=fn.getName().str();
   auto found=owner.find(name);
   if(!replaceNative && fn.getSection()==".ksyms"){
    if(join && found!=owner.end()){
     errs()<<"compiled provider collides with checked native import: "<<name<<'\n';return 1;
    }
    continue;
   }
   needed.insert(name);
   if(found==owner.end())continue;
   unsigned target=found->second;
   if(target==root){errs()<<"ambiguous compiled provider: "<<name<<'\n';return 1;}
   imports.emplace_back(&fn,providers[target]->getFunction(name));
   if(sourceClosure){
    edges[i].push_back(target);
    if(!incoming[target]++)order.push_back(target);
   }
  }
 }
 if(sourceClosure){
  const size_t reached=order.size();
  order.resize(1);
  for(unsigned pos=0;pos<order.size();++pos)
   for(unsigned target:edges[order[pos]])
    if(!--incoming[target])order.push_back(target);
  if(order.size()!=reached){errs()<<"cyclic source provider dependencies\n";return 1;}
  std::vector<std::unique_ptr<Module>> sorted;
  for(unsigned i:order)if(i!=root)sorted.push_back(std::move(providers[i]));
  // Keep data-only providers and ordinary symbol resolution intact.
  for(auto &provider:providers)if(provider)sorted.push_back(std::move(provider));
  providers=std::move(sorted);
 }
 std::vector<bool> erased,unused;
 std::set<std::string> privateImports;
 for(auto [candidate,definition]:imports){
  Function &function=*candidate,&provider=*definition;
  if(function.getCallingConv()!=provider.getCallingConv() &&
     directSourceCImport(function,provider,sourceClosure,replaceNative) &&
     provider.getCallingConv()==CallingConv::Fast)
   privateImports.insert(function.getName().str());
  // Ordinary C imports and equal private packets need the same one-way
  // narrow-input reconciliation. A real BPF definition normalizes its own
  // inputs; retain the caller's operands/promises and every result distinction.
  // Full source records and the existing normalization proof remain required.
  if(
     function.getCallingConv()==provider.getCallingConv() &&
     provider.getSection()!=".ksyms" &&
     completeArgumentRecords(function) && completeArgumentRecords(provider))
   normalizeArgumentExtensions(function,provider,replaceNative);
  bool discard=discardedResult(function,provider);
  bool unobserved=unusedPointerArguments(function,provider);
  bool records=(completeArgumentRecords(function) && completeArgumentRecords(provider)) ||
      completeSourceArgumentRecords(function,provider,sourceClosure);
  if((function.getFunctionType()!=provider.getFunctionType() && !discard && !unobserved) || function.getCallingConv()!=provider.getCallingConv() ||
     function.getAddressSpace()!=provider.getAddressSpace() || !function.getSubprogram() || !provider.getSubprogram() ||
     !sameRegisterABI(function,provider,discard) || !records ||
     !component_link::sameUnitSourceTypes(function,provider)){
   errs()<<"incompatible logical source prototype: "<<function.getName()<<" physical="<<(function.getFunctionType()==provider.getFunctionType())<<" discarded="<<discard<<" registers="<<sameRegisterABI(function,provider,discard)<<" complete="<<records<<" source="<<component_link::sameUnitSourceTypes(function,provider)<<'\n';return 1;
  }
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
 if(join) {
  // Each input owns its generated implementations. Preserve real bodies and
  // global argument contracts rather than coalescing equal helper spellings.
  // The shared compiler role also recognizes retained CPU-storage products.
  // Public imports and escaped addresses keep their ordinary symbol identity.
  auto scopeImplementations=[&](Module &module,unsigned ordinal) {
   for(Function &function:module) {
    bool reader=function.hasLinkOnceODRLinkage() && function.hasFnAttribute("ebpfos.checked.read");
    if(function.isDeclaration() || function.hasLocalLinkage() || function.hasAddressTaken() ||
       needed.count(function.getName().str()) || (!reader && !ebpfos::unitLocalCompilerFunction(function)))continue;
    auto *scope=function.getSubprogram();
    if(!scope || !scope->isDistinct())continue;
    function.setName(function.getName()+".ebpfos.unit"+Twine(ordinal));
    scope->replaceLinkageName(MDString::get(module.getContext(),function.getName()));
   }
  };
  scopeImplementations(*caller,0);
  for(unsigned i=0;i<providers.size();++i)scopeImplementations(*providers[i],i+1);
  // LinkOnlyNeeded can reuse an existing strong definition. A private
  // implementation whose identity could not be separated must not silently
  // become another input's body (for example when both addresses escape).
  std::set<std::string> implementations;
  auto uniqueImplementations=[&](Module &module) {
   for(Function &function:module)
    if(!function.isDeclaration() && !function.hasLocalLinkage() &&
       ebpfos::unitLocalCompilerFunction(function) &&
       !implementations.insert(function.getName().str()).second) {
     errs()<<"ambiguous compiler implementation identity: "<<function.getName()<<'\n';return false;
    }
   return true;
  };
  if(!uniqueImplementations(*caller))return 1;
  for(auto &provider:providers)if(!uniqueImplementations(*provider))return 1;
  std::set<std::string> originalDefinitions;
  if(sourceClosure)
   for(Function &function:*caller)
    if(!function.isDeclaration())originalDefinitions.insert(function.getName().str());
  Linker linker(*caller);
  for(auto &provider:providers)
   if(linker.linkInModule(std::move(provider),Linker::Flags::LinkOnlyNeeded))return 1;
  // These are implementations inside one original-source graph, not separate
  // callable exports. Ordinary optimization may specialize their real callback
  // operands and remove unused definitions. Keep all caller definitions and
  // shared data linkage; escaping function values remain actual uses.
  if(sourceClosure)
   for(Function &function:*caller)
    if(!function.isDeclaration() && !function.hasLocalLinkage() &&
       !originalDefinitions.count(function.getName().str())) {
     function.setLinkage(GlobalValue::InternalLinkage);
     function.setVisibility(GlobalValue::DefaultVisibility);
     function.setDLLStorageClass(GlobalValue::DefaultStorageClass);
     function.setComdat(nullptr);
     // BTF takes its linkage from the debug scope. Check each private
     // body with its callers' arguments and keep only roots in entry sections.
     if(Triple(caller->getTargetTriple()).isBPF()) {
      ebpfos::normalizeDebugLinkage(function);
      if(function.getSection().starts_with("component/"))function.setSection(".text");
     }
    }
  // A newly joined source provider can expose an aggregate register result
  // after the caller's earlier preparation. Legalize these bound calls with
  // the existing compiler transformation, after checking every source ABI.
  // Complete bodies, effects and debug scopes still face normal BPF admission.
  for(const auto &name:privateImports){
   // A second input must not re-export the address or retain a C call.
   auto *fn=caller->getFunction(name);
   if(!fn)continue;
   if(fn->isDeclaration() || !fn->hasLocalLinkage() || fn->hasAddressTaken() ||
      fn->getCallingConv()!=CallingConv::Fast){
    errs()<<"non-private source definition: "<<name<<'\n';return 1;
   }
   for(auto *user:fn->users()){
    auto *call=dyn_cast<CallInst>(user);
    if(!call || call->getCallingConv()!=fn->getCallingConv() ||
       call->getFunctionType()!=fn->getFunctionType()){
     errs()<<"incompatible private call: "<<name<<'\n';return 1;
    }
   }
  }
  if(sourceClosure){
   component_link::inlineRegisterResults(*caller);
   if(verifyModule(*caller,&errs()))return 1;
  }
 }
 
 std::error_code error;raw_fd_ostream output(argv[first+1],error,sys::fs::OF_None);
 if(error){errs()<<error.message()<<'\n';return 1;}
 WriteBitcodeToFile(*caller,output);return 0;
}
