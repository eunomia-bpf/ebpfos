// SPDX-License-Identifier: GPL-2.0-only
#include "asm_file_binding.h"
#include "asm_register_results.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/JSON.h"
#include <iostream>
using namespace llvm;
using namespace asm_lifter;

int main(int argc,char **argv) {
  if (argc<6) {
    errs()<<"usage: asm-file-lift INPUT.bc OBJECT.o SYMBOLS.txt OUTPUT.bc REPORT.json [--no-inline] [--features FILE]\n";return 2;
  }
  bool noInline=false;std::optional<MachineFeatures> features;
  for (int i=6;i<argc;++i) {
    if (StringRef(argv[i])=="--no-inline") noInline=true;
    else if (StringRef(argv[i])=="--features" && i+1<argc) {
      auto parsed=readMachineFeatures(argv[++i]);
      if (!parsed) {errs()<<toString(parsed.takeError());return 2;}
      features=std::move(*parsed);
    } else {errs()<<"unknown/missing option: "<<argv[i]<<"\n";return 2;}
  }
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if (!module) {error.print(argv[0],errs());return 1;}
  auto binary=object::ObjectFile::createObjectFile(argv[2]);
  if (!binary) {errs()<<toString(binary.takeError());return 1;}
  auto &object=*binary->getBinary();
  ObjectDecoder decoder;
  SourceDirectionFlags directions({},features?&*features:nullptr);
  std::ifstream selection(argv[3]);std::string name;json::Array outcomes;
  bool all=true;
  while (std::getline(selection,name)) {
    if (name.empty()) continue;
    object::symbol_iterator symbol=object.symbol_end();
    for (auto candidate:object.symbols())
      if (cantFail(candidate.getName())==name && cantFail(candidate.getType())==object::SymbolRef::ST_Function) {
        symbol=object::symbol_iterator(candidate);break;
      }
    Function *function=module->getFunction(name);
    FunctionRegisterABI abi;
    std::vector<CallInst *> callers;
    json::Array callerContexts;
    std::string failure;
    if (!function) {
      // Discover a fixed-register ABI by structurally decoding the literal
      // CALL operand and parsing LLVM's constraints. Templates are not edited.
      for (auto &owner:*module) for (auto &block:owner) for (auto &instruction:block) {
        auto *call=dyn_cast<CallInst>(&instruction);
        auto *assembly=call?dyn_cast<InlineAsm>(call->getCalledOperand()):nullptr;
        if (!assembly) continue;
        bool named=false;
        SmallVector<MCInst> parsed;
        std::unique_ptr<MCRegisterInfo> registers;
        std::unique_ptr<MCInstrInfo> opcodes;
        auto inspect=[&](const MCInst &inst,const MCInstrInfo &info,const MCRegisterInfo &,
                         MCContext &,const MCSubtargetInfo &,const Target &) {
          if (!info.get(inst.getOpcode()).isCall() || inst.getNumOperands()!=1 || !inst.getOperand(0).isExpr()) return;
          if (auto *target=dyn_cast<MCSymbolRefExpr>(inst.getOperand(0).getExpr()))
            named|=target->getSymbol().getName()==name;
        };
        parse(assembly->getAsmString(),parsed,registers,opcodes,inspect);
        if (!named) continue;
        FunctionRegisterABI observed;
        if (!inlineABI(*call,observed)) {failure="caller ABI contains unbound constraints";break;}
        SmallVector<MCInst> complete;
        bool singleCall=parse(assembly->getAsmString(),complete,registers,opcodes,{},true) &&
            complete.size()==1 && opcodes->getName(complete.front().getOpcode())=="CALL64pcrel32" &&
            !complete.front().getFlags();
        observed.directionFlagClear=singleCall && directions.clearBefore(*call);
        callerContexts.push_back(json::Object{{"function",owner.getName()},
            {"single_direct_call",singleCall},{"direction_flag_clear",observed.directionFlagClear}});
        if (!function) {
          abi=observed;
          function=Function::Create(assembly->getFunctionType(),GlobalValue::ExternalLinkage,name,*module);
          function->addFnAttr("ebpfos.asm.register-abi");
        } else if (function->getFunctionType()!=assembly->getFunctionType() ||
                   abi.inputs!=observed.inputs || abi.outputs!=observed.outputs) {
          failure="incompatible caller register ABIs";break;
        }
        abi.directionFlagClear&=observed.directionFlagClear;
        // Only an entire instructions-only single CALL can be rebound now.
        // Alternatives/side instructions retain their original obligations.
        if (singleCall)
          callers.push_back(call);
      }
    } else if (!cABI(*function,abi)) failure="unsupported C ABI";
    if (symbol==object.symbol_end()) failure="function missing from assembled object";
    if (!function && failure.empty()) failure="no observed caller ABI";
    bool success=false;
    if (failure.empty()) {
      auto *prototype=function->getSubprogram()?function->getSubprogram()->getType():nullptr;
      success=liftObjectFunction(*function,object,*symbol,abi,decoder,failure,features?&*features:nullptr);
      if (success) {
        auto *entry=function;
        function=registerCallView(*entry,abi);
        if (function!=entry) {
          debugInfo(*entry,object,*symbol,prototype);
          if (noInline) entry->addFnAttr(Attribute::NoInline);
        }
        debugInfo(*function,object,*symbol,prototype);
        // Measurement may retain real subprogram bodies for stock function
        // records; normal product compilation is free to inline them.
        if (noInline) function->addFnAttr(Attribute::NoInline);
        for (auto *call:callers) {
          IRBuilder<> builder(call);auto *direct=builder.CreateCall(function,SmallVector<Value *>(call->args()));
          direct->setDebugLoc(call->getDebugLoc());call->replaceAllUsesWith(direct);call->eraseFromParent();
        }
      }
    }
    outcomes.push_back(json::Object{{"function",name},{"lifted",success},{"failure",failure},
      {"direction_flag_clear_on_entry",abi.directionFlagClear},
      {"caller_contexts",std::move(callerContexts)},
      {"rebound_single_call_sites",int64_t(success?callers.size():0)}});
    all&=success;
  }
  if (!module->getModuleFlag("Debug Info Version")) module->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  std::error_code io;raw_fd_ostream output(argv[4],io);if (io) {errs()<<io.message();return 1;}
  if (verifyModule(*module,&errs())) return 1;
  WriteBitcodeToFile(*module,output);
  raw_fd_ostream report(argv[5],io);if (io) {errs()<<io.message();return 1;}
  report<<formatv("{0:2}\n",json::Value(json::Object{{"schema",1},{"functions",std::move(outcomes)}}));
  return all?0:3;
}
