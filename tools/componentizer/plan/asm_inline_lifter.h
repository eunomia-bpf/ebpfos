// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "asm_indirect_outputs.h"
#include "asm_object_assembler.h"
#include "asm_register_results.h"
#include "asm_successor_results.h"

namespace asm_lifter {
// Bind the source's LLVM constraints, assemble with MC, and reuse the same
// register/flags translator as file assembly. Ordinary memory reads can
// feed that computation; ordinary scalar MOV stores are IR assignments.
// Atomics and machine contexts need their
// effect lowerings. No instruction with an unsupported effect is dropped.
inline bool liftInlineComputation(CallBase *call,InlineAsm *assembly,
                                  std::string *diagnostic=nullptr,
                                  const MachineFeatures *features=nullptr,
                                  SmallVectorImpl<Instruction *> *deadRegisters=nullptr,
                                  bool directionFlagClear=false,
                                  InstructionRefusal *refusal=nullptr) {
  if (refusal) *refusal={};
  auto fail=[&](Twine why) {if (diagnostic) *diagnostic=why.str();return false;};
  auto *branch=dyn_cast<CallBrInst>(call);
  if ((!isa<CallInst>(call) && !branch) || assembly->getDialect()!=InlineAsm::AD_ATT || assembly->canThrow() ||
      call->getNumOperandBundles())
    return fail("control-flow/dialect binding required");
  if (auto *source=dyn_cast<CallInst>(call))
    if (auto indirect=bindIndirectRegisterOutputs(*source,*assembly)) {
      if (!liftInlineComputation(indirect->call,
          cast<InlineAsm>(indirect->call->getCalledOperand()),diagnostic,features,
          deadRegisters,directionFlagClear,refusal)) {
        // A rejected instruction leaves the original source site intact.
        // Only this temporary allocation and its result stores are removed.
        while (source->getPrevNode()!=indirect->call) source->getPrevNode()->eraseFromParent();
        indirect->call->eraseFromParent();return false;
      }
      if (indirect->sourceResult) source->replaceAllUsesWith(indirect->sourceResult);
      source->eraseFromParent();return true;
    }
  InlineBindings binding;
  if (!binding.bind(*call,*assembly)) return fail(binding.failure);
  binding.abi.directionFlagClear=directionFlagClear;
  if (auto *facts=call->getMetadata("ebpfos.asm.zero-high-banks"))
    for (auto &operand:facts->operands())
      if (auto *bank=mdconst::dyn_extract<ConstantInt>(operand))
        for (unsigned input=0;input<binding.arguments.size();++input) {
          auto reg=machineRegister(binding.abi.inputs[input]);
          if (binding.arguments[input]->getType()->isIntegerTy(32) && reg &&
              !reg->shift && bank->getValue()==reg->index)
            binding.abi.zeroHighInputs.insert(input);
        }

  for (unsigned i=0;i<binding.abi.inputs.size();++i) {
    auto reg=machineRegister(binding.abi.inputs[i]);
    if (reg && reg->index==4 &&
        (reg->bits!=64 || !isStackRegisterIntrinsic(binding.arguments[i],Intrinsic::read_register)))
      return fail("stack input requires the caller's execution stack");
  }
  std::string expanded;
  if (!expand(assembly->getAsmString(),binding.operands,expanded,true)) return fail("template expansion required");
  // A valued asm-goto returns its source registers as well as the chosen
  // successor. The selector is written only in the synthetic return blocks;
  // select a bank that cannot overwrite any source register result.
  std::string successorRegister;
  SmallVector<Type *> branchResults;
  if (branch) {
    std::set<unsigned> outputs;
    for (StringRef output:binding.abi.outputs)
      if (auto reg=machineRegister(output)) outputs.insert(reg->index);
    for (unsigned bank:{0U,1U,2U,3U,6U,7U,8U,9U,10U,11U,12U,13U,14U,15U})
      if (!outputs.count(bank)) {successorRegister=registerText(bank,32);break;}
    if (successorRegister.empty()) return fail("successor requires an unused result register");
    if (auto *structure=dyn_cast<StructType>(call->getType()))
      branchResults.append(structure->element_begin(),structure->element_end());
    else if (!call->getType()->isVoidTy()) branchResults.push_back(call->getType());
    branchResults.push_back(Type::getInt32Ty(call->getContext()));
  }
  // This helper exists only as IR and is inlined by the ordinary O2 pipeline.
  std::string text=".text\n.type __inline_mc_body,@function\n__inline_mc_body:\n"+expanded;
  if (branch) {
    // MOV leaves source flags and register outputs intact at every exit.
    text+="\n.text\n";
    for (unsigned i=0;i<=binding.labels;++i)
      text+="__inline_mc_exit_"+std::to_string(i)+":\nmovl $"+
          std::to_string(i)+","+successorRegister+"\nretq\n";
  } else text+="\nretq\n";
  text+=".size __inline_mc_body,.-__inline_mc_body\n";
  InitializeAllTargetInfos();InitializeAllTargetMCs();InitializeAllAsmParsers();
  auto assembled=assembleTemplate(text);if (!assembled) return fail(toString(assembled.takeError()));
  auto &object=*assembled->getBinary();ObjectDecoder decoder;
  decoder.bindRuntimeCapture=[&](StringRef group,unsigned bits,uint64_t initial) {
    return runtime_capture::bind(*call->getModule(),group,bits,initial)!=nullptr;
  };
  std::optional<object::SymbolRef> symbol;std::optional<uint64_t> exitsBegin;
  for (auto candidate:object.symbols()) {
    auto name=cantFail(candidate.getName());
    if (name=="__inline_mc_body") symbol=candidate;
    if (name=="__inline_mc_exit_0") exitsBegin=cantFail(candidate.getAddress());
  }
  if (!symbol) return fail("MC function extent missing");
  uint64_t bodySize=object::ELFSymbolRef(*symbol).getSize();
  if (branch && !exitsBegin) return fail("MC successor extent missing");
  if (exitsBegin) *exitsBegin-=cantFail(symbol->getAddress());
  auto decoded=decodeObjectFunction(object,*symbol,decoder,features,refusal);
  if (!decoded) return fail(toString(decoded.takeError()));
  if (branch && !call->getType()->isVoidTy())
    for (auto candidate:object.symbols()) {
      StringRef name=cantFail(candidate.getName());
      if (!name.consume_front("__inline_mc_exit_")) continue;
      unsigned successor;
      if (name.getAsInteger(10,successor) || successor>binding.labels) continue;
      auto *destination=successor?branch->getIndirectDest(successor-1):branch->getDefaultDest();
      if (resultObservedFrom(*branch,destination)) continue;
      uint64_t begin=cantFail(candidate.getAddress())-cantFail(symbol->getAddress());
      // The appended MOV and RET are decoded, just like source instructions.
      // Omit source outputs only at that exit's RET; keep its selector live.
      auto exit=llvm::find_if(*decoded,[&](const auto &item){return item.offset==begin;});
      if (exit==decoded->end() || exit+1==decoded->end() ||
          (exit+1)->offset!=exit->offset+exit->size ||
          decoder.opcodes->getName((exit+1)->inst.getOpcode())!="RET64") continue;
      for (unsigned output=0;output<binding.abi.outputs.size();++output)
        binding.abi.unusedExitOutputs[(exit+1)->offset].insert(output);
    }
  bool writesStack=false;
  // Only an original LLVM unreachable supplies the no-return source contract.
  // The appended RET is bookkeeping, never a witness for that contract.
  if (!branch && call->getType()->isVoidTy() && binding.arguments.empty() &&
      isa_and_nonnull<UnreachableInst>(call->getNextNonDebugInstruction()) &&
      decoded->size()==2 && decoded->front().offset==0 &&
      decoder.opcodes->getName(decoded->front().inst.getOpcode())=="TRAP" &&
      exactTerminalTrap(decoded->front()) &&
      decoder.opcodes->getName(decoded->back().inst.getOpcode())=="RET64" &&
      decoded->back().offset==2 && bodySize==3 && terminalTrapObject(object) &&
      assembly->hasSideEffects()) {
    unsigned descriptor=koperation_data::descriptorId(*call->getModule(),"ud2_terminal");
    if (descriptor) {
      IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
      emitTerminalTrap(builder,descriptor);
      call->eraseFromParent();return true;
    }
  }
  InstructionRefusal checkedInstruction;
  auto refuseInstruction=[&](Twine why) {
    if (refusal) *refusal=checkedInstruction;
    return fail(why);
  };
  for (const auto &item:*decoded) {
    const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
    StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
    checkedInstruction=instructionRefusal(item,
        &item+1<decoded->data()+decoded->size()?&item+1:nullptr,decoder);
    if (opcode=="TRAP") return refuseInstruction(trapContextRequirement(object));
    if (opcode=="LOCK_PREFIX") {
      return refuseInstruction("locked instruction requires its atomic effect lowering");
    }
    for (unsigned n=0;n<desc.getNumDefs();++n) {
      const auto &operand=item.inst.getOperand(n);
      if (operand.isReg()) {
        auto reg=machineRegister(decoder.registers->getName(operand.getReg()));
        writesStack|=reg && reg->index==4;
      }
    }
    // Only our appended return ends an inline helper. CFG pruning can leave
    // a source RET as the last decoded instruction; that RET exits the
    // original caller and must retain its execution-context requirement.
    if (opcode=="RET64" && (branch?item.offset>=*exitsBegin:item.offset+item.size==bodySize)) continue;
    if (opcode=="MOVSB" || opcode=="MOVSW" || opcode=="MOVSL" || opcode=="MOVSQ" ||
        opcode=="STOSB" || opcode=="STOSW" || opcode=="STOSL" || opcode=="STOSQ") {
      if (!assembly->hasSideEffects() || !directionFlagClear)
        return refuseInstruction("string memory instruction requires side effects and a proved clear direction flag");
      continue; // Shared emitter validates the address/REP operands and state.
    }
    if (stringPortWidth(opcode)) {
      if (!assembly->hasSideEffects() || !directionFlagClear)
        return refuseInstruction("string port instruction requires side effects and a proved clear direction flag");
      continue;
    }
    if (registerPortWidth(opcode)) {
      if (!assembly->hasSideEffects()) return refuseInstruction("port instruction requires a side-effecting source");
      continue;
    }
    if (opcode=="LIDT64m" || opcode=="SIDT64m" || opcode=="SGDT64m" || opcode=="LGDT64m" || opcode=="MOV64rc" || opcode=="MOV64cr" || opcode=="RDMSR" || opcode=="WRMSR" || opcode=="RDTSC" || opcode=="RDTSCP" || opcode=="CPUID" || opcode=="MOV32rs" || opcode=="RDFSBASE" || opcode=="RDFSBASE64" || opcode=="RDSEED64r" || opcode=="RDRAND64r" || opcode=="LFENCE" || opcode=="SFENCE" ||
        opcode=="CLFLUSH" || opcode=="CLFLUSHOPT" || opcode=="CLWB" ||
        opcode=="PREFETCHT0" || opcode=="PREFETCHW" || opcode=="WBINVD" || opcode=="WBNOINVD") {
      if (opcode!="CPUID" && opcode!="RDSEED64r" && opcode!="RDRAND64r" && !assembly->hasSideEffects())
        return refuseInstruction("machine instruction requires a side-effecting source");
      continue; // FunctionEmitter binds each opcode to its own descriptor.
    }
    if (desc.isCall()) {
      if (!assembly->hasSideEffects() || !directionFlagClear)
        return refuseInstruction("C call requires side effects and a proved clear direction flag");
      continue; // Shared emitter checks relocation, prototype and live state.
    }
    bool scalarStore=streamingStoreWidth(opcode)!=0 || opcode=="SETCCm";
    for (unsigned bits:{8U,16U,32U,64U}) {
      std::string width=std::to_string(bits);
      scalarStore|=opcode=="MOV"+width+"mr" || opcode=="MOV"+width+"mi" ||
          (bits==64 && opcode=="MOV64mi32");
      for (StringRef operation:{"AND","OR"})
        for (StringRef form:{"mr","mi","mi8","mi32"})
          scalarStore|=opcode==operation.str()+width+form.str();
    }
    if (desc.mayLoad() || scalarStore) {
      bool scalar=false;
      for (unsigned bits:{16U,32U,64U})
        scalar|=opcode=="CMOV"+std::to_string(bits)+"rm";
      for (unsigned bits:{8U,16U,32U,64U}) {
        std::string width=std::to_string(bits);
        scalar|=opcode=="MUL"+width+"m";
        for (StringRef operation:{"MOV","ADD","SUB","ADC","SBB","AND","OR","XOR","IMUL","CMP","TEST"})
          scalar|=opcode==operation.str()+width+"rm";
        for (StringRef operation:{"CMP","TEST"})
          for (StringRef form:{"mr","mi","mi8","mi32"})
            scalar|=opcode==operation.str()+width+form.str();
        for (unsigned source:{8U,16U,32U})
          scalar|=source<bits && opcode=="MOVZX"+width+"rm"+std::to_string(source);
      }
      if (!scalar && !scalarStore) return refuseInstruction(Twine("memory instruction requires its lowering: ")+opcode);
      for (const auto &operand:item.inst) if (operand.isReg() && operand.getReg()) {
        StringRef reg=decoder.registers->getName(operand.getReg());
        if (reg=="GS" || reg=="FS") return refuseInstruction("segmented memory needs a typed machine context");
      }
    }
    bool carryOnly=opcode=="CLC" || opcode=="STC" || opcode=="CMC";
    if ((desc.mayStore() && !scalarStore) || desc.isCall() ||
        (desc.hasUnmodeledSideEffects() && opcode!="RET64" && !carryOnly) ||
        opcode=="RET64")
      return refuseInstruction(Twine("effect instruction requires its lowering: ")+opcode);
  }
  SmallVector<Type *> types;
  for (auto *argument:binding.arguments) types.push_back(argument->getType());
  if (branch) binding.abi.outputs.push_back(StringRef(successorRegister).drop_front().upper());
  auto *resultType=branch?(branchResults.size()==1?branchResults.front():
      StructType::get(call->getContext(),branchResults)):call->getType();
  auto *signature=FunctionType::get(resultType,types,false);
  auto *helper=Function::Create(signature,GlobalValue::PrivateLinkage,"p.inline.mc",call->getModule());
  FunctionEmitter emitter(*helper,decoder,object,assembly->hasSideEffects(),true);std::string failure;
  if (!emitter.emit(*decoded,binding.abi,failure,refusal)) {helper->eraseFromParent();return fail(failure);}
  helper->addFnAttr("ebpfos.asm.register-abi");
  auto originalInputs=binding.abi.inputs,originalOutputs=binding.abi.outputs;
  auto projection=branch?RegisterResultProjection{}:projectRegisterResults(helper,binding.abi);
  bool stackIdentity=false;
  for (unsigned out=0;out<projection.inputs.size();++out)
    if (originalOutputs[out]=="RSP" && projection.inputs[out]>=0 &&
        originalInputs[projection.inputs[out]]=="RSP" && !projection.constants[out])
      stackIdentity=true;
  // A dead register result cannot authorize changing the execution stack.
  // Explicit stack writes need the full-width entry/exit identity proof.
  if (writesStack && !stackIdentity) {
    helper->eraseFromParent();return fail("stack write requires a bound, unchanged execution stack");
  }
  if (stackIdentity) helper->addFnAttr("ebpfos.asm.stack-identity");
  auto stack=branch?std::pair<CallInst *,CallInst *>{}:
      projectedStackIdentity(*cast<CallInst>(call),projection,binding.arguments);
  if (stack.second && deadRegisters) {
    auto *extract=dyn_cast<ExtractValueInst>(stack.second->getArgOperand(1));
    // The caller may be traversing the source block. Defer deletion of
    // adjacent instructions until that traversal completes.
    deadRegisters->push_back(stack.second);
    if (extract) deadRegisters->push_back(extract);
    deadRegisters->push_back(stack.first);
  }
  helper->addFnAttr(Attribute::AlwaysInline);
  if (binding.memoryClobber) {
    // A register calculation can have a compiler memory clobber. Retain the
    // source barrier in place; this is ordering metadata, with no native code.
    IRBuilder<> builder(call);
    builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"","~{memory}",true));
  }
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  SmallVector<Value *> arguments;
  if (projection.inputs.empty()) arguments=binding.arguments;
  else for (unsigned original:projection.arguments) arguments.push_back(binding.arguments[original]);
  auto *replacement=builder.CreateCall(helper,arguments);
  if (binding.memoryClobber)
    builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"","~{memory}",true));
  if (branch) {
    Value *successor=replacement;
    if (!call->getType()->isVoidTy()) {
      successor=builder.CreateExtractValue(replacement,branchResults.size()-1);
      Value *result;
      if (call->getType()->isStructTy()) {
        result=PoisonValue::get(call->getType());
        for (unsigned i=0;i+1<branchResults.size();++i)
          result=builder.CreateInsertValue(result,builder.CreateExtractValue(replacement,i),i);
      } else result=builder.CreateExtractValue(replacement,0);
      // The ordinary call dominates all original successors, including their
      // PHIs. Do not move an output load to just the default destination.
      call->replaceAllUsesWith(result);
    }
    // Keep exactly the original edge multiplicities, including duplicate
    // successors. Normal LLVM simplification removes unselected edges and
    // updates PHIs once configured alternatives make this result constant.
    auto *choice=builder.CreateSwitch(successor,branch->getDefaultDest(),binding.labels);
    for (unsigned i=0;i<binding.labels;++i)
      choice->addCase(builder.getInt32(i+1),branch->getIndirectDest(i));
    branch->eraseFromParent();return true;
  }
  // Projection indices name helper arguments, whereas source constraints can
  // include immediates that never became arguments. Reconstruct with the
  // original bound values rather than source operand positions.
  Value *result=projection.reconstruct(builder,*call,replacement,binding.arguments);
  call->replaceAllUsesWith(result);call->eraseFromParent();
  return true;
}
} // namespace asm_lifter
