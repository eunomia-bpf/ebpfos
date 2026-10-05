// SPDX-License-Identifier: GPL-2.0-only
// Emit typed entries in the source module; L1 supplies binding and lifetime.
#include "route_btf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/MemoryBuffer.h"
#include <cstdlib>
using namespace llvm;
namespace {
static bool abiAttribute(Attribute attr) {
  if(!attr.isEnumAttribute() && !attr.isTypeAttribute() && !attr.isIntAttribute())return false;
  switch(attr.getKindAsEnum()) {
  case Attribute::SExt: case Attribute::ZExt: case Attribute::InReg:
  case Attribute::ByVal: case Attribute::StructRet: case Attribute::ByRef:
  case Attribute::InAlloca: case Attribute::Preallocated: case Attribute::Nest:
  case Attribute::SwiftSelf: case Attribute::SwiftError: case Attribute::Alignment:
    return true;
  default:return false;
  }
}
static AttributeSet abiAttributes(LLVMContext &context,AttributeSet source) {
  SmallVector<Attribute> attrs;
  for(auto attr:source)if(abiAttribute(attr))attrs.push_back(attr);
  return AttributeSet::get(context,attrs);
}
static AttributeList callABI(Function &source) {
  auto &context=source.getContext();SmallVector<AttributeSet> params;
  for(unsigned i=0;i<source.arg_size();i++)params.push_back(abiAttributes(context,source.getAttributes().getParamAttrs(i)));
  return AttributeList::get(context,AttributeSet{},abiAttributes(context,source.getAttributes().getRetAttrs()),params);
}
static bool sameType(Type *a,Type *b) {
  if(a->getTypeID()!=b->getTypeID())return false;
  if(a->isIntegerTy())return a->getIntegerBitWidth()==b->getIntegerBitWidth();
  if(a->isPointerTy())return a->getPointerAddressSpace()==b->getPointerAddressSpace();
  if(auto *x=dyn_cast<StructType>(a)) {
    auto *y=cast<StructType>(b);
    if(x->isOpaque() || y->isOpaque() || x->isPacked()!=y->isPacked() || x->getNumElements()!=y->getNumElements())return false;
    for(unsigned i=0;i<x->getNumElements();i++)if(!sameType(x->getElementType(i),y->getElementType(i)))return false;
  } else if(auto *x=dyn_cast<ArrayType>(a)) {
    auto *y=cast<ArrayType>(b);return x->getNumElements()==y->getNumElements() && sameType(x->getElementType(),y->getElementType());
  } else if(auto *x=dyn_cast<VectorType>(a)) {
    auto *y=cast<VectorType>(b);return x->getElementCount()==y->getElementCount() && sameType(x->getElementType(),y->getElementType());
  }
  return true;
}
static std::string nativeMismatch(Function &source,Function *native) {
  if(!native)return "native_abi_declaration_missing";
  if(source.isVarArg()!=native->isVarArg() || source.arg_size()!=native->arg_size())return "native_argument_count";
  if(!sameType(source.getReturnType(),native->getReturnType()))return "native_return_type";
  for(unsigned i=0;i<source.arg_size();i++) {
    if(!sameType(source.getArg(i)->getType(),native->getArg(i)->getType()))return "native_parameter_type";
    for(auto kind:{Attribute::ByVal,Attribute::StructRet,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated}) {
      auto a=source.getAttributes().getParamAttrs(i).getAttribute(kind),
           b=native->getAttributes().getParamAttrs(i).getAttribute(kind);
      if(a.isValid()!=b.isValid())return "native_aggregate_passing";
      if(a.isValid() && !sameType(a.getValueAsType(),b.getValueAsType()))return "native_aggregate_layout";
    }
  }
  return "";
}
// Native extension attributes belong to the C-facing entry. Aggregate
// attributes keep the structurally equivalent types in the source module.
static AttributeList entryABI(Function &source,Function &native) {
  auto attrs=callABI(source);auto &context=source.getContext();
  for(unsigned index=0;index<=source.arg_size();index++) {
    auto nativeAttrs=index ? native.getAttributes().getParamAttrs(index-1) : native.getAttributes().getRetAttrs();
    for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg}) {
      attrs=attrs.removeAttributeAtIndex(context,index,kind);
      auto attr=nativeAttrs.getAttribute(kind);
      if(attr.isValid())attrs=attrs.addAttributeAtIndex(context,index,attr);
    }
  }
  return attrs;
}
static std::string typeString(Type *type) {
  std::string result;raw_string_ostream output(result);type->print(output);return result;
}
// A verifier/JIT ABI is not inferred by flattening a BTF spelling. The actual
// lowered Kbuild function type is forwarded, including sret/byval and pairs.
// ABI lowering remains the normal compiler pipeline's job, and can reject it.
static Function *entry(Module &module,Function &source,Function &native,unsigned func,unsigned proto,
                       StringRef spelling,bool single) {
  auto &context=module.getContext();
  std::string name=single ? "ebpfos_function_entry" : "ebpfos_entry_"+ebpfos::digest(source.getName());
  if(module.getNamedValue(name))report_fatal_error("route entry name already exists");
  auto *result=Function::Create(source.getFunctionType(),GlobalValue::ExternalLinkage,name,module);
  if (!single && source.isWeakForLinker()) result->setLinkage(source.getLinkage());
  result->setCallingConv(CallingConv::C);
  result->setAttributes(entryABI(source,native));
  result->setDSOLocal(true);
  result->setSection(".text.ebpfos.entry");
  result->addFnAttr(Attribute::NoInline);
  auto *block=BasicBlock::Create(context,"entry",result);
  IRBuilder<> builder(block);
  DIBuilder debug(module,true);
  if(auto *original=source.getSubprogram()) {
    auto *scope=original->getScope();
    auto *sp=debug.createFunction(scope,name,name,original->getFile(),original->getLine(),
      original->getType(),original->getScopeLine(),original->getFlags(),
      DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized);
    sp->replaceUnit(original->getUnit());
    result->setSubprogram(sp);
    auto types=original->getType()->getTypeArray();
    for(unsigned index=1;index<types.size();index++)if(auto *type=dyn_cast_or_null<DIType>(types[index]))
      debug.createParameterVariable(sp,"arg"+std::to_string(index-1),index,original->getFile(),original->getLine(),type,true);
    builder.SetCurrentDebugLocation(DILocation::get(context,original->getLine(),0,sp));
  }
  SmallVector<Value*> args;
  unsigned i=0;for(auto &arg:result->args()) {arg.setName("arg"+std::to_string(i++));args.push_back(&arg);}
  auto *call=builder.CreateCall(source.getFunctionType(),&source,args);
  call->setCallingConv(source.getCallingConv());call->setAttributes(callABI(source));
  if(source.getReturnType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(call);
  if(auto *sp=result->getSubprogram())debug.finalizeSubprogram(sp);
  debug.finalize();
  auto number=[&](uint64_t n){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),n));};
  SmallVector<Metadata*> arguments;
  for(auto &arg:source.args())arguments.push_back(MDString::get(context,typeString(arg.getType())));
  auto *record=MDNode::get(context,{number(1),MDString::get(context,name),MDString::get(context,source.getName()),
    number(func),number(proto),number(source.getCallingConv()),MDString::get(context,typeString(source.getReturnType())),
    MDNode::get(context,arguments),MDString::get(context,spelling)});
  result->setMetadata("ebpfos.route.entry",record);
  module.getOrInsertNamedMetadata("ebpfos.route.entries")->addOperand(record);
  return result;
}
struct RouteEntry : PassInfoMixin<RouteEntry> {
  bool automatic=false;
  explicit RouteEntry(bool value=false) : automatic(value) {}
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_ROUTE_BTF"),*symbol=std::getenv("EBPFOS_ROUTE_SYMBOL"),
               *cohort=std::getenv("EBPFOS_ROUTE_COHORT"),*abiPath=std::getenv("EBPFOS_ROUTE_NATIVE_ABI");
    if(!path || !abiPath || (!symbol && !cohort))report_fatal_error("route entry needs matching BTF, native ABI dictionary and source symbol or cohort");
    std::set<std::string> names;
    if(symbol)names.insert(symbol);
    if(cohort) {
      auto file=MemoryBuffer::getFile(cohort);
      if(!file)report_fatal_error("cannot read route cohort");
      SmallVector<StringRef> lines;(*file)->getBuffer().split(lines,'\n');
      for(auto line:lines)if(!line.trim().empty())names.insert(line.trim().str());
    }
    if(automatic) {
      for(auto iterator=names.begin();iterator!=names.end();) {
        auto *fn=module.getFunction(*iterator);
        if(!fn || fn->isDeclaration())iterator=names.erase(iterator);else ++iterator;
      }
      if(names.empty())return PreservedAnalyses::all();
    }
    ebpfos::BTF btf(path);if(!btf.data)report_fatal_error(Twine(btf.error));
    SMDiagnostic diagnostic;auto native=parseIRFile(abiPath,diagnostic,module.getContext());
    if(!native) {diagnostic.print("route-entry",errs());report_fatal_error("cannot read native ABI dictionary");}
    json::Object report;bool changed=false;
    for(auto &name:names) {
      json::Object row;auto *source=module.getFunction(name);
      auto ids=btf.find(BTF_KIND_FUNC,name);
      std::string failure;
      if(!source || source->isDeclaration())failure="source_definition_missing";
      else if(source->isVarArg())failure="variadic_native_entry";
      else if(ids.size()!=1)failure="native_btf_function_count_"+std::to_string(ids.size());
      else if(!source->getSubprogram() || !source->getSubprogram()->getType())failure="source_debug_prototype_missing";
      if(failure.empty())failure=nativeMismatch(*source,native->getFunction(name));
      if(!failure.empty()) {row["error"]=failure;report[name]=std::move(row);continue;}
      unsigned id=ids.front(),proto=btf.type(id)->type;
      auto *prototype=btf.type(proto);
      if(!prototype || !btf_is_func_proto(prototype))report_fatal_error("native BTF FUNC does not name a FUNC_PROTO");
      auto *emitted=entry(module,*source,*native->getFunction(name),id,proto,name,symbol!=nullptr);
      json::Array arguments;
      for(auto &arg:source->args())arguments.push_back(typeString(arg.getType()));
      row["entry"]=emitted->getName().str();row["btf_func"]=id;row["btf_proto"]=proto;
      row["source_calling_convention"]=source->getCallingConv();row["entry_calling_convention"]=unsigned(CallingConv::C);
      row["result"]=typeString(source->getReturnType());row["arguments"]=std::move(arguments);
      report[name]=std::move(row);changed=true;
    }
    if(verifyModule(module,&errs()))report_fatal_error("invalid typed route entry");
    outs()<<json::Value(std::move(report))<<'\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
struct ValidateEntry : PassInfoMixin<ValidateEntry> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    auto *contexts=module.getNamedMetadata("ebpfos.route.context.entries");
    if (contexts) for (auto *record:contexts->operands()) {
      // The shared context table survives component extraction and renaming.
      // Its native-context discriminator distinguishes the full BTF backend
      // from the historical scalar/u32 diagnostic slot.
      if (record->getNumOperands()!=10) continue;
      auto *mode=dyn_cast<MDString>(record->getOperand(9));
      if (!mode || mode->getString()!="native-context") continue;
      auto *name=dyn_cast<MDString>(record->getOperand(1));
      auto *source=dyn_cast<MDString>(record->getOperand(8));
      auto *entry=name ? module.getFunction(name->getString()) : nullptr;
      if (!entry) report_fatal_error("native context entry definition lost during lowering");
      auto &function=*entry;
      if (!name || !source || function.getMetadata("ebpfos.route.context.entry")!=record || function.isDeclaration() ||
          function.isVarArg() || function.getCallingConv()!=CallingConv::C || function.arg_size()!=1 ||
          !function.getArg(0)->getType()->isPointerTy() ||
          function.getArg(0)->getType()->getPointerAddressSpace()!=0 || !function.getReturnType()->isIntegerTy(32) ||
          function.getSection()!=("fentry/"+source->getString()).str())
        report_fatal_error("native context entry ABI changed during lowering");
    }
    auto *entries=module.getNamedMetadata("ebpfos.route.entries");
    if(!entries || entries->getNumOperands()==0)return PreservedAnalyses::all();
    const char *path=std::getenv("EBPFOS_ROUTE_NATIVE_ABI");
    if(!path)report_fatal_error("entry ABI validation needs native ABI dictionary");
    SMDiagnostic diagnostic;auto native=parseIRFile(path,diagnostic,module.getContext());
    if(!native) {diagnostic.print("route-entry",errs());report_fatal_error("cannot read native ABI dictionary");}
    for(auto *record:entries->operands()) {
      if(record->getNumOperands()<3)report_fatal_error("invalid typed entry metadata");
      auto *exportName=dyn_cast<MDString>(record->getOperand(1));
      auto *name=dyn_cast<MDString>(record->getOperand(2));
      if(!name || !exportName)report_fatal_error("typed entry lacks native source or export name");
      auto *entry=module.getFunction(exportName->getString());
      if(!entry || entry->isDeclaration())report_fatal_error("native entry definition lost during lowering: "+exportName->getString());
      auto &function=*entry;
      auto *prototype=native->getFunction(name->getString());
      std::string mismatch=nativeMismatch(function,prototype);
      if(mismatch.empty() && function.getCallingConv()!=CallingConv::C)mismatch="native_calling_convention";
      if(mismatch.empty())for(unsigned index=0;index<=function.arg_size();index++) {
        auto actual=index ? function.getAttributes().getParamAttrs(index-1) : function.getAttributes().getRetAttrs();
        auto expected=index ? prototype->getAttributes().getParamAttrs(index-1) : prototype->getAttributes().getRetAttrs();
        for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg})
          if(actual.hasAttribute(kind)!=expected.hasAttribute(kind))mismatch="native_extension_attributes";
      }
      if(!mismatch.empty())report_fatal_error("native entry ABI changed during lowering: "+name->getString()+": "+mismatch);
    }
    return PreservedAnalyses::all();
  }
};

}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-route-entry",LLVM_VERSION_STRING,
    [](PassBuilder &builder){
      builder.registerPipelineStartEPCallback([](ModulePassManager &pm,OptimizationLevel) {
        const char *enabled=std::getenv("EBPFOS_ROUTE_EMIT");
        if(enabled && StringRef(enabled)=="1")pm.addPass(RouteEntry(true));
      });
      builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &pm,ArrayRef<PassBuilder::PipelineElement>){
        if(name=="ebpfos-route-entry")pm.addPass(RouteEntry{});
        else if(name=="ebpfos-route-validate-entry")pm.addPass(ValidateEntry{});
        else return false;
        return true;
      });}};
}
