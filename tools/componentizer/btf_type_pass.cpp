// SPDX-License-Identifier: GPL-2.0-only
// Recover source type descriptions from matching-image BTF. These descriptions
// are not verifier provenance, allocation bounds, ownership or pointer trust.
#include "btf_image_types.h"
#include "btf_debug_types.h"
#include "native_set/call_witness.h"
#include "native_set/bound_cpu_nulls.h"
#include "native_set/call_sites.h"
#include "native_set/source_boundary_calls.h"
#include "whole_kernel/btf_function_names.h"
#include "btf_object_layout.h"
#include "debug_linkage.h"
#include "component_link/promoted_pointer_debug.h"
#include "component_link/transport_abi.h"
#include "component_link/scalar_object_writers.h"
#include "component_link/record_representation_readers.h"
#include "idioms/native_used_fields.h"
#include "idioms/readonly_source_types.h"
#include "idioms/readonly_argument_contracts.h"
#include "idioms/readonly_record_views.h"
#include "idioms/numeric_address_uses.h"
#include "idioms/checked_pointer_reads.h"
#include "idioms/finite_symbol_results.h"
#include "idioms/read_loads.h"
#include "idioms/global_read_address_cells.h"
#include "idioms/indexed_global_scalar_reads.h"
#include "idioms/loaded_word_reads.h"
#include "idioms/writable_record_arguments.h"
#include "idioms/indexed_object_arguments.h"
#include "idioms/writable_source_record_arguments.h"
#include "idioms/container_argument_contracts.h"
#include "idioms/typed_scalar_store_widths.h"
#include "idioms/typed_memory_fields.h"
#include "idioms/checked_record_bounds.h"
#include "idioms/percpu_store_footprint.h"
#include "idioms/percpu_symbol_types.h"
#include "idioms/optional_record_writers.h"
#include "idioms/object_writes.h"
#include "idioms/private_pointer_spills.h"
#include "idioms/writable_scalar_arguments.h"
#include "idioms/inlined_scalar_outputs.h"
#include "idioms/buffer_size_arguments.h"
#include "idioms/forwarded_buffer_arguments.h"
#include "idioms/image_nonnull_contracts.h"
#include "idioms/closed_image_nonnull.h"
#include "idioms/image_integer_contracts.h"
#include "idioms/writable_byte_arguments.h"
#include "idioms/writer_argument_contracts.h"
#include "idioms/fixed_memory_equality.h"
#include "idioms/pointer_exchange_values.h"
#include "idioms/user_address_values.h"
#include "plan/koperation_result.h"
#include "native_set/declarations.h"
#include "native_set/source_abi_views.h"
#include "native_set/call_declarations.h"
#include "native_set/variadic_word_calls.h"
#include "native_set/register_results.h"
#include "native_set/user_write_results.h"
#include "native_set/forwarded_addresses.h"
#include "native_set/forwarded_scalar_bounds.h"
#include "native_set/forwarded_trusted_arguments.h"
#include "native_set/formatted_list_calls.h"
#include "native_set/string_contract_calls.h"
#include "native_set/bound_object_consumers.h"
#include "native_set/scalar_packet_calls.h"
#include "native_set/scalar_result_calls.h"
#include "native_set/data_descriptions.h"
#include "native_set/constant_formal_calls.h"
#include "native_set/object_formal_calls.h"
#include "native_set/callback_formal_calls.h"
#include "native_set/null_formal_calls.h"
#include "native_set/nullable_result_calls.h"
#include "native_set/initializer_references.h"
#include "native_set/memory_effects.h"
#include "native_set/stock_helper_reads.h"
#include "native_set/cpu_pointer_reads.h"
#include "native_set/read_globals.h"
#include "native_set/global_declarations.h"
#include "native_set/object_arguments.h"
#include "native_set/global_object_uses.h"
#include "native_set/global_identities.h"
#include "native_set/global_storage_views.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/TargetParser/Triple.h"
#include <cstdlib>
#include <tuple>
#include <functional>
#include <optional>
#include <tuple>
using namespace llvm;
namespace {
using ebpfos::Address;
using ebpfos::ImageTypes;
using ebpfos::objectParameterLayout;
using ebpfos::readonly_arguments::observesArgument;
using ebpfos::readonly_arguments::addressEquality;
using ebpfos::readonly_arguments::noPointerEscape;
using ebpfos::readonly_arguments::scalarMemoryReads;
using ebpfos::readonly_arguments::memoryPointeeABI;

// Result of the producer's native KOperation FUNC, not a debug-type guess.
// Only r0 (including extractvalue 0 from tied-register outputs) carries it.
static std::optional<Address> koperationResult(ImageTypes &types, Instruction &value) {
  if (auto *call=dyn_cast<CallInst>(&value);call && !call->isInlineAsm() &&
      call->getType()->isPointerTy() && call->arg_size()==1) {
    auto *callee=dyn_cast<ConstantExpr>(call->getCalledOperand());
    auto *number=callee && callee->getOpcode()==Instruction::IntToPtr ?
        dyn_cast<ConstantInt>(callee->getOperand(0)) : nullptr;
    auto *symbol=dyn_cast<GlobalVariable>(call->getArgOperand(0));
    if (number && number->getZExtValue()==154 && symbol &&
        symbol->getSection()==".ksyms" && symbol->getMetadata("ebpfos.percpu.symbol")) {
      auto ids=types.image.find(BTF_KIND_VAR,symbol->getName());
      if (ids.size()==1) {
        unsigned id=types.image.type(ids[0])->type;
        auto *object=types.image.type(types.image.strip(id,false));
        if (object && btf_is_struct(object))return Address{id,0};
      }
    }
  }
  unsigned id=ebpfos::koperationFunction(value);
  auto *function=types.image.type(id);
  if (!id || !function || !btf_is_func(function) ||
      types.functionSignatureTags.count(id))return std::nullopt;
  auto *signature=types.image.type(function->type);
  if (!signature || !btf_is_func_proto(signature))return std::nullopt;
  auto *result=types.image.type(types.image.strip(signature->type,false));
  if (!result || !btf_is_ptr(result))return std::nullopt;
  // Preserve contracts we cannot interpret instead of erasing TYPE_TAGs.
  unsigned target=types.image.strip(result->type,false);
  auto *record=types.image.type(target);
  if (!target || !record || btf__resolve_size(types.image.data,target)<=0 || btf_is_type_tag(record) || btf_is_fwd(record) ||
      types.declarationTags.count(target) || !types.addressValue(value.getType()))return std::nullopt;
  return Address{result->type,0};
}

using ebpfos::DebugTypes;

static const btf_type *prototype(ImageTypes &types, Function &function) {
  // Packing can keep the same number of opaque pointer registers while
  // changing their source positions and introducing the scalar packet.
  // The original native prototype no longer describes this interface.
  // Its revised source debug types and retained argument contracts do.
  if(function.hasFnAttribute("ebpfos.scalar-tail"))return nullptr;
  auto *scope=function.getSubprogram();
  // The executable symbol identifies an existing image FUNC even when a
  // producer has renamed its debug scope. Source names remain useful for
  // specialized clones whose executable symbol has no image FUNC at all.
  auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
  if (ids.empty() && scope && !function.isDeclaration())
    ids=types.image.find(BTF_KIND_FUNC,scope->getName());
  if (ids.size()!=1) return nullptr;
  auto *result=types.image.type(types.image.type(ids[0])->type);
  return result && btf_is_func_proto(result) ? result : nullptr;
}
using x86_effects::matches;
using x86_effects::matchesStorage;
using x86_effects::constantAddress;
using x86_effects::sourceStorageRoots;
struct NativeGlobalDeclarations : PassInfoMixin<NativeGlobalDeclarations> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("native global declarations require EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    unsigned count=ebpfos::native_set::materializeGlobalDeclarations(module,types,
        [&](Type *type,unsigned id){return matchesStorage(types,type,id);});
    outs()<<json::Value(json::Object{{"native_global_declarations",count}})<<'\n';
    return count ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
struct NativeGlobalReads : PassInfoMixin<NativeGlobalReads> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("native global reads require EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    unsigned count=ebpfos::native_set::importGlobalScalarReads(module,types,
        [&](Type *type,unsigned id){return matchesStorage(types,type,id);});
    unsigned arguments=ebpfos::native_set::importGlobalObjectArguments(module,types);
    arguments+=ebpfos::native_set::importGlobalNativeObjects(module,types,path);
    outs()<<json::Value(json::Object{{"native_global_scalar_reads",count},
        {"native_global_object_arguments",arguments}})<<'\n';
    return count || arguments ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

static bool matches(ImageTypes &types, Function &function, const btf_type *proto) {
  if (!proto || function.isVarArg() || btf_vlen(proto)!=function.arg_size() ||
      !matches(types,function.getReturnType(),proto->type))return false;
  for (Argument &arg:function.args())
    if (!matches(types,arg.getType(),btf_params(proto)[arg.getArgNo()].type))return false;
  return true;
}

// Restore only a complete source inline boundary whose executable graph is
// identical to an original retained body. Debug locations identify candidates;
// they cannot replace the graph, source-type, or matching-image ABI checks.
static unsigned restoreNativeInlineFrames(Module &module, ImageTypes &types,
                                          const ebpfos::native_set::List &list, unsigned &refusals) {
  using Key=std::pair<DISubprogram *,DILocation *>;
  struct Frame { Function *caller; Key key; SmallVector<Instruction *,8> instructions; };
  SmallVector<Frame,8> frames;
  for(Function &caller:module) {
    // LLVM can clone a complete inline frame into another block, and give
    // caller branches that frame's location. Each block must independently
    // match the entire retained body; a split partial frame still refuses.
    std::map<std::tuple<DISubprogram *,DILocation *,BasicBlock *>,unsigned> indexes;
    for(Instruction &instruction:instructions(caller)) {
      auto location=instruction.getDebugLoc();
      if(!location || !location->getInlinedAt())continue;
      auto *scope=location->getScope()->getSubprogram();
      if(!scope || !list.inlineSources.count(scope->getName().str()))continue;
      Key key{scope,location->getInlinedAt()};
      auto inserted=indexes.emplace(std::make_tuple(scope,location->getInlinedAt(),
                                                    instruction.getParent()),frames.size());
      if(inserted.second)frames.push_back({&caller,key,{}});
      frames[inserted.first->second].instructions.push_back(&instruction);
    }
  }
  // A catalog candidate without one callable image target cannot authorize
  // replacing an inline instruction graph by a native call. Leave that
  // graph to the ordinary source lowering, just as unsupported frames below.
  // Filter before opening retained templates or interpreting their result
  // ABI: absent _Bool targets otherwise fail the object/register width check
  // even though no native boundary can be constructed at all.
  llvm::erase_if(frames,[&](const Frame &frame) {
    auto name=frame.key.first->getName();
    auto ids=types.image.find(BTF_KIND_FUNC,list.sources.at(name.str()));
    if(ids.size()==1) {
      auto *proto=types.image.type(types.image.type(ids[0])->type);
      if(proto && btf_is_func_proto(proto))return false;
    }
    errs()<<"native inline "<<name<<" in "<<frame.caller->getName()
          <<": unavailable image boundary keeps original source instructions\n";
    ++refusals;return true;
  });
  if(frames.empty())return 0;
  const char *path=std::getenv("EBPFOS_NATIVE_INLINE_IR");
  if(!path)report_fatal_error("native inline frames require EBPFOS_NATIVE_INLINE_IR");
  SMDiagnostic error;
  auto retained=parseIRFile(path,error,module.getContext());
  if(!retained) {
    error.print("native inline template",errs());
    report_fatal_error("cannot read original native inline LLVM bodies");
  }
  if(retained->getDataLayout()!=module.getDataLayout() ||
      retained->getTargetTriple()!=module.getTargetTriple())
    report_fatal_error("native inline template target differs from source module");
  auto basic=[](DIType *type) -> DIBasicType * {
    SmallPtrSet<DIType *,8> seen;
    while(type && seen.insert(type).second) {
      if(auto *result=dyn_cast<DIBasicType>(type))return result;
      auto *derived=dyn_cast<DIDerivedType>(type);
      if(!derived || (derived->getTag()!=dwarf::DW_TAG_typedef &&
          derived->getTag()!=dwarf::DW_TAG_const_type && derived->getTag()!=dwarf::DW_TAG_volatile_type))return nullptr;
      type=derived->getBaseType();
    }
    return nullptr;
  };
  auto resultType=[&](DISubprogram *scope) -> DIBasicType * {
    if(!scope || !scope->getType() || scope->getType()->getTypeArray().size()==0)return nullptr;
    return basic(dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[0]));
  };
  std::function<bool(DIType *,DIType *,unsigned)> sameArgumentType;
  sameArgumentType=[&](DIType *a,DIType *b,unsigned depth) {
    if(!a || !b || depth>32)return false;
    auto typedefBase=[](DIType *type) {
      for(unsigned n=0;n<32;++n) {
        auto *derived=dyn_cast<DIDerivedType>(type);
        if(!derived || derived->getTag()!=dwarf::DW_TAG_typedef)return type;
        type=derived->getBaseType();if(!type)return (DIType *)nullptr;
      }
      return (DIType *)nullptr;
    };
    a=typedefBase(a);b=typedefBase(b);if(!a || !b)return false;
    if(auto *sa=dyn_cast<DIBasicType>(a)) {
      auto *sb=dyn_cast<DIBasicType>(b);
      return sb && sa->getSizeInBits()==sb->getSizeInBits() && sa->getEncoding()==sb->getEncoding();
    }
    auto *pa=dyn_cast<DIDerivedType>(a),*pb=dyn_cast<DIDerivedType>(b);
    if(!pa || !pb || pa->getTag()!=pb->getTag())return false;
    if(pa->getTag()==dwarf::DW_TAG_pointer_type)
      return pa->getSizeInBits()==pb->getSizeInBits() &&
          pa->getDWARFAddressSpace()==pb->getDWARFAddressSpace() &&
          sameArgumentType(pa->getBaseType(),pb->getBaseType(),depth+1);
    if(pa->getTag()==dwarf::DW_TAG_const_type || pa->getTag()==dwarf::DW_TAG_volatile_type)
      return sameArgumentType(pa->getBaseType(),pb->getBaseType(),depth+1);
    return false;
  };
  auto sourceIdentity=[&](DISubprogram *source,DISubprogram *reference) {
    auto *a=source->getFile(),*b=reference->getFile();
    auto *at=resultType(source),*bt=resultType(reference);
    bool sameResult=at && bt && at->getSizeInBits()==bt->getSizeInBits() && at->getEncoding()==bt->getEncoding();
    auto voidResult=[](DISubprogram *scope) {
      return scope && scope->getType() && scope->getType()->getTypeArray().size()!=0 &&
          !scope->getType()->getTypeArray()[0];
    };
    sameResult |= voidResult(source) && voidResult(reference);
    if(!source->getType() || !reference->getType())return false;
    auto sourceArgs=source->getType()->getTypeArray();
    auto referenceArgs=reference->getType()->getTypeArray();
    if(sourceArgs.size()!=referenceArgs.size())return false;
    for(unsigned n=1;n<sourceArgs.size();++n) {
      auto *sa=basic(dyn_cast_or_null<DIType>(sourceArgs[n]));
      auto *ra=basic(dyn_cast_or_null<DIType>(referenceArgs[n]));
      if(sa && ra) {
        if(sa->getSizeInBits()!=ra->getSizeInBits() || sa->getEncoding()!=ra->getEncoding())return false;
      } else if(!sameArgumentType(dyn_cast_or_null<DIType>(sourceArgs[n]),
                                  dyn_cast_or_null<DIType>(referenceArgs[n]),0))return false;
    }
    return a && b && a->getChecksum() && b->getChecksum() &&
        *a->getChecksum()==*b->getChecksum() && source->getName()==reference->getName() &&
        source->getLine()==reference->getLine() && source->getScopeLine()==reference->getScopeLine() &&
        sameResult;
  };
  unsigned sourceLocationKind=module.getContext().getMDKindID("srcloc");
  auto semanticMetadata=[&](Instruction *instruction) {
    SmallVector<std::pair<unsigned,MDNode *>,4> result,all;
    instruction->getAllMetadataOtherThanDebugLoc(all);
    for(auto &item:all)if(item.first!=sourceLocationKind)result.push_back(item);
    return result;
  };
  struct Slot {Type *type; WeakTrackingVH input; unsigned field;};
  struct Plan {Frame *frame; Function *reference; Instruction *result;
               SmallVector<Instruction *,8> executable; SmallVector<WeakTrackingVH,5> arguments;
               CallInst *assembly=nullptr; SmallVector<Slot,5> slots;};
  SmallVector<Plan,8> plans;
  for(auto &frame:frames) {
    StringRef name=frame.key.first->getName();
    auto fail=[&](StringRef reason) {report_fatal_error(Twine("native inline ")+name+": "+reason);};
    Function *reference=nullptr;
    for(Function &candidate:*retained)
      if(!candidate.isDeclaration() && candidate.getSubprogram() && candidate.getSubprogram()->getName()==name) {
        if(reference)fail("ambiguous original retained body");reference=&candidate;
      }
    // Registration/source-call support does not imply inline-frame support.
    // Preserve unsupported frames for the existing compiler path; importing
    // direct calls below still checks their complete matching-image ABI.
    auto ids=types.image.find(BTF_KIND_FUNC,list.sources.at(name.str()));
    auto *proto=ids.size()==1 ? types.image.type(types.image.type(ids[0])->type) : nullptr;
    bool scalarArguments=reference && reference->arg_size()<=5 &&
        llvm::all_of(reference->args(),[&](Argument &argument) {
          auto *type=argument.getType();
          if(type->isIntegerTy())return type->getIntegerBitWidth()<=64;
          // Fixed scalar pointees use the existing kfunc memory contract.
          // Records, void, function pointers and other spaces stay unchanged.
          if(!type->isPointerTy() || type->getPointerAddressSpace()!=0 || !proto ||
              !btf_is_func_proto(proto) || argument.getArgNo()>=btf_vlen(proto))return false;
          auto *pointer=types.image.type(types.image.strip(btf_params(proto)[argument.getArgNo()].type));
          auto *leaf=pointer && btf_is_ptr(pointer) ? types.image.type(types.image.strip(pointer->type)) : nullptr;
          return leaf && btf_is_int(leaf) && (leaf->size==1 || leaf->size==2 || leaf->size==4 || leaf->size==8);
        });
    // Computational assembly already has its existing lowering, including
    // useful scalar bounds. This extension restores complete effect frames.
    bool effectFrame=reference && llvm::any_of(instructions(reference),[](Instruction &instruction) {
      auto *call=dyn_cast<CallBase>(&instruction);
      auto *assembly=call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
      return assembly && assembly->hasSideEffects();
    });
    bool scalarResult=reference && (reference->getReturnType()->isVoidTy() ||
        (reference->getReturnType()->isIntegerTy() && reference->getReturnType()->getIntegerBitWidth()<=64));
    if(reference && !reference->isVarArg() &&
        (!scalarArguments || !scalarResult || reference->size()!=1 || (!reference->arg_empty() && !effectFrame))) {
      errs()<<"native inline "<<name<<" in "<<frame.caller->getName()
            <<": refused frame: non-scalar, computational or multi-block boundary uses existing lowering\n";
      ++refusals;continue;
    }
    if(!reference || !scalarArguments || reference->isVarArg() || reference->size()!=1 ||
        (!reference->getReturnType()->isVoidTy() &&
         (!reference->getReturnType()->isIntegerTy() || reference->getReturnType()->getIntegerBitWidth()>64)) ||
        reference->getAddressSpace()!=0 ||
        (reference->getCallingConv()!=CallingConv::C && reference->getCallingConv()!=CallingConv::Fast))
      fail("original body is not a single fixed-argument scalar or void boundary");
    bool isVoid=reference->getReturnType()->isVoidTy();
    auto *debugResult=resultType(reference->getSubprogram());
    if(!reference->getSubprogram()->getType())fail("original body is missing its source signature");
    auto signature=reference->getSubprogram()->getType()->getTypeArray();
    if(signature.size()!=reference->arg_size()+1)fail("original body has an incompatible source argument count");
    if(isVoid && signature[0])fail("original void body has an incompatible source type");
    if(!isVoid && !debugResult)fail("original body is missing its source scalar type");
    auto *nativeResult=proto ? types.image.type(types.image.strip(proto->type)) : nullptr;
    bool booleanRegister=!isVoid && reference->getReturnType()->isIntegerTy(1) &&
        debugResult->getEncoding()==dwarf::DW_ATE_boolean && debugResult->getSizeInBits()==8 &&
        nativeResult && btf_is_int(nativeResult) && nativeResult->size==1 &&
        (btf_int_encoding(nativeResult)&BTF_INT_BOOL);
    if(!isVoid && ((!booleanRegister && debugResult->getSizeInBits()!=reference->getReturnType()->getIntegerBitWidth()) ||
        (debugResult->getEncoding()!=dwarf::DW_ATE_signed && debugResult->getEncoding()!=dwarf::DW_ATE_unsigned &&
         debugResult->getEncoding()!=dwarf::DW_ATE_signed_char && debugResult->getEncoding()!=dwarf::DW_ATE_unsigned_char &&
         debugResult->getEncoding()!=dwarf::DW_ATE_boolean)))fail("unsupported source scalar result");
    if(!proto || !btf_is_func_proto(proto) || !matches(types,*reference,proto))
      fail("retained body ABI differs from matching-image FUNC_PROTO");
    if(!isVoid && (!nativeResult || !btf_is_int(nativeResult) ||
        ((btf_int_encoding(nativeResult)&BTF_INT_SIGNED)!=0)!=(debugResult->getEncoding()==dwarf::DW_ATE_signed ||
                                                               debugResult->getEncoding()==dwarf::DW_ATE_signed_char) ||
        ((btf_int_encoding(nativeResult)&BTF_INT_BOOL)!=0)!=(debugResult->getEncoding()==dwarf::DW_ATE_boolean)))
      fail("source scalar encoding differs from matching-image result");
    if(auto *existing=module.getFunction(name);existing &&
        (existing->getFunctionType()!=reference->getFunctionType() || existing->getAddressSpace()!=0 ||
         (existing->getCallingConv()!=CallingConv::C && existing->getCallingConv()!=CallingConv::Fast)))
      fail("existing source boundary has an incompatible ABI");
    SmallVector<Instruction *,8> body;
    for(Instruction &instruction:reference->getEntryBlock()) {
      if(isa<DbgInfoIntrinsic>(instruction) || isa<ReturnInst>(instruction))continue;
      auto location=instruction.getDebugLoc();
      if(!location || location->getInlinedAt() || location->getScope()->getSubprogram()!=reference->getSubprogram() ||
          instruction.isTerminator() || isa<PHINode>(instruction))fail("retained body has a mixed or incomplete frame");
      body.push_back(&instruction);
    }
    auto *returned=dyn_cast<ReturnInst>(reference->getEntryBlock().getTerminator());
    auto *output=returned ? dyn_cast_or_null<Instruction>(returned->getReturnValue()) : nullptr;
    if(body.empty() || !returned || (!isVoid && (!output || !is_contained(body,output))))
      fail("retained result is not produced by the frame");
    if(isVoid && !llvm::any_of(body,[](Instruction *instruction){return instruction->mayHaveSideEffects();}))
      fail("retained void frame has no observable effects");
    auto inspect=[&]() -> std::optional<Plan> {
    auto refuse=[&](StringRef reason) -> std::optional<Plan> {
      errs()<<"native inline "<<name<<" in "<<frame.caller->getName()<<": refused frame: "<<reason<<"\n";
      ++refusals;return std::nullopt;
    };
    if(!sourceIdentity(frame.key.first,reference->getSubprogram()))return refuse("source checksum/type differs from retained body");
    SmallVector<Instruction *,8> executable;
    for(auto *instruction:frame.instructions)if(!isa<DbgInfoIntrinsic>(instruction))executable.push_back(instruction);
    if(executable.empty() || executable.size()>body.size())return refuse("inline frame is incomplete or has extra executable instructions");
    auto *block=executable.front()->getParent();
    for(auto *instruction:frame.instructions)if(instruction->getParent()!=block)return refuse("inline frame spans basic blocks");
    unsigned position=0;
    for(auto it=executable.front()->getIterator();; ++it) {
      if(!isa<DbgInfoIntrinsic>(*it)) {
        if(position==executable.size() || &*it!=executable[position++])return refuse("inline frame contains foreign instructions");
      }
      if(&*it==executable.back())break;
    }
    DenseMap<Value *,Value *> values;
    // Debug constants propose a specialization; they never establish it.
    // The complete executable graph below must still match after LLVM folds
    // only pure constant arithmetic. Conflicting or unavailable values refuse.
    for(auto *instruction:frame.instructions)if(auto *debug=dyn_cast<DbgValueInst>(instruction)) {
      auto *variable=debug->getVariable();
      if(!variable->isParameter() || variable->getScope()!=frame.key.first ||
          variable->getArg()>reference->arg_size() ||
          debug->getNumVariableLocationOps()!=1 || debug->getExpression()->getNumElements())continue;
      auto *constant=dyn_cast<ConstantInt>(debug->getValue());
      auto *argument=reference->getArg(variable->getArg()-1);
      if(!constant || constant->getType()!=argument->getType())continue;
      auto inserted=values.try_emplace(argument,constant);
      if(!inserted.second && inserted.first->second!=constant)
        return refuse("conflicting constant argument specialization");
    }
    unsigned actualIndex=0;
    for(auto *expected:body) {
      Instruction *comparison=expected->clone();
      for(unsigned n=0;n<expected->getNumOperands();++n)
        if(auto found=values.find(expected->getOperand(n));found!=values.end())
          comparison->setOperand(n,found->second);
      bool constantArithmetic=comparison->getType()->isIntegerTy() &&
          semanticMetadata(comparison).empty() &&
          (isa<BinaryOperator>(comparison) || isa<CastInst>(comparison) || isa<CmpInst>(comparison)) &&
          llvm::all_of(comparison->operands(),[](Use &operand){return isa<ConstantInt>(operand.get());});
      bool present=actualIndex<executable.size() && executable[actualIndex]->isIdenticalTo(comparison);
      if(constantArithmetic && !present)if(auto *folded=ConstantFoldInstruction(comparison,module.getDataLayout())) {
        comparison->deleteValue();
        if(isa<UndefValue>(folded) || isa<PoisonValue>(folded))
          return refuse("constant argument specialization is undefined");
        values[expected]=folded;continue;
      }
      if(actualIndex==executable.size()) {
        comparison->deleteValue();
        // A discarded scalar result can leave only the effect in the caller.
        // Omit a pure, non-trapping suffix only; escapes are checked below.
        auto suffix=ArrayRef<Instruction *>(body).drop_front(llvm::find(body,expected)-body.begin());
        if(!isVoid && effectFrame && llvm::all_of(suffix,[&](Instruction *instruction) {
          return !instruction->mayHaveSideEffects() && !instruction->mayReadFromMemory() &&
              semanticMetadata(instruction).empty() && isSafeToSpeculativelyExecute(instruction);
        }))break;
        return refuse("inline frame is incomplete or has extra executable instructions");
      }
      auto *actual=executable[actualIndex++];
      if(expected->getNumOperands()!=actual->getNumOperands()) {
        comparison->deleteValue();
        return refuse("inline instruction operand count differs from original retained body");
      }
      bool operands=true;
      for(unsigned n=0;n<expected->getNumOperands();++n) {
        Value *operand=expected->getOperand(n);
        if(auto found=values.find(operand);found!=values.end())operand=found->second;
        else if(auto *argument=dyn_cast<Argument>(operand)) {
          Value *actualOperand=actual->getOperand(n);
          if(argument->getParent()!=reference || actualOperand->getType()!=argument->getType() ||
              isa<UndefValue>(actualOperand) || isa<PoisonValue>(actualOperand)) {operands=false;break;}
          values[argument]=actualOperand;operand=actualOperand;
        }
        else if(auto *intrinsic=dyn_cast<Function>(operand);intrinsic && intrinsic->isIntrinsic()) {
          auto *actualIntrinsic=dyn_cast<Function>(actual->getOperand(n));
          if(!actualIntrinsic || !actualIntrinsic->isIntrinsic() ||
              intrinsic->getIntrinsicID()!=actualIntrinsic->getIntrinsicID() ||
              intrinsic->getFunctionType()!=actualIntrinsic->getFunctionType()) {operands=false;break;}
          operand=actualIntrinsic;
        }
        else if(isa<MetadataAsValue>(operand)) {
          if(operand!=actual->getOperand(n)) {operands=false;break;}
        }
        else if((!isa<Constant>(operand) && !isa<InlineAsm>(operand)) ||
            isa<GlobalValue>(operand) || isa<ConstantExpr>(operand)) {operands=false;break;}
        comparison->setOperand(n,operand);
      }
      // Ordinary tail hints describe LLVM calls; inline assembly is emitted
      // verbatim rather than as a C tail transfer. Keep explicit musttail /
      // notail constraints, call attributes, operands and clobbers intact.
      auto *actualCall=dyn_cast<CallInst>(actual);
      auto *expectedCall=dyn_cast<CallInst>(comparison);
      auto ordinaryTail=[](CallInst *call) {
        return call && (call->getTailCallKind()==CallInst::TCK_None ||
                        call->getTailCallKind()==CallInst::TCK_Tail);
      };
      if(actualCall && actualCall->isInlineAsm() && expectedCall &&
          expectedCall->isInlineAsm() && ordinaryTail(actualCall) && ordinaryTail(expectedCall))
        expectedCall->setTailCallKind(actualCall->getTailCallKind());
      bool same=operands && actual->isIdenticalTo(comparison) && semanticMetadata(actual)==semanticMetadata(expected);
      comparison->deleteValue();if(!same)return refuse("inline instruction graph differs from original retained body");
      values[expected]=actual;
    }
    if(actualIndex!=executable.size())return refuse("inline frame is incomplete or has extra executable instructions");
    auto *result=isVoid ? nullptr : dyn_cast_or_null<Instruction>(values.lookup(output));
    SmallPtrSet<Instruction *,8> members(executable.begin(),executable.end());
    SmallVector<WeakTrackingVH,5> arguments;
    for(Argument &argument:reference->args()) {
      Value *actual=values.lookup(&argument);
      if(!actual)return refuse("original argument cannot be recovered from the graph");
      if(auto *instruction=dyn_cast<Instruction>(actual);instruction && members.count(instruction))
        return refuse("recovered argument is produced inside the removed frame");
      arguments.push_back(actual);
    }
    bool escaped=false;
    for(auto *instruction:executable)for(User *user:instruction->users()) {
      auto *use=dyn_cast<Instruction>(user);
      if(use && (members.count(use) || isa<DbgInfoIntrinsic>(use)))continue;
      if(instruction!=result)return refuse("intermediate inline value escapes the frame");
      escaped=true;
    }
    // An unused result does not remove a volatile hardware effect. Preserve
    // that complete effect as a native call even when its scalar is discarded.
    if(!isVoid && !escaped && !effectFrame)return refuse("inline scalar boundary has no external result use");
    return Plan{&frame,reference,result,executable,arguments};
    };
    // Inlining can promote private scalar output slots completely to SSA.
    // Recover that original pointer ABI only for a single exact assembly call
    // with direct, fixed scalar loads/stores and every returned field covered.
    auto promotedSlots=[&]() -> std::optional<Plan> {
      if(!isVoid || !sourceIdentity(frame.key.first,reference->getSubprogram()) ||
          !llvm::all_of(reference->args(),[](Argument &a){return a.getType()->isPointerTy();}))return std::nullopt;
      auto plainMemory=[&](Instruction *instruction) {
        return llvm::all_of(semanticMetadata(instruction),[](const auto &item) {
          return item.first==LLVMContext::MD_tbaa;
        });
      };
      DenseMap<Argument *,LoadInst *> loads;
      DenseMap<Argument *,ExtractValueInst *> stores;
      CallInst *expected=nullptr;
      for(auto *instruction:body) {
        if(auto *load=dyn_cast<LoadInst>(instruction)) {
          auto *argument=dyn_cast<Argument>(load->getPointerOperand());
          if(!argument || argument->getParent()!=reference || load->isVolatile() || load->isAtomic() ||
              !load->getType()->isIntegerTy() || loads.count(argument) || expected || !plainMemory(load))return std::nullopt;
          loads[argument]=load;
        } else if(auto *store=dyn_cast<StoreInst>(instruction)) {
          auto *argument=dyn_cast<Argument>(store->getPointerOperand());
          auto *value=dyn_cast<ExtractValueInst>(store->getValueOperand());
          if(!argument || argument->getParent()!=reference || !value || !expected ||
              value->getAggregateOperand()!=expected || value->getNumIndices()!=1 ||
              store->isVolatile() || store->isAtomic() || stores.count(argument) || !plainMemory(store))return std::nullopt;
          stores[argument]=value;
        } else if(auto *extract=dyn_cast<ExtractValueInst>(instruction)) {
          if(!expected || extract->getAggregateOperand()!=expected || extract->getNumIndices()!=1 ||
              !extract->getType()->isIntegerTy() || !semanticMetadata(extract).empty())return std::nullopt;
        } else if(auto *call=dyn_cast<CallInst>(instruction)) {
          if(expected || !call->isInlineAsm() || !cast<InlineAsm>(call->getCalledOperand())->hasSideEffects())return std::nullopt;
          expected=call;
        } else return std::nullopt;
      }
      auto *tuple=expected ? dyn_cast<StructType>(expected->getType()) : nullptr;
      if(!tuple || tuple->getNumElements()!=reference->arg_size() || stores.size()!=reference->arg_size())return std::nullopt;
      CallInst *actual=nullptr;
      SmallVector<Instruction *,8> executable;
      for(auto *instruction:frame.instructions)if(!isa<DbgInfoIntrinsic>(instruction)) {
        executable.push_back(instruction);
        if(auto *call=dyn_cast<CallInst>(instruction)) {
          if(actual || !call->isInlineAsm())return std::nullopt;
          actual=call;
        } else if(auto *extract=dyn_cast<ExtractValueInst>(instruction)) {
          if(!actual || extract->getAggregateOperand()!=actual || !semanticMetadata(extract).empty())return std::nullopt;
        } else return std::nullopt;
      }
      if(!actual || actual->getType()!=tuple || actual->getNumOperands()!=expected->getNumOperands())return std::nullopt;
      auto *block=actual->getParent();unsigned position=0;
      for(auto it=executable.front()->getIterator();; ++it) {
        if(!isa<DbgInfoIntrinsic>(*it)) {
          if(position==executable.size() || &*it!=executable[position++])return std::nullopt;
        }
        if(&*it==executable.back())break;
      }
      for(auto *instruction:executable)if(instruction->getParent()!=block)return std::nullopt;
      DenseMap<Argument *,Value *> inputs;
      auto *comparison=cast<CallInst>(expected->clone());bool operands=true;
      for(unsigned n=0;n<expected->arg_size();++n) {
        auto *load=dyn_cast<LoadInst>(expected->getArgOperand(n));
        auto *argument=load ? dyn_cast<Argument>(load->getPointerOperand()) : nullptr;
        auto *value=actual->getArgOperand(n);
        if(!argument || loads.lookup(argument)!=load || value->getType()!=load->getType() ||
            isa<UndefValue>(value) || isa<PoisonValue>(value) ||
            (isa<Instruction>(value) && is_contained(executable,cast<Instruction>(value)))) {operands=false;break;}
        auto inserted=inputs.try_emplace(argument,value);
        if(!inserted.second && inserted.first->second!=value) {operands=false;break;}
        comparison->setArgOperand(n,value);
      }
      auto ordinary=[](CallInst *call){return call->getTailCallKind()==CallInst::TCK_None || call->getTailCallKind()==CallInst::TCK_Tail;};
      if(ordinary(actual) && ordinary(comparison))comparison->setTailCallKind(actual->getTailCallKind());
      bool same=operands && actual->isIdenticalTo(comparison) && semanticMetadata(actual)==semanticMetadata(expected);
      comparison->deleteValue();if(!same)return std::nullopt;
      for(auto &load:loads)if(!inputs.count(load.first))return std::nullopt;
      SmallVector<Slot,5> slots;
      std::set<unsigned> indexes;
      for(Argument &argument:reference->args()) {
        auto *extract=stores.lookup(&argument);if(!extract)return std::nullopt;
        auto field=extract->getIndices()[0];auto *type=extract->getType();
        auto *pointer=types.image.type(types.image.strip(btf_params(proto)[argument.getArgNo()].type));
        auto *leaf=pointer && btf_is_ptr(pointer) ? types.image.type(types.image.strip(pointer->type)) : nullptr;
        if(!leaf || !btf_is_int(leaf) || !type->isIntegerTy() ||
            type->getIntegerBitWidth()!=leaf->size*8 || field>=tuple->getNumElements() ||
            tuple->getElementType(field)!=type || !indexes.insert(field).second)return std::nullopt;
        if(auto *load=loads.lookup(&argument);load && load->getType()!=type)return std::nullopt;
        Value *input=inputs.lookup(&argument);if(!input)input=ConstantInt::get(type,0);
        slots.push_back({type,input,field});
      }
      return Plan{&frame,reference,nullptr,{}, {},actual,slots};
    };
    if(auto plan=promotedSlots())plans.push_back(*plan);
    else if(auto plan=inspect())plans.push_back(*plan);
  }
  // All selected boundaries have been checked before mutating caller code.
  for(auto &plan:plans) {
    auto *scope=plan.frame->key.first;auto *callee=module.getFunction(scope->getName());
    if(!callee) {
      callee=Function::Create(plan.reference->getFunctionType(),GlobalValue::ExternalLinkage,scope->getName(),module);
      callee->setAttributes(plan.reference->getAttributes().removeFnAttributes(module.getContext()));
    }
    IRBuilder<> builder(plan.assembly ? plan.assembly : plan.executable.front());
    SmallVector<Value *,5> arguments;
    if(plan.assembly) {
      IRBuilder<> allocations(&*plan.frame->caller->getEntryBlock().getFirstInsertionPt());
      for(auto &slot:plan.slots) {
        auto *local=allocations.CreateAlloca(slot.type,nullptr,"native.scalar.slot");
        local->setAlignment(module.getDataLayout().getABITypeAlign(slot.type));
        builder.CreateLifetimeStart(local);
        if(!slot.input)report_fatal_error("native slot input disappeared while restoring another frame");
        builder.CreateStore(slot.input,local);arguments.push_back(local);
      }
    }
    for(auto &argument:plan.arguments) {
      if(!argument)report_fatal_error("native inline argument disappeared while restoring another frame");
      arguments.push_back(argument);
    }
    auto *call=builder.CreateCall(callee,arguments);call->setCallingConv(callee->getCallingConv());
    call->setAttributes(plan.reference->getAttributes().removeFnAttributes(module.getContext()));
    call->setDebugLoc(plan.frame->key.second);
    if(plan.assembly) {
      Value *tuple=PoisonValue::get(plan.assembly->getType());
      for(unsigned n=0;n<plan.slots.size();++n) {
        auto &slot=plan.slots[n];auto *value=builder.CreateLoad(slot.type,arguments[n]);
        tuple=builder.CreateInsertValue(tuple,value,{slot.field});
        builder.CreateLifetimeEnd(arguments[n]);
      }
      plan.assembly->replaceAllUsesWith(tuple);plan.assembly->eraseFromParent();continue;
    }
    if(plan.result)plan.result->replaceAllUsesWith(call);
    for(auto *instruction:plan.frame->instructions)if(isa<DbgInfoIntrinsic>(instruction))instruction->eraseFromParent();
    for(auto *instruction:reverse(plan.executable)) {
      instruction->dropDroppableUses();
      if(!instruction->use_empty())report_fatal_error("native inline erasure retained a semantic SSA use");
      instruction->eraseFromParent();
    }
  }
  return plans.size();
}

