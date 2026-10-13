// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "writable_scalar_arguments.h"
#include "user_address_values.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Analysis/LoopInfo.h"
#include <tuple>
#include <set>

namespace ebpfos {
inline bool hasBufferSizeArguments(const BTF &image) {
  auto ids=image.find(BTF_KIND_STRUCT,"bpf_subprog_arg_info");
  if(ids.empty())return false;
  // Multiple retained verifier layouts need not be one nominal object.
  // This is only a capability query: require the same feature in every
  // candidate, without selecting or equating their BTF identities.
  for(unsigned id:ids) {
    auto *record=image.type(id);bool size=false,address=false;
    for(unsigned i=0;i<btf_vlen(record);++i) {
      llvm::StringRef name=btf__name_by_offset(image.data,btf_members(record)[i].name_off);
      size|=name=="mem_size_reg";address|=name=="user_address";
    }
    if(!size || !address)return false;
  }
  return true;
}

// Read the source ABI tags without the typed DINodeArray iterator: annotation
// tuples contain strings, not DINodes. Contradictory size/address roles refuse.
inline llvm::DenseMap<unsigned,unsigned> bufferSizeArguments(llvm::Function &function) {
  using namespace llvm;
  DenseMap<unsigned,unsigned> sizes;SmallPtrSet<DILocalVariable *,16> seen;
  std::set<unsigned> addresses,conflicts;
  auto *scope=function.getSubprogram();if (!scope)return sizes;
  auto inspect=[&](DILocalVariable *variable) {
    if (variable->getScope()!=scope || !variable->getArg() || !seen.insert(variable).second)return;
    auto *annotations=variable->getAnnotations().get();if (!annotations)return;
    unsigned argument=variable->getArg()-1;
    for (const MDOperand &operand:annotations->operands()) {
      auto *node=dyn_cast_or_null<MDNode>(operand.get());
      if (!node || node->getNumOperands()!=2)continue;
      auto *kind=dyn_cast<MDString>(node->getOperand(0));
      auto *value=dyn_cast<MDString>(node->getOperand(1));
      if (!kind || kind->getString()!="btf_decl_tag" || !value)continue;
      StringRef tag=value->getString();unsigned count;
      if (tag=="arg:address")addresses.insert(argument);
      if (tag.consume_front("arg:sz:") && !tag.getAsInteger(10,count)) {
        if (sizes.count(argument) && sizes[argument]!=count)conflicts.insert(argument);
        sizes[argument]=count;
      }
    }
  };
  for (DINode *node:scope->getRetainedNodes())if (auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
  for (Instruction &instruction:instructions(function)) {
    if (auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(debug->getVariable());
    for (DPValue &debug:instruction.getDbgValueRange())inspect(debug.getVariable());
  }
  for (unsigned argument:addresses)sizes.erase(argument);
  for (unsigned argument:conflicts)sizes.erase(argument);
  return sizes;
}

// Describe a byte-copy ABI, not an allocation or an assumed source bound.
// Global call checking must prove each actual span. The independent body can
// forward unchanged pairs to checked operations; direct accesses gain no
// dynamic bound. User addresses are values, never kernel buffers.
inline bool bufferArgumentDependency(llvm::Value *value, llvm::Argument &argument) {
  using namespace llvm;
  SmallVector<Value *,16> pending{value};SmallPtrSet<Value *,32> seen;
  while(!pending.empty()) {
    auto *next=pending.pop_back_val();if(next==&argument)return true;
    if(!seen.insert(next).second)continue;
    auto *instruction=dyn_cast<Instruction>(next);
    if(!instruction || isa<LoadInst>(instruction) || isa<CallBase>(instruction))continue;
    for(Value *operand:instruction->operand_values())pending.push_back(operand);
  }
  return false;
}
inline bool byteBufferSource(llvm::DIType *type, bool &readonly, bool &user) {
  using namespace llvm;
  auto unwrap=[&](DIType *value,bool pointee) {
    SmallPtrSet<DIType *,8> seen;
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(value)) {
      if(!seen.insert(value).second || !derived->getAnnotations().empty())break;
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      if(pointee && tag==dwarf::DW_TAG_const_type)readonly=true;
      value=derived->getBaseType();
    }
    return value;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(unwrap(type,false));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      pointer->getSizeInBits()!=64 || pointer->getDWARFAddressSpace())return false;
  user=userAddressType(type)!=nullptr;
  if(!user && !pointer->getAnnotations().empty())return false;
  auto *base=unwrap(pointer->getBaseType(),true);
  if(!base)return true;
  auto *basic=dyn_cast<DIBasicType>(base);
  return basic && basic->getSizeInBits()==8 &&
      (basic->getEncoding()==dwarf::DW_ATE_signed_char ||
       basic->getEncoding()==dwarf::DW_ATE_unsigned_char);
}
// A numeric value tested in a loop is not necessarily a byte count (decimal
// formatting, for example, divides that value while advancing an output).
// Require the selected count to decrease by the cursor's constant byte step
// in the same exiting loop. This describes an input ABI, not a callee bound.
inline bool bufferByteCountLoop(llvm::Function &function, llvm::Argument &count,
                               llvm::ArrayRef<llvm::Argument *> buffers) {
  using namespace llvm;
  DominatorTree dominators(function);LoopInfo loops(dominators);
  const auto &layout=function.getParent()->getDataLayout();
  for(Instruction &instruction:instructions(function)) {
    auto *remaining=dyn_cast<PHINode>(&instruction);
    auto *loop=remaining?loops.getLoopFor(remaining->getParent()):nullptr;
    if(!remaining || !remaining->getType()->isIntegerTy(64) || !loop ||
        remaining->getParent()!=loop->getHeader())continue;
    uint64_t bytes=0;bool initial=false,valid=true;
    SmallPtrSet<Value *,4> counters{remaining};
    for(unsigned i=0;i<remaining->getNumIncomingValues();++i) {
      Value *incoming=remaining->getIncomingValue(i);
      if(!loop->contains(remaining->getIncomingBlock(i))) {
        initial=true;valid&=incoming==&count;continue;
      }
      auto *step=dyn_cast<BinaryOperator>(incoming);
      auto *amount=step?dyn_cast<ConstantInt>(step->getOperand(1)):nullptr;
      uint64_t width=0;
      if(step && step->getOperand(0)==remaining && amount) {
        if(step->getOpcode()==Instruction::Sub && amount->getValue().isStrictlyPositive())
          width=amount->getZExtValue();
        if(step->getOpcode()==Instruction::Add && amount->isNegative())
          width=(-amount->getValue()).getZExtValue();
      }
      if(!width || width>INT64_MAX || (bytes && bytes!=width)){valid=false;break;}
      bytes=width;counters.insert(incoming);
    }
    if(!valid || !initial || !bytes)continue;
    bool tested=false;
    for(BasicBlock *block:loop->getBlocks()) {
      auto *branch=dyn_cast<BranchInst>(block->getTerminator());
      auto *compare=branch && branch->isConditional()?dyn_cast<ICmpInst>(branch->getCondition()):nullptr;
      if(compare && loop->isLoopExiting(block))
        tested|=counters.contains(compare->getOperand(0)) || counters.contains(compare->getOperand(1));
    }
    if(!tested)continue;
    for(PHINode &cursor:loop->getHeader()->phis()) {
      bool pointer=cursor.getType()->isPointerTy();
      if(!pointer && (!cursor.getType()->isIntegerTy(64) || layout.isNonIntegralAddressSpace(0)))continue;
      bool rooted=false,advanced=true;
      for(unsigned i=0;i<cursor.getNumIncomingValues();++i) {
        Value *incoming=cursor.getIncomingValue(i);
        if(!loop->contains(cursor.getIncomingBlock(i))) {
          bool source=false;
          for(Argument *buffer:buffers)source|=bufferArgumentDependency(incoming,*buffer);
          rooted|=source;advanced&=source;continue;
        }
        APInt offset(64,0);bool known=false;
        if(auto *step=dyn_cast<GetElementPtrInst>(incoming))
          known=pointer && step->getPointerOperand()==&cursor && step->accumulateConstantOffset(layout,offset);
        else if(auto *step=dyn_cast<BinaryOperator>(incoming);step && !pointer &&
            step->getOpcode()==Instruction::Add)
          for(unsigned operand=0;operand<2;++operand)
            if(auto *amount=dyn_cast<ConstantInt>(step->getOperand(operand));amount &&
                step->getOperand(1-operand)==&cursor){offset=amount->getValue();known=true;}
        advanced&=known && (offset==APInt(64,bytes) || offset==-APInt(64,bytes));
      }
      if(rooted && advanced)return true;
    }
  }
  return false;
}
// A source user address carries no kernel extent, independently of how many
// buffers or counts the function has. The existing verifier address contract
// preserves that domain while refusing ordinary memory access in the body.
inline unsigned describeUserAddressArguments(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.isVarArg() || !scope || !scope->getType() ||
        !scope->getAnnotations().empty() ||
        scope->getType()->getTypeArray().size()!=function.arg_size()+1)continue;
    SmallPtrSet<DILocalVariable *,8> candidates;
    for(Argument &argument:function.args()) {
      auto *source=scalarArgumentSource(argument);
      if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
          argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
          argument.hasPreallocatedAttr() || argument.hasNonNullAttr() ||
          argument.getDereferenceableBytes() || argument.getDereferenceableOrNullBytes() ||
          !userAddressType(source) ||
          // Closed user-address storage already has a logical/physical word
          // ABI. Do not pin it before that existing representation lowering.
          userAddressArgument(argument))continue;
      auto collect=[&](DILocalVariable *variable) {
        if(variable->getScope()==scope && variable->getArg()==argument.getArgNo()+1 &&
            variable->getType()==source && variable->getAnnotations().empty())candidates.insert(variable);
      };
      for(DINode *node:scope->getRetainedNodes())
        if(auto *variable=dyn_cast<DILocalVariable>(node))collect(variable);
      for(Instruction &instruction:instructions(function)) {
        if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))collect(value->getVariable());
        for(DPValue &value:instruction.getDbgValueRange())collect(value.getVariable());
      }
    }
    if(candidates.empty())continue;
    auto &context=module.getContext();
    auto *tags=MDTuple::get(context,{MDTuple::get(context,{
        MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:address")})});
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    auto replace=[&](DILocalVariable *variable) {
      if(!candidates.contains(variable))return variable;
      auto [found,inserted]=replacements.try_emplace(variable);
      if(inserted)found->second=DILocalVariable::get(context,scope,variable->getName(),
          variable->getFile(),variable->getLine(),variable->getType(),variable->getArg(),
          variable->getFlags(),variable->getAlignInBits(),tags);
      return found->second;
    };
    SmallVector<Metadata *,8> retained;
    for(DINode *node:scope->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node)?replace(cast<DILocalVariable>(node)):node);
    for(Instruction &instruction:instructions(function)) {
      if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(replace(value->getVariable()));
      for(DPValue &value:instruction.getDbgValueRange())value.setVariable(replace(value.getVariable()));
    }
    scope->replaceRetainedNodes(MDTuple::get(context,retained));
    changed+=replacements.size();
    errs()<<"USER_ADDRESS_ARGUMENTS "<<function.getName()<<" arguments="<<replacements.size()<<'\n';
  }
  return changed;
}
inline unsigned describeBufferSizeArguments(llvm::Module &module) {
  using namespace llvm;
  if(module.getDataLayout().getPointerSizeInBits(0)!=64)return 0;
  unsigned changed=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    // Private C callers also feed register-ABI assembly bodies. Describe their
    // source spans for that adapter; tags alone grant no memory authority.
    if(function.isDeclaration() || function.isVarArg() ||
        !scope || !scope->getType() || !scope->getAnnotations().empty() ||
        scope->getType()->getTypeArray().size()!=function.arg_size()+1)continue;
    Argument *count=nullptr;bool ambiguous=false;
    SmallVector<std::tuple<Argument *,bool,bool>,4> buffers;
    for(Argument &argument:function.args()) {
      // A checked non-null precondition is independent of byte extent.
      // Preserve U's contract rather than excluding its source pointer.
      auto *source=scalarArgumentSource(argument,false,argument.getType()->isPointerTy());
      if(argument.getType()->isIntegerTy(64)) {
        while(auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
          if(!derived->getAnnotations().empty() || derived->getTag()!=dwarf::DW_TAG_typedef) {
            source=nullptr;break;
          }
          source=derived->getBaseType();
        }
        auto *basic=dyn_cast_or_null<DIBasicType>(source);
        if(basic && basic->getSizeInBits()==64 && basic->getEncoding()==dwarf::DW_ATE_unsigned) {
          if(count)ambiguous=true;
          count=&argument;
        }
      } else if(argument.getType()->isPointerTy() && !argument.getType()->getPointerAddressSpace() &&
          !argument.hasByValAttr() && !argument.hasStructRetAttr()) {
        bool readonly=false,user=false;
        if(byteBufferSource(source,readonly,user))buffers.push_back({&argument,readonly,user});
      }
    }
    if(!count || ambiguous || buffers.size()<2)continue;
    // A sole unsigned-word parameter need not be the extent of every input.
    // Other scalar arguments can delimit a different source/output range
    // (or an interior offset). Such interfaces need separate span relations;
    // do not attach the unrelated word count to all their byte pointers.
    for(Argument &argument:function.args()) {
      if(&argument==count || !argument.getType()->isIntegerTy())continue;
      auto *source=scalarArgumentSource(argument);
      while(auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
        if(!derived->getAnnotations().empty() || derived->getTag()!=dwarf::DW_TAG_typedef) {
          source=nullptr;break;
        }
        source=derived->getBaseType();
      }
      if(!isa_and_nonnull<DIBasicType>(source))continue;
      for(Instruction &instruction:instructions(function)) {
        auto *address=dyn_cast<GetElementPtrInst>(&instruction);
        bool buffer=false,index=false;
        if(address) {
          for(auto [input,readonly,user]:buffers)
            buffer|=bufferArgumentDependency(address->getPointerOperand(),*input);
          for(Value *offset:address->indices())index|=bufferArgumentDependency(offset,argument);
        } else if(auto *pointer=dyn_cast<IntToPtrInst>(&instruction)) {
          for(auto [input,readonly,user]:buffers)
            buffer|=bufferArgumentDependency(pointer->getOperand(0),*input);
          index=bufferArgumentDependency(pointer->getOperand(0),argument);
        }
        if(buffer && index){ambiguous=true;break;}
      }
      if(ambiguous)break;
    }
    if(ambiguous)continue;
    bool sizedMemory=false,countCondition=false,pointerLoop=false,bufferWrite=false;
    for(Instruction &instruction:instructions(function)) {
      if(auto *store=dyn_cast<StoreInst>(&instruction))
        for(auto [argument,readonly,user]:buffers)
          bufferWrite|=!user && bufferArgumentDependency(store->getPointerOperand(),*argument);
      if(auto *compare=dyn_cast<ICmpInst>(&instruction))
        countCondition|=bufferArgumentDependency(compare->getOperand(0),*count) ||
            bufferArgumentDependency(compare->getOperand(1),*count);
      if(auto *memory=dyn_cast<MemIntrinsic>(&instruction))
        sizedMemory|=bufferArgumentDependency(memory->getLength(),*count);
      if(auto *call=dyn_cast<CallBase>(&instruction);call && call->isInlineAsm()) {
        bool sizeInput=false,userAddress=false;unsigned bufferInputs=0;
        for(auto [argument,readonly,user]:buffers)userAddress|=user;
        for(Value *input:call->args()) {
          sizeInput|=bufferArgumentDependency(input,*count);
          for(auto [argument,readonly,user]:buffers)
            bufferInputs+=bufferArgumentDependency(input,*argument);
        }
        // A source user address is a value even after its source clamp;
        // it contributes no readable kernel span to the global contract.
        sizedMemory|=sizeInput && (bufferInputs>=2 || (bufferInputs && userAddress));
      }
      if(auto *phi=dyn_cast<PHINode>(&instruction);phi && phi->getType()->isPointerTy())
        for(Value *incoming:phi->incoming_values()) {
          auto *step=dyn_cast<GetElementPtrInst>(incoming);
          if(!step || step->getPointerOperand()!=phi || step->hasAllZeroIndices())continue;
          for(auto [argument,readonly,user]:buffers)
            pointerLoop|=bufferArgumentDependency(phi,*argument);
        }
      // MC and source register cursors retain the integral pointer word in
      // a PHI, advancing it by a constant byte step. This discovers the same
      // caller-checked byte ABI; it grants no callee access or numeric bound.
      if(auto *phi=dyn_cast<PHINode>(&instruction);phi && phi->getType()->isIntegerTy(64) &&
          !module.getDataLayout().isNonIntegralAddressSpace(0))
        for(Value *incoming:phi->incoming_values()) {
          auto *step=dyn_cast<BinaryOperator>(incoming);
          if(!step || step->getOpcode()!=Instruction::Add)continue;
          bool increment=false;
          for(unsigned i=0;i<2;++i)
            if(auto *amount=dyn_cast<ConstantInt>(step->getOperand(i));amount &&
                !amount->isZero() && step->getOperand(1-i)==phi)increment=true;
          if(increment)for(auto [argument,readonly,user]:buffers)
            pointerLoop|=bufferArgumentDependency(phi,*argument);
        }
    }
    // A count-controlled reader is not a copying ABI. Its callers may hold
    // probe-only pointers; replacing that contract with a trusted byte span
    // would discard provenance and is correctly refused by the verifier.
    // Preserve reader contracts unless the source actually copies memory.
    SmallVector<Argument *,4> roots;
    for(auto [argument,readonly,user]:buffers)roots.push_back(argument);
    if(!sizedMemory && !(countCondition && pointerLoop && bufferWrite &&
        bufferByteCountLoop(function,*count,roots)))continue;
    DenseMap<unsigned,SmallVector<Metadata *,2>> descriptions;
    auto &context=module.getContext();
    for(auto [argument,readonly,user]:buffers) {
      bool observed=user;
      for(Instruction &instruction:instructions(function)) {
        Value *address=nullptr;
        if(auto *load=dyn_cast<LoadInst>(&instruction))address=load->getPointerOperand();
        if(auto *store=dyn_cast<StoreInst>(&instruction))address=store->getPointerOperand();
        if(address)observed|=bufferArgumentDependency(address,*argument);
        if(auto *call=dyn_cast<CallBase>(&instruction))
          if(call->isInlineAsm() || isa<MemIntrinsic>(call))
            for(Value *input:call->args())observed|=bufferArgumentDependency(input,*argument);
      }
      if(!observed)continue;
      auto tag=[&](StringRef value) {return MDTuple::get(context,{
          MDString::get(context,"btf_decl_tag"),MDString::get(context,value)});};
      auto &annotations=descriptions[argument->getArgNo()+1];
      if(user)annotations.push_back(tag("arg:address"));
      else {
        annotations.push_back(tag("arg:sz:"+std::to_string(count->getArgNo())));
        if(readonly)annotations.push_back(tag("arg:readonly"));
      }
    }
    if(descriptions.empty())continue;
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    auto replace=[&](DILocalVariable *variable) {
      auto found=descriptions.find(variable->getArg());
      if(variable->getScope()!=scope || found==descriptions.end())return variable;
      SmallVector<Metadata *,4> annotations;
      if(auto *existing=variable->getAnnotations().get())
        for(const MDOperand &operand:existing->operands()) {
          auto *pair=dyn_cast_or_null<MDNode>(operand.get());
          auto *kind=pair && pair->getNumOperands()==2?dyn_cast<MDString>(pair->getOperand(0)):nullptr;
          auto *value=kind?dyn_cast<MDString>(pair->getOperand(1)):nullptr;
          if(!kind || !value || kind->getString()!="btf_decl_tag" ||
              value->getString()!="arg:nonnull")return variable;
          // Scalar user addresses intentionally carry no pointer precondition.
          if(llvm::any_of(found->second,[](Metadata *entry) {
            auto *pair=cast<MDNode>(entry);
            return cast<MDString>(pair->getOperand(1))->getString()=="arg:address";
          }))return variable;
          annotations.push_back(operand.get());
        }
      annotations.append(found->second.begin(),found->second.end());
      auto [entry,inserted]=replacements.try_emplace(variable,nullptr);
      if(inserted)entry->second=DILocalVariable::get(context,scope,variable->getName(),
          variable->getFile(),variable->getLine(),variable->getType(),variable->getArg(),
          variable->getFlags(),variable->getAlignInBits(),MDTuple::get(context,annotations));
      return entry->second;
    };
    SmallVector<Metadata *,8> retained;
    for(DINode *node:scope->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node)?replace(cast<DILocalVariable>(node)):node);
    for(Instruction &instruction:instructions(function)) {
      if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(replace(value->getVariable()));
      for(DPValue &value:instruction.getDbgValueRange())value.setVariable(replace(value.getVariable()));
    }
    scope->replaceRetainedNodes(MDTuple::get(context,retained));
    if(!replacements.empty()) {
      changed+=replacements.size();
      errs()<<"BUFFER_SIZE_ARGUMENTS "<<function.getName()<<" arguments="<<replacements.size()<<'\n';
    }
  }
  return changed+describeUserAddressArguments(module);
}
} // namespace ebpfos
