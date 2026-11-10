// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "../native_set/stock_helper_reads.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Bitcode/BitcodeReader.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cstdlib>

namespace component_link {
// A body module read lazily in import mode: materializing a body loads the
// metadata that body reaches, rather than the whole module-level block.
// Textual IR parses as getLazyIRFileModule parses it.
inline std::unique_ptr<llvm::Module> lazyNativeBodies(llvm::StringRef path,llvm::SMDiagnostic &error,
    llvm::LLVMContext &context) {
  using namespace llvm;
  auto file=MemoryBuffer::getFileOrSTDIN(path,/*IsText=*/true);
  if(!file) {
    error=SMDiagnostic(path,SourceMgr::DK_Error,"Could not open input file: "+file.getError().message());
    return nullptr;
  }
  auto &buffer=*file;
  if(!isBitcode(reinterpret_cast<const unsigned char *>(buffer->getBufferStart()),
      reinterpret_cast<const unsigned char *>(buffer->getBufferEnd())))
    return getLazyIRModule(std::move(buffer),error,context,true);
  auto module=getOwningLazyBitcodeModule(std::move(buffer),context,/*ShouldLazyLoadMetadata=*/true,
      /*IsImporting=*/true);
  if(!module) {
    handleAllErrors(module.takeError(),[&](ErrorInfoBase &failure) {
      error=SMDiagnostic(path,SourceMgr::DK_Error,failure.message());
    });
    return nullptr;
  }
  return std::move(*module);
}
// Import real C readers, rather than reinterpret their unsized native pointer
// interface as bounded memory. Every imported access remains ordinary IR and
// is checked in its caller. There is no library-name or byte-pattern recipe.
class NativeReadonlyBodies {
  llvm::Module &output;
  ebpfos::ImageTypes &image;
  std::unique_ptr<llvm::Module> native;
  std::map<llvm::Function *, unsigned> state;
  llvm::SmallVector<llvm::Function *, 16> order;
  llvm::ValueToValueMapTy copies;

  static bool scalar(llvm::Type *type, bool result = false) {
    return (result && type->isVoidTy()) || type->isPointerTy() ||
        (type->isIntegerTy() && type->getIntegerBitWidth() <= 64);
  }
  static bool bufferDescription(llvm::DIType *type) {
    using namespace llvm;
    SmallPtrSet<DIType *,8> seen;bool pointer=false;
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!seen.insert(type).second || !derived->getAnnotations().empty())return false;
      unsigned tag=derived->getTag();
      if(tag==dwarf::DW_TAG_pointer_type) {
        if(pointer || derived->getSizeInBits()!=64 || derived->getDWARFAddressSpace())return false;
        pointer=true;
      } else if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return false;
      type=derived->getBaseType();
    }
    auto *basic=dyn_cast_or_null<DIBasicType>(type);
    return pointer && (!type || (basic && basic->getSizeInBits()<=64 &&
        (basic->getEncoding()==dwarf::DW_ATE_signed || basic->getEncoding()==dwarf::DW_ATE_unsigned ||
         basic->getEncoding()==dwarf::DW_ATE_signed_char || basic->getEncoding()==dwarf::DW_ATE_unsigned_char)));
  }
  bool describe(llvm::Function &function) {
    auto ids=image.image.find(BTF_KIND_FUNC,function.getName());
    auto *scope=function.getSubprogram();
    // ImageTypes decodes source transfers in either sharing mode separately
    // from argument roles; body annotations and all actual accesses still
    // obey the original reader proof below.
    if(ids.size()!=1 || !scope || !scope->getType() ||
        !scope->getAnnotations().empty() || image.hasFunctionArgumentContracts(ids[0]) ||
        !image.describes(image.image.type(ids[0])->type,scope->getType()))return false;
    // Named kfunc contracts are not ordinary C parameter names. Keep their
    // boundary checks; this reader rule does not project __sz/__uninit/etc.
    auto *prototype=image.image.type(image.image.type(ids[0])->type);
    for(unsigned i=0;i<btf_vlen(prototype);++i)
      if(llvm::StringRef(btf__name_by_offset(image.image.data,btf_params(prototype)[i].name_off)).contains("__"))return false;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()!=function.arg_size()+1)return false;
    for(auto &arg:function.args())if(arg.getType()->isPointerTy() &&
        !bufferDescription(llvm::dyn_cast_or_null<llvm::DIType>(signature[arg.getArgNo()+1])))return false;
    for(auto *node:scope->getRetainedNodes())
      if(auto *v=llvm::dyn_cast<llvm::DILocalVariable>(node))
        if(v->getArg() && !v->getAnnotations().empty())return false;
    return true;
  }