// Retain original-source argument evidence while every caller body exists.
struct ClosedImageNonnull : PassInfoMixin<ClosedImageNonnull> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    auto result=ebpfos::retainClosedImageNonnullArguments(module);
    auto integers=ebpfos::retainClosedImageIntegerArguments(module);
    outs()<<json::Value(json::Object{{"source_nonnull_arguments",result.inferred},
        {"source_nonnull_rounds",result.rounds},
        {"source_integer_arguments",int64_t(integers.facts.arguments.size())},
        {"source_integer_rounds",integers.rounds}})<<'\n';
    return PreservedAnalyses::none();
  }
};
// The operator's declared native stage changes only the callee boundary.
// Its ABI and debug prototype come from the matching, augmented image FUNC;
// the list is never a source for a manufactured function signature.
struct NativeSet : PassInfoMixin<NativeSet> {
  bool preparation;
  bool sourceFrames;
  explicit NativeSet(bool preparation=false,bool sourceFrames=true)
      :preparation(preparation),sourceFrames(sourceFrames) {}
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *listPath=std::getenv("EBPFOS_NATIVE_SET");
    if (!listPath)return PreservedAnalyses::all();
    auto list=ebpfos::native_set::read(listPath);
    ebpfos::native_set::selectSourceBoundaries(module,list);
    // A listed native symbol may already have a definition even when the
    // source-facing mapping uses another name. Its original body is declared
    // native too, and must not survive as an executable .ksyms definition.
    for(auto &entry:list.entries) {
      auto inserted=list.sources.emplace(entry.first,entry.first);
      if(!inserted.second && inserted.first->second!=entry.first)
        report_fatal_error(Twine("native-set native symbol remapped: ")+entry.first);
    }
    const char *imagePath=std::getenv("EBPFOS_TYPE_BTF");
    if (!imagePath)report_fatal_error("ebpfos-native-set requires EBPFOS_TYPE_BTF");
    ImageTypes types(imagePath,module.getDataLayout());
    unsigned nativePointerReads=ebpfos::native_set::importNativeCpuPointerReads(module,list,types,imagePath);
    if(nativePointerReads)outs()<<"{\"native_cpu_pointer_reads\":"<<nativePointerReads<<"}\n";
    unsigned nativeIdentities=ebpfos::native_set::importNativeGlobalIdentities(module,types,
        [&](Type *type,unsigned id){return matchesStorage(types,type,id);},
        imagePath);
    if(nativeIdentities)outs()<<"{\"native_global_identities\":"<<nativeIdentities<<"}\n";
    unsigned nativeDataDescriptions=ebpfos::native_set::materializeImageDataDescriptions<DebugTypes>(module,types,
        [&](Type *type,unsigned id){return matchesStorage(types,type,id);});
    if(nativeDataDescriptions)outs()<<"{\"native_data_descriptions\":"<<nativeDataDescriptions<<"}\n";
    unsigned nativeCallbacks=ebpfos::native_set::bindCallbackFormalCalls(module,list,types,
        [](ImageTypes &types,Function &function,const btf_type *proto){return matches(types,function,proto);});
    if(nativeCallbacks)outs()<<"{\"native_callback_formals\":"<<nativeCallbacks<<"}\n";
    unsigned nativeObjectFormals=ebpfos::native_set::bindObjectFormalCalls(module,list,types,
        [](ImageTypes &types,Type *value,unsigned id){return matches(types,value,id);});
    if(nativeObjectFormals)outs()<<"{\"native_object_formals\":"<<nativeObjectFormals<<"}\n";
    unsigned nativeLists=ebpfos::native_set::bindFormattedListCalls(module,list,types,
        [](ImageTypes &types,Function &function,const btf_type *proto){return matches(types,function,proto);});
    if(nativeLists)outs()<<"{\"native_formatted_lists\":"<<nativeLists<<"}\n";
    unsigned nativeStrings=ebpfos::native_set::bindStringContractCalls(module,list,types,
        [](ImageTypes &types,Function &function,const btf_type *proto){return matches(types,function,proto);});
    if(nativeStrings)outs()<<"{\"native_string_contracts\":"<<nativeStrings<<"}\n";
    unsigned nativeConstantFormals=ebpfos::native_set::bindConstantFormalCalls(module,list,types,
        [](ImageTypes &types,Type *value,unsigned id){return matches(types,value,id);});
    if(nativeConstantFormals)outs()<<"{\"native_constant_formals\":"<<nativeConstantFormals<<"}\n";
    unsigned nativeNullFormals=ebpfos::native_set::bindNullFormalCalls(module,list,types,
        [](ImageTypes &types,Function &function,const btf_type *proto){return matches(types,function,proto);});
    if(nativeNullFormals)outs()<<"{\"native_null_formals\":"<<nativeNullFormals<<"}\n";
    unsigned nativeScalarResults=ebpfos::native_set::bindScalarResultCalls(module,list,types,
        [](ImageTypes &types,Type *value,unsigned id){return matches(types,value,id);},
        [](ImageTypes &types,Type *value,unsigned id){return matchesStorage(types,value,id);});
    if(nativeScalarResults)outs()<<"{\"native_scalar_results\":"<<nativeScalarResults<<"}\n";
    unsigned nativeScalarPackets=ebpfos::native_set::bindScalarPacketCalls(module,list,types,
        [](ImageTypes &types,Function &function,const btf_type *proto){return matches(types,function,proto);});
    if(nativeScalarPackets)outs()<<"{\"native_scalar_packets\":"<<nativeScalarPackets<<"}\n";
    unsigned variadicWords=ebpfos::native_set::bindVariadicWordCalls(module,list);
    if(variadicWords)outs()<<"{\"native_variadic_word_calls\":"<<variadicWords<<"}\n";
    unsigned assemblyDeclarations=ebpfos::native_set::materializeNativeVoidCallDeclarations(module,list,types.image);
    std::set<std::string> nativeSources;
    for(auto &mapping:list.sources)nativeSources.insert(mapping.first);
    unsigned discardedAddressability=ebpfos::native_set::discardNativeAddressability(
        module,std::getenv("EBPFOS_SOURCE_ELF"),nativeSources);
    if(discardedAddressability)
      outs()<<"{\"native_discarded_addressability\":"<<discardedAddressability<<"}\n";
    unsigned registerResults=ebpfos::native_set::bindUserReadResults(module,list);
    unsigned userWrites=ebpfos::native_set::bindUserWriteResults(module,list);
    unsigned stockReads=ebpfos::native_set::importStockHelperReads(module,imagePath,types.image);
    unsigned inlineRefusals=0;
    // Reconciliation and retained BPF units run after source-x86 lowering.
    // Their debug frames describe already compiled instructions, not source
    // graphs to reconstruct from an x86 template. Keep the same strict direct
    // imports without repeating the earlier source-frame transformation.
    unsigned inlineFrames=sourceFrames && !Triple(module.getTargetTriple()).isBPF() ?
        restoreNativeInlineFrames(module,types,list,inlineRefusals) : 0;
    auto &context=module.getContext();DIBuilder debug(module,true);
    auto *file=debug.createFile("matching-image-btf",".");
    DebugTypes declarations(types,debug,file,true);
    struct Import {Function *source;std::string native;unsigned function,prototype;DISubroutineType *signature;};
    SmallVector<Import,8> imports;
    auto fail=[](StringRef name,StringRef reason) {
      report_fatal_error(Twine("native-set ")+name+": "+reason);
    };
    auto supportedConvention=[](CallingConv::ID convention) {
      return convention==CallingConv::C || convention==CallingConv::Fast;
    };
    auto nativeAttributes=[](AttributeList attributes) {
      for(unsigned index:attributes.indexes())for(Attribute attribute:attributes.getAttributes(index))
        if(attribute.hasAttribute(Attribute::ByVal) || attribute.hasAttribute(Attribute::ByRef) ||
            attribute.hasAttribute(Attribute::InAlloca) || attribute.hasAttribute(Attribute::Preallocated) ||
            attribute.hasAttribute(Attribute::StructRet) || attribute.hasAttribute(Attribute::InReg) ||
            attribute.hasAttribute(Attribute::Nest) || attribute.hasAttribute(Attribute::SwiftSelf) ||
            attribute.hasAttribute(Attribute::SwiftError))return false;
      return true;
    };
    auto registerValue=[](Type *type,bool result=false) {
      return (result && type->isVoidTy()) ||
          (type->isPointerTy() && !type->getPointerAddressSpace()) ||
          (type->isIntegerTy() && type->getIntegerBitWidth()<=64);
    };
    auto aliasTargets=ebpfos::native_set::definitionAliasTargets(module);
    if(preparation)for(auto at=list.sources.begin();at!=list.sources.end();) {
      auto *source=module.getFunction(at->first);
      if(!source){++at;continue;}
      // LLVM aliases require a definition. Retain this source body during
      // whole-image preparation; per-unit imports still require real ABI
      // validation after extraction, with no invented alias wrapper.
      if(aliasTargets.contains(source)) {
        errs()<<"native preparation deferred "<<at->first<<" -> "<<at->second
              <<": source alias requires its definition\n";
        at=list.sources.erase(at);continue;
      }
      auto ids=types.image.find(BTF_KIND_FUNC,at->second);
      auto *proto=ids.size()==1?types.image.type(types.image.type(ids[0])->type):nullptr;
      bool compatible=proto && btf_is_func_proto(proto) && !source->isVarArg() &&
          !source->hasFnAttribute("ebpfos.scalar-tail") &&
          source->arg_size()<=5 && registerValue(source->getReturnType(),true) &&
          llvm::all_of(source->args(),[&](Argument &arg){return registerValue(arg.getType());}) &&
          matches(types,*source,proto) &&
          !source->getAddressSpace() && supportedConvention(source->getCallingConv()) &&
          nativeAttributes(source->getAttributes());
      if(compatible || source->getMetadata("ebpfos.native.entry")){++at;continue;}
      // No binding or permission is granted. Preserve this source and its
      // calls for normal lowering; the strict per-unit import and module-cut
      // checks still refuse an unavailable outside dependency.
      errs()<<"native preparation deferred "<<at->first<<" -> "<<at->second
            <<": source requires a checked ABI adapter\n";
      at=list.sources.erase(at);
    }
    // Import a declared boundary's calls after its stored source value has
    // a supported representation. Deleting that body first loses the source
    // producer graph and leaves an unrelocatable kfunc address in data.
    // Alias groups share one native symbol, so a pending initializer on any
    // member prevents another alias from replacing that symbol prematurely.
    constexpr StringLiteral pendingInitializer="ebpfos.native.pending-initializer";
    std::set<std::string> pendingSymbols;
    for(auto &mapping:list.sources)
      if(auto *source=module.getFunction(mapping.first))
        if(ebpfos::native_set::nativeDataInitializer(*source)) {
          auto prior=source->getFnAttribute(pendingInitializer);
          bool callableBinding=bool(source->getMetadata("ebpfos.binding"));
          callableBinding |= list.entries.at(mapping.second).macro=="NATIVE_STATIC_CALL";
          // Extraction can retain the binding on the outgoing call while
          // cutting its function body and declaration metadata.
          for(User *user:source->users())
            if(auto *call=dyn_cast<CallBase>(user);call && call->getMetadata("ebpfos.binding") &&
                call->getCalledOperand()->stripPointerCasts()==source)callableBinding=true;
          // A generated callable binding can have no body yet. Its stored
          // source value still needs materialization before a native import;
          // treating the declaration as a ksym would erase that obligation.
          if(!source->isDeclaration() || callableBinding ||
             (prior.isStringAttribute() && prior.getValueAsString()==mapping.second))
            pendingSymbols.insert(mapping.second);
        }
    unsigned deferredInitializers=0;
    // Existing packet, result and constant-formal adapters get first choice.
    // A fresh C ABI is an alternative only after those consumers have run.
    if(const char *registry=std::getenv("EBPFOS_NATIVE_REGISTRY"))
      ebpfos::native_set::sourceABIViews(module,list,
          ebpfos::native_set::read(registry,false),types.image,
          [&](Function &function,const btf_type *prototype) {
            return matches(types,function,prototype);
          });
    // Validate each selected source before deleting any bodies. A previous
    // metadata record does not substitute for the actual image prototype.
    for(auto &mapping:list.sources) {
      auto *source=module.getFunction(mapping.first);if(!source)continue;
      // Retained initializer metadata can mention unused callback declarations.
      // With no live use there is no native call ABI to import. Any actual
      // call/address use still goes through every ordinary check below.
      if(source->isDeclaration() && source->hasZeroLiveUses())continue;
      auto ids=types.image.find(BTF_KIND_FUNC,mapping.second);
      if(ids.size()!=1)fail(mapping.second,"missing or ambiguous matching-image FUNC");
      auto *native=types.image.type(ids[0]);auto *proto=types.image.type(native->type);
      // Source preparation can encode a single argument/NULL pointer result.
      // Its scalar decoder is for compiled globals, not the registered C ABI.
      // Restore that exact result only with unchanged matching arguments;
      // the normal image/type/callsite checks below still validate the import.
      if(proto && btf_is_func_proto(proto) && btf_vlen(proto)==source->arg_size()) {
        auto *result=types.image.type(types.image.strip(proto->type));
        bool arguments=result && btf_is_ptr(result);
        for(Argument &argument:source->args())
          arguments &= matches(types,argument.getType(),btf_params(proto)[argument.getArgNo()].type);
        if(arguments) {
          if(auto *restored=ebpfos::restoreSingleSymbolResult(*source))source=restored;
          else if(auto *restored=ebpfos::native_set::restoreNullableArgumentResult(*source))source=restored;
        }
      }
      if(source->hasFnAttribute("ebpfos.scalar-tail"))
        fail(mapping.first,"unresolved compiler packet ABI at native boundary");
      if(!proto || !btf_is_func_proto(proto) || !matches(types,*source,proto) ||
          source->getAddressSpace()!=0 || !supportedConvention(source->getCallingConv()) ||
          !nativeAttributes(source->getAttributes()))
        fail(mapping.first,"source ABI differs from matching-image FUNC_PROTO");
      // LLVM can assign fastcc to an optimized internal C function. A checked
      // native import has the original FUNC's C boundary: normalize only its
      // direct outgoing calls, with unchanged primitive arguments/results.
      // Indirect uses and mandatory tail transfers need a separate ABI proof.
      if(!pendingSymbols.count(mapping.second) &&
         source->getCallingConv()==CallingConv::Fast && source->hasAddressTaken())
        fail(mapping.first,"fastcc import has address-taken uses");
      auto nativeTags=types.image.storageDeclTags.find(ids[0]);
      if(nativeTags!=types.image.storageDeclTags.end())for(auto &tag:nativeTags->second)
        if(std::get<0>(tag) || std::get<1>(tag)<-1 || std::get<1>(tag)>=int32_t(btf_vlen(proto)))
          fail(mapping.second,"image function DECL_TAG cannot be represented");
      if(auto *existing=module.getFunction(mapping.second);existing &&
          (existing->getFunctionType()!=source->getFunctionType() ||
           !supportedConvention(existing->getCallingConv()) || existing->getAddressSpace()!=0 ||
           !nativeAttributes(existing->getAttributes())))
        fail(mapping.second,"native symbol already has an incompatible LLVM ABI");
      for(auto *call:ebpfos::native_set::directCallSites(*source))
        if(call->getFunctionType()!=source->getFunctionType() ||
             call->getCallingConv()!=source->getCallingConv() || !nativeAttributes(call->getAttributes()) ||
             (source->getCallingConv()==CallingConv::Fast && isa<CallInst>(call) && cast<CallInst>(call)->isMustTailCall()))
          fail(mapping.first,"callsite ABI differs from matching-image FUNC_PROTO");
      for(auto &contract:list.contracts) {
        auto &args=contract.arguments;if(args[0]!=mapping.second)continue;
        unsigned index=0;
        if(StringRef(args[1]).getAsInteger(10,index) || index>=btf_vlen(proto))
          fail(mapping.second,"contract argument index is invalid");
        if(contract.macro=="NATIVE_POINTEE_TAG") {
          auto *pointer=types.image.type(types.image.strip(btf_params(proto)[index].type,false));
          bool found=false;
          if(pointer && btf_is_ptr(pointer)) {
            unsigned next=pointer->type;std::set<unsigned> seen;
            while(next && seen.insert(next).second) {
              auto *type=types.image.type(next);if(!type)break;
              if(btf_is_type_tag(type)) {found |= types.image.name(next)==args[2];next=type->type;}
              else if(btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type) || btf_is_typedef(type))next=type->type;
              else break;
            }
          }
          if(!found)fail(mapping.second,"image is missing declared pointee TYPE_TAG");
          continue;
        }
        std::string expected=args[2];
        if(contract.macro=="NATIVE_ENUM_MAX" || contract.macro=="NATIVE_COUNT_MAX") {
          unsigned id=types.image.strip(btf_params(proto)[index].type);
          std::string record=args[2],sentinel;
          if(contract.macro=="NATIVE_COUNT_MAX") {
            auto *scalar=types.image.type(id);
            if(!scalar || (!btf_is_int(scalar) && !btf_is_enum(scalar) && !btf_is_enum64(scalar)) ||
                (scalar->size!=4 && scalar->size!=8))fail(mapping.second,"count contract requires a 32/64-bit integer");
            record="ebpfos_native_scalar_counts";
            sentinel="__native_count_"+mapping.second+"_"+std::to_string(index);
            auto counts=types.image.find(BTF_KIND_ENUM,record);
            auto wide=types.image.find(BTF_KIND_ENUM64,record);counts.insert(counts.end(),wide.begin(),wide.end());
            if(counts.size()!=1)fail(mapping.second,"missing or ambiguous configured count enum");
            id=counts.front();
          } else sentinel=args[3];
          auto *enumeration=types.image.type(id);uint64_t bound=0;bool found=false;
          if(!enumeration || (!btf_is_enum(enumeration) && !btf_is_enum64(enumeration)) ||
              types.image.name(id)!=record)fail(mapping.second,"enum contract differs from image argument");
          for(unsigned i=0;i<btf_vlen(enumeration);++i) {
            unsigned offset=btf_is_enum(enumeration) ? btf_enum(enumeration)[i].name_off : btf_enum64(enumeration)[i].name_off;
            if(StringRef(btf__name_by_offset(types.image.data,offset))!=sentinel)continue;
            if(found)fail(mapping.second,"ambiguous enum sentinel");
            if(btf_is_enum(enumeration) && btf_kflag(enumeration) && btf_enum(enumeration)[i].val<=0)
              fail(mapping.second,"enum sentinel must be positive");
            found=true;bound=btf_is_enum(enumeration) ? uint64_t(uint32_t(btf_enum(enumeration)[i].val)) :
                uint64_t(btf_enum64(enumeration)[i].val_lo32) | uint64_t(btf_enum64(enumeration)[i].val_hi32)<<32;
          }
          if(!found || !bound || bound>INT64_MAX)fail(mapping.second,"missing or invalid enum sentinel");
          if(contract.macro=="NATIVE_COUNT_MAX" && bound-1>UINT32_MAX)
            fail(mapping.second,"configured count exceeds the scalar maximum contract");
          expected="arg:max:"+std::to_string(bound-1);
        }
        auto tags=types.image.storageDeclTags.find(ids[0]);bool found=false;
        if(tags!=types.image.storageDeclTags.end())
          found=tags->second.count({false,int32_t(index),expected});
        if(!found)fail(mapping.second,"image is missing declared parameter DECL_TAG");
      }
      if(pendingSymbols.count(mapping.second)) {
        if(ebpfos::native_set::nativeDataInitializer(*source))
          source->addFnAttr(pendingInitializer,mapping.second);
        ++deferredInitializers;continue;
      }
      source->removeFnAttr(pendingInitializer);
      declarations.supported=true;
      auto *signature=dyn_cast_or_null<DISubroutineType>(declarations.get(native->type));
      if(!signature || !declarations.supported)
        fail(mapping.second,"image prototype cannot be represented as declaration debug types");
      imports.push_back({source,mapping.second,ids[0],native->type,signature});
    }
    if(imports.empty()) {
      debug.finalize();
      if(stockReads || deferredInitializers) {
        outs()<<"{\"native_entries\":0,\"stock_helper_reads\":"<<stockReads
              <<",\"native_deferred_initializers\":"<<deferredInitializers<<"}\n";
        return PreservedAnalyses::none();
      }
      if(inlineRefusals)outs()<<"{\"native_inline_frames\":0,\"native_inline_refusals\":"<<inlineRefusals<<"}\n";
      return discardedAddressability || nativeDataDescriptions || nativePointerReads ? PreservedAnalyses::none() : PreservedAnalyses::all();
    }
    ebpfos::native_set::NativeMemoryEffects nativeEffects(imagePath);
    if(!module.getNamedMetadata("llvm.dbg.cu"))
      debug.createCompileUnit(dwarf::DW_LANG_C11,file,"eBPFOS matching BTF",true,"",0);
    if(!module.getModuleFlag("Debug Info Version"))
      module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    auto number=[&](unsigned value) {return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),value));};
    auto *inventory=module.getOrInsertNamedMetadata("ebpfos.native.entries");
    auto *sourceCalls=module.getOrInsertNamedMetadata("ebpfos.native.source.calls");
    unsigned bodies=0,calls=0,nativeMemoryFree=0;
    if(assemblyDeclarations) outs()<<"{\"native_assembly_declarations\":"<<assemblyDeclarations<<"}\n";
    if(userWrites) outs()<<"{\"native_user_write_calls\":"<<userWrites<<"}\n";
    if(registerResults) outs()<<"{\"native_register_result_calls\":"<<registerResults<<"}\n";
    ebpfos::native_set::NativeAddressParameters addressParameters;
    ebpfos::native_set::ScalarBounds scalarBounds;
    // Capture the source call graphs before deleting any selected body.
    // Otherwise import order turns a known leaf into an opaque declaration.
    DenseMap<Function *,std::optional<bool>> sourceMemoryReads;
    for(auto &entry:imports)
      sourceMemoryReads[entry.source]=ebpfos::native_set::originalAddressableMemoryReads(*entry.source);
    for(auto &entry:imports) {
      auto *source=entry.source;
      auto originalMemoryReads=sourceMemoryReads.lookup(source);
      // A later import sees a declaration, not the source body that proved
      // this fact. Keep it only for the same validated native symbol.
      if(!originalMemoryReads && source->getName()==entry.native) {
        if(ebpfos::nativeAddressableMemoryFact(*source,"ebpfos.native.addressable-memory-free"))
          originalMemoryReads=false;
        else if(ebpfos::nativeAddressableMemoryFact(*source,"ebpfos.native.addressable-memory-read-only"))
          originalMemoryReads=true;
      }
      auto *record=MDTuple::get(context,{MDString::get(context,source->getName()),
          MDString::get(context,entry.native),number(entry.function),number(entry.prototype)});
      bool present=false;for(auto *old:inventory->operands())present |= old==record;
      if(!present)inventory->addOperand(record);
      for(Instruction &instruction:instructions(source))if(auto *call=dyn_cast<CallBase>(&instruction))
        if(auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());callee && !callee->isIntrinsic()) {
          auto *edge=MDTuple::get(context,{MDString::get(context,source->getName()),MDString::get(context,callee->getName())});
          bool existing=false;for(auto *old:sourceCalls->operands())existing |= old==edge;
          if(!existing)sourceCalls->addOperand(edge);
        }
      for(auto *call:ebpfos::native_set::directCallSites(*source)) {
          MDNode *callRecord=record;
          if(auto *old=call->getMetadata("ebpfos.native.entry");old && old->getNumOperands()==4) {
            auto *oldSource=dyn_cast<MDString>(old->getOperand(0));
            auto *oldNative=dyn_cast<MDString>(old->getOperand(1));
            auto mapping=oldSource ? list.sources.find(oldSource->getString().str()) : list.sources.end();
            if(oldNative && oldNative->getString()==entry.native && mapping!=list.sources.end() && mapping->second==entry.native)
              callRecord=MDTuple::get(context,{oldSource,MDString::get(context,entry.native),number(entry.function),number(entry.prototype)});
          }
          ebpfos::native_set::markNativeCall(*call,callRecord);
          call->setCallingConv(CallingConv::C);
          call->setMetadata("ebpfos.binding",nullptr);++calls;
        }
      SmallVector<std::pair<unsigned,MDNode *>,8> metadata;source->getAllMetadata(metadata);
      if(!source->isDeclaration()) {
        source->deleteBody();++bodies;
        for(auto &old:metadata)source->setMetadata(old.first,old.second);
      }
      source->setMetadata("ebpfos.binding",nullptr);
      auto *target=module.getFunction(entry.native);
      if(!target) {
        target=Function::Create(source->getFunctionType(),GlobalValue::ExternalLinkage,entry.native,module);
        target->setAttributes(source->getAttributes());
      }
      // If the alias is encountered first, the native definition is itself
      // another declared source. Capture/delete it in its own inventory row.
      if(target!=source)ebpfos::native_set::replaceNativeSource(*source,*target);
      target->setLinkage(GlobalValue::ExternalLinkage);target->setVisibility(GlobalValue::DefaultVisibility);
      target->setCallingConv(CallingConv::C);
      target->setDSOLocal(false);target->setComdat(nullptr);target->setSection(".ksyms");
      target->setMetadata("ebpfos.binding",nullptr);target->setMetadata("ebpfos.native.entry",record);
      bool noAddressableMemory=(originalMemoryReads && !*originalMemoryReads) ||
          nativeEffects.addressableMemoryFree(entry.native,target->getFunctionType());
      target->setMetadata("ebpfos.native.addressable-memory-free",
          noAddressableMemory ? ebpfos::nativeMemoryProof(context) : nullptr);
      nativeMemoryFree+=noAddressableMemory;
      bool noAddressableWrites=originalMemoryReads.has_value() ||
          nativeEffects.addressableMemoryReadOnly(entry.native,target->getFunctionType());
      target->setMetadata("ebpfos.native.addressable-memory-read-only",
          noAddressableWrites ? ebpfos::nativeMemoryProof(context) : nullptr);
      SmallVector<Metadata *,8> scalarAccesses;
      if(auto accesses=nativeEffects.scalarMemory(entry.native,target->getFunctionType()))
        for(auto &access:*accesses)
          scalarAccesses.push_back(MDTuple::get(context,{
            ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),access.argument)),
            ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),access.offset,true)),
            ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),access.bytes)),
            ConstantAsMetadata::get(ConstantInt::get(Type::getInt1Ty(context),access.reads)),
            ConstantAsMetadata::get(ConstantInt::get(Type::getInt1Ty(context),access.writes))}));
      target->setMetadata("ebpfos.native.scalar-memory",
          scalarAccesses.empty() ? nullptr : MDTuple::get(context,scalarAccesses));
      // Body-derived optimization summaries must not describe an external
      // declaration. Parameter/return ABI attributes and callsites survive.
      target->setAttributes(target->getAttributes().removeFnAttributes(context));
      SmallVector<Metadata *,4> annotations;
      auto tags=types.image.storageDeclTags.find(entry.function);
      if(tags!=types.image.storageDeclTags.end())for(auto &tag:tags->second)
        if(!std::get<0>(tag) && std::get<1>(tag)>=0 && std::get<2>(tag)=="arg:address")
          addressParameters[target].insert(std::get<1>(tag));
      if(tags!=types.image.storageDeclTags.end())for(auto &tag:tags->second)
        if(std::get<1>(tag)==-1) {
          if(std::get<0>(tag))fail(entry.native,"unsupported image DECL_TAG flag");
          annotations.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,std::get<2>(tag))}));
        }
      auto *scope=debug.createFunction(file,entry.native,entry.native,file,0,entry.signature,0,
          DINode::FlagPrototyped,DISubprogram::SPFlagOptimized,nullptr,nullptr,nullptr,
          debug.getOrCreateArray(annotations));
      TrackingMDRef scopeReference(scope);
      SmallVector<Metadata *,8> parameters;
      auto *proto=types.image.type(entry.prototype);
      auto signature=entry.signature->getTypeArray();
      for(unsigned index=0;index<btf_vlen(proto);++index) {
        SmallVector<Metadata *,4> argumentTags;
        if(tags!=types.image.storageDeclTags.end())for(auto &tag:tags->second)
          if(std::get<1>(tag)==int32_t(index)) {
            if(std::get<0>(tag))fail(entry.native,"unsupported image parameter DECL_TAG flag");
            argumentTags.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,std::get<2>(tag))}));
          }
        StringRef name=btf__name_by_offset(types.image.data,btf_params(proto)[index].name_off);
        parameters.push_back(debug.createParameterVariable(scope,name,index+1,file,0,cast<DIType>(signature[index+1]),
            false,DINode::FlagZero,debug.getOrCreateArray(argumentTags)));
      }
      // A zero-parameter declaration may reuse an already resolved, uniqued
      // DISubprogram on a repeated pass. Mutating its empty retained-node list
      // would make it distinct, which LLVM forbids on function declarations.
      if(!parameters.empty())scope->replaceRetainedNodes(debug.getOrCreateArray(parameters));
      target->setSubprogram(cast<DISubprogram>(scopeReference.get()));
      if(tags!=types.image.storageDeclTags.end())for(auto &tag:tags->second) {
        auto spelling=StringRef(std::get<2>(tag));
        int32_t index=std::get<1>(tag);uint32_t maximum;
        if(!std::get<0>(tag) && index>=0 && spelling.consume_front("arg:max:") &&
            !spelling.getAsInteger(10,maximum))scalarBounds[target][index]=maximum;
      }
    }
    unsigned forwardedAddresses=ebpfos::native_set::describeForwardedUserAddresses(module,addressParameters);
    unsigned forwardedScalars=ebpfos::native_set::describeForwardedScalarBounds(module,std::move(scalarBounds));
    debug.finalize();
    // Preserve an erased native-consumer interface before a diagnostic caller
    // or read outlining can replace it with private memory/address bits. Only
    // closed address-only uses qualify; all actual callers remain checked.
    DIBuilder inputDebug(module,true);
    auto *inputFile=inputDebug.createFile("matching-image-object-inputs","/");
    DebugTypes inputTypes(types,inputDebug,inputFile,true);
    unsigned erasedInputs=ebpfos::native_set::describeForwardedTrustedArguments(module,types,
        [&](unsigned id)->DIType * {
          auto *type=inputTypes.get(id);return inputTypes.supported ? type : nullptr;
        },true);
    inputDebug.finalize();
    unsigned cpuNulls=sourceFrames ? 0 :
        ebpfos::native_set::reuseBoundCpuInstanceNullComparisons(module,types,imagePath,
            [&](Type *type,unsigned id){return matchesStorage(types,type,id);});
    if(verifyModule(module,&errs()))report_fatal_error("native-set produced invalid LLVM IR");
    outs()<<"{\"native_entries\":"<<imports.size()<<",\"native_bodies\":"<<bodies
          <<",\"native_calls\":"<<calls<<",\"forwarded_user_addresses\":"<<forwardedAddresses
          <<",\"forwarded_scalar_bounds\":"<<forwardedScalars
          <<",\"erased_object_inputs\":"<<erasedInputs
          <<",\"cpu_instance_null_comparisons\":"<<cpuNulls
          <<",\"native_addressable_memory_free\":"<<nativeMemoryFree
          <<",\"stock_helper_reads\":"<<stockReads
          <<",\"native_deferred_initializers\":"<<deferredInitializers
          <<",\"native_inline_frames\":"<<inlineFrames<<",\"native_inline_refusals\":"<<inlineRefusals<<"}\n";
    return PreservedAnalyses::none();
  }
};
// Internal lowering can change the return ABI without changing arguments
// (for example, adding dispatch status). Keep the native parameter contract
// independently; an adapter's inherited debug scope does not identify its ABI.
static const btf_type *nativeDefinitionParameters(ImageTypes &types,Function &function) {
  auto *scope=function.getSubprogram();
  if (function.isDeclaration() || function.isVarArg() ||
      function.hasFnAttribute("ebpfos.scalar-tail") || !scope || !scope->getType() ||
      (scope->getName()!=function.getName() &&
       (scope->getName()!=wk::btfFunctionName(function.getName()) ||
        scope->getLinkageName()!=scope->getName())))return nullptr;
  auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
  if (ids.size()!=1 || types.functionSignatureTags.count(ids[0]))return nullptr;
  auto *proto=types.image.type(types.image.type(ids[0])->type);
  if (!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=function.arg_size())return nullptr;
  auto description=scope->getType()->getTypeArray();
  if (description.size()!=function.arg_size()+1)return nullptr;
  for (Argument &arg:function.args()) {
    unsigned id=btf_params(proto)[arg.getArgNo()].type;
    auto *source=dyn_cast_or_null<DIType>(description[arg.getArgNo()+1]);
    if (!matches(types,arg.getType(),id))return nullptr;
    if (!types.describesParameter(id,source) &&
        !(arg.onlyReadsMemory() && ebpfos::nativeUsedFieldLayout(types,id,source,arg)))return nullptr;
  }
  return proto;
}
// Import declarations retain the source function signature. If their generic IR
// fallback describes a native typed pointer as void*, recover the authoritative
// source prototype rather than emitting the erased pointee into object BTF.
// Definitions retain their source debug types, even after a source-level cast.
static bool erasedImportPointer(ImageTypes &types, Function &function,
                                const btf_type *proto) {
  auto *scope=function.getSubprogram();
  // This pass has already attached a matching-image declaration. Its nested
  // incomplete pointer types are intentional and need no second import.
  if (scope && scope->getFile() &&
      scope->getFile()->getFilename()=="matching-image-btf")return false;
  if (!scope || !scope->getType())return true;
  auto description=scope->getType()->getTypeArray();
  if (description.size()!=function.arg_size()+1)return true;
  auto erased=[&](unsigned id,DIType *source) {
    auto *native=types.image.type(types.image.strip(id));
    if (!native || !btf_is_ptr(native))return false;
    return !types.describes(id,source);
  };
  if (erased(proto->type,dyn_cast_or_null<DIType>(description[0])))return true;
  for (Argument &arg:function.args())
    if (erased(btf_params(proto)[arg.getArgNo()].type,
               dyn_cast_or_null<DIType>(description[arg.getArgNo()+1])))return true;
  return false;
}

