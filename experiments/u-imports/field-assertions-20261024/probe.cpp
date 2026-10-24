// Read source annotation records and their local guards. These are proposed
// conditions to test against writes, never a global field invariant or a
// decoded machine-effect proof. In particular, a warning can return.
#include "componentizer/idioms/field_write_source.h"
#include "llvm/IR/CFG.h"
#include <fstream>

static bool bareUd2(CallBase &call,InlineAsm &assembly) {
  if(!isa<CallInst>(call) || call.arg_size() || call.hasOperandBundles() ||
      assembly.canThrow() || assembly.isAlignStack() ||
      assembly.getDialect()!=InlineAsm::AD_ATT ||
      Triple(call.getModule()->getTargetTriple()).getArch()!=Triple::x86_64)return false;
  for(const auto &constraint:assembly.ParseConstraints())
    if(constraint.Type!=InlineAsm::isClobber)return false;
  static std::map<std::string,bool> cache;
  std::string text=assembly.getAsmString();auto found=cache.find(text);
  if(found!=cache.end())return found->second;
  static const bool initialized=[] {
    LLVMInitializeX86TargetInfo();LLVMInitializeX86TargetMC();LLVMInitializeX86AsmParser();return true;
  }();
  (void)initialized;
  Triple triple("x86_64-pc-linux-gnu");MCTargetOptions options;std::string error;
  auto *target=TargetRegistry::lookupTarget(triple.str(),error);if(!target)return false;
  auto registers=std::unique_ptr<MCRegisterInfo>(target->createMCRegInfo(triple.str()));
  auto instructions=std::unique_ptr<MCInstrInfo>(target->createMCInstrInfo());
  auto info=std::unique_ptr<MCAsmInfo>(target->createMCAsmInfo(*registers,triple.str(),options));
  auto subtarget=std::unique_ptr<MCSubtargetInfo>(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
  SourceMgr sources;sources.setDiagHandler([](const SMDiagnostic &,void *) {});
  sources.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(".text\n"+text+"\n"),SMLoc());
  MCContext context(triple,info.get(),registers.get(),subtarget.get(),&sources,&options);
  auto objectInfo=std::unique_ptr<MCObjectFileInfo>(target->createMCObjectFileInfo(context,false));
  context.setObjectFileInfo(objectInfo.get());
  koperation_data::EncodingStreamer stream(context,*instructions,*target);
  auto parser=std::unique_ptr<MCAsmParser>(createMCAsmParser(sources,context,stream,*info));
  auto targetParser=std::unique_ptr<MCTargetAsmParser>(target->createMCAsmParser(*subtarget,*parser,*instructions,options));
  parser->setTargetParser(*targetParser);
  bool exact=!parser->Run(false) && !stream.unresolved && stream.literalBytes.empty() &&
      stream.instructions.size()==1 && stream.instructions[0].opcode=="TRAP" &&
      stream.instructions[0].bytes==SmallVector<uint8_t>({0x0f,0x0b});
  cache[text]=exact;return exact;
}

static bool requiresNonnull(Value *condition,bool taken,Value *value,unsigned depth=0) {
  if(depth>16)return false;
  if(auto *compare=dyn_cast<ICmpInst>(condition)) {
    auto predicate=compare->getPredicate();
    Value *left=compare->getOperand(0),*right=compare->getOperand(1);
    if(right==value){std::swap(left,right);predicate=ICmpInst::getSwappedPredicate(predicate);}
    if(!taken)predicate=ICmpInst::getInversePredicate(predicate);
    return left==value && isa<ConstantPointerNull>(right) && predicate==ICmpInst::ICMP_NE;
  }
  if(auto *binary=dyn_cast<BinaryOperator>(condition)) {
    if((taken && binary->getOpcode()==Instruction::And) ||
        (!taken && binary->getOpcode()==Instruction::Or))
      return requiresNonnull(binary->getOperand(0),taken,value,depth+1) ||
          requiresNonnull(binary->getOperand(1),taken,value,depth+1);
    if(binary->getOpcode()==Instruction::Xor)
      for(unsigned i=0;i<2;++i)if(auto *constant=dyn_cast<ConstantInt>(binary->getOperand(i));
          constant && constant->getType()->isIntegerTy(1))
        return requiresNonnull(binary->getOperand(1-i),taken!=constant->isOne(),value,depth+1);
  }
  return false;
}