public:
  // A reader's facts that need neither its body nor its debug graph.
  static bool readerHeader(const llvm::Function &function) {
    using namespace llvm;
    if(function.isVarArg() || function.getAddressSpace() ||
        function.getCallingConv()!=CallingConv::C || function.hasPersonalityFn() ||
        function.getReturnType()->isPointerTy() || !scalar(function.getReturnType(),true) ||
        function.hasFnAttribute(Attribute::Naked) || function.hasFnAttribute(Attribute::ReturnsTwice) ||
        function.hasFnAttribute(Attribute::Convergent) || !function.onlyReadsMemory())return false;
    for(const Argument &argument:function.args())
      if(!scalar(argument.getType()) || (argument.getType()->isPointerTy() &&
          (argument.getType()->getPointerAddressSpace() || argument.hasByValAttr() ||
           argument.hasStructRetAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())))return false;
    return true;
  }
private:
  bool reader(llvm::Function &function) {
    using namespace llvm;
    auto found=state.find(&function);
    if(found!=state.end())return found->second==2;
    state[&function]=1;
    if(!readerHeader(function))return false;
    // Header facts can rule out a reader without loading its body/debug graph.
    // Exact-definition and source/body proofs still require materialization.
    if(auto error=function.materialize()) {consumeError(std::move(error));return false;}
    if(!function.hasExactDefinition() || !describe(function))return false;
    for(Instruction &instruction:instructions(function)) {
      if(isa<DbgInfoIntrinsic>(instruction))continue;
      if(auto *call=dyn_cast<CallInst>(&instruction)) {
        auto *callee=call->getCalledFunction();
        if(!callee || callee->isIntrinsic() || call->isMustTailCall() || call->hasOperandBundles() ||
            call->getFunctionType()!=callee->getFunctionType() ||
            call->getCallingConv()!=callee->getCallingConv() || !reader(*callee))return false;
      } else if(auto *load=dyn_cast<LoadInst>(&instruction)) {
        if(load->isVolatile() || load->isAtomic() || !load->getType()->isIntegerTy() ||
            load->getType()->getIntegerBitWidth()>64)return false;
      } else if(!isa<BinaryOperator>(instruction) && !isa<CastInst>(instruction) &&
          !isa<ICmpInst>(instruction) && !isa<GetElementPtrInst>(instruction) &&
          !isa<PHINode>(instruction) && !isa<SelectInst>(instruction) &&
          !isa<BranchInst>(instruction) && !isa<ReturnInst>(instruction))return false;
      if(!scalar(instruction.getType(),true) || isa<IntToPtrInst>(instruction) ||
          isa<AddrSpaceCastInst>(instruction))return false;
      for(Value *operand:instruction.operand_values()) {
        if(isa<GlobalValue>(operand) && (!isa<CallInst>(instruction) ||
            cast<CallInst>(instruction).getCalledOperand()!=operand))return false;
        if(isa<ConstantExpr>(operand))return false;
      }
      if(auto *gep=dyn_cast<GetElementPtrInst>(&instruction))
        if(!gep->getSourceElementType()->isIntegerTy() || gep->getPointerAddressSpace())return false;
    }
    state[&function]=2;order.push_back(&function);return true;
  }
  llvm::Function *copy(llvm::Function &function) {
    using namespace llvm;
    if(auto found=copies.find(&function);found!=copies.end())return cast<Function>(found->second);
    auto *fresh=Function::Create(function.getFunctionType(),GlobalValue::InternalLinkage,
        "__ebpfos_readonly_body_"+function.getName(),output);
    fresh->copyAttributesFrom(&function);fresh->setLinkage(GlobalValue::InternalLinkage);
    fresh->setSection("");fresh->setComdat(nullptr);fresh->setDSOLocal(true);
    copies[&function]=fresh;
    for(Argument &arg:function.args())copies[&arg]=fresh->getArg(arg.getArgNo());
    for(Instruction &instruction:instructions(function))if(auto *call=dyn_cast<CallInst>(&instruction)) {
      auto *callee=call->getCalledFunction();
      if(isa<DbgInfoIntrinsic>(call))copies[callee]=output.getOrInsertFunction(
          callee->getName(),callee->getFunctionType()).getCallee();
      else copy(*callee);
    }
    SmallVector<ReturnInst *,4> returns;
    CloneFunctionInto(fresh,&function,copies,CloneFunctionChangeType::DifferentModule,returns);
    return fresh;
  }