// A source translation unit may only have a forward declaration for an
// argument record. The matching native FUNC identifies the complete outer
// record; leaving the forward type on a compiled definition makes the stock
// verifier unable to validate calls to that definition.
static bool incompleteDefinitionParameter(ImageTypes &types, unsigned id,
                                          DIType *source) {
  auto *pointer=types.image.type(types.image.strip(id));
  if (!pointer || !btf_is_ptr(pointer) ||
      !types.describesParameter(id,source))return false;
  auto *native=types.image.type(types.image.strip(pointer->type));
  if (!native || !(btf_is_struct(native) || btf_is_union(native)))return false;
  auto *derived=dyn_cast_or_null<DIDerivedType>(source);
  if (!derived || derived->getTag()!=dwarf::DW_TAG_pointer_type)return false;
  source=derived->getBaseType();
  while (auto *wrapper=dyn_cast_or_null<DIDerivedType>(source)) {
    unsigned tag=wrapper->getTag();
    if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    source=wrapper->getBaseType();
  }
  auto *record=dyn_cast_or_null<DICompositeType>(source);
  return record && record->isForwardDecl() &&
      record->getName()==types.image.name(types.image.strip(pointer->type));
}

static unsigned callParameters(Module &module, ImageTypes &types, unsigned &unused);
static unsigned readonlyChains(Module &module);

