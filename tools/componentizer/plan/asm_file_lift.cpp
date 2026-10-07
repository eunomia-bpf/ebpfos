// SPDX-License-Identifier: GPL-2.0-only
#include "asm_function_lifter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/JSON.h"
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include <iostream>
using namespace llvm;
using namespace asm_lifter;
namespace {
std::string fullRegister(StringRef constraint) {
  if (!constraint.consume_front("{") || !constraint.consume_back("}")) return {};
  std::string name=constraint.upper();
  auto reg=machineRegister(name);if (!reg) return {};
  static const char *base[]={"RAX","RCX","RDX","RBX","RSP","RBP","RSI","RDI"};
  return reg->index<8?base[reg->index]:"R"+std::to_string(reg->index);
}
bool inlineABI(CallBase &call,FunctionRegisterABI &abi) {
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly || !isa<CallInst>(call)) return false;
  for (auto &constraint:assembly->ParseConstraints()) {
    if (constraint.Type==InlineAsm::isClobber) continue;
    if (constraint.isIndirect || constraint.isMultipleAlternative || constraint.Codes.size()!=1) return false;
    StringRef code=constraint.Codes.front();std::string name=fullRegister(code);
    if (constraint.Type==InlineAsm::isOutput) {
      if (name.empty()) return false;abi.outputs.push_back(name);
    } else {
      if (name.empty()) {
        unsigned index=0;if (code.getAsInteger(10,index) || index>=abi.outputs.size()) return false;
        name=abi.outputs[index];
      }
      abi.inputs.push_back(name);
    }
  }
  return abi.inputs.size()==call.arg_size();
}
bool cABI(Function &function,FunctionRegisterABI &abi) {
  if (function.getCallingConv()!=CallingConv::C || function.isVarArg() || function.arg_size()>6) return false;
  static const char *arguments[]={"RDI","RSI","RDX","RCX","R8","R9"};
  for (unsigned i=0;i<function.arg_size();++i) abi.inputs.push_back(arguments[i]);
  if (!function.getReturnType()->isVoidTy()) abi.outputs.push_back("RAX");
  return true;
}
void debugInfo(Function &function,const object::ObjectFile &object,object::SymbolRef symbol) {
  auto dwarf=DWARFContext::create(object);
  auto section=cantFail(symbol.getSection());
  DILineInfo line=dwarf->getLineInfoForAddress({cantFail(symbol.getAddress()),section->getIndex()},
      DILineInfoSpecifier(DILineInfoSpecifier::FileLineInfoKind::AbsoluteFilePath));
  DIBuilder debug(*function.getParent());
  auto *file=debug.createFile(line.FileName,"");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"eBPFOS LLVM MC assembly lifter",false,"",0);
  SmallVector<Metadata *> types;
  std::function<DIType *(Type *)> type=[&](Type *value)->DIType * {
    if (value->isVoidTy()) return nullptr;
    if (value->isIntegerTy()) return debug.createBasicType("unsigned register",value->getIntegerBitWidth(),dwarf::DW_ATE_unsigned);
    if (value->isPointerTy()) return debug.createPointerType(nullptr,64);
    if (auto *structure=dyn_cast<StructType>(value)) {
      SmallVector<Metadata *> members;
      auto *layout=function.getParent()->getDataLayout().getStructLayout(structure);
      for (unsigned i=0;i<structure->getNumElements();++i) {
        Type *element=structure->getElementType(i);
        members.push_back(debug.createMemberType(file,"register"+std::to_string(i),file,line.Line,
            function.getParent()->getDataLayout().getTypeSizeInBits(element),
            function.getParent()->getDataLayout().getABITypeAlign(element).value()*8,
            layout->getElementOffsetInBits(i),DINode::FlagZero,type(element)));
      }
      return debug.createStructType(file,"asm_register_results",file,line.Line,layout->getSizeInBits(),
          layout->getAlignment().value()*8,DINode::FlagZero,nullptr,debug.getOrCreateArray(members));
    }
    return nullptr;
  };
  types.push_back(type(function.getReturnType()));
  for (auto &arg:function.args()) types.push_back(type(arg.getType()));
  auto *subroutine=debug.createSubroutineType(debug.getOrCreateTypeArray(types));
  auto *subprogram=debug.createFunction(unit,function.getName(),function.getName(),file,line.Line,
      subroutine,line.Line,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  function.setSubprogram(subprogram);
  for (auto &arg:function.args()) {
    std::string name="arg"+std::to_string(arg.getArgNo());arg.setName(name);
    auto *parameter=debug.createParameterVariable(subprogram,name,arg.getArgNo()+1,
        file,line.Line,type(arg.getType()),true);
    debug.insertDbgValueIntrinsic(&arg,parameter,debug.createExpression(),
        DILocation::get(function.getContext(),line.Line,0,subprogram),
        &*function.getEntryBlock().getFirstInsertionPt());
  }
  for (auto &block:function) for (auto &instruction:block)
    instruction.setDebugLoc(DILocation::get(function.getContext(),line.Line,0,subprogram));
  debug.finalize();
}
}
int main(int argc,char **argv) {
  if (argc!=6 && (argc!=7 || StringRef(argv[6])!="--no-inline")) {
    errs()<<"usage: asm-file-lift INPUT.bc OBJECT.o SYMBOLS.txt OUTPUT.bc REPORT.json [--no-inline]\n";return 2;
  }
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if (!module) {error.print(argv[0],errs());return 1;}
  auto binary=object::ObjectFile::createObjectFile(argv[2]);
  if (!binary) {errs()<<toString(binary.takeError());return 1;}
  auto &object=*binary->getBinary();
  ObjectDecoder decoder;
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
        if (!function) {
          abi=observed;
          function=Function::Create(assembly->getFunctionType(),GlobalValue::ExternalLinkage,name,*module);
        } else if (function->getFunctionType()!=assembly->getFunctionType() ||
                   abi.inputs!=observed.inputs || abi.outputs!=observed.outputs) {
          failure="incompatible caller register ABIs";break;
        }
        // Only an entire instructions-only single CALL can be rebound now.
        // Alternatives/side instructions retain their original obligations.
        SmallVector<MCInst> complete;
        if (parse(assembly->getAsmString(),complete,registers,opcodes,{},true) && complete.size()==1)
          callers.push_back(call);
      }
    } else if (!cABI(*function,abi)) failure="unsupported C ABI";
    if (symbol==object.symbol_end()) failure="function missing from assembled object";
    if (!function && failure.empty()) failure="no observed caller ABI";
    bool success=false;
    if (failure.empty()) {
      // Section-bearing objects cannot be treated as plain code. The image
      // census retains their records; function lifting must implement their
      // selected semantics before it can remove that obligation.
      auto functionSection=cantFail(symbol->getSection());
      uint64_t start=cantFail(symbol->getAddress());
      uint64_t size=object::ELFSymbolRef(*symbol).getSize();
      for (auto section:object.sections()) {
        StringRef sectionName=cantFail(section.getName());
        if (!sectionName.starts_with(".rela")) continue;
        if (!sectionName.contains("altinstructions") && !sectionName.contains("__ex_table") && !sectionName.contains("__jump_table")) continue;
        for (auto relocation:section.relocations()) {
          auto target=relocation.getSymbol();
          if (target==object.symbol_end()) continue;
          auto targetSection=cantFail(target->getSection());
          auto addend=object::ELFRelocationRef(relocation).getAddend();
          if (!addend) {failure=toString(addend.takeError());break;}
          uint64_t offset=cantFail(target->getAddress())+*addend;
          if (targetSection==functionSection && offset>=start && offset<start+size)
            failure="Linux section semantics remain open: "+sectionName.str();
        }
      }
      if (failure.empty()) success=liftObjectFunction(*function,object,*symbol,abi,decoder,failure);
      if (success) {
        debugInfo(*function,object,*symbol);
        // Measurement may retain real subprogram bodies for stock function
        // records; normal product compilation is free to inline them.
        if (argc==7) function->addFnAttr(Attribute::NoInline);
        for (auto *call:callers) {
          IRBuilder<> builder(call);auto *direct=builder.CreateCall(function,SmallVector<Value *>(call->args()));
          direct->setDebugLoc(call->getDebugLoc());call->replaceAllUsesWith(direct);call->eraseFromParent();
        }
      }
    }
    outcomes.push_back(json::Object{{"function",name},{"lifted",success},{"failure",failure},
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