int main(int argc,char **argv) {
  if(argc!=4 && argc!=5){errs()<<"usage: probe source.bc source.btf output.tsv [reader-names]\n";return 2;}
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  ebpfos::ImageTypes storage(argv[2],module->getDataLayout());StorageTypes=&storage;
  const auto &image=storage.image;
  if(!image.data){errs()<<image.error<<'\n';return 1;}
  x86_effects::sourceStorageRoots(*module,storage,OriginalStorageRoots,true);
  std::error_code ec;raw_fd_ostream out(argv[3],ec);
  if(ec){errs()<<ec.message()<<'\n';return 1;}
  out<<"kind\tfunction\tannotation\tguard\tload\tsource\tflags\tir_terminal\tlocal_candidate\tbtf_id\ttype\tfield\toffset\tbytes\tproperty\tunresolved_storage\tread_promotion\n";
  unsigned annotations=0,fields=0;
  std::set<std::pair<unsigned,uint64_t>> candidateFields;
  for(auto &function:*module) {
    if(function.isDeclaration())continue;
    DominatorTree dominance(function);
    DenseMap<Instruction *,unsigned> sites;unsigned ordinal=0;
    for(auto &instruction:instructions(function))sites[&instruction]=ordinal++;
    const auto *signature=prototype(function,image);
    for(auto &instruction:instructions(function)) {
      auto *call=dyn_cast<CallBase>(&instruction);if(!call)continue;
      std::string source,flagsText;bool terminal=false,declaredBug=false;
      if(call->getIntrinsicID()==Intrinsic::trap) {
        source="trap_intrinsic";declaredBug=true;
      } else if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
          assembly && StringRef(assembly->getAsmString()).contains("__bug_table")) {
        // Annotation inventory only, using the same flag operand convention
        // as plan/x86_ir_pass.cpp::BugFlags. This does not decode the asm or
        // prove Linux's exception dispatch, publication or object lifetime.
        source="bug_record_unknown";
        if(call->arg_size()==5)
          if(auto *flags=dyn_cast<ConstantInt>(call->getArgOperand(3));
              flags && flags->getBitWidth()<=64) {
            flagsText=std::to_string(flags->getZExtValue());
            declaredBug=!(flags->getZExtValue()&1);
            source=declaredBug ? "bug_record" : "warning_record";
          }
      } else if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
          assembly && isa_and_nonnull<UnreachableInst>(call->getNextNonDebugInstruction()) &&
          bareUd2(*call,*assembly)) {
        source="decoded_ud2";declaredBug=true;
      } else continue;
      ++annotations;
      terminal=isa_and_nonnull<UnreachableInst>(call->getNextNonDebugInstruction());
      bool candidate=declaredBug && terminal;
      auto prefix=[&](StringRef kind,StringRef guard,StringRef load) {
        out<<kind<<'\t'<<function.getName()<<'\t'<<sites[call]<<'\t'<<guard<<'\t'
            <<load<<'\t'<<source<<'\t'<<flagsText<<'\t'<<unsigned(terminal)<<'\t'<<unsigned(candidate)<<'\t';
      };
      prefix("annotation","","");out<<"\t\t\t\t\t\t\t0\n";
      std::set<BasicBlock *> predecessors;
      for(auto *bb:llvm::predecessors(call->getParent()))predecessors.insert(bb);
      for(auto *bb:predecessors) {
        auto *branch=dyn_cast<BranchInst>(bb->getTerminator());
        if(!branch || !branch->isConditional() || branch->getSuccessor(0)==branch->getSuccessor(1))continue;
        bool failed=branch->getSuccessor(0)==call->getParent();
        if(!dominance.dominates(BasicBlockEdge(bb,call->getParent()),call->getParent()))continue;
        bool continuing=!failed;
        SmallVector<Value *,16> pending{branch->getCondition()};SmallPtrSet<Value *,32> visited;
        while(!pending.empty()) {
          Value *value=pending.pop_back_val();if(!visited.insert(value).second)continue;
          auto *load=dyn_cast<LoadInst>(value);
          if(!load) {
            if(auto *operation=dyn_cast<Instruction>(value);operation && !isa<CallBase>(operation))
              for(auto &operand:operation->operands())if(!isa<BasicBlock>(operand))pending.push_back(operand.get());
            continue;
          }
          Type *type=load->getType();
          if(!type->isPointerTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64))continue;
          auto width=module->getDataLayout().getTypeStoreSize(type);
          if(width.isScalable() || !width.getFixedValue() || width.getFixedValue()>8)continue;
          unsigned bytes=width.getFixedValue();std::string property;
          if(type->isPointerTy()) {
            if(requiresNonnull(branch->getCondition(),continuing,load))property="nonnull";
          } else {
            unsigned bits=type->getIntegerBitWidth();ConstantRange full(bits,true);
            auto range=ebpfos::sourceGuardRange(branch->getCondition(),continuing,load,full);
            if(!range.isEmptySet() && !range.isFullSet() && range.getUnsignedMax().ult(full.getUnsignedMax()))
              property="unsigned_max="+std::to_string(range.getUnsignedMax().getZExtValue());
          }
          if(property.empty())continue;
          auto bindings=loadingBindings(load->getPointerOperand(),function,signature,image,true,bytes);
          std::set<std::pair<unsigned,uint64_t>> emitted;
          for(auto binding:bindings) {
            if(!binding.root || binding.offset<0)continue;
            std::set<unsigned> active;
            auto field=storedField(image,binding.root,binding.offset,bytes,active,type->isPointerTy());
            if(!field || !emitted.emplace(field->root,field->offset).second)continue;
            bool declaringField=btf_is_struct(image.type(field->root)) && !field->name.empty();
            prefix(declaringField ? "guard_field" : "guard_cell",
                std::to_string(sites[branch]),std::to_string(sites[load]));
            out<<field->root<<'\t'<<image.name(field->root)<<'\t'<<field->name<<'\t'
                <<field->offset<<'\t'<<bytes<<'\t'<<property<<'\t'<<unsigned(binding.unresolvedStorage)<<"\t0\n";
            ++fields;
            // A scalar/pointer type is shared by unrelated storage cells.
            // Only a declaring struct field identifies a universal subject.
            if(candidate && declaringField)candidateFields.emplace(field->root,field->offset);
          }
          if(emitted.empty()) {
            prefix("unresolved_guard_load",std::to_string(sites[branch]),std::to_string(sites[load]));
            out<<"\t\t\t\t"<<bytes<<'\t'<<property<<"\t1\t0\n";
          }
        }
      }
    }
  }
  unsigned readerRows=0,readerFunctions=0;std::set<std::string> selected;
  if(argc==5) {
    std::ifstream names(argv[4]);
    for(std::string name;std::getline(names,name);)if(!name.empty())selected.insert(name);
    for(auto &function:*module)if(!function.isDeclaration() && selected.count(function.getName().str())) {
      ++readerFunctions;const auto *signature=prototype(function,image);unsigned site=0;
      for(auto &instruction:instructions(function)) {
        unsigned current=site++;auto *load=dyn_cast<LoadInst>(&instruction);if(!load)continue;
        Type *type=load->getType();
        if(!type->isPointerTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64))continue;
        auto width=module->getDataLayout().getTypeStoreSize(type);
        if(width.isScalable() || !width.getFixedValue() || width.getFixedValue()>8)continue;
        unsigned bytes=width.getFixedValue();std::set<std::pair<unsigned,uint64_t>> emitted;
        for(auto binding:loadingBindings(load->getPointerOperand(),function,signature,image,true,bytes)) {
          if(!binding.root || binding.offset<0)continue;
          std::set<unsigned> active;
          auto field=storedField(image,binding.root,binding.offset,bytes,active,type->isPointerTy());
          if(!field || !candidateFields.count({field->root,field->offset}) ||
              !emitted.emplace(field->root,field->offset).second)continue;
          out<<"reader_field\t"<<function.getName()<<"\t\t\t"<<current
              <<"\tretained_reader\t\t0\t0\t"<<field->root<<'\t'<<image.name(field->root)<<'\t'
              <<field->name<<'\t'<<field->offset<<'\t'<<bytes<<"\t\t"<<unsigned(binding.unresolvedStorage)<<"\t0\n";
          ++readerRows;
        }
      }
    }
  }
  outs()<<"annotations="<<annotations<<" guard_observation_rows="<<fields<<" requested_readers="<<selected.size()
      <<" found_reader_functions="<<readerFunctions<<" reader_rows="<<readerRows<<" read_promotions=0\n";
}