static DIType *objectFieldSource(DIType *source,int64_t offset,uint64_t bytes) {
  while (auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
    unsigned tag=derived->getTag();
    if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    source=derived->getBaseType();
  }
  auto *record=dyn_cast_or_null<DICompositeType>(source);
  if (!record || record->getTag()!=dwarf::DW_TAG_structure_type || offset<0)return nullptr;
  for (auto *element:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(element);
    if (!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember())continue;
    uint64_t start=member->getOffsetInBits();
    if (start==uint64_t(offset)*8 && member->getSizeInBits()==bytes*8)return member->getBaseType();
    if (start<=uint64_t(offset)*8 && uint64_t(offset)*8+bytes*8<=start+member->getSizeInBits())
      if (auto *nested=objectFieldSource(member->getBaseType(),offset-start/8,bytes))return nested;
  }
  return nullptr;
}

// Follow actual source pointer uses, without inserting checks or instructions.
// Unresolved/dynamic addresses and integer pointer representations keep their
// existing lowering. Every loaded pointer must have a matching complete object
// layout before its offsets can reach ordinary BTF reads or writes.
static bool objectParameterUses(ImageTypes &types,Argument &argument,unsigned pointer,DIType *source,
                                bool &publication,bool &writer) {
  struct State {Value *value;unsigned object;DIType *source;int64_t offset;};
  SmallVector<State,16> work;
  DenseMap<Value *,std::tuple<unsigned,DIType *,int64_t>> seen;
  auto enter=[&](Value *value,unsigned id,DIType *description,int64_t offset)->bool {
    auto key=std::make_tuple(id,description,offset);
    auto [where,inserted]=seen.try_emplace(value,key);
    if (!inserted)return where->second==key;
    work.push_back({value,id,description,offset});return true;
  };
  auto pointee=[&](Value *value,unsigned id,DIType *description)->bool {
    id=types.image.strip(id,false);
    auto *ptr=types.image.type(id);
    auto *debug=dyn_cast_or_null<DIDerivedType>(description);
    if (!ptr || !btf_is_ptr(ptr) || !debug || debug->getTag()!=dwarf::DW_TAG_pointer_type ||
        !objectParameterLayout(types,id,description))return false;
    unsigned object=types.image.strip(ptr->type,false);
    auto *record=types.image.type(object);
    // Opaque or scalar pointees may be compared/published, but this walk
    // grants them no dereference or address arithmetic.
    return enter(value,record && btf_is_struct(record) ? object : 0,debug->getBaseType(),0);
  };
  if (!pointee(&argument,pointer,source))return false;
  for (unsigned i=0;i<work.size();++i) {
    auto state=work[i];
    for (User *user:state.value->users()) {
      auto *instruction=dyn_cast<Instruction>(user);
      if (!instruction || isa<DbgInfoIntrinsic>(instruction))continue;
      if (auto *gep=dyn_cast<GetElementPtrInst>(instruction)) {
        APInt offset(types.layout.getIndexTypeSizeInBits(gep->getType()),0);
        if (!state.object || gep->getPointerOperand()!=state.value || !gep->accumulateConstantOffset(types.layout,offset) ||
            !offset.isSignedIntN(64))return false;
        int64_t delta=offset.getSExtValue();
        if ((delta>0 && state.offset>INT64_MAX-delta) || (delta<0 && state.offset<INT64_MIN-delta) ||
            !enter(gep,state.object,state.source,state.offset+delta))return false;
      } else if (auto *load=dyn_cast<LoadInst>(instruction)) {
        if (load->getPointerOperand()!=state.value)return false;
        auto width=types.layout.getTypeStoreSize(load->getType());
        if (width.isScalable())return false;
        auto field=types.field(state.object,state.offset,width.getFixedValue());
        if (!field)return false;
        auto *native=types.image.type(types.image.strip(*field,false));
        if (btf_is_ptr(native)) {
          if (!load->getType()->isPointerTy())return false;
          auto *description=objectFieldSource(state.source,state.offset,width.getFixedValue());
          if (!description || !pointee(load,*field,description))return false;
        } else if (load->getType()->isPointerTy())return false;
      } else if (auto *store=dyn_cast<StoreInst>(instruction)) {
        if (store->getValueOperand()==state.value) {
          // A private native-call frame preserves a spill's actual pointer;
          // it does not publish a live reference into kernel storage.
          if(ebpfos::privatePointerArgumentSpill(*store))continue;
          // Publishing this input into a matching native pointer cell imposes
          // a caller requirement. It supplies no stored-value/lifetime fact:
          // the independently checked global call and actual store still
          // reject untrusted, expired, wrongly typed or qualified pointers.
          if(state.value!=&argument || state.offset || store->isAtomic() ||
              types.layout.getPointerSizeInBits(0)!=64 ||
              store->getPointerOperand()->getType()->getPointerAddressSpace())return false;
          int64_t offset=0;
          Value *destination=GetPointerBaseWithConstantOffset(
              store->getPointerOperand(),offset,types.layout);
          if(offset<0)return false;
          unsigned storage=0;
          if(auto *global=dyn_cast<GlobalVariable>(destination)) {
            if(global->isConstant() || global->isThreadLocal() ||
                global->getAddressSpace() || global->isExternallyInitialized())return false;
            auto ids=types.image.find(BTF_KIND_VAR,global->getName());
            if(ids.size()!=1 || types.declarationTags.count(ids[0]))return false;
            auto *variable=types.image.type(ids[0]);
            if(btf_var(variable)->linkage==BTF_VAR_GLOBAL_EXTERN ||
                !ebpfos::native_set::persistentGlobalVariables(types).contains(variable))return false;
            storage=variable->type;
          } else if(auto *formal=dyn_cast<Argument>(destination)) {
            // Storing an incoming pointer into another checked record formal
            // requires the same nominal value contract as a global slot.
            // This describes the value input only: the destination, write
            // authority, field contract and value lifetime are still checked.
            auto &function=*argument.getParent();
            auto *proto=prototype(types,function);
            auto *scope=function.getSubprogram();
            auto *signature=scope ? scope->getType():nullptr;
            if(formal->getParent()!=&function || !formal->getType()->isPointerTy() ||
                !proto || !matches(types,function,proto) ||
                !signature || signature->getTypeArray().size()!=function.arg_size()+1 ||
                formal->getType()->getPointerAddressSpace() || formal->hasByValAttr() ||
                formal->hasStructRetAttr() || formal->hasInAllocaAttr() ||
                formal->hasPreallocatedAttr())return false;
            unsigned id=types.image.strip(btf_params(proto)[formal->getArgNo()].type,false);
            auto *native=types.image.type(id);
            auto *description=dyn_cast_or_null<DIType>(signature->getTypeArray()[formal->getArgNo()+1]);
            if(!native || !btf_is_ptr(native) || !objectParameterLayout(types,id,description))return false;
            storage=types.image.strip(native->type,false);
            auto *record=types.image.type(storage);
            if(!record || !btf_is_struct(record) || !record->size)return false;
          } else return false;
          auto field=types.field(storage,offset,8);
          auto *target=field ? types.image.type(types.image.strip(*field,false)):nullptr;
          if(!target || !btf_is_ptr(target) ||
              !types.equivalent(types.image.strip(*field,false),types.image.strip(pointer,false)))return false;
          publication=true;
          continue;
        }
        // A native object's exact destination keeps its checked type. This
        // adds a caller obligation, never field authority or a stored-value
        // lifetime proof.
        if (store->getPointerOperand()!=state.value || store->isAtomic())return false;
        auto width=types.layout.getTypeStoreSize(store->getValueOperand()->getType());
        if (width.isScalable())return false;
        auto field=types.field(state.object,state.offset,width.getFixedValue());
        auto *native=field ? types.image.type(types.image.strip(*field,false)) : nullptr;
        if (!native || btf_is_ptr(native)!=store->getValueOperand()->getType()->isPointerTy())return false;
        writer=true;
      } else if (isa<ICmpInst>(instruction) || isa<ReturnInst>(instruction)) {
        // Comparisons add no source object offsets.
      } else if (auto *call=dyn_cast<CallBase>(instruction)) {
        if (!call->getCalledFunction() || call->getCalledOperand()==state.value)return false;
        // The independently checked callee contract governs its accesses.
      } else if (isa<BitCastInst>(instruction) || isa<FreezeInst>(instruction)) {
        if (!enter(instruction,state.object,state.source,state.offset))return false;
      } else if (auto *bits=dyn_cast<PtrToIntInst>(instruction)) {
        // Linux's scalar assembly ABI can carry a pointer unchanged into a
        // typed CPU slot. That consumer requires a BTF pointer at the compiled
        // entry, even when the source never dereferences this argument. This
        // is an incoming typed-object requirement, not a scalar-to-pointer
        // conversion or a lifetime fact. Every call and store remains checked.
        if (state.value!=&argument || state.offset || !bits->getType()->isIntegerTy(64) ||
            types.layout.getPointerSizeInBits(0)!=64 ||
            types.layout.isNonIntegralAddressSpace(0) || bits->use_empty())return false;
        for (Use &use:bits->uses()) {
          if (isa<DbgInfoIntrinsic>(use.getUser()))continue;
          auto *call=dyn_cast<CallInst>(use.getUser());
          unsigned id=call ? ebpfos::koperationFunction(*call):0;
          auto *native=types.image.type(id);
          auto memory=call ? ebpfos::percpuStoreFootprint(*call,types.image):std::nullopt;
          auto *record=call ? ebpfos::existingKoperationMetadata(*call,"ebpfos.koperation.percpu-cmpxchg"):nullptr;
          auto *width=record && record->getNumOperands()==2 ? mdconst::dyn_extract<ConstantInt>(record->getOperand(0)):nullptr;
          auto *offset=width ? mdconst::dyn_extract<ConstantInt>(record->getOperand(1)):nullptr;
          auto *root=call && call->arg_size()==3 ? dyn_cast<GlobalVariable>(call->getArgOperand(0)):nullptr;
          auto area=ebpfos::cpuAreaView(types.image);
          if (!native || !btf_is_func(native) ||
              types.image.name(id)!="bpf_ebpfos_kop_percpu_area_cmpxchg64" ||
              !memory || memory->bytes!=8 || !width || width->getZExtValue()!=64 ||
              !offset || !root || root->getName()!="__percpu_area" || !area ||
              !call->isArgOperand(&use) || call->getArgOperandNo(&use)!=1)return false;
          auto field=types.field(area->type,offset->getZExtValue(),8);
          if (!field || !types.equivalent(types.image.strip(*field,false),
                                         types.image.strip(pointer,false)))return false;
        }
        publication=true;
      } else return false;
    }
  }
  return true;
}

// This classifies an incoming interface requirement, not the validity of its
// body. Preserve a matching native record writer even when an indexed use
// cannot close the offset walk above. Pointer loads are followed as pointers;
// integer decoding and unrelated call results supply no object identity here.
// The verifier still checks every bound, loaded pointer, store and lifetime.