public:
  NativeReadonlyBodies(llvm::Module &output,ebpfos::ImageTypes &image,const char *path,const char *btf=nullptr):output(output),image(image) {
    llvm::SMDiagnostic error;
    native=path ? lazyNativeBodies(path,error,output.getContext()) :
        ebpfos::native_set::readNativeHelperIR(btf,"kernel/ebpfos/native_inline.o","",output.getContext());
    if(!native) {error.print("native-readonly-bodies",llvm::errs());return;}
    const auto &a=output.getDataLayout(),&b=native->getDataLayout();
    if(!llvm::Triple(native->getTargetTriple()).isX86() || !a.isLittleEndian() || !b.isLittleEndian() ||
        a.getPointerSizeInBits()!=64 || b.getPointerSizeInBits()!=64)native.reset();
  }
  unsigned run(bool source=false) {
    using namespace llvm;
    if(!native || !(Triple(output.getTargetTriple()).isBPF() ||
        (source && Triple(output.getTargetTriple()).getArch()==Triple::x86_64)))return 0;
    SmallVector<std::pair<CallInst *,Function *>,16> selected;
    for(Function &function:output)if(!function.isDeclaration())for(Instruction &instruction:instructions(function)) {
      auto *call=dyn_cast<CallInst>(&instruction);auto *callee=call?call->getCalledFunction():nullptr;
      if(!callee || !callee->isDeclaration() || (!source && callee->getSection()!=".ksyms") ||
          call->isMustTailCall() || call->hasOperandBundles() ||
          call->getFunctionType()!=callee->getFunctionType() || call->getCallingConv()!=CallingConv::C)continue;
      if(!source) {
        auto *record=callee->getMetadata("ebpfos.native.entry");
        if(!record || record->getNumOperands()!=4 || call->getMetadata("ebpfos.native.entry")!=record)continue;
        auto *name=dyn_cast<MDString>(record->getOperand(1));
        auto *id=mdconst::dyn_extract<ConstantInt>(record->getOperand(2));
        auto *proto=mdconst::dyn_extract<ConstantInt>(record->getOperand(3));
        auto ids=image.image.find(BTF_KIND_FUNC,callee->getName());
        if(!name || name->getString()!=callee->getName() || !id || !proto || ids.size()!=1 ||
            id->getZExtValue()!=ids[0] || proto->getZExtValue()!=image.image.type(ids[0])->type)continue;
        // Late expansion retains the existing unsized-void interface. Typed
        // readers must be imported before address and argument lowering.
        auto *signature=image.image.type(proto->getZExtValue());bool opaque=false;
        for(unsigned i=0;i<btf_vlen(signature);++i) {
          auto *pointer=image.image.type(image.image.strip(btf_params(signature)[i].type));
          opaque |= pointer && btf_is_ptr(pointer) && !image.image.strip(pointer->type);
        }
        if(!opaque || !any_of(call->args(),[](Value *arg){return arg->getType()->isPointerTy();}))continue;
      }
      auto *body=native->getFunction(callee->getName());
      if(!body || body->getFunctionType()!=callee->getFunctionType() || !reader(*body))continue;
      selected.push_back({call,body});
    }
    for(auto [call,body]:selected)copy(*body);
    // reader() records children before parents. Inline those copied edges
    // first, preserving each original body and debug owner exactly once.
    for(auto *body:order)if(copies.count(body)) {
      auto *fresh=cast<Function>(copies[body]);SmallVector<CallInst *,8> calls;
      for(Instruction &instruction:instructions(fresh))if(auto *call=dyn_cast<CallInst>(&instruction))
        if(!isa<DbgInfoIntrinsic>(call))calls.push_back(call);
      for(auto *call:calls) {InlineFunctionInfo info;if(!InlineFunction(*call,info).isSuccess())
        report_fatal_error("native reader closure inline failed");}
    }
    for(auto [call,body]:selected) {
      call->setCalledFunction(cast<Function>(copies[body]));
      // The selected code is now compiled source, not a native import edge.
      call->setMetadata("ebpfos.native.entry",nullptr);
      InlineFunctionInfo info;if(!InlineFunction(*call,info).isSuccess())
        report_fatal_error("native reader call inline failed");
    }
    for(auto *body:llvm::reverse(order))if(copies.count(body))cast<Function>(copies[body])->eraseFromParent();
    if(!selected.empty())errs()<<"native_readonly_calls "<<selected.size()<<'\n';
    return selected.size();
  }
};
// The Native IR as reader() and run() see it, small enough to open for each
// unit: the types stage reads it through EBPFOS_NATIVE_BODY_IR in place of
// the whole linked IR (tools/aot/tree.mk, native-readers.bc). Every
// definition that readerHeader() admits keeps its body, attributes and debug
// graph. Every other function a kept body calls stays a declaration with its
// name, type and attributes, which reader() refuses by the same header facts;
// a function nothing names is left out, which run() refuses as a missing
// body. Aliases, interfaces and variables become declarations, and readers
// refuse every global operand. The module keeps the metadata the kept bodies reach, and
// names no compile unit in llvm.dbg.cu: lazyNativeBodies() loads a body's
// metadata on demand, and named compile units would all load with the first.
inline std::pair<unsigned,unsigned> keepNativeReaders(llvm::Module &module) {
  using namespace llvm;
  SmallPtrSet<Function *,32> readers;
  for(Function &function:module)
    if(!function.isDeclaration() && NativeReadonlyBodies::readerHeader(function))readers.insert(&function);
  for(GlobalVariable &global:make_early_inc_range(module.globals()))
    if(global.hasAppendingLinkage())global.eraseFromParent();
  auto declare=[&](GlobalValue &value) {
    GlobalValue *declaration=nullptr;
    if(auto *type=dyn_cast<FunctionType>(value.getValueType()))
      declaration=Function::Create(type,GlobalValue::ExternalLinkage,value.getAddressSpace(),"",&module);
    else declaration=new GlobalVariable(module,value.getValueType(),false,GlobalValue::ExternalLinkage,
        nullptr,"",nullptr,GlobalValue::NotThreadLocal,value.getAddressSpace());
    declaration->takeName(&value);
    value.replaceAllUsesWith(declaration);
  };
  for(GlobalAlias &alias:make_early_inc_range(module.aliases())) {declare(alias);alias.eraseFromParent();}
  for(GlobalIFunc &ifunc:make_early_inc_range(module.ifuncs())) {declare(ifunc);ifunc.eraseFromParent();}
  for(Function &function:module)
    if(!function.isDeclaration() && !readers.count(&function)) {
      function.deleteBody();function.setComdat(nullptr);
    }
  for(GlobalVariable &global:module.globals()) {
    global.setInitializer(nullptr);global.setLinkage(GlobalValue::ExternalLinkage);
    global.setComdat(nullptr);global.clearMetadata();
  }
  // Values that metadata still names stay, so every kept node is unchanged.
  for(GlobalVariable &global:make_early_inc_range(module.globals())) {
    global.removeDeadConstantUsers();
    if(global.use_empty() && !ValueAsMetadata::getIfExists(&global))global.eraseFromParent();
  }
  for(Function &function:make_early_inc_range(module))
    if(function.isDeclaration() && !readers.count(&function) && !function.isIntrinsic()) {
      function.removeDeadConstantUsers();
      if(function.use_empty() && !ValueAsMetadata::getIfExists(&function))function.eraseFromParent();
    }
  DebugInfoFinder reached;
  for(Function *function:readers) {
    if(auto *scope=function->getSubprogram())reached.processSubprogram(scope);
    for(Instruction &instruction:instructions(*function))reached.processInstruction(module,instruction);
  }
  if(auto *list=module.getNamedMetadata("llvm.dbg.cu"))list->eraseFromParent();
  return {readers.size(),reached.compile_unit_count()};
}
inline unsigned inlineNativeReadonlyBodies(llvm::Module &module,bool source=false,ebpfos::ImageTypes *types=nullptr) {
  // A leaf with no source import has nothing to expose. Avoid reopening the
  // whole Native provider merely for LLVM debug/lifetime intrinsics.
  bool calls=false;
  for(llvm::Function &function:module)for(llvm::Instruction &instruction:llvm::instructions(function))
    if(auto *call=llvm::dyn_cast<llvm::CallInst>(&instruction))
      if(auto *callee=call->getCalledFunction();callee && callee->isDeclaration() && !callee->isIntrinsic())calls=true;
  if(!calls)return 0;
  const char *body=std::getenv("EBPFOS_NATIVE_BODY_IR");
  const char *btf=std::getenv("EBPFOS_TYPE_BTF");
  source |= llvm::Triple(module.getTargetTriple()).getArch()==llvm::Triple::x86_64;
  if(!btf || !(source || llvm::Triple(module.getTargetTriple()).isBPF()))return 0;
  std::optional<ebpfos::ImageTypes> owned;
  if(!types)types=&owned.emplace(btf,module.getDataLayout());
  NativeReadonlyBodies importer(module,*types,body,btf);
  return importer.run(source);
}
} // namespace component_link
