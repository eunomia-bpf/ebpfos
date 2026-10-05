// SPDX-License-Identifier: GPL-2.0-only
// Stock tracing admission root. The component export keeps its native ABI.
#include "route_btf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
using namespace llvm;
namespace {
static unsigned words(Type *type, const DataLayout &layout) {
  if (type->isPointerTy()) return 1;
  if (type->isIntegerTy()) return (type->getIntegerBitWidth()+63)/64;
  if (type->isStructTy() || type->isArrayTy()) {
    if (!type->isSized()) report_fatal_error("publish_entry_unsized_argument");
    return (layout.getTypeAllocSize(type).getFixedValue()+7)/8;
  }
  report_fatal_error("publish_entry_unsupported_argument");
}
static Value *decode(IRBuilder<> &builder, Value *context, Type *type,
                     uint64_t offset, const DataLayout &layout) {
  auto *address=builder.CreateConstGEP1_64(builder.getInt8Ty(),context,offset);
  if (type->isIntegerTy() || type->isPointerTy()) {
    auto *value=builder.CreateLoad(type,address);
    value->setAlignment(Align(std::min<uint64_t>(8,layout.getABITypeAlign(type).value())));
    return value;
  }
  Value *result=UndefValue::get(type);
  if (auto *structure=dyn_cast<StructType>(type)) {
    auto *shape=layout.getStructLayout(structure);
    for (unsigned i=0;i<structure->getNumElements();i++)
      result=builder.CreateInsertValue(result,decode(builder,context,structure->getElementType(i),
                                        offset+shape->getElementOffset(i),layout),i);
  } else if (auto *array=dyn_cast<ArrayType>(type)) {
    auto stride=layout.getTypeAllocSize(array->getElementType()).getFixedValue();
    for (unsigned i=0;i<array->getNumElements();i++)
      result=builder.CreateInsertValue(result,decode(builder,context,array->getElementType(),offset+i*stride,layout),i);
  } else report_fatal_error("publish_entry_unsupported_argument");
  return result;
}
struct PublishEntry : PassInfoMixin<PublishEntry> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    auto *records=module.getNamedMetadata("ebpfos.route.entries");
    if (!records || !records->getNumOperands()) return PreservedAnalyses::all();
    if (records->getNumOperands()!=1) report_fatal_error("publish_entry_requires_one_component");
    const char *path=std::getenv("EBPFOS_ROUTE_BTF");
    if (!path) report_fatal_error("publish_entry_requires_matching_btf");
    ebpfos::BTF btf(path);
    if (!btf.data) report_fatal_error(Twine(btf.error));
    auto *record=records->getOperand(0);
    auto *name=dyn_cast<MDString>(record->getOperand(1));
    auto *source=dyn_cast<MDString>(record->getOperand(8));
    if (!name || !source) report_fatal_error("publish_entry_invalid_contract");
    auto *entry=module.getFunction(name->getString());
    if (!entry || entry->isDeclaration()) report_fatal_error("publish_entry_export_missing");
    // libbpf links subprogram calls only from the standard .text section.
    // This changes ELF placement, not the exported function's calling ABI.
    entry->setSection(".text");
    auto ids=btf.find(BTF_KIND_FUNC,source->getString());
    if (ids.size()!=1) report_fatal_error("publish_entry_btf_function_missing");
    auto *prototype=btf.type(btf.type(ids.front())->type);
    if (!prototype || !btf_is_func_proto(prototype)) report_fatal_error("publish_entry_btf_prototype_missing");
    unsigned nativeWords=0;
    for (unsigned i=0;i<btf_vlen(prototype);i++) {
      auto id=btf_params(prototype)[i].type;
      if (!id) report_fatal_error("publish_entry_variadic");
      auto size=btf__resolve_size(btf.data,id);
      if (size<=0 || size>16) report_fatal_error("publish_entry_argument_size");
      nativeWords+=(size+7)/8;
    }
    unsigned llvmWords=0;
    for (auto &argument:entry->args()) {
      auto attrs=entry->getAttributes().getParamAttrs(argument.getArgNo());
      if (attrs.hasAttribute(Attribute::StructRet) || attrs.hasAttribute(Attribute::ByVal) ||
          attrs.hasAttribute(Attribute::ByRef) || attrs.hasAttribute(Attribute::InAlloca))
        report_fatal_error("publish_entry_memory_argument_abi");
      llvmWords+=words(argument.getType(),module.getDataLayout());
    }
    if (llvmWords!=nativeWords) report_fatal_error("publish_entry_native_word_layout_mismatch");
    if (nativeWords>12) report_fatal_error("publish_entry_argument_word_limit");
    if (module.getNamedValue("ebpfos_program")) report_fatal_error("publish_entry_root_already_exists");
    auto &context=module.getContext();
    auto *root=Function::Create(FunctionType::get(Type::getInt32Ty(context),
      {PointerType::getUnqual(context)},false),GlobalValue::ExternalLinkage,"ebpfos_program",module);
    root->setDSOLocal(true);
    root->setSection("fentry/"+source->getString().str());
    root->addFnAttr(Attribute::NoInline);
    root->getArg(0)->setName("ctx");
    IRBuilder<> builder(BasicBlock::Create(context,"entry",root));
    DIBuilder debug(module,true);
    if (auto *original=entry->getSubprogram()) {
      auto *file=original->getFile();
      auto *integer=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
      auto *pointer=debug.createPointerType(integer,64);
      auto *status=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
      auto *shape=debug.createSubroutineType(debug.getOrCreateTypeArray({status,pointer}));
      auto *sp=debug.createFunction(original->getScope(),root->getName(),root->getName(),file,
        original->getLine(),shape,original->getLine(),DINode::FlagZero,DISubprogram::SPFlagDefinition);
      sp->replaceUnit(original->getUnit());root->setSubprogram(sp);
      auto *arg=debug.createParameterVariable(sp,"ctx",1,file,original->getLine(),pointer,true);
      auto *location=DILocation::get(context,original->getLine(),0,sp);
      builder.SetCurrentDebugLocation(location);
      debug.insertDbgValueIntrinsic(root->getArg(0),arg,debug.createExpression(),location,builder.GetInsertBlock());
      debug.finalizeSubprogram(sp);
    }
    SmallVector<Value*> args;uint64_t offset=0;
    for (auto &arg:entry->args()) {
      args.push_back(decode(builder,root->getArg(0),arg.getType(),offset,module.getDataLayout()));
      offset+=words(arg.getType(),module.getDataLayout())*8;
    }
    auto *call=builder.CreateCall(entry->getFunctionType(),entry,args);
    call->setCallingConv(entry->getCallingConv());
    call->setAttributes(entry->getAttributes());
    builder.CreateRet(builder.getInt32(0));
    debug.finalize();
    root->setMetadata("ebpfos.route.admission",record);
    if (!module.getGlobalVariable("ebpfos_entry_license")) {
      auto *license=new GlobalVariable(module,ArrayType::get(builder.getInt8Ty(),4),true,
        GlobalValue::ExternalLinkage,ConstantDataArray::getString(context,"GPL"),"ebpfos_entry_license");
      license->setSection("license");
    }
    if (verifyModule(module,&errs())) report_fatal_error("publish_entry_invalid_ir");
    outs()<<json::Value(json::Object{{source->getString(),json::Object{
      {"source",source->getString()},{"entry",root->getName()},{"typed_entry",name->getString()},
      {"attach_btf_id",ids.front()},{"argument_words",nativeWords},
      {"role",mdconst::extract<ConstantInt>(record->getOperand(3))->getZExtValue()},
      {"program_type",26},{"expected_attach_type",24},{"entry_mode","typed-export"}}}})<<'\n';
    return PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-route-publish",LLVM_VERSION_STRING,[](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &pm,ArrayRef<PassBuilder::PipelineElement>) {
      if (name!="ebpfos-route-publish-entry") return false;
      pm.addPass(PublishEntry());return true;
    });
  }};
}