// Read-only kernel object arguments use existing untrusted BTF contracts,
// including functions that write through other arguments or global storage.
// A value published into a typed pointer slot instead requires the checked
// trusted-or-NULL contract: an untrusted entry would fail the stored-value rule.
// Original pointer-bearing kernel-record writers retain a nominal trusted
// interface. Every caller must supply that object; generic scalar/byte buffers
// keep their bounded-memory ABI. The verifier still checks each actual store.
// These tags do not establish field non-nullness, ownership or live phase.
static unsigned typedObjectParameters(Module &module, ImageTypes &types,bool publicationOnly=false) {
  unsigned count=0;
  auto &context=module.getContext();
  std::map<std::string,unsigned> names;
  for (unsigned id=1;id<btf__type_cnt(types.image.data);++id)
    if (btf_is_struct(types.image.type(id)))
      ++names[StringRef(types.image.name(id)).split("___").first.str()];
  for (Function &function:module) {
    auto *scope=function.getSubprogram();
    auto *proto=prototype(types,function);
    // Ordinary BPF globals still need scalar return registers. A native
    // writer's input requirement does not prove or change its return ABI;
    // the verifier independently checks the actual result.
    auto *result=function.getReturnType();
    bool scalarResult=result->isVoidTy() ||
        (result->isIntegerTy() && result->getIntegerBitWidth()<=64);
    if (function.isDeclaration() || function.hasLocalLinkage() || !scope ||
        (!scalarResult && (!result->isPointerTy() || result->getPointerAddressSpace())) ||
        !scope->getType() || (proto && btf_vlen(proto)!=function.arg_size()))continue;
    bool nativeABI=!proto || matches(types,function,proto);
    auto signature=scope->getType()->getTypeArray();
    if (signature.size()!=function.arg_size()+1)continue;
    SmallVector<Metadata *,8> retained;
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    for (DINode *node:scope->getRetainedNodes()) {
      auto *variable=dyn_cast<DILocalVariable>(node);
      unsigned index=variable ? variable->getArg() : 0;
      if (!index || index>function.arg_size() || variable->getScope()!=scope) {retained.push_back(node);continue;}
      auto *argument=function.getArg(index-1);
      // A changed neighbouring ABI slot cannot erase this unchanged pointer's
      // native requirement. Require the retained physical position; the exact
      // native pointee/layout and source declaration are checked below.
      if(!nativeABI && !component_link::unchangedPointerTransport(function,index-1)) {
        retained.push_back(node);continue;
      }
      // At component link time a compiled publisher may need a stricter input
      // than a read-only interface. Strengthen the exact ordinary profile;
      // qualified, size, context and other contracts remain untouched. This
      // adds checks at every BPF caller; it cannot promote that caller's value
      // or establish a native caller's compatibility with the stronger entry.
      bool readProfile=publicationOnly &&
          function.getAttributes().hasParamAttr(argument->getArgNo(),"ebpfos.inferred.read.object") &&
          variable->getAnnotations().size()==1;
      if(readProfile) {
        auto *tuple=dyn_cast<MDTuple>(variable->getAnnotations()->getOperand(0));
        auto *kind=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(0)):nullptr;
        auto *value=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(1)):nullptr;
        readProfile=kind && value && kind->getString()=="btf_decl_tag" && value->getString()=="arg:untrusted";
      }
      // A checked non-NULL requirement supplies no nominal object role. Keep
      // that requirement when adding the independently checked object role.
      bool nonnullProfile=false;
      if(variable->getAnnotations().size()==1) {
        auto *tuple=dyn_cast<MDTuple>(variable->getAnnotations()->getOperand(0));
        auto *kind=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(0)):nullptr;
        auto *value=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(1)):nullptr;
        nonnullProfile=kind && value && kind->getString()=="btf_decl_tag" && value->getString()=="arg:nonnull";
      }
      if(!variable->getAnnotations().empty() && !readProfile && !nonnullProfile) {retained.push_back(node);continue;}
      // An unobserved input needs no object contract. Keep its source pointer
      // description available to the existing zero-word argument lowering;
      // a declaration tag here would pin an otherwise unused memory input to
      // a register and can make an over-five-input body impossible to emit.
      if (all_of(argument->users(),[](User *user) {
            return isa<DbgInfoIntrinsic>(user);
          })) {retained.push_back(node);continue;}
      auto *source=dyn_cast_or_null<DIType>(signature[index]);
      // A new compiled interface may have no native function of that name.
      // Its exact retained parameter and complete source object layout still
      // bind the existing kernel BTF type; the full read-use walk below must
      // close before any tag is added. Never override a mismatched prototype.
      if(ebpfos::recordRepresentationReader(*argument,nullptr,false)) {
        retained.push_back(node);continue;
      }
      auto *scalarRecord=ebpfos::writableSourceRecordType(*argument,source);
      if(scalarRecord && ebpfos::requiresIncomingMemoryObject(*argument,scalarRecord->getSizeInBits()/8) &&
          ebpfos::writableSourceRecordArgument(*argument,source,true,{},true,true)) {
        retained.push_back(node);continue;
      }
      unsigned id=types.image.strip(proto ? btf_params(proto)[index-1].type :
          types.fromDebug(source),false);
      auto *pointer=types.image.type(id);
      unsigned target=pointer && btf_is_ptr(pointer) ? types.image.strip(pointer->type,false) : 0;
      auto *record=types.image.type(target);
      bool publication=false,writer=false;
      if (!argument->getType()->isPointerTy() || argument->getType()->getPointerAddressSpace() ||
          argument->hasByValAttr() || variable->getType()!=source || !record ||
          !btf_is_struct(record) || !record->size || types.image.name(target).empty()) {
        retained.push_back(node);continue;
      }
      // A complete source-checked enclosing window is wider than this
      // member's native pointee. Keep its bounded-memory ABI: narrowing it to
      // the member BTF type loses the already-proved enclosing accesses.
      // Escapes and unresolved effects cannot establish this closed proof.
      if(ebpfos::writableEnclosingRecordExtent(*argument,source)) {
        retained.push_back(node);continue;
      }
      bool nativeWriter=proto && ebpfos::native_set::nativeStorageHasPointer(types,target) &&
          objectParameterLayout(types,id,source) && ebpfos::writesThroughObject(*argument,types.image);
      // An input's exact use graph is independent of other pointer producers
      // and of the return ABI. Describe that input only when the complete
      // source/layout walk closes; every caller, access and returned value
      // still has to satisfy its own verifier contract.
      bool closed=objectParameterUses(types,*argument,id,source,publication,writer);
      // A source/image difference in an unused child does not erase the
      // native read interface. This independent complete use walk proves
      // every embedded scalar access against the unchanged native fields;
      // it grants no pointer load, publication, write or extra extent.
      if(!closed && argument->onlyReadsMemory() &&
          ebpfos::nativeUsedFieldLayout(types,id,source,*argument)) {
        closed=true;publication=false;writer=false;
      }
      if((!closed && !nativeWriter) ||
          (writer && (!proto || !ebpfos::native_set::nativeStorageHasPointer(types,target)))) {
        retained.push_back(node);continue;
      }
      if(!closed)publication=false;
      writer |= nativeWriter;
      if(publicationOnly && !publication) {retained.push_back(node);continue;}
      // The stock resolver requires an unambiguous kernel record name.
      std::string wanted=types.image.name(target);
      if (names[StringRef(wanted).split("___").first.str()]!=1) {retained.push_back(node);continue;}
      SmallVector<Metadata *,1> annotations;
      auto tag=[&](StringRef name) {annotations.push_back(MDTuple::get(context,{
          MDString::get(context,"btf_decl_tag"),MDString::get(context,name)}));};
      // A trusted object contract already requires a non-NULL pointer unless
      // arg:nullable is present. arg:nonnull selects the bounded-memory ABI
      // and cannot be combined with that nominal contract. Keep it only for
      // an untrusted read profile, where the two requirements are independent.
      if(nonnullProfile && !publication && !writer)
        annotations.push_back(variable->getAnnotations()->getOperand(0));
      tag(publication || writer ? "arg:trusted" : "arg:untrusted");
      // A mandatory source access requires a non-NULL object at this
      // compiled interface. This is a checked caller obligation, not a
      // non-NULL fact about any caller or an LLVM optimization promise.
      // Optional source accesses retain their nullable object contract.
      bool required=writer && ebpfos::requiresIncomingMemoryObject(*argument,record->size);
      if(!nonnullProfile && (publication || (writer && !required)))tag("arg:nullable");
      auto *next=DILocalVariable::get(context,scope,variable->getName(),variable->getFile(),
          variable->getLine(),source,index,variable->getFlags(),variable->getAlignInBits(),
          MDTuple::get(context,annotations));
      retained.push_back(next);replacements[variable]=next;
      argument->addAttr(Attribute::get(context,"ebpfos.typed.object"));
      // This inferred read interface may precede layout recovery. A later
      // matching native consumer can impose a stronger checked object role;
      // explicit source annotations are never marked or replaced here.
      if(!publication && !writer)
        argument->addAttr(Attribute::get(context,"ebpfos.inferred.read.object"));
      ++count;
    }
    scope->replaceRetainedNodes(MDTuple::get(context,retained));
    for (Instruction &instruction:instructions(function)) {
      if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
        if (auto *next=replacements.lookup(value->getVariable()))value->setVariable(next);
      for (DPValue &value:instruction.getDbgValueRange())
        if (auto *next=replacements.lookup(value.getVariable()))value.setVariable(next);
    }
  }
  return count;
}

// Completing a source prototype must also update its parameter variables.
// BTF declaration tags are attached to those nodes; leaving their old types
// disconnects the recovered signature from the global-call contract consumer.
static void replaceParameterDebugTypes(Function &function,ArrayRef<Metadata *> signature,
                                      DISubprogram *previousScope=nullptr) {
  auto *scope=function.getSubprogram();
  if (!previousScope)previousScope=scope;
  DenseMap<DILocalVariable *,DILocalVariable *> replacements;
  auto replace=[&](DILocalVariable *variable) -> DILocalVariable * {
    unsigned index=variable->getArg();
    if (variable->getScope()!=previousScope || !index || index>=signature.size())return variable;
    auto *type=dyn_cast_or_null<DIType>(signature[index]);
    if (!type || (variable->getType()==type && previousScope==scope))return variable;
    auto found=replacements.find(variable);
    if (found!=replacements.end())return found->second;
    auto *replacement=DILocalVariable::get(function.getContext(),scope,
        variable->getName(),variable->getFile(),variable->getLine(),type,index,
        variable->getFlags(),variable->getAlignInBits(),
        cast_or_null<MDTuple>(variable->getRawAnnotations()));
    replacements[variable]=replacement;return replacement;
  };
  SmallVector<Metadata *,8> retained;
  for (DINode *node:scope->getRetainedNodes()) {
    auto *variable=dyn_cast<DILocalVariable>(node);
    retained.push_back(variable ? replace(variable) : node);
  }
  for (Instruction &instruction:instructions(function))
    if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
      value->setVariable(replace(value->getVariable()));
  if (!replacements.empty())scope->replaceRetainedNodes(MDTuple::get(function.getContext(),retained));
}

// Decode exact finite PHI/select choices and boolean casts using LLVM values.
// Non-boolean cycles and unknown integer leaves remain unresolved.
static bool constantIndices(Value *value,std::set<int64_t> &choices,
    SmallPtrSet<Value *,16> &active,DenseMap<Value *,std::set<int64_t>> &done) {
  if(!value->getType()->isIntegerTy() || value->getType()->getIntegerBitWidth()>64 ||
      isa<UndefValue>(value) || isa<PoisonValue>(value))return false;
  if(auto *constant=dyn_cast<ConstantInt>(value)) {
    choices.insert(constant->getSExtValue());return true;
  }
  auto cached=done.find(value);
  if(cached!=done.end()) {choices.insert(cached->second.begin(),cached->second.end());return true;}
  // i1 has precisely these two signed bit patterns. A zext maps true to 1;
  // a sext (or the GEP's implicit sign extension) maps it to -1.
  if(value->getType()->isIntegerTy(1)) {choices.insert(0);choices.insert(-1);return true;}
  if(!active.insert(value).second)return false;
  std::set<int64_t> result;
  if(auto *cast=dyn_cast<CastInst>(value)) {
    unsigned opcode=cast->getOpcode();
    if(opcode!=Instruction::ZExt && opcode!=Instruction::SExt && opcode!=Instruction::Trunc)return false;
    std::set<int64_t> inputs;
    if(!constantIndices(cast->getOperand(0),inputs,active,done))return false;
    unsigned from=cast->getOperand(0)->getType()->getIntegerBitWidth(),to=cast->getType()->getIntegerBitWidth();
    for(int64_t input:inputs) {
      APInt bits(from,input,true);
      result.insert((opcode==Instruction::SExt?bits.sextOrTrunc(to):bits.zextOrTrunc(to)).getSExtValue());
    }
  } else {
    SmallVector<Value *,8> inputs;
    if(auto *phi=dyn_cast<PHINode>(value))for(Value *input:phi->incoming_values())inputs.push_back(input);
    else if(auto *select=dyn_cast<SelectInst>(value))inputs={select->getTrueValue(),select->getFalseValue()};
    else return false;
    for(Value *input:inputs)if(!constantIndices(input,result,active,done))return false;
  }
  active.erase(value);done[value]=result;choices.insert(result.begin(),result.end());return true;
}
// A load may choose among distinct native field addresses. Only its loaded
// pointer type is a single fact; the variable address retains every offset.
template<typename Resolve>
static std::optional<Address> loadedPointer(ImageTypes &types,Value *address,Type *result,
                                            Resolve resolve,SmallPtrSet<Value *,16> seen={}) {
  if(!address || !types.addressValue(result))return std::nullopt;
  auto bytes=types.layout.getTypeStoreSize(result);
  if(bytes.isScalable())return std::nullopt;
  auto memberPointer=[&](Address location) -> std::optional<Address> {
    if(auto member=types.field(location.object,location.offset,bytes.getFixedValue()))
      return types.pointer(*member,result);
    return std::nullopt;
  };
  if(auto location=resolve(address))return memberPointer(*location);
  if(!seen.insert(address).second)return std::nullopt;
  if(auto *gep=dyn_cast<GEPOperator>(address)) {
    unsigned bits=types.layout.getIndexSizeInBits(gep->getPointerAddressSpace());
    if(bits>64)return std::nullopt;
    MapVector<Value *,APInt> variables;APInt constant(bits,0);
    if(!gep->collectOffset(types.layout,bits,variables,constant) || variables.size()!=1)return std::nullopt;
    auto base=resolve(gep->getPointerOperand());if(!base)return std::nullopt;
    std::set<int64_t> choices;SmallPtrSet<Value *,16> active;DenseMap<Value *,std::set<int64_t>> done;
    auto &variable=*variables.begin();
    if(!constantIndices(variable.first,choices,active,done) || choices.empty())return std::nullopt;
    std::optional<Address> fact;
    for(int64_t choice:choices) {
      bool overflow=false;
      APInt delta=APInt(bits,choice,true).smul_ov(variable.second,overflow);
      if(overflow)return std::nullopt;
      delta=delta.sadd_ov(constant,overflow);int64_t offset;
      if(overflow || __builtin_add_overflow(base->offset,delta.getSExtValue(),&offset))return std::nullopt;
      auto next=memberPointer({base->object,offset});
      if(!next || (fact && *fact!=*next))return std::nullopt;
      fact=next;
    }
    return fact;
  }
  SmallVector<Value *,8> inputs;
  if(auto *phi=dyn_cast<PHINode>(address))for(Value *input:phi->incoming_values())inputs.push_back(input);
  else if(auto *select=dyn_cast<SelectInst>(address))inputs={select->getTrueValue(),select->getFalseValue()};
  else return std::nullopt;
  std::optional<Address> fact;
  for(Value *input:inputs) {
    auto next=loadedPointer(types,input,result,resolve,seen);
    if(!next || (fact && *fact!=*next))return std::nullopt;
    fact=next;
  }
  return fact;
}

// Prove a loop-carried address type by induction, without publishing the
// hypothesis as a fact. A known incoming address anchors the proof; every
// other incoming path must reproduce its exact native type and offset.
static std::optional<Address> inductiveLoad(ImageTypes &types,Value *address,Type *result,
    PHINode &anchor,Address hypothesis,const DenseMap<Value *,Address> &facts,
    SmallPtrSet<Value *,16> seen);
