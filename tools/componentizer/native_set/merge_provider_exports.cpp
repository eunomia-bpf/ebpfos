// SPDX-License-Identifier: GPL-2.0-only
// Replay generated exports into their owning native LLVM unit before final
// optimization. Import no second copy of the unit's original code or data.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/InstrTypes.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
#include <set>
using namespace llvm;
namespace {
// This comparison is only the physical ABI. Pointer authority and source
// prototypes remain the original export's checked boundary contracts.
bool sameType(Type *a,Type *b,std::set<std::pair<Type *,Type *>> &seen) {
  if(a==b)return true;
  if(a->getTypeID()!=b->getTypeID())return false;
  if(!seen.insert({a,b}).second)return true;
  if(auto *x=dyn_cast<IntegerType>(a))return x->getBitWidth()==cast<IntegerType>(b)->getBitWidth();
  if(auto *x=dyn_cast<PointerType>(a))return x->getAddressSpace()==cast<PointerType>(b)->getAddressSpace();
  if(auto *x=dyn_cast<FunctionType>(a)) {
    auto *y=cast<FunctionType>(b);
    if(x->isVarArg()!=y->isVarArg() || x->getNumParams()!=y->getNumParams() ||
        !sameType(x->getReturnType(),y->getReturnType(),seen))return false;
    for(unsigned i=0;i<x->getNumParams();++i)if(!sameType(x->getParamType(i),y->getParamType(i),seen))return false;
    return true;
  }
  if(auto *x=dyn_cast<StructType>(a)) {
    auto *y=cast<StructType>(b);
    if(x->isOpaque() || y->isOpaque())return false;
    if(x->isPacked()!=y->isPacked() || x->getNumElements()!=y->getNumElements())return false;
    for(unsigned i=0;i<x->getNumElements();++i)if(!sameType(x->getElementType(i),y->getElementType(i),seen))return false;
    return true;
  }
  if(auto *x=dyn_cast<ArrayType>(a)) {
    auto *y=cast<ArrayType>(b);
    return x->getNumElements()==y->getNumElements() && sameType(x->getElementType(),y->getElementType(),seen);
  }
  return a->isVoidTy() || a->isFloatingPointTy();
}
bool sameType(Type *a,Type *b) {std::set<std::pair<Type *,Type *>> seen;return sameType(a,b,seen);}
bool sameAttributes(AttributeSet a,AttributeSet b) {
  if(a.getNumAttributes()!=b.getNumAttributes())return false;
  auto y=b.begin();
  for(auto x:a) {
    auto z=*y++;
    if(x.isTypeAttribute() && z.isTypeAttribute()) {
      if(x.getKindAsEnum()!=z.getKindAsEnum() || !sameType(x.getValueAsType(),z.getValueAsType()))return false;
    } else if(x.getAsString()!=z.getAsString())return false;
  }
  return true;
}
bool sameABI(Function &a,Function &b) {
  if(a.getCallingConv()!=b.getCallingConv() || a.getAddressSpace()!=b.getAddressSpace() ||
      !sameType(a.getFunctionType(),b.getFunctionType()) ||
      !sameAttributes(a.getAttributes().getRetAttrs(),b.getAttributes().getRetAttrs()) ||
      !sameAttributes(a.getAttributes().getFnAttrs(),b.getAttributes().getFnAttrs()))return false;
  for(unsigned i=0;i<a.arg_size();++i)
    if(!sameAttributes(a.getAttributes().getParamAttrs(i),b.getAttributes().getParamAttrs(i)))return false;
  return true;
}
// Opaque LLVM pointers encode neither record layout nor qualifiers. Reusing a
// private symbol therefore also requires its complete original C type graph.
// Unknown debug descriptions refuse rather than becoming layout equivalence.
struct SourceTypes {
  std::set<std::pair<Metadata *,Metadata *>> seen;
  bool equal(Metadata *a,Metadata *b) {
    if(a==b && (!a || (!isa<DIType>(a) && !isa<MDTuple>(a))))return true;
    if(!a || !b || a->getMetadataID()!=b->getMetadataID())return false;
    if(!seen.insert({a,b}).second)return true;
    if(auto *x=dyn_cast<MDString>(a))return x->getString()==cast<MDString>(b)->getString();
    if(auto *x=dyn_cast<ConstantAsMetadata>(a)) {
      auto *u=dyn_cast<ConstantInt>(x->getValue());
      auto *v=dyn_cast<ConstantInt>(cast<ConstantAsMetadata>(b)->getValue());
      return u && v && u->getValue()==v->getValue();
    }
    if(auto *x=dyn_cast<MDTuple>(a)) {
      auto *y=cast<MDTuple>(b);if(x->getNumOperands()!=y->getNumOperands())return false;
      for(unsigned i=0;i<x->getNumOperands();++i)if(!equal(x->getOperand(i),y->getOperand(i)))return false;
      return true;
    }
    if(auto *x=dyn_cast<DIType>(a)) {
      auto *y=cast<DIType>(b);
      if(x->getTag()!=y->getTag() || x->getName()!=y->getName() || x->getSizeInBits()!=y->getSizeInBits() ||
          x->getAlignInBits()!=y->getAlignInBits() || x->getOffsetInBits()!=y->getOffsetInBits() ||
          x->getFlags()!=y->getFlags())return false;
      if(auto *u=dyn_cast<DIBasicType>(x))return u->getEncoding()==cast<DIBasicType>(y)->getEncoding();
      if(auto *u=dyn_cast<DIDerivedType>(x)) {
        auto *v=cast<DIDerivedType>(y);
        return u->getDWARFAddressSpace()==v->getDWARFAddressSpace() &&
          equal(u->getBaseType(),v->getBaseType()) && equal(u->getExtraData(),v->getExtraData()) &&
          equal(u->getRawAnnotations(),v->getRawAnnotations());
      }
      if(auto *u=dyn_cast<DICompositeType>(x)) {
        auto *v=cast<DICompositeType>(y);
        if(u->getIdentifier()!=v->getIdentifier() || u->getRuntimeLang()!=v->getRuntimeLang() ||
            u->getRawVTableHolder() || v->getRawVTableHolder() || u->getRawDataLocation() ||
            v->getRawDataLocation() || u->getRawAssociated() || v->getRawAssociated() ||
            u->getRawAllocated() || v->getRawAllocated() || u->getRawRank() || v->getRawRank() ||
            !u->getTemplateParams().empty() || !v->getTemplateParams().empty())return false;
        return equal(u->getBaseType(),v->getBaseType()) && equal(u->getRawElements(),v->getRawElements()) &&
          equal(u->getRawAnnotations(),v->getRawAnnotations());
      }
      if(auto *u=dyn_cast<DISubroutineType>(x)) {
        auto *v=cast<DISubroutineType>(y);
        return u->getCC()==v->getCC() && equal(u->getRawTypeArray(),v->getRawTypeArray());
      }
      return false;
    }
    if(auto *x=dyn_cast<DIEnumerator>(a)) {
      auto *y=cast<DIEnumerator>(b);
      return x->getName()==y->getName() && x->getValue()==y->getValue() && x->isUnsigned()==y->isUnsigned();
    }
    if(auto *x=dyn_cast<DISubrange>(a)) {
      auto *y=cast<DISubrange>(b);
      return equal(x->getRawCountNode(),y->getRawCountNode()) && equal(x->getRawLowerBound(),y->getRawLowerBound()) &&
        equal(x->getRawUpperBound(),y->getRawUpperBound()) && equal(x->getRawStride(),y->getRawStride());
    }
    return false;
  }
};
std::string filePath(DIFile *file) {
  if(!file)return {};
  SmallString<256> path(file->getFilename());
  if(!sys::path::is_absolute(path)) {
    path=file->getDirectory();sys::path::append(path,file->getFilename());
  }
  sys::path::remove_dots(path,true);return path.str().str();
}
bool sameOrigin(Function &a,Function &b) {
  auto *x=a.getSubprogram(),*y=b.getSubprogram();
  return x && y && x->getUnit() && y->getUnit() && x->getName()==y->getName() &&
    x->getLine()==y->getLine() && filePath(x->getFile())==filePath(y->getFile()) &&
    filePath(x->getUnit()->getFile())==filePath(y->getUnit()->getFile());
}
}
int main(int argc,char **argv) {
  if(argc!=5) {
    errs()<<"usage: merge-provider-exports OWNING_UNIT PROVIDER_UNIT EXPORT_NAMES OUTPUT_BC\n";return 2;
  }
  LLVMContext context;SMDiagnostic diagnostic;
  auto base=parseIRFile(argv[1],diagnostic,context),provider=parseIRFile(argv[2],diagnostic,context);
  if(!base || !provider){diagnostic.print(argv[0],errs());return 1;}
  json::Array reasons;auto refuse=[&](StringRef symbol,StringRef why) {
    reasons.push_back(json::Object{{"symbol",symbol},{"reason",why}});
  };
  if(base->getTargetTriple()!=provider->getTargetTriple() || base->getDataLayout()!=provider->getDataLayout())
    refuse("","target triple or data layout differs");
  std::ifstream input(argv[3]);if(!input)return 1;
  std::set<std::string> selected;std::string line;
  while(std::getline(input,line))if(!line.empty() && !selected.insert(line).second)refuse(line,"repeated export");
  if(selected.empty())refuse("","no exports requested");
  std::set<Function *> dependencies;
  std::set<Constant *> visited;
  auto inspect=[&](auto &&inspect,Constant *value)->void {
    if(!visited.insert(value).second)return;
    if(auto *f=dyn_cast<Function>(value)) {
      if(selected.count(f->getName().str()) || f->isIntrinsic())return;
      auto *original=base->getFunction(f->getName());
      if(!original)refuse(f->getName(),"callee absent from owning native unit");
      else if(original->isDeclaration()!=f->isDeclaration())refuse(f->getName(),"callee definition availability differs");
      else if(f->isDeclaration())refuse(f->getName(),"callee body and complete source prototype are unavailable");
      else if(!sameABI(*original,*f))refuse(f->getName(),"callee physical ABI or attributes differ");
      else if(original->getLinkage()!=f->getLinkage())refuse(f->getName(),"callee linkage differs");
      else if(!f->isDeclaration() && !sameOrigin(*original,*f))
        refuse(f->getName(),"callee owning unit or source definition differs or is unavailable");
      else if(!f->isDeclaration() && (!original->getSubprogram()->getType() || !f->getSubprogram()->getType() ||
          !SourceTypes().equal(original->getSubprogram()->getType(),f->getSubprogram()->getType())))
        refuse(f->getName(),"callee complete source prototype differs or is unsupported");
      else dependencies.insert(original);
      return;
    }
    // A private string's ordinal, for example, is not its identity across
    // compilations. Keep such exports in the full original owning unit until
    // an actual data-identity mapping is available; never duplicate storage.
    if(isa<GlobalValue>(value) || isa<BlockAddress>(value)) {
      refuse(isa<GlobalValue>(value)?cast<GlobalValue>(value)->getName():StringRef(),
        "runtime data or alias dependency requires owning-unit identity");return;
    }
    for(auto &operand:value->operands())if(auto *constant=dyn_cast<Constant>(operand))inspect(inspect,constant);
  };
  for(auto &name:selected) {
    auto *f=provider->getFunction(name);
    if(base->getNamedValue(name))refuse(name,"export already present in owning unit");
    if(!f || f->isDeclaration() || f->isWeakForLinker() || f->hasAvailableExternallyLinkage() ||
        f->getCallingConv()!=CallingConv::C || f->hasFnAttribute(Attribute::Naked)) {
      refuse(name,"no strong generated C definition");continue;
    }
    for(auto &i:instructions(f)) {
      if(auto *call=dyn_cast<CallBase>(&i);call && call->isInlineAsm())
        refuse(name,"inline assembly requires its original owning unit");
      for(auto &operand:i.operands())
        if(auto *constant=dyn_cast<Constant>(operand))inspect(inspect,constant);
    }
    if(f->hasPersonalityFn() || f->hasPrefixData() || f->hasPrologueData())refuse(name,"extra function data requires owning-unit identity");
  }
  if(!reasons.empty()) {
    outs()<<formatv("{0:2}\n",json::Value(json::Object{{"imported",0},{"refused",std::move(reasons)}}));return 1;
  }
  // Only the generated definitions cross the merge. Existing globals and
  // functions stay the same LLVM values, including their initializers and all
  // internal callers. Temporarily expose exact callees for LLVM's symbol map.
  std::map<Function *,GlobalValue::LinkageTypes> linkage;
  std::map<Function *,std::vector<Instruction *>> bodies;
  std::map<GlobalVariable *,Constant *> initializers;
  for(auto &f:*base)for(auto &i:instructions(f))bodies[&f].push_back(&i);
  for(auto &g:base->globals())if(g.hasInitializer() && g.getName()!="llvm.compiler.used")
    initializers[&g]=g.getInitializer();
  for(auto *f:dependencies) {linkage[f]=f->getLinkage();f->setLinkage(GlobalValue::ExternalLinkage);}
  for(auto &f:*provider)if(!selected.count(f.getName().str())) {
    f.deleteBody();f.setLinkage(GlobalValue::ExternalLinkage);f.setComdat(nullptr);
  }
  for(auto &g:provider->globals()) {
    g.setInitializer(nullptr);g.setLinkage(GlobalValue::ExternalLinkage);g.setComdat(nullptr);
  }
  for(auto name:{"llvm.used","llvm.compiler.used"})if(auto *g=provider->getNamedGlobal(name))g->eraseFromParent();
  provider->setModuleInlineAsm("");
  // Unused original aliases must not import a duplicate owning-unit graph.
  for(auto &alias:provider->aliases())alias.dropAllReferences();
  while(!provider->alias_empty())provider->alias_begin()->eraseFromParent();
  SmallVector<GlobalValue *> keep;
  for(auto &name:selected) {
    auto *f=provider->getFunction(name);
    keep.push_back(Function::Create(f->getFunctionType(),GlobalValue::ExternalLinkage,name,*base));
  }
  appendToCompilerUsed(*base,keep);
  if(Linker::linkModules(*base,std::move(provider),Linker::Flags::LinkOnlyNeeded))return 1;
  for(auto &[f,original]:linkage)f->setLinkage(original);
  for(auto &[f,body]:bodies) {
    std::vector<Instruction *> after;for(auto &i:instructions(f))after.push_back(&i);
    if(body!=after)report_fatal_error("provider merge replaced original instructions");
  }
  for(auto &[g,initializer]:initializers)
    if(g->getInitializer()!=initializer)report_fatal_error("provider merge replaced original storage");
  for(auto &name:selected)if(!base->getFunction(name) || base->getFunction(name)->isDeclaration())return 1;
  if(verifyModule(*base,&errs()))return 1;
  std::error_code error;raw_fd_ostream output(argv[4],error);if(error)return 1;WriteBitcodeToFile(*base,output);
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"imported",selected.size()},
    {"original_callees",dependencies.size()},{"original_bodies_preserved",bodies.size()},
    {"original_initializers_preserved",initializers.size()},
    {"refused",std::move(reasons)}}));return 0;
}
