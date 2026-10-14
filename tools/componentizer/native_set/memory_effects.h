// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../indirect_calls/asm_memory_effects.h"
#include "../idioms/native_memory_effects.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SourceMgr.h"
#include <functional>

namespace ebpfos::native_set {
// This is used only while proving an entire original body read-only, never
// to recover addresses after changing a segment base. In particular it must
// not refine per-CPU spans in the general inline-assembly effect analysis.
inline bool originalSegmentStateOnly(llvm::CallBase &call) {
  using namespace llvm;
  auto source=ebpfos::assemblyMemoryEffectsSource(call);
  if(!source)return false;
  auto assembled=asm_lifter::assembleTemplate((Twine(".text\n")+*source+"\n").str());
  if(!assembled){consumeError(assembled.takeError());return false;}
  asm_lifter::ObjectDecoder decoder;bool found=false;
  for(auto section:assembled->getBinary()->sections()) {
    if(section.relocation_begin()!=section.relocation_end())return false;
    auto flags=object::ELFSectionRef(section).getFlags();
    if(!section.getSize() || !(flags&ELF::SHF_ALLOC))continue;
    auto name=section.getName();
    if(!name){consumeError(name.takeError());return false;}
    if(*name!=".text" || !(flags&ELF::SHF_EXECINSTR) || (flags&ELF::SHF_WRITE))return false;
    auto contents=section.getContents();
    if(!contents){consumeError(contents.takeError());return false;}
    auto bytes=arrayRefFromStringRef(*contents);
    for(uint64_t offset=0;offset<bytes.size();) {
      MCInst instruction;uint64_t size=0;
      if(!decoder.decode(bytes.drop_front(offset),offset,instruction,size) ||
         size>bytes.size()-offset || instruction.getFlags())return false;
      auto opcode=decoder.opcodes->getName(instruction.getOpcode());bool state=opcode=="SWAPGS";
      for(StringRef operation:{"RDFSBASE","RDGSBASE","WRFSBASE","WRGSBASE"})
        state |= opcode==operation || opcode==(operation+"64").str();
      if(!state || !llvm::all_of(instruction,[](auto &operand){return operand.isReg();}))return false;
      found=true;offset+=size;
    }
  }
  return found;
}
// Preserve the original source body's absence of callback-storage writes
// before native import removes that body and its LLVM optimization attributes.
// A successful result states whether reads remain opaque. It is not an LLVM
// memory attribute, call contract, pointer authority or assembly lowering.
inline std::optional<bool> originalAddressableMemoryReads(llvm::Function &body) {
  using namespace llvm;
  if(body.isDeclaration() || body.isMaterializable() || !body.hasExactDefinition() ||
     body.getMetadata("ebpfos.binding"))return std::nullopt;
  bool reads=false;
  for(Instruction &instruction:instructions(body)) {
    if(isa<DbgInfoIntrinsic>(instruction))continue;
    if(auto *call=dyn_cast<CallBase>(&instruction)) {
      if(call->hasOperandBundles())return std::nullopt;
      if(call->isInlineAsm()) {
        for(auto &constraint:cast<InlineAsm>(call->getCalledOperand())->ParseConstraints())
          if(constraint.isIndirect && constraint.Type==InlineAsm::isOutput)return std::nullopt;
        auto effects=ebpfos::assemblyMemoryEffects(*call);
        if(!effects && originalSegmentStateOnly(*call)) {reads=true;continue;}
        if(!effects || effects->writes || effects->unknownWrites ||
           effects->requiresNoRedZone)return std::nullopt;
        reads |= effects->reads || effects->unknownReads;
      } else {
        auto memory=call->getMemoryEffects();
        auto addressable=memory.getModRef(IRMemLocation::ArgMem) |
                         memory.getModRef(IRMemLocation::Other);
        if(isModSet(addressable))return std::nullopt;
        // Inaccessible compiler/CPU state is not a source write, but keep
        // its observer obligation instead of granting value encoding.
        reads |= isRefSet(addressable) ||
                 memory.getModRef(IRMemLocation::InaccessibleMem)!=ModRefInfo::NoModRef;
      }
    } else if(isa<LoadInst>(instruction) || isa<FenceInst>(instruction)) {
      // LLVM's volatile/atomic ordering effects can include a conservative
      // write marker. These instructions still store no source value.
      reads=true;
    } else {
      if(instruction.mayWriteToMemory())return std::nullopt;
      reads |= instruction.mayReadFromMemory();
    }
  }
  return reads;
}
// Retained bodies describe the actual imported native operation. This proof
// is used only by callback-storage analysis; it changes no LLVM attributes.
class NativeMemoryEffects {
  llvm::LLVMContext context;
  std::unique_ptr<llvm::Module> provider;
  static bool sameType(llvm::Type *left, llvm::Type *right) {
    if(left->isVoidTy())return right->isVoidTy();
    if(left->isIntegerTy())return right->isIntegerTy(left->getIntegerBitWidth());
    if(left->isPointerTy())return right->isPointerTy() &&
        left->getPointerAddressSpace()==right->getPointerAddressSpace();
    return false;
  }
public:
  explicit NativeMemoryEffects(const char *image) {
    llvm::SmallString<256> path(image);llvm::sys::path::remove_filename(path);
    llvm::sys::path::append(path,"kernel","ebpfos","native_inline.o");
    if(!llvm::sys::fs::exists(path))return;
    llvm::SMDiagnostic diagnostic;
    provider=llvm::parseIRFile(path,diagnostic,context);
    if(provider && (llvm::Triple(provider->getTargetTriple()).getArch()!=llvm::Triple::x86_64 ||
        !provider->getModuleInlineAsm().empty()))provider.reset();
  }
  bool addressableMemoryFree(llvm::StringRef name,llvm::FunctionType *signature) {
    using namespace llvm;
    auto *body=provider ? provider->getFunction(name) : nullptr;
    if(!body || body->isDeclaration() || body->isVarArg() || signature->isVarArg() ||
        body->arg_size()!=signature->getNumParams() ||
        !sameType(body->getReturnType(),signature->getReturnType()))return false;
    for(Argument &argument:body->args())
      if(!sameType(argument.getType(),signature->getParamType(argument.getArgNo())))return false;
    for(Instruction &instruction:instructions(body)) {
      if(isa<DbgInfoIntrinsic>(instruction))continue;
      if(auto *call=dyn_cast<CallBase>(&instruction)) {
        if(!call->isInlineAsm())return false;
        auto effects=ebpfos::assemblyMemoryEffects(*call);
        if(!effects || effects->reads || effects->writes || effects->unknownReads ||
            effects->unknownWrites || effects->requiresNoRedZone || !effects->accesses.empty())return false;
      } else if(instruction.mayReadOrWriteMemory())return false;
    }
    return true;
  }
  // Reads need not be empty to prove the absence of writes. In particular,
  // translation-state instructions retain opaque reads, which must continue
  // to prevent callback-value encoding. This fact changes no LLVM attributes.
  bool addressableMemoryReadOnly(llvm::StringRef name,llvm::FunctionType *signature) {
    using namespace llvm;
    auto *body=provider ? provider->getFunction(name) : nullptr;
    if(!body || body->isDeclaration() || body->isVarArg() || signature->isVarArg() ||
       body->arg_size()!=signature->getNumParams() ||
       !sameType(body->getReturnType(),signature->getReturnType()))return false;
    for(Argument &argument:body->args())
      if(!sameType(argument.getType(),signature->getParamType(argument.getArgNo())))return false;
    for(Instruction &instruction:instructions(body)) {
      if(isa<DbgInfoIntrinsic>(instruction))continue;
      if(auto *call=dyn_cast<CallBase>(&instruction)) {
        if(!call->isInlineAsm())return false;
        // Indirect outputs may require a backend spill independently of the
        // decoded stream. No absent machine store certifies those outputs.
        for(auto &constraint:cast<InlineAsm>(call->getCalledOperand())->ParseConstraints())
          if(constraint.isIndirect && constraint.Type==InlineAsm::isOutput)return false;
        auto effects=ebpfos::assemblyMemoryEffects(*call);
        if(!effects || effects->writes || effects->unknownWrites ||
           effects->requiresNoRedZone)return false;
      } else if(isa<LoadInst>(instruction) || isa<FenceInst>(instruction)) {
        // Volatile/atomic reads and fences retain conservative LLVM ordering
        // effects. They do not store a source value; reads stay opaque below.
        continue;
      } else if(instruction.mayWriteToMemory())return false;
    }
    return true;
  }
  std::optional<std::vector<ebpfos::NativeScalarAccess>> scalarMemory(
      llvm::StringRef name,llvm::FunctionType *signature) {
    using namespace llvm;
    auto *body=provider ? provider->getFunction(name) : nullptr;
    if(!body || body->isDeclaration() || body->isVarArg() || signature->isVarArg() ||
       body->arg_size()!=signature->getNumParams() ||
       !sameType(body->getReturnType(),signature->getReturnType()))return std::nullopt;
    for(Argument &argument:body->args())
      if(!sameType(argument.getType(),signature->getParamType(argument.getArgNo())))return std::nullopt;
    // This summary also permits fixed private caller slots to retain their
    // nonescaping data classification. Check complete pointer uses, including
    // unused projections, rather than relying on a nocapture attribute.
    for(Argument &argument:body->args())if(argument.getType()->isPointerTy()) {
      SmallVector<Value *,8> pending{&argument};SmallPtrSet<Value *,16> seen;
      while(!pending.empty()) {
        auto *pointer=pending.pop_back_val();if(!seen.insert(pointer).second)continue;
        for(User *user:pointer->users()) {
          if(isa<DbgInfoIntrinsic>(user))continue;
          if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
            APInt offset(64,0);
            if(gep->getPointerOperand()!=pointer || gep->getPointerAddressSpace() ||
               !gep->accumulateConstantOffset(provider->getDataLayout(),offset))return std::nullopt;
            pending.push_back(gep);continue;
          }
          if(auto *load=dyn_cast<LoadInst>(user);load && load->getPointerOperand()==pointer)continue;
          if(auto *store=dyn_cast<StoreInst>(user);store && store->getPointerOperand()==pointer &&
             store->getValueOperand()!=pointer)continue;
          return std::nullopt;
        }
      }
    }
    auto &layout=provider->getDataLayout();
    std::vector<ebpfos::NativeScalarAccess> result;
    SmallPtrSet<Value *,16> loads;
    SmallVector<Value *,8> stored;
    for(Instruction &instruction:instructions(body)) {
      if(isa<DbgInfoIntrinsic>(instruction))continue;
      Value *address=nullptr;Type *type=nullptr;bool reads=false,writes=false;
      if(auto *load=dyn_cast<LoadInst>(&instruction)) {
        if(load->isAtomic())return std::nullopt;
        address=load->getPointerOperand();type=load->getType();reads=true;
      } else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
        if(store->isAtomic())return std::nullopt;
        address=store->getPointerOperand();type=store->getValueOperand()->getType();writes=true;
      } else if(auto *call=dyn_cast<CallBase>(&instruction)) {
        if(!call->isInlineAsm())return std::nullopt;
        auto effects=ebpfos::assemblyMemoryEffects(*call);
        if(!effects || effects->reads || effects->writes || effects->unknownReads ||
           effects->unknownWrites || effects->requiresNoRedZone || !effects->accesses.empty())return std::nullopt;
      } else if(instruction.mayReadOrWriteMemory())return std::nullopt;
      if(!address)continue;
      if(!type->isIntegerTy() || (type->getIntegerBitWidth()!=8 && type->getIntegerBitWidth()!=16 &&
          type->getIntegerBitWidth()!=32 && type->getIntegerBitWidth()!=64) ||
         !address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace() ||
         layout.getIndexTypeSizeInBits(address->getType())!=64)return std::nullopt;
      int64_t offset=0;
      auto *argument=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(address,offset,layout));
      if(!argument || argument->getParent()!=body)return std::nullopt;
      result.push_back({argument->getArgNo(),offset,type->getIntegerBitWidth()/8,reads,writes});
      if(reads)loads.insert(&instruction);
      if(writes)stored.push_back(cast<StoreInst>(instruction).getValueOperand());
    }
    // Integer storage must not hide a source function or pointer address.
    // CPU register results and ordinary scalar computation remain scalar;
    // pointer casts, symbols, undef and unavailable producers stay opaque.
    SmallPtrSet<Value *,32> seen;
    std::function<bool(Value *)> scalar=[&](Value *value) {
      if(!value->getType()->isIntegerTy() || value->getType()->getIntegerBitWidth()>64)return false;
      if(isa<ConstantInt>(value) || isa<Argument>(value) || loads.count(value))return true;
      if(!seen.insert(value).second)return true;
      if(auto *call=dyn_cast<CallBase>(value))return call->isInlineAsm();
      if(auto *extract=dyn_cast<ExtractValueInst>(value)) {
        auto *call=dyn_cast<CallBase>(extract->getAggregateOperand());
        return call && call->isInlineAsm();
      }
      auto *instruction=dyn_cast<Instruction>(value);
      if(!instruction || (!isa<BinaryOperator>(instruction) && !isa<ICmpInst>(instruction) &&
          !isa<SelectInst>(instruction) && !isa<PHINode>(instruction) &&
          !isa<FreezeInst>(instruction) && !isa<CastInst>(instruction)))return false;
      for(auto &operand:instruction->operands())if(!scalar(operand))return false;
      return true;
    };
    for(auto *value:stored)if(!scalar(value))return std::nullopt;
    if(result.empty())return std::nullopt;
    return result;
  }
};
} // namespace ebpfos::native_set