static std::optional<Address> inductiveAddress(ImageTypes &types,Value *value,
    PHINode &anchor,Address hypothesis,const DenseMap<Value *,Address> &facts,
    SmallPtrSet<Value *,16> seen={}) {
  if(!value || !types.addressValue(value->getType()))return std::nullopt;
  if(value==&anchor)return hypothesis;
  if(auto known=constantAddress(types,value,facts))return known;
  if(!seen.insert(value).second)return std::nullopt;
  auto copy=[&](Value *input) {return inductiveAddress(types,input,anchor,hypothesis,facts,seen);};
  if(auto *load=dyn_cast<LoadInst>(value)) {
    if(load->isAtomic())return std::nullopt;
    return inductiveLoad(types,load->getPointerOperand(),load->getType(),anchor,hypothesis,facts,seen);
  }
  if(isa<PHINode>(value) || isa<SelectInst>(value)) {
    SmallVector<Value *,8> inputs;
    if(auto *phi=dyn_cast<PHINode>(value))for(Value *input:phi->incoming_values())inputs.push_back(input);
    else {auto *select=cast<SelectInst>(value);inputs={select->getTrueValue(),select->getFalseValue()};}
    std::optional<Address> result;
    for(Value *input:inputs) {
      if(isa<ConstantPointerNull>(input))continue;
      auto next=copy(input);
      if(!next || (result && *result!=*next))return std::nullopt;
      result=next;
    }
    return result;
  }
  auto *operation=dyn_cast<Operator>(value);if(!operation)return std::nullopt;
  if(auto *gep=dyn_cast<GEPOperator>(value)) {
    APInt bytes(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
    if(!gep->accumulateConstantOffset(types.layout,bytes) || !bytes.isSignedIntN(64))return std::nullopt;
    auto result=copy(gep->getPointerOperand());int64_t offset;
    if(result && !__builtin_add_overflow(result->offset,bytes.getSExtValue(),&offset)) {
      result->offset=offset;return result;
    }
  } else if(operation->getOpcode()==Instruction::PtrToInt ||
            operation->getOpcode()==Instruction::IntToPtr ||
            operation->getOpcode()==Instruction::BitCast) {
    return copy(operation->getOperand(0));
  } else if(operation->getOpcode()==Instruction::Add || operation->getOpcode()==Instruction::Sub) {
    auto *constant=dyn_cast<ConstantInt>(operation->getOperand(1));
    if(!constant || !constant->getValue().isSignedIntN(64))return std::nullopt;
    auto result=copy(operation->getOperand(0));int64_t offset;
    if(!result)return std::nullopt;
    bool overflow=operation->getOpcode()==Instruction::Add ?
        __builtin_add_overflow(result->offset,constant->getSExtValue(),&offset) :
        __builtin_sub_overflow(result->offset,constant->getSExtValue(),&offset);
    if(!overflow) {result->offset=offset;return result;}
  }
  return std::nullopt;
}
static std::optional<Address> inductiveLoad(ImageTypes &types,Value *address,Type *result,
    PHINode &anchor,Address hypothesis,const DenseMap<Value *,Address> &facts,
    SmallPtrSet<Value *,16> seen) {
  return loadedPointer(types,address,result,[&](Value *value) {
    return inductiveAddress(types,value,anchor,hypothesis,facts,seen);
  },seen);
}
static std::optional<Address> inductivePhi(ImageTypes &types,PHINode &phi,
                                          const DenseMap<Value *,Address> &facts) {
  std::optional<Address> anchor;
  for(Value *input:phi.incoming_values())if(auto known=constantAddress(types,input,facts)) {
    if(anchor && *anchor!=*known)return std::nullopt;
    anchor=known;
  }
  if(!anchor || !anchor->object || btf__resolve_size(types.image.data,anchor->object)<=0)return std::nullopt;
  for(Value *input:phi.incoming_values()) {
    if(isa<ConstantPointerNull>(input))continue;
    auto next=inductiveAddress(types,input,phi,*anchor,facts);
    if(!next || *next!=*anchor)return std::nullopt;
  }
  return anchor;
}

// BTF has record forward declarations, but no forward-enum encoding. LLVM
// otherwise emits these source nodes as zero-sized enums, causing the kernel
// to reject the entire BTF graph (and libbpf to drop global-call checking).
// Complete only an empty source forward enum with one matching-image enum.
// Ambiguous names and annotated types retain their original description.
static unsigned completeForwardEnums(Module &module, ImageTypes &types,
                                     DebugTypes &imported) {
  SmallPtrSet<MDNode *,32> seen;
  SmallVector<TrackingMDRef,64> nodes;
  std::function<void(Metadata *)> collect = [&](Metadata *metadata) {
    auto *node=dyn_cast_or_null<MDNode>(metadata);
    if (!node || !seen.insert(node).second)return;
    nodes.emplace_back(node);
    for (const MDOperand &operand:node->operands())collect(operand.get());
  };
  for (NamedMDNode &named:module.named_metadata())
    for (MDNode *node:named.operands())collect(node);
  for (GlobalObject &global:module.global_objects()) {
    SmallVector<std::pair<unsigned,MDNode *>,8> attachments;
    global.getAllMetadata(attachments);
    for (auto [kind,node]:attachments)collect(node);
  }
  for (Function &function:module)
    for (Instruction &instruction:instructions(function)) {
      SmallVector<std::pair<unsigned,MDNode *>,8> attachments;
      instruction.getAllMetadata(attachments);
      for (auto [kind,node]:attachments)collect(node);
      for (Value *operand:instruction.operands())
        if (auto *metadata=dyn_cast<MetadataAsValue>(operand))collect(metadata->getMetadata());
      for (DPValue &value:instruction.getDbgValueRange())collect(value.getVariable());
    }
  DenseMap<Metadata *,Metadata *> replacements;
  for (const TrackingMDRef &reference:nodes) {
    auto *source=dyn_cast_or_null<DICompositeType>(reference.get());
    if (!source || source->getTag()!=dwarf::DW_TAG_enumeration_type ||
        !source->isForwardDecl() || source->getSizeInBits() ||
        !source->getElements().empty() || source->getName().empty() ||
        source->getBaseType() || !source->getAnnotations().empty())continue;
    auto ids=types.image.find(BTF_KIND_ENUM,source->getName());
    auto wide=types.image.find(BTF_KIND_ENUM64,source->getName());
    ids.insert(ids.end(),wide.begin(),wide.end());
    if (ids.size()!=1)continue;
    auto *native=types.image.type(ids.front());
    if (!native->size || native->size>8 || !isPowerOf2_64(native->size))continue;
    imported.supported=true;
    auto *complete=imported.get(ids.front());
    if (imported.supported && complete)replacements[source]=complete;
  }
  if (replacements.empty())return 0;
  // Updating direct metadata references preserves source scopes, qualifiers
  // and all enclosing fields. Tracking references survive uniquing collisions
  // when a modified parent merges with an existing metadata node.
  for (TrackingMDRef &reference:nodes) {
    auto *node=cast<MDNode>(reference.get());
    for (unsigned i=0;i<node->getNumOperands();++i) {
      auto found=replacements.find(node->getOperand(i).get());
      if (found==replacements.end())continue;
      node->replaceOperandWith(i,found->second);
      node=cast<MDNode>(reference.get());
    }
  }
  return replacements.size();
}

struct TypeRecovery : PassInfoMixin<TypeRecovery> {
  bool objectModel=false;
  explicit TypeRecovery(bool objects=false) : objectModel(objects) {}
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    unsigned restoredNativeCalls=ebpfos::native_set::restoreNativeCallWitnesses(module);
    unsigned indexedObjects=ebpfos::selectIndexedObjectArguments(module);
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if (!path)report_fatal_error("ebpfos-btf-types requires EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    unsigned globalIdentities=ebpfos::native_set::importNativeGlobalIdentities(module,types,
        [&](Type *type,unsigned id){return matchesStorage(types,type,id);},path);
    // Capture complete byte-copy contracts before native field-width lowering
    // obscures the original representation operations.
    unsigned representationReaders=objectModel ? component_link::lowerRecordRepresentationReaders(module) : 0;
    unsigned scalarObjectWriters=objectModel ? component_link::lowerScalarObjectWriters(module) : 0;
    // Width retention applies to real symbol storage as well as source formals.
    // This layout lookup grants no binding, write authority or pointer fact;
    // those still pass through the ordinary storage and pre-load checks.
    auto storeRoots=objectModel ? ebpfos::scalarStoreSymbolRoots(module,types,
        [&](Type *type,unsigned id){return matchesStorage(types,type,id);}):DenseMap<Value *,unsigned>{};
    unsigned bulkStoreWidths=objectModel ? ebpfos::lowerTypedScalarBulkSets(module,types,storeRoots):0;
    if(bulkStoreWidths)outs()<<"{\"scalar_field_bulk_sets\":"<<bulkStoreWidths<<"}\n";
    unsigned fieldStoreWidths=objectModel ? ebpfos::preserveTypedScalarStoreWidths(module,types,storeRoots):0;
    if(fieldStoreWidths)outs()<<"{\"preserved_scalar_store_widths\":"<<fieldStoreWidths<<"}\n";
    unsigned globalReads=ebpfos::native_set::importNativeGlobalScalarReads(module,types,
        [&](Type *type,unsigned id){return matchesStorage(types,type,id);},path);
    // Earlier source lowering can remove an allocation's last executable use,
    // even when this pass imports no global reads. Recompute witness liveness
    // before checking emitted data; live and source-retained objects stay live.
    unsigned initializerWitnesses=ebpfos::retainUnitInitializerWitnesses(module);
    // Callback encoding and source lowering may materialize an initializer.
    // Refuse only native addresses still present at the final type stage.
    SmallVector<StringRef> metadataKinds;module.getContext().getMDKindNames(metadataKinds);
    for(unsigned kind=0;kind<metadataKinds.size();++kind)if(metadataKinds[kind]=="ebpfos.native.entry")
      for(Function &function:module)if(function.isDeclaration() && function.getMetadata(kind))
        if(auto *global=ebpfos::native_set::nativeDataInitializer(function))
          report_fatal_error(Twine("native function ")+function.getName()+
              ": unmaterialized native function address in global initializer "+global->getName());
    auto &context=module.getContext();DIBuilder debug(module,true);
    auto *file=debug.createFile("matching-image-btf",".");
    DebugTypes imported(types,debug,file), declarations(types,debug,file,true);
    DICompileUnit *unit=nullptr;unsigned recovered=0,imports=0,values=0,fields=0,containers=0,integerPointers=0,koperationReturns=0;
    unsigned fieldMemoryOperations=0;
    unsigned enums=completeForwardEnums(module,types,imported);
    ebpfos::markContainerArguments(module);
    unsigned containerArguments=ebpfos::describeContainerArguments(module,types);
    bool changed=restoredNativeCalls!=0 || bulkStoreWidths!=0 || fieldStoreWidths!=0 || indexedObjects!=0 || enums!=0 || containerArguments!=0 || globalIdentities!=0 || globalReads!=0 || initializerWitnesses!=0;unsigned loopPointers=0;
    auto number=[&](int64_t value) {return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),value));};
    DenseMap<GlobalVariable *,Address> globalFacts;
    unsigned storageRoots=sourceStorageRoots(module,types,globalFacts);
    for (Function &function:module) {
      if (function.isIntrinsic())continue;
      auto *proto=prototype(types,function);
      bool exact=matches(types,function,proto);
      auto *source=function.getSubprogram();
      bool incomplete=false;
      if (exact && source && !function.isDeclaration() && source->getType()) {
        auto description=source->getType()->getTypeArray();
        if (description.size()==function.arg_size()+1)
          for (Argument &arg:function.args())
            incomplete |= incompleteDefinitionParameter(types,
                btf_params(proto)[arg.getArgNo()].type,
                dyn_cast_or_null<DIType>(description[arg.getArgNo()+1]));
      }
      // Repair erased source declarations and incomplete outer records of
      // definitions from the matching FUNC, keeping body debug scopes intact.
      if (exact && (!function.getSubprogram() ||
          incomplete ||
          (function.isDeclaration() && erasedImportPointer(types,function,proto)))) {
        imported.supported=true;
        SmallVector<Metadata *,8> signature{imported.get(proto->type)};
        for (Argument &arg:function.args())signature.push_back(imported.get(btf_params(proto)[arg.getArgNo()].type));
        DebugTypes *target=&imported;
        // Retain complete source types whenever they import cleanly. Only a
        // declaration whose unrelated nested graph cannot be represented
        // needs incomplete types behind its record members' pointers.
        if ((function.isDeclaration() || incomplete) && !imported.supported) {
          target=&declarations;
          target->supported=true;
          signature.clear();
          signature.push_back(target->get(proto->type));
          for (Argument &arg:function.args())
            signature.push_back(target->get(btf_params(proto)[arg.getArgNo()].type));
        }
        auto functionIds=types.image.find(BTF_KIND_FUNC,function.getName());
        bool declTags=functionIds.size()==1 && types.functionSignatureTags.count(functionIds[0]);
        if (target->supported && !declTags) {
          auto *signatureType=debug.createSubroutineType(debug.getOrCreateTypeArray(signature));
          // A real source declaration can carry argument/function annotations.
          // Retain its scope while replacing erased types, just as for a
          // definition. Inherited adapter scopes belong to another symbol.
          bool sourceDeclaration=function.isDeclaration() && source &&
              source->getName()==function.getName() &&
              (source->getLinkageName().empty() || source->getLinkageName()==function.getName());
          if (incomplete || sourceDeclaration) {
            auto *previousScope=source;
            if (sourceDeclaration) {
              // LLVM requires declarations to use uniqued nodes. Build
              // a new node rather than mutating the shared source node.
              source=DISubprogram::get(context,source->getScope(),source->getName(),
                  source->getLinkageName(),source->getFile(),source->getLine(),
                  signatureType,source->getScopeLine(),source->getContainingType(),
                  source->getVirtualIndex(),source->getThisAdjustment(),source->getFlags(),
                  source->getSPFlags(),source->getUnit(),source->getTemplateParams(),
                  source->getDeclaration(),source->getRetainedNodes(),source->getThrownTypes(),
                  source->getAnnotations(),source->getTargetFuncName());
              function.setSubprogram(source);
            } else source->replaceType(signatureType);
            replaceParameterDebugTypes(function,signature,previousScope);
            if (function.isDeclaration())++imports;else ++recovered;
            changed=true;
          } else {
            if (!unit)unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"eBPFOS matching BTF",true,"",0);
            auto flags=DISubprogram::SPFlagOptimized;
            if (!function.isDeclaration())flags |= DISubprogram::SPFlagDefinition;
            if (function.hasLocalLinkage())flags |= DISubprogram::SPFlagLocalToUnit;
            auto *scope=debug.createFunction(file,function.getName(),function.getName(),file,0,
                signatureType,0,DINode::FlagPrototyped,flags);
            if (!function.isDeclaration())scope->replaceUnit(unit);
            function.setSubprogram(scope);
            if (!function.isDeclaration())for (Argument &arg:function.args()) {
              StringRef name=btf__name_by_offset(types.image.data,btf_params(proto)[arg.getArgNo()].name_off);
              auto *variable=debug.createParameterVariable(scope,name.empty() ? "arg"+std::to_string(arg.getArgNo()) : name.str(),arg.getArgNo()+1,
                  file,0,cast<DIType>(signature[arg.getArgNo()+1]),true);
              debug.insertDbgValueIntrinsic(&arg,variable,debug.createExpression(),DILocation::get(context,0,0,scope),
                  &*function.getEntryBlock().getFirstInsertionPt());
            }
            for (Instruction &instruction:instructions(function))
              if (!instruction.getDebugLoc())instruction.setDebugLoc(DebugLoc(DILocation::get(context,0,0,scope)));
            if (function.isDeclaration())++imports;else ++recovered;
            changed=true;
          }
        }
      }
      if (function.isDeclaration())continue;
      DenseMap<Value *,Address> facts;DenseMap<Value *,Address> expected;
      for (auto &global:globalFacts)facts[global.first]=global.second;
      for (Instruction &instruction:instructions(function))
        if (auto fact=koperationResult(types,instruction)) {
          facts[&instruction]=*fact;++koperationReturns;
        }
      DenseMap<Value *,Address> descriptions;
      SmallPtrSet<Value *,16> ambiguous;
      auto describe=[&](Value *value,Address fact) {
        auto found=descriptions.find(value);
        if (found!=descriptions.end() && found->second!=fact)ambiguous.insert(value);
        else descriptions.try_emplace(value,fact);
      };
      if (auto *parameters=nativeDefinitionParameters(types,function)) {
        for (Argument &arg:function.args())if (auto fact=types.pointer(btf_params(parameters)[arg.getArgNo()].type,arg.getType()))facts[&arg]=*fact;
      } else if (exact) {
        for (Argument &arg:function.args())if (auto fact=types.pointer(btf_params(proto)[arg.getArgNo()].type,arg.getType()))facts[&arg]=*fact;
      }
      for (Argument &arg:function.args())
        if (function.hasLocalLinkage() ||
            function.getAttributes().hasParamAttr(arg.getArgNo(),"ebpfos.container.contract"))
          if (auto view=ebpfos::containerArgument(arg))
            if (unsigned object=ebpfos::containerObject(types,*view))
              facts[&arg]=Address{object,int64_t(view->offset)};
      if (exact) {
        for (BasicBlock &block:function)if (auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
          if (ret->getReturnValue())if (auto fact=types.pointer(proto->type,ret->getReturnValue()->getType()))expected[ret->getReturnValue()]=*fact;
      }
      for (Instruction &instruction:instructions(function)) {
        if (auto *value=dyn_cast<DbgValueInst>(&instruction)) {
          if (value->getExpression()->getNumElements() || value->getNumVariableLocationOps()!=1)continue;
          auto *location=value->getValue();if (!location)continue;
          if (auto fact=types.pointer(types.fromDebug(value->getVariable()->getType()),location->getType())) {
            // A void* alias describes no pointee. Seeding it on a load or
            // call would block the stronger field/return fact below, and it
            // must not make a typed description of the same value ambiguous.
            if (!fact->object)continue;
            if (isa<Argument>(location)) {
              if (value->getVariable()->getScope()==function.getSubprogram() && value->getVariable()->getArg())
                describe(location,*fact);
            } else describe(location,*fact);
          }
        } else if (auto *decl=dyn_cast<DbgDeclareInst>(&instruction)) {
          if (decl->getExpression()->getNumElements())continue;
          unsigned id=types.fromDebug(decl->getVariable()->getType());
          if (id && isa_and_nonnull<AllocaInst>(decl->getAddress()))describe(decl->getAddress(),Address{id,0});
        }
      }
      for (auto &description:descriptions) {
        if (ambiguous.count(description.first))continue;
        auto *value=description.first;
        if (isa<Argument>(value) || isa<AllocaInst>(value) || isa<LoadInst>(value) || isa<CallInst>(value))
          facts.try_emplace(value,description.second);
        else expected.try_emplace(value,description.second);
      }
      // Recompute derived facts until stable. Only exact homogeneous joins,
      // full pointer-width conversions and constant address offsets qualify.
      bool progress=true;SmallPtrSet<Instruction *,16> containerValues;
      while (progress) {
        progress=false;
        for (Instruction &instruction:instructions(function)) {
          if (!types.addressValue(instruction.getType()) || facts.count(&instruction))continue;
          std::optional<Address> fact;
          auto copy=[&](Value *value) {fact=constantAddress(types,value,facts);};
          if (auto *gep=dyn_cast<GetElementPtrInst>(&instruction)) {
            APInt offset(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
            if (gep->accumulateConstantOffset(types.layout,offset) && offset.isSignedIntN(64)) {
              copy(gep->getPointerOperand());
              if (fact) {int64_t next;if (__builtin_add_overflow(fact->offset,offset.getSExtValue(),&next))fact.reset();else fact->offset=next;}
            }
          } else if (auto *conversion=dyn_cast<CastInst>(&instruction)) {
            if ((isa<PtrToIntInst>(conversion) || isa<IntToPtrInst>(conversion) || isa<BitCastInst>(conversion)) &&
                types.addressValue(conversion->getOperand(0)->getType()))copy(conversion->getOperand(0));
          } else if (auto *binary=dyn_cast<BinaryOperator>(&instruction)) {
            auto *constant=dyn_cast<ConstantInt>(binary->getOperand(1));
            if (constant && constant->getValue().isSignedIntN(64) &&
                (binary->getOpcode()==Instruction::Add || binary->getOpcode()==Instruction::Sub)) {
              copy(binary->getOperand(0));
              if (fact) {int64_t next;bool overflow=binary->getOpcode()==Instruction::Add ?
                  __builtin_add_overflow(fact->offset,constant->getSExtValue(),&next) :
                  __builtin_sub_overflow(fact->offset,constant->getSExtValue(),&next);
                if (overflow)fact.reset();else fact->offset=next;}
            }
          } else if (auto *load=dyn_cast<LoadInst>(&instruction)) {
            fact=loadedPointer(types,load->getPointerOperand(),load->getType(),
                [&](Value *value) {return constantAddress(types,value,facts);});
          } else if (auto *call=dyn_cast<CallInst>(&instruction)) {
            if (auto *callee=call->getCalledFunction())if (auto *calleeProto=prototype(types,*callee))
              if (matches(types,*callee,calleeProto))fact=types.pointer(calleeProto->type,call->getType());
          } else if (isa<PHINode>(instruction) || isa<SelectInst>(instruction)) {
            SmallVector<Value *,8> inputs;
            if (auto *phi=dyn_cast<PHINode>(&instruction))for (Value *value:phi->incoming_values())inputs.push_back(value);
            else {auto *select=cast<SelectInst>(&instruction);inputs={select->getTrueValue(),select->getFalseValue()};}
            bool complete=true;
            for (Value *value:inputs) {
              if (value==&instruction || isa<ConstantPointerNull>(value))continue;
              auto found=facts.find(value);
              if (found==facts.end() || (fact && *fact!=found->second)) {complete=false;break;}
              fact=found->second;
            }
            if (!complete) {
              fact.reset();
              if(auto *phi=dyn_cast<PHINode>(&instruction)) {
                fact=inductivePhi(types,*phi,facts);
                if(fact)++loopPointers;
              }
            }
          }
          if (!fact)continue;
          auto destination=expected.find(&instruction);
          if (destination!=expected.end() && fact->offset<0 && fact->offset!=INT64_MIN) {
            auto child=types.field(destination->second.object,-fact->offset,0);
            if (child && types.image.strip(*child)==types.image.strip(fact->object)) {
              fact=destination->second;containerValues.insert(&instruction);
            }
          }
          facts[&instruction]=*fact;progress=true;
        }
      }
      if(objectModel)fieldMemoryOperations+=ebpfos::lowerFieldMemoryCopies(function,types,
          [&](Value *value)->std::optional<Address> {
            auto *argument=dyn_cast_or_null<Argument>(getUnderlyingObject(value));
            // A proved byte interface has no nominal field boundaries. Keep
            // whole representation operations intact; a native/qualified
            // endpoint still supplies its own cuts below.
            if(argument && ebpfos::scalarArgumentSource(*argument,false,true) &&
                (function.getAttributes().hasParamAttr(argument->getArgNo(),"ebpfos.record.writer.extent") ||
                 function.getAttributes().hasParamAttr(argument->getArgNo(),"ebpfos.record.representation.reader.extent")))return std::nullopt;
            return constantAddress(types,value,facts);
          });
      for (Argument &arg:function.args()) {
        auto found=facts.find(&arg);
        if (found==facts.end()) {
          if (function.getAttributes().hasParamAttr(arg.getArgNo(),"ebpfos.btf.pointee")) {
            function.removeParamAttr(arg.getArgNo(),"ebpfos.btf.pointee");changed=true;
          }
          continue;
        }
        auto attr=Attribute::get(context,"ebpfos.btf.pointee",std::to_string(found->second.object));
        if (function.getAttributes().getParamAttr(arg.getArgNo(),"ebpfos.btf.pointee")!=attr) {arg.addAttr(attr);changed=true;}
      }
      for (Instruction &instruction:instructions(function)) {
        // Recompute pass-owned descriptions; facts from a previous run must
        // not survive when their inputs or the matching BTF have changed.
        for (const char *key:{"ebpfos.btf.pointee","ebpfos.btf.access","ebpfos.btf.container"})
          if (instruction.getMetadata(key)) {instruction.setMetadata(key,nullptr);changed=true;}
        auto found=facts.find(&instruction);
        if (found!=facts.end()) {
          auto *description=MDNode::get(context,{number(found->second.object),number(found->second.offset)});
          if (instruction.getMetadata("ebpfos.btf.pointee")!=description) {
            instruction.setMetadata("ebpfos.btf.pointee",description);changed=true;
          }
          ++values;integerPointers+=instruction.getType()->isIntegerTy();
        }
        Value *address=nullptr;Type *value=nullptr;
        if (auto *load=dyn_cast<LoadInst>(&instruction)) {address=load->getPointerOperand();value=load->getType();}
        if (auto *store=dyn_cast<StoreInst>(&instruction)) {address=store->getPointerOperand();value=store->getValueOperand()->getType();}
        auto origin=constantAddress(types,address,facts);
        if (origin)if (auto member=types.field(origin->object,origin->offset,
            types.layout.getTypeStoreSize(value).getFixedValue())) {
          auto *description=MDNode::get(context,{number(origin->object),number(origin->offset),number(*member)});
          if (instruction.getMetadata("ebpfos.btf.access")!=description) {
            instruction.setMetadata("ebpfos.btf.access",description);changed=true;
          }
          ++fields;
        }
        if (containerValues.count(&instruction)) {
          auto *description=MDNode::get(context,{MDString::get(context,"enclosing-allocation-required")});
          if (instruction.getMetadata("ebpfos.btf.container")!=description) {
            instruction.setMetadata("ebpfos.btf.container",description);changed=true;
          }
          ++containers;
        }
      }
    }
    // Finish retained parameter nodes before annotating ordinary BPF calls.
    // Otherwise a second pass sees parameters absent on the first pass.
    debug.finalize();
    DIBuilder trustedDebug(module,true);
    DebugTypes trustedTypes(types,trustedDebug,file,true);
    unsigned trustedArguments=objectModel ? ebpfos::native_set::describeForwardedTrustedArguments(module,types,
        [&](unsigned id)->DIType * {auto *type=trustedTypes.get(id);return trustedTypes.supported ? type : nullptr;}) : 0;
    trustedDebug.finalize();
    representationReaders+=objectModel ? component_link::lowerRecordRepresentationReaders(module) : 0;
    scalarObjectWriters+=objectModel ? component_link::lowerScalarObjectWriters(module) : 0;
    unsigned objectParameters=0;
    if(objectModel) {
      unsigned roles,readers,writers;
      do {
        roles=typedObjectParameters(module,types);objectParameters+=roles;
        readers=component_link::lowerRecordRepresentationReaders(module);representationReaders+=readers;
        writers=component_link::lowerScalarObjectWriters(module);scalarObjectWriters+=writers;
      } while(roles || readers || writers);
    }
    changed |= objectParameters!=0 || scalarObjectWriters!=0 || representationReaders!=0;
    changed |= trustedArguments!=0;
    unsigned pointerDifferences=ebpfos::lowerSameObjectPointerDifferences(module);
    unsigned memoryEqualities=ebpfos::lowerFixedMemoryEquality(module);
    unsigned pointerExchanges=ebpfos::lowerPointerExchangeValues(module);
    unsigned userAddresses=ebpfos::lowerUserAddressValues(module);
    changed |= pointerDifferences!=0 || memoryEqualities!=0 || pointerExchanges!=0 || userAddresses!=0;
    // Infer the required incoming record extents while the original loads
    // still describe representation copies. Keep those ABI requirements
    // across ordinary scalar-returning read lowering, without LLVM nonnull.
    ebpfos::markRecordWriterContracts(module);
    unsigned instructionReaders=0;
    for(Function &function:module)
      instructionReaders+=ebpfos::describeInstructionReaderParameters(function);
    unsigned requiredObjects=ebpfos::retainRequiredMemoryArguments(module);
    unsigned chainLoads=readonlyChains(module);
    unsigned unused=0,callTypes=callParameters(module,types,unused);
    // Newly emitted required-memory preconditions can strengthen a native
    // forwarding interface. Compose them in this pass as well; linked inputs
    // must not require a second type pass to expose the checked contract.
    if (callTypes && objectModel) {
      DIBuilder requiredDebug(module,true);
      DebugTypes requiredTypes(types,requiredDebug,file,true);
      trustedArguments += ebpfos::native_set::describeForwardedTrustedArguments(module,types,
          [&](unsigned id)->DIType * {auto *type=requiredTypes.get(id);return requiredTypes.supported ? type : nullptr;});
      requiredDebug.finalize();
    }
    changed |= trustedArguments!=0;
    changed |= chainLoads!=0 || callTypes!=0 || unused!=0 || instructionReaders!=0 || requiredObjects!=0;
    globalReads+=ebpfos::native_set::importGlobalScalarReads(module,types,
        [&](Type *type,unsigned id){return matchesStorage(types,type,id);});
    unsigned globalArguments=ebpfos::native_set::importGlobalObjectArguments(module,types);
    globalArguments+=ebpfos::native_set::importGlobalNativeObjects(module,types,path);
    unsigned boundConsumers=ebpfos::native_set::forwardBoundObjectConsumers(module,types,path);
    changed |= globalReads!=0 || globalArguments!=0 || boundConsumers!=0;
    changed |= fieldMemoryOperations!=0;
    if ((recovered || imports) && !module.getModuleFlag("Debug Info Version"))
      module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    if (verifyModule(module,&errs()))report_fatal_error("BTF recovery produced invalid LLVM debug information");
    outs()<<json::Value(json::Object{{"prototypes",recovered},{"import_prototypes",imports},{"global_storage_roots",storageRoots},{"pointer_values",values},
        {"integer_pointer_values",integerPointers},{"loop_pointer_values",loopPointers},
        {"field_accesses",fields},{"container_relations",containers},
        {"field_memory_operations",fieldMemoryOperations},
        {"call_parameters",callTypes},{"unused_pointer_operands",unused},{"koperation_pointer_results",koperationReturns},
        {"instruction_reader_contracts",instructionReaders},
        {"container_argument_contracts",containerArguments},
        {"indexed_object_arguments",indexedObjects},
        {"bound_object_consumers",boundConsumers},{"native_global_scalar_reads",globalReads},{"native_global_object_arguments",globalArguments},{"forward_enums",enums},{"read_chain_loads",chainLoads},{"typed_object_parameters",objectParameters},{"scalar_object_writers",scalarObjectWriters},{"record_representation_readers",representationReaders},{"forwarded_trusted_arguments",trustedArguments},
        {"native_global_identities",globalIdentities},
        {"initializer_witnesses",initializerWitnesses},
        {"same_object_pointer_differences",pointerDifferences},
        {"fixed_memory_equalities",memoryEqualities},{"pointer_exchanges",pointerExchanges},{"user_address_copies",userAddresses}})<<'\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

// A native struct pointer crossing a global BPF call is not a byte buffer.
// Without an argument contract, stock BPF converts its BTF signature into
// PTR_TO_MEM and checks a whole-record access at the caller. Use the stock
// untrusted struct-pointer contract: it preserves native type identity, gives
// no trust or write permission, and the verifier still checks every caller.
// Apply this only to matching compiled global definitions, never arbitrary
// pointers inferred from value analysis or a native caller frame.

// Source primitive/void pointers use stock untrusted memory rather than a
// native record identity. Recognizing this shape establishes no memory extent.
static bool primitiveMemoryPointer(Function &function, unsigned index,
                                   DIType *source) {
    auto *argument=function.getArg(index);
    if (!argument->getType()->isPointerTy() ||
        argument->getType()->getPointerAddressSpace()!=0)return false;
    auto unqualified=[](DIType *type) {
      while (auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
        unsigned tag=derived->getTag();
        if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
            tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
        type=derived->getBaseType();
      }
      return type;
    };
    auto *pointer=dyn_cast_or_null<DIDerivedType>(unqualified(source));
    if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getSizeInBits()!=function.getParent()->getDataLayout().getPointerSizeInBits(0) ||
        !ImageTypes::pointerTags(pointer).empty())return false;
    auto *base=unqualified(pointer->getBaseType());
    // BTF floats are not primitive memory arguments in the stock contract.
    bool primitive=!base;
    if (auto *basic=dyn_cast_or_null<DIBasicType>(base))
      primitive=basic->getEncoding()!=dwarf::DW_ATE_float &&
                basic->getEncoding()!=dwarf::DW_ATE_complex_float;
    if (auto *record=dyn_cast_or_null<DICompositeType>(base))
      primitive=record->getTag()==dwarf::DW_TAG_enumeration_type;
    return primitive;
}
static bool unobservedPrimitivePointer(Function &function, unsigned index,
                                      DIType *source) {
    // readnone alone does not establish this stronger unused-value property:
    // comparisons, address casts and escapes may still observe the pointer.
    return primitiveMemoryPointer(function,index,source) &&
        !observesArgument(*function.getArg(index));
}


static unsigned callParameters(Module &module, ImageTypes &types, unsigned &unused) {
    // Older verifier images reject these new preconditions. Probe the actual
    // image's argument representation before emitting the candidate ABI.
    unsigned recordBounds=ebpfos::checkFixedRecordBounds(module,types);
    auto &context=module.getContext();unsigned tagged=ebpfos::hasBufferSizeArguments(types.image) ?
        ebpfos::describeBufferSizeArguments(module) + ebpfos::describeForwardedBufferArguments(module) : 0;
    tagged+=recordBounds;
    tagged+=ebpfos::describeInlinedScalarOutputs(module);
    for(Function &function:module)tagged+=ebpfos::describeInstructionReaderParameters(function);
    for(Function &function:module)tagged+=ebpfos::describeByteWriterParameters(function);
    // Analyze the original source descriptions before annotating any callee.
    // Otherwise module order could turn a newly emitted callee contract into
    // an apparent source annotation and suppress its caller's closed graph.
    SmallPtrSet<Argument *,32> scalarWriters,sourceRecordWriters,optionalRecordWriters,representationReaders,requiredReaders;
    for(Function &function:module) {
      if(function.isDeclaration() || function.hasLocalLinkage())continue;
      for(Argument &argument:function.args()) {
        auto *source=ebpfos::scalarArgumentSource(argument);
        if(ebpfos::writableScalarArgument(argument,source))scalarWriters.insert(&argument);
        if(ebpfos::writableSourceRecordArgument(argument,source))sourceRecordWriters.insert(&argument);
        else if(ebpfos::optionalRecordWriter(argument,source))optionalRecordWriters.insert(&argument);
        bool required=false;
        if(ebpfos::recordRepresentationReader(argument,&required)) {
          representationReaders.insert(&argument);
          if(required)requiredReaders.insert(&argument);
        }
      }
    }
    for(Argument *reader:representationReaders)
      reader->addAttr(Attribute::get(context,"ebpfos.record.representation.reader.extent",
          std::to_string(ebpfos::representationRecord(reader,true)->getSizeInBits()/8)));
    for(Argument *reader:requiredReaders)
      reader->addAttr(Attribute::get(context,"ebpfos.record.representation.reader.required"));
    auto uniqueRecord=[&](unsigned id) {
      std::string name=types.image.name(id);
      auto essential=[](StringRef name) {return name.split("___").first;};
      unsigned candidates=0;
      for (unsigned next=1;next<btf__type_cnt(types.image.data);++next)
        if (btf_is_struct(types.image.type(next)) &&
            essential(types.image.name(next))==essential(name))++candidates;
      return candidates==1;
    };
    for (Function &function:module) {
      auto *contract=function.getMetadata("ebpfos.component.entry");
      auto *scope=function.getSubprogram();
      if (function.isDeclaration() || function.hasLocalLinkage() || !scope ||
          !scope->getType())continue;
      StringRef name=function.getName();
      // Exact source signatures describe ordinary compiled BPF calls.
      // The annotation below grants neither trust nor ownership; stock call
      // checking must still establish the caller's pointer type and lifetime.
      auto ids=types.image.find(BTF_KIND_FUNC,name);
      if (ids.size()==1 && types.hasFunctionArgumentContracts(ids.front()))continue;
      auto *proto=ids.size()==1 ?
          types.image.type(types.image.type(ids.front())->type) : nullptr;
      if (proto && (!btf_is_func_proto(proto) || !matches(types,function,proto)))
        proto=nativeDefinitionParameters(types,function);
      // LLVM gives linked private bodies unique symbols while retaining their
      // original debug spelling. Generic memory contracts depend on the source
      // argument descriptions and complete access graph, not that spelling.
      // Native record identity still requires this actual symbol's matching
      // parameter prototype and the source layout checks below. Return-only
      // lowering must retain the same input contract as the earlier fact pass.
      auto signature=scope->getType()->getTypeArray();
      if (signature.size()!=function.arg_size()+1)continue;
      auto nativeRecordParameter=[&](unsigned index,DIType *source) {
        unsigned id=proto ? btf_params(proto)[index].type : 0;
        auto *pointer=types.image.type(types.image.strip(id));
        auto *record=pointer && btf_is_ptr(pointer) ?
            types.image.type(types.image.strip(pointer->type)) : nullptr;
        bool native=record && btf_is_struct(record) && record->size &&
            !types.image.name(types.image.strip(pointer->type)).empty() &&
            (contract || uniqueRecord(types.image.strip(pointer->type)));
        if (!native || types.describes(id,source))return native;
        auto *outer=source;
        while (auto *derived=dyn_cast_or_null<DIDerivedType>(outer))
          outer=derived->getBaseType();
        auto *description=dyn_cast_or_null<DICompositeType>(outer);
        return description && !description->isForwardDecl() &&
            uniqueRecord(types.image.strip(pointer->type)) &&
            types.describesParameter(id,source);
      };
      memoryPointeeABI(function,nativeRecordParameter);
      scope=function.getSubprogram();signature=scope->getType()->getTypeArray();
      SmallVector<Metadata *,8> retained;
      DenseMap<DILocalVariable *,DILocalVariable *> replacements;
      for (DINode *node:scope->getRetainedNodes()) {
        auto *variable=dyn_cast<DILocalVariable>(node);
        unsigned index=variable ? variable->getArg() : 0;
        if (!index || index>function.arg_size() || variable->getScope()!=scope) {
          retained.push_back(node);continue;
        }
        auto *source=dyn_cast_or_null<DIType>(signature[index]);
        // A closed optional writer keeps the stock writable MEM_OR_NULL
        // prototype and the source NULL branch. No trust, ownership or LLVM
        // non-null fact is added; stock checks the actual call and stores.
        if(variable->getType()==source && variable->getAnnotations().empty() &&
            optionalRecordWriters.contains(function.getArg(index-1))) {
          retained.push_back(node);continue;
        }
        bool unobserved=variable->getType()==source &&
            unobservedPrimitivePointer(function,index-1,source);
        // Stock primitive/void untrusted arguments are fault-safe read-only
        // memory, with no native identity or trusted extent. Formal LLVM
        // attributes, closed integer-read graphs or address equality establish
        // this profile; const spelling alone does not. Keep observed addresses.
        bool readonlyMemory=variable->getType()==source &&
            variable->getAnnotations().empty() &&
            primitiveMemoryPointer(function,index-1,source) &&
            ((function.getArg(index-1)->onlyReadsMemory() &&
              (function.getArg(index-1)->hasNoCaptureAttr() ||
               noPointerEscape(*function.getArg(index-1)))) ||
             scalarMemoryReads(*function.getArg(index-1)) ||
             addressEquality(*function.getArg(index-1)));
        bool nativeRecord=variable->getType()==source &&
            nativeRecordParameter(index-1,source);
        bool writableScalar=variable->getType()==source && variable->getAnnotations().empty() &&
            primitiveMemoryPointer(function,index-1,source) &&
            scalarWriters.contains(function.getArg(index-1));
        // A closed scalar writer requires a writable complete object. Express
        // that ABI with the stock bounded-memory contract, not kernel pointer
        // identity. Every compiled caller must prove its extent, writability
        // and non-nullness. This is not an LLVM nonnull inference: executable
        // IR and null_pointer_is_valid remain unchanged. NULL-sensitive views,
        // escapes, pointer fields and original source tags are excluded.
        bool writableRecord=false;
        if (nativeRecord && proto) {
          auto *pointer=types.image.type(types.image.strip(btf_params(proto)[index-1].type, false));
          auto *record=pointer && btf_is_ptr(pointer) ?
              types.image.type(types.image.strip(pointer->type, false)) : nullptr;
          // Image BTF may omit source type tags. It cannot override the
          // original closed mutable-field proof or grant ownership writes.
          if (record && btf_is_struct(record) && sourceRecordWriters.contains(function.getArg(index-1)) &&
              ebpfos::boundedRecordWriter(*function.getArg(index-1), types.image, pointer->type)) {
            writableRecord=true;
          }
        }
        // Complete C scalar fields need a generic writable byte extent, not
        // native kernel type identity. Preserve the original source record
        // and instructions when the native graph is unavailable or differs.
        if(!writableRecord && variable->getType()==source && variable->getAnnotations().empty())
          writableRecord=sourceRecordWriters.contains(function.getArg(index-1));
        // Copy-only readers retain complete byte extents. Required readers
        // declare a non-null object at compiled calls; readers that observe
        // NULL keep nullable memory. Neither interface grants pointee authority.
        bool requiredReader=variable->getType()==source && variable->getAnnotations().empty() &&
            requiredReaders.contains(function.getArg(index-1));
        if(variable->getType()==source && variable->getAnnotations().empty() &&
            representationReaders.contains(function.getArg(index-1)) && !requiredReader) {
          retained.push_back(node);continue;
        }
        // LLVM nonnull is a producer contract, including the whole-image
        // all-callsite inference for private interfaces. Carry it to stock
        // generic memory arguments only when their source extent is complete.
        // This grants no native BTF identity, trust or extra accessible bytes.
        auto unqualified=[](DIType *type) {
          while (auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
            unsigned tag=derived->getTag();
            if (!ImageTypes::pointerTags(derived).empty())return static_cast<DIType *>(nullptr);
            if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
                tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
            type=derived->getBaseType();
          }
          return type;
        };
        auto *sourcePointer=dyn_cast_or_null<DIDerivedType>(unqualified(source));
        auto *extent=sourcePointer && sourcePointer->getTag()==dwarf::DW_TAG_pointer_type ?
            unqualified(sourcePointer->getBaseType()) : nullptr;
        bool nonnull=function.getArg(index-1)->hasNonNullAttr() &&
            function.getArg(index-1)->getType()->isPointerTy() &&
            function.getArg(index-1)->getType()->getPointerAddressSpace()==0 &&
            variable->getType()==source && sourcePointer &&
            sourcePointer->getSizeInBits()==module.getDataLayout().getPointerSizeInBits(0) &&
            extent && extent->getSizeInBits() && !(extent->getSizeInBits()%8) &&
            variable->getAnnotations().empty();
        if (auto *description=dyn_cast_or_null<DICompositeType>(extent))
          nonnull &= !description->isForwardDecl();
        // This is a checked requirement of the existing bounded-memory ABI,
        // not all-caller inference. A matching native record layout does not
        // remove a mandatory bounded-memory precondition. Keep every original
        // qualifier and leave stored-value type/lifetime checks independent.
        bool requiredMemory=!unobserved && !readonlyMemory &&
            variable->getType()==source && variable->getAnnotations().empty() &&
            sourcePointer && sourcePointer->getTag()==dwarf::DW_TAG_pointer_type &&
            sourcePointer->getSizeInBits()==module.getDataLayout().getPointerSizeInBits(0) &&
            extent && extent->getSizeInBits() && !(extent->getSizeInBits()%8) &&
            (!isa<DICompositeType>(extent) || !cast<DICompositeType>(extent)->isForwardDecl()) &&
            (ebpfos::requiresIncomingMemoryObject(*function.getArg(index-1),extent->getSizeInBits()/8) ||
             (function.getAttributes().getParamAttr(index-1,ebpfos::RequiredMemoryAttribute).isStringAttribute() &&
              function.getAttributes().getParamAttr(index-1,ebpfos::RequiredMemoryAttribute).getValueAsString()==
                  std::to_string(extent->getSizeInBits()/8)));
        if (!unobserved && !readonlyMemory && !nativeRecord && !nonnull && !writableScalar && !writableRecord && !requiredReader && !requiredMemory) {retained.push_back(node);continue;}
        SmallVector<Metadata *,4> annotations;
        bool existing=false;
        if (auto *array=dyn_cast_or_null<MDNode>(variable->getRawAnnotations()))
          for (const MDOperand &operand:array->operands()) {
            annotations.push_back(operand.get());
            auto *annotation=dyn_cast_or_null<MDNode>(operand.get());
            if (!annotation || annotation->getNumOperands()!=2)continue;
            auto *kind=dyn_cast<MDString>(annotation->getOperand(0));
            auto *value=dyn_cast<MDString>(annotation->getOperand(1));
            existing |= kind && value && kind->getString()=="btf_decl_tag" &&
                (unobserved || value->getString().starts_with("arg:"));
          }
        if (existing) {retained.push_back(node);continue;}
        // An unobserved pointer value can be replaced by NULL at direct
        // compiled calls. Erased pointees retain their source contract in
        // source.value-abi; primitive registers receive the zero-extent
        // contract needed for independent global verification. This eliminates dead
        // address computations without changing an observable source value.
        if (unobserved || !observesArgument(*function.getArg(index-1))) {
          for (User *user:function.users()) {
            auto *call=dyn_cast<CallBase>(user);
            if (!call || call->getCalledFunction()!=&function)continue;
            unsigned argument=index-1;
            if (call->paramHasAttr(argument,Attribute::NonNull) ||
                call->paramHasAttr(argument,Attribute::Dereferenceable) ||
                call->paramHasAttr(argument,Attribute::ByVal))continue;
            auto *value=ConstantPointerNull::get(cast<PointerType>(function.getArg(argument)->getType()));
            if (call->getArgOperand(argument)!=value) {
              call->setArgOperand(argument,value);++unused;
            }
          }
          if (!unobserved) {retained.push_back(node);continue;}
        }
        annotations.push_back(MDTuple::get(context,{
          MDString::get(context,"btf_decl_tag"),
          // Preparation may retain a writer profile after optimization removed
          // its stores. An erased, unused/read-only pointee has no writable
          // extent: use its actual access profile, preserving source.value-abi.
          MDString::get(context,requiredReader || requiredMemory || (!unobserved && !readonlyMemory && (writableRecord || writableScalar ||
              (!nativeRecord && nonnull))) ?
              "arg:nonnull" : "arg:untrusted")}));
        auto *replacement=DILocalVariable::get(context,scope,variable->getName(),
            variable->getFile(),variable->getLine(),source,index,variable->getFlags(),
            variable->getAlignInBits(),MDTuple::get(context,annotations));
        retained.push_back(replacement);replacements[variable]=replacement;++tagged;
      }
      if (replacements.empty())continue;
      scope->replaceRetainedNodes(MDTuple::get(context,retained));
      for (Instruction &instruction:instructions(function))
        if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction)) {
          auto found=replacements.find(value->getVariable());
          if (found!=replacements.end())value->setVariable(found->second);
        }
    }
    tagged += ebpfos::describeImageNonnullArguments(module,
        ebpfos::hasUntrustedNonnullArguments(types.image));
    tagged += ebpfos::describeClosedImageIntegerArguments(module);
    return tagged;
}
struct CallTypes : PassInfoMixin<CallTypes> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    unsigned indexedObjects=ebpfos::selectIndexedObjectArguments(module);
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if (!path)report_fatal_error("ebpfos-btf-call-types requires EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    unsigned differences=ebpfos::lowerSameObjectPointerDifferences(module);
    unsigned equalities=ebpfos::lowerFixedMemoryEquality(module);
    unsigned exchanges=ebpfos::lowerPointerExchangeValues(module);
    unsigned userAddresses=ebpfos::lowerUserAddressValues(module);
    unsigned unused=0,tagged=callParameters(module,types,unused);
    if (verifyModule(module,&errs()))report_fatal_error("invalid BTF call argument descriptions");
    outs()<<json::Value(json::Object{{"call_parameters",tagged},{"indexed_object_arguments",indexedObjects},{"unused_pointer_operands",unused},
        {"same_object_pointer_differences",differences},{"fixed_memory_equalities",equalities},
        {"pointer_exchanges",exchanges},{"user_address_copies",userAddresses}})<<'\n';
    return indexedObjects || tagged || unused || differences || equalities || exchanges || userAddresses ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};


static unsigned readonlyChains(Module &module) {
  if (!Triple(module.getTargetTriple()).isBPF() ||
      module.getDataLayout().getPointerSizeInBits(0)!=64)return 0;
  SmallPtrSet<LoadInst *,32> selected;
  const char *readImagePath=std::getenv("EBPFOS_TYPE_BTF");
  std::unique_ptr<ebpfos::BTF> readImage;
  if(readImagePath)readImage=std::make_unique<ebpfos::BTF>(readImagePath);
  component_link::PointerSourceDescriptions pointerSources(module);
  auto unqualified=[](DIType *type) {
    while (auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if (!derived->getAnnotations().empty())return static_cast<DIType *>(nullptr);
      unsigned tag=derived->getTag();
      if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  for (Function &function:module) {
    auto *scope=function.getSubprogram();
    if (function.isDeclaration() || !scope || !scope->getType())continue;
    auto signature=scope->getType()->getTypeArray();
    if (signature.size()!=function.arg_size()+1)continue;
    for (Argument &argument:function.args()) {
      if(argument.getType()->isIntegerTy()) {
        SmallVector<LoadInst *,8> reads;
        if(ebpfos::integerInputReads(argument,reads))selected.insert(reads.begin(),reads.end());
        continue;
      }
      if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace()!=0)continue;
      auto *source=dyn_cast_or_null<DIType>(signature[argument.getArgNo()+1]);
      auto *pointer=dyn_cast_or_null<DIDerivedType>(unqualified(source));
      if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
          !pointer->getAnnotations().empty())continue;
      if (pointer->getSizeInBits()!=64 || !ImageTypes::pointerTags(pointer).empty() ||
          !ebpfos::readonlySourcePointee(pointer->getBaseType()))continue;
      bool described=false,conflict=false;
      auto inspect=[&](DILocalVariable *variable) {
        if(variable->getScope()!=scope || variable->getArg()!=argument.getArgNo()+1)return;
        described=true;conflict|=variable->getType()!=source || !variable->getAnnotations().empty();
      };
      for (DINode *node:scope->getRetainedNodes())if(auto *v=dyn_cast<DILocalVariable>(node))inspect(v);
      for (Instruction &i:instructions(function)) {
        if(auto *v=dyn_cast<DbgVariableIntrinsic>(&i))inspect(v->getVariable());
        for(DPValue &v:i.getDbgValueRange())inspect(v.getVariable());
      }
      if (!described || conflict)continue;
      SmallVector<LoadInst *,8> reads;
      // Volatile loads and barriers suppress LLVM's readonly inference.
      // The complete address-use graph establishes this read-only contract
      // directly, without adding an LLVM attribute or dropping an effect.
      auto *record=dyn_cast_or_null<DICompositeType>(unqualified(pointer->getBaseType()));
      bool adjusted=record && record->getSizeInBits() && !(record->getSizeInBits()%8) &&
          ebpfos::readonlyViewOutsidePointee(argument,record->getSizeInBits()/8);
      // Fixed equality compares representations, including unowned address
      // slots, as numeric bytes. Keep a const source on the existing closed
      // untrusted-reader ABI: native BTF pointer fields must not turn those
      // numeric observations into capabilities. Writer inputs keep their
      // independently checked complete writable-memory contract.
      bool equalityView=false;
      for(Instruction &instruction:instructions(function)) {
        auto *load=dyn_cast<LoadInst>(&instruction);int64_t offset=0;
        equalityView |= load && load->getMetadata("ebpfos.memory.equality") &&
            GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,module.getDataLayout())==&argument;
      }
      // A NULL-preserving member view can produce scalar address bits even
      // without a pointer-valued load. Keep that calculation and check each
      // scalar read through the same independently verified memory ABI.
      // A complete scalar-only graph also consumes no native record identity.
      // Check each read through the existing ordinary reader ABI, including
      // fixed fields, unions, bitfields and indexed source arrays. Preserve
      // NULL tests, offsets, load widths and volatility; writes and escapes
      // remain outside the graph and keep their original pointer contract.
      bool scalarView=scalarMemoryReads(argument);
      if (ebpfos::chainReads(argument,function,reads,adjusted || equalityView || scalarView))
        selected.insert(reads.begin(),reads.end());
    }
    // A bounded writer can also read a pointer field whose complete use
    // graph is read-only. Keep the required input extent established before
    // outlining; no loaded address becomes writable or trusted. Include the
    // slot load itself so its result crosses the ordinary reader ABI as bits.
    for (Instruction &instruction:instructions(function)) {
      auto *load=dyn_cast<LoadInst>(&instruction);
      if(!load || !load->getType()->isPointerTy() || load->isAtomic() ||
          load->getType()->getPointerAddressSpace())continue;
      int64_t offset=0;
      auto *argument=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(
          load->getPointerOperand(),offset,module.getDataLayout()));
      if(!argument || (offset<0 && !function.hasLocalLinkage() && !function.getAttributes().hasParamAttr(
          argument->getArgNo(),"ebpfos.container.contract")))continue;
      if(function.getAttributes().hasParamAttr(argument->getArgNo(),"ebpfos.typed.object"))continue;
      auto contract=function.getAttributes().getParamAttr(
          argument->getArgNo(),"ebpfos.record.writer.extent");
      auto *record=ebpfos::writableSourceRecordType(*argument,
          ebpfos::scalarArgumentSource(*argument));
      bool slot=record && contract.isStringAttribute() &&
          contract.getValueAsString()==std::to_string(record->getSizeInBits()/8) &&
          ebpfos::pointerSourceSpan(record,offset,8,8);
      if(!slot) {
        auto source=ebpfos::scalarArgumentSource(*argument);
        auto view=ebpfos::sourceEnclosingWriterView(*argument,source);
        auto contract=function.getAttributes().getParamAttr(
            argument->getArgNo(),"ebpfos.enclosing.writer.extent");
        slot=view && contract.isStringAttribute() &&
            contract.getValueAsString()==std::to_string(view->extent()) &&
            uint64_t(offset)<view->extent() && 8<=view->extent()-uint64_t(offset) &&
            ebpfos::pointerSourceSpan(view->record,offset+view->memberOffset,8,8);
      }
      if(!slot && (function.hasLocalLinkage() || function.getAttributes().hasParamAttr(argument->getArgNo(),"ebpfos.container.contract"))) {
        auto view=ebpfos::containerArgument(*argument);
        int64_t within=0;
        slot=view && !__builtin_add_overflow(offset,int64_t(view->offset),&within) &&
            within>=0 && ebpfos::pointerSourceSpan(view->record,uint64_t(within),8,8);
      }
      if(!slot)continue;
      SmallVector<LoadInst *,8> reads;
      if(ebpfos::chainReads(*load,function,reads)) {
        selected.insert(load);selected.insert(reads.begin(),reads.end());
      }
    }
    // A declared unowned pointer slot can have a closed read-only consumer
    // even when the parent also has unrelated writes or output observations.
    // Keep the original slot load and its incoming storage obligations. Only
    // its complete read slice uses the existing independently checked reader;
    // no loaded representation becomes a trusted or writable pointer.
    auto ordinarySlot=[&](LoadInst &load) {
      if(load.isAtomic() || !load.getType()->isPointerTy() ||
          load.getType()->getPointerAddressSpace())return false;
      auto *pointer=dyn_cast_or_null<DIDerivedType>(unqualified(pointerSources.loadedPointer(load)));
      return pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
          pointer->getSizeInBits()==64 && !pointer->getDWARFAddressSpace() &&
          pointer->getAnnotations().empty() && ImageTypes::pointerTags(pointer).empty() &&
          (ebpfos::readonlySourcePointee(pointer->getBaseType()) ||
           (isa_and_nonnull<DISubroutineType>(unqualified(pointer->getBaseType())) &&
            ebpfos::numericPointerRead(load)));
    };
    for(Instruction &instruction:instructions(function)) {
      auto *load=dyn_cast<LoadInst>(&instruction);
      if(!load || !ordinarySlot(*load))continue;
      // Keep the original pointer field load and its checked capability.
      // Fixed scalar observations may use a different record view; other
      // read slices still require their complete read-only consumer graph.
      auto *sourcePointer=cast<DIDerivedType>(unqualified(pointerSources.loadedPointer(*load)));
      auto *sourceRecord=dyn_cast_or_null<DICompositeType>(unqualified(sourcePointer->getBaseType()));
      if(sourceRecord && sourceRecord->getTag()==dwarf::DW_TAG_structure_type &&
          !sourceRecord->isForwardDecl() && sourceRecord->getSizeInBits() &&
          !(sourceRecord->getSizeInBits()%8)) {
        // A parent with a bounded-memory contract, or no native BTF record,
        // exposes pointer slots as address bits, not pointer capabilities.
        // Check individual scalar observations through the existing reader;
        // keep the slot load, writers and escaping/native consumers unchanged.
        auto *parent=dyn_cast<Argument>(getUnderlyingObject(load->getPointerOperand()));
        auto *parentPointer=parent ? dyn_cast_or_null<DIDerivedType>(
            unqualified(ebpfos::scalarArgumentSource(*parent))) : nullptr;
        auto *parentRecord=parentPointer && parentPointer->getTag()==dwarf::DW_TAG_pointer_type ?
            dyn_cast_or_null<DICompositeType>(unqualified(parentPointer->getBaseType())) : nullptr;
        bool addressBits=readImage && parent && parentRecord &&
            !parentRecord->isForwardDecl() && parentRecord->getAnnotations().empty() && !parentRecord->getName().empty() &&
            parentRecord->getTag()==dwarf::DW_TAG_structure_type &&
            parentRecord->getSizeInBits() && !(parentRecord->getSizeInBits()%8) &&
            !function.getAttributes().hasParamAttr(parent->getArgNo(),"ebpfos.typed.object") &&
            (readImage->find(BTF_KIND_STRUCT,parentRecord->getName()).empty() ||
             (function.getAttributes().getParamAttr(parent->getArgNo(),ebpfos::RequiredMemoryAttribute).isStringAttribute() &&
              function.getAttributes().getParamAttr(parent->getArgNo(),ebpfos::RequiredMemoryAttribute).getValueAsString()==
                  std::to_string(parentRecord->getSizeInBits()/8)));
        // A source record view may also escape to a native consumer. Keep
        // that pointer, its stores/calls and all their checked obligations.
        // Fixed scalar observations use the ordinary untrusted reader,
        // independently of the pointer's other consumers. No capability follows.
        for(Instruction &use:instructions(function)) {
          auto *read=dyn_cast<LoadInst>(&use);
          if(!read || read->isAtomic())continue;
          bool pointerBits=addressBits && read->getType()->isPointerTy() &&
              ordinarySlot(*read);
          if(!pointerBits && (!read->getType()->isIntegerTy() ||
              (read->getType()->getIntegerBitWidth()!=8 &&
               read->getType()->getIntegerBitWidth()!=16 &&
               read->getType()->getIntegerBitWidth()!=32 &&
               read->getType()->getIntegerBitWidth()!=64)))continue;
          int64_t offset=0;
          if(GetPointerBaseWithConstantOffset(read->getPointerOperand(),offset,
              module.getDataLayout())!=load)continue;
          uint64_t bytes=sourceRecord->getSizeInBits()/8;
          // A pointer representation read through bounded memory also
          // returns ordinary address bits. Its source qualifiers must permit
          // that observation; neither stores nor native consumers acquire a
          // capability from the integer result of the checked reader.
          uint64_t width=pointerBits ? 8 : read->getType()->getIntegerBitWidth()/8;
          if(offset<0 || uint64_t(offset)>bytes || width>bytes-uint64_t(offset) ||
              addressBits)
            selected.insert(read);
        }
      }
      auto *root=dyn_cast<Argument>(getUnderlyingObject(load->getPointerOperand()));
      if(root && function.getAttributes().hasParamAttr(root->getArgNo(),"ebpfos.typed.object")) {
        auto *pointer=cast<DIDerivedType>(unqualified(pointerSources.loadedPointer(*load)));
        auto *record=dyn_cast_or_null<DICompositeType>(unqualified(pointer->getBaseType()));
        // Keep ordinary in-record typed reads direct. Only a source member
        // view outside its nominal record extent needs this read-only ABI.
        // Pointer cells/unknown extents do not become enclosing allocations.
        if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->isForwardDecl() ||
            !record->getSizeInBits() || record->getSizeInBits()%8 ||
            !ebpfos::readonlyViewOutsidePointee(*load,function,record->getSizeInBits()/8))continue;
      }
      SmallVector<LoadInst *,8> reads;
      if(!ebpfos::chainReads(*load,function,reads) ||
          !all_of(reads,[&](LoadInst *read) {
            return !read->getType()->isPointerTy() ?
                !(read->getType()->isIntegerTy(64) && ebpfos::integerAddressUse(*read)) :
                ordinarySlot(*read);
          }))continue;
      selected.insert(reads.begin(),reads.end());
    }
    // Indexed numeric global storage needs no pointee capability. Keep its
    // original GEP and check only the scalar read through the ordinary ABI.
    for (Instruction &instruction:instructions(function))
      if(auto *load=dyn_cast<LoadInst>(&instruction);load &&
          ebpfos::indexedGlobalScalarRead(*load))selected.insert(load);
    // Integer fields can decode a read address while their other scalar uses
    // remain outside a read graph. Keep the field load and all its numeric
    // consumers; check only the complete decoded pointer-use graph.
    for (Instruction &instruction:instructions(function)) {
      auto *pointer=dyn_cast<IntToPtrInst>(&instruction);
      if(!pointer || !ebpfos::loadedWordReadAddress(*pointer))continue;
      SmallVector<LoadInst *,8> reads;
      if(ebpfos::chainReads(*pointer,function,reads,true))selected.insert(reads.begin(),reads.end());
    }
    // An ordinary compiled global can also return address bits. Its retained
    // source result carries no pointee capability: outline every load in the
    // complete closed use graph just as for a loaded pointer field. Keep the
    // call, its effects, all decoding operations and every source store.
    for (Instruction &instruction:instructions(function)) {
      auto *call=dyn_cast<CallInst>(&instruction);
      if(!call || !ebpfos::loadedReadAddress(*call))continue;
      SmallVector<LoadInst *,8> reads;
      if(ebpfos::chainReads(*call,function,reads,true))selected.insert(reads.begin(),reads.end());
    }
    // A pointer or integral address cell in mapped source globals supplies bits, not
    // authority for the object it points at. Keep that cell load unchanged;
    // outline only the closed read graph reached through its loaded value.
    for (Instruction &instruction:instructions(function)) {
      auto *load=dyn_cast<LoadInst>(&instruction);
      if (!load || load->isAtomic())continue;
      bool pointerCell=load->getType()->isPointerTy() &&
          !load->getType()->getPointerAddressSpace();
      bool integerCell=load->getType()->isIntegerTy(64) && ebpfos::integerAddressUse(*load);
      if(!pointerCell && !integerCell)continue;
      if (!ebpfos::globalReadAddressCell(*load)) {
        auto *global=dyn_cast<GlobalVariable>(load->getPointerOperand()->stripPointerCasts());
        if (!global || !global->hasInitializer() || global->getValueType()!=load->getType() ||
            global->getAddressSpace()!=0)continue;
        SmallVector<DIGlobalVariableExpression *,2> descriptions;
        global->getDebugInfo(descriptions);
        if (descriptions.empty())continue;
        bool described=true;
        for (auto *description:descriptions) {
          auto *source=unqualified(description->getVariable()->getType());
          if(integerCell) {
            // Only complete unannotated integer words describe this address
            // representation. Keep the cell load, casts and source arithmetic;
            // the closed use graph checks every reconstructed-address read.
            auto *word=dyn_cast_or_null<DIBasicType>(source);
            described &= word && word->getSizeInBits()==64 &&
                (word->getEncoding()==dwarf::DW_ATE_signed ||
                 word->getEncoding()==dwarf::DW_ATE_unsigned);
            continue;
          }
          auto *pointer=dyn_cast_or_null<DIDerivedType>(
              source);
          described &= pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
              pointer->getSizeInBits()==64 && pointer->getAnnotations().empty() &&
              ImageTypes::pointerTags(pointer).empty();
          if (pointer && pointer->getBaseType()) {
            auto *pointee=unqualified(pointer->getBaseType());
            auto *record=dyn_cast_or_null<DICompositeType>(pointee);
            described &= pointee && (!record || record->getAnnotations().empty());
          }
        }
        if (!described)continue;
      }
      SmallVector<LoadInst *,8> reads;
      if (ebpfos::chainReads(*load,function,reads))selected.insert(reads.begin(),reads.end());
    }
  }
  return ebpfos::outlineReadLoads(module,selected);
}
// Infer source-required native object inputs while their establishing accesses
// are still visible. This adds checked caller obligations, never pointer facts.
struct NativeObjectArguments : PassInfoMixin<NativeObjectArguments> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    unsigned restored=ebpfos::native_set::restoreNativeCallWitnesses(module);
    // Expose checked address-bit exchanges before inferring nominal object
    // roles. Preserve their mandatory source accesses before those roles
    // and later packet guards obscure the ordinary source descriptions.
    unsigned exchanges=ebpfos::lowerPointerExchangeValues(module);
    unsigned required=exchanges ? ebpfos::retainRequiredMemoryArguments(module) : 0;
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("native object arguments require EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    // Nominal read descriptions can expose a native consumer's stronger
    // requirement. Settle both analyses before outlining or callback capture
    // hides the caller's original uses. Each change only adds a caller
    // obligation; the ordinary verifier still checks every actual argument.
    unsigned count=0,changed;
    do {
      DIBuilder debug(module,true);
      auto *file=debug.createFile("matching-image-object-arguments","/");
      DebugTypes descriptions(types,debug,file,true);
      changed=ebpfos::native_set::describeForwardedTrustedArguments(module,types,
          [&](unsigned id)->DIType * {
            auto *type=descriptions.get(id);
            return descriptions.supported ? type : nullptr;
          });
      debug.finalize();
      changed+=component_link::lowerRecordRepresentationReaders(module);
      changed+=typedObjectParameters(module,types);
      changed+=component_link::lowerScalarObjectWriters(module);
      count+=changed;
    } while(changed);
    if(verifyModule(module,&errs()))report_fatal_error("invalid native object arguments");
    outs()<<json::Value(json::Object{{"native_object_arguments",count},{"restored_native_calls",restored},
        {"required_memory_arguments",required},{"pointer_exchanges",exchanges}})<<'\n';
    // Nullable forwarding may also preserve a pointer selection as control
    // flow without adding an argument description.
    return PreservedAnalyses::none();
  }
};
// The same allocation/consumer rule is independently replayable on retained
// lowered units; normal type recovery invokes it for every source module.
struct BoundObjectConsumers : PassInfoMixin<BoundObjectConsumers> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("bound object consumers require matching-image BTF");
    ImageTypes types(path,module.getDataLayout());
    unsigned count=ebpfos::native_set::forwardBoundObjectConsumers(module,types,path);
    if(verifyModule(module,&errs()))report_fatal_error("invalid bound object consumer");
    outs()<<json::Value(json::Object{{"bound_object_consumers",count}})<<'\n';
    return count ? PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
struct ReadChains : PassInfoMixin<ReadChains> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    ebpfos::markRecordWriterContracts(module);
    unsigned count=readonlyChains(module);
    if(verifyModule(module,&errs()))report_fatal_error("invalid read-chain lowering");
    outs()<<json::Value(json::Object{{"read_chain_loads",count}})<<'\n';
    return count ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

// Reconcile incoming requirements after native/provider binding on retained
// units too. The same source/layout classifier checks each caller; it never
// promotes a loaded pointer. Nullable selections retain their source arms.
struct PublicationArguments : PassInfoMixin<PublicationArguments> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("publication arguments require EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    DIBuilder debug(module,true);
    auto *file=debug.createFile("matching-image-publication-arguments","/");
    DebugTypes descriptions(types,debug,file,true);
    unsigned forwarded=ebpfos::native_set::describeForwardedTrustedArguments(module,types,
        [&](unsigned id)->DIType * {
          auto *type=descriptions.get(id);
          return descriptions.supported ? type : nullptr;
        });
    debug.finalize();
    unsigned count=component_link::lowerRecordRepresentationReaders(module);
    count+=typedObjectParameters(module,types,true);
    count+=component_link::lowerScalarObjectWriters(module);
    if(verifyModule(module,&errs()))report_fatal_error("invalid publication arguments");
    outs()<<json::Value(json::Object{{"publication_arguments",count},
        {"forwarded_arguments",forwarded}})<<'\n';
    return PreservedAnalyses::none();
  }
};

struct ScalarObjectWriters : PassInfoMixin<ScalarObjectWriters> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    unsigned readers=component_link::lowerRecordRepresentationReaders(module);
    unsigned count=component_link::lowerScalarObjectWriters(module);
    outs()<<json::Value(json::Object{{"scalar_object_writers",count},{"record_representation_readers",readers}})<<'\n';
    return count ? PreservedAnalyses::none():PreservedAnalyses::all();
  }
};

}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-btf-types",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
        if (name=="ebpfos-closed-image-nonnull")passes.addPass(ClosedImageNonnull());
        else if (name=="ebpfos-native-set")passes.addPass(NativeSet());
        else if (name=="ebpfos-native-preparation")passes.addPass(NativeSet(true));
        else if (name=="ebpfos-native-preparation-reconcile")passes.addPass(NativeSet(true,false));
        else if (name=="ebpfos-native-reconcile")passes.addPass(NativeSet(false,false));
        else if (name=="ebpfos-native-global-declarations")passes.addPass(NativeGlobalDeclarations());
        else if (name=="ebpfos-native-global-reads")passes.addPass(NativeGlobalReads());
        else if (name=="ebpfos-btf-types")passes.addPass(TypeRecovery());
        else if (name=="ebpfos-btf-object-types")passes.addPass(TypeRecovery(true));
        else if (name=="ebpfos-btf-call-types")passes.addPass(CallTypes());
        else if (name=="ebpfos-btf-native-object-arguments")passes.addPass(NativeObjectArguments());
        else if (name=="ebpfos-scalar-object-writers")passes.addPass(ScalarObjectWriters());
        else if (name=="ebpfos-btf-publication-arguments")passes.addPass(PublicationArguments());
        else if (name=="ebpfos-btf-bound-object-consumers")passes.addPass(BoundObjectConsumers());
        else if (name=="ebpfos-btf-read-chains")passes.addPass(ReadChains());
        else return false;
        return true;
      });}};
}
