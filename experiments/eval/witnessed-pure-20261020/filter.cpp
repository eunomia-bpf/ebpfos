// SPDX-License-Identifier: GPL-2.0-only
// Keep executable pure fixtures before linking independent extraction units.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/IPO/Internalize.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "owned_memory.h"
#include <fstream>
#include <string>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc==5 && std::string(argv[1])=="--target-like") {
  LLVMContext context;SMDiagnostic diagnostic;
  auto reference=parseIRFile(argv[2],diagnostic,context),module=parseIRFile(argv[3],diagnostic,context);
  if(!reference || !module)return 4;
  module->setTargetTriple(reference->getTargetTriple());module->setDataLayout(reference->getDataLayout());
  std::error_code error;raw_fd_ostream out(argv[4],error,sys::fs::OF_None);if(error)return 5;WriteBitcodeToFile(*module,out);return 0;
 }
 bool pureVoid=argc==5 && std::string(argv[4])=="--pure-void";
 bool tnum=argc==5 && std::string(argv[4])=="--tnum-inputs";
 bool tables=argc==5 && std::string(argv[4])=="--owned-tables";
 bool sparseWrites=argc==5 && std::string(argv[4])=="--owned-sparse-writes";
 bool normalizedTime=argc==5 && std::string(argv[4])=="--normalized-time";
 bool writes=tables || sparseWrites || normalizedTime || argc==5 && std::string(argv[4])=="--owned-writes";
 bool volatileReads=argc==5 && std::string(argv[4])=="--owned-volatile";
 bool mapInputs=argc==5 && std::string(argv[4])=="--owned-map";
 bool sparse=mapInputs || volatileReads || sparseWrites || (argc==5 && std::string(argv[4])=="--owned-sparse");
 bool owned=writes || sparse || (argc==5 && std::string(argv[4])=="--owned-memory");
 if(argc!=4 && !owned && !pureVoid && !tnum)return 2;
 std::ifstream inputs(argv[1]);std::ofstream report(std::string(argv[3])+"/eligibility.csv");
 std::ofstream contracts(std::string(argv[3])+"/owned-inputs.csv");contracts<<"function,argument,bytes,alignment\n";
 report<<"function,reason\n";std::string line;
 while(std::getline(inputs,line)) {
  auto tab=line.find('\t');auto id=line.substr(0,tab),name=line.substr(tab+1);std::string reason;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=id=="missing"?nullptr:parseIRFile(std::string(argv[2])+"/"+id+".bc",diagnostic,context);
  auto *function=module?module->getFunction(name):nullptr;
  if(!function || function->isDeclaration())reason="no source body";
  else if(tnum && name!="tnum_step")reason="tnum recipe requires tnum_step";
  else if(normalizedTime && !normalizedTimeSignature(*function))reason="normalization recipe requires void(timespec64*,i64,i64)";
  else if(owned){std::map<unsigned,OwnedInput> inputs;reason=ownedInputs(*function,inputs,writes,nullptr,sparse,tables,volatileReads,mapInputs,sparseWrites,normalizedTime);}
  else if(!pureFixtureBody(*function))reason="needs owned memory or execution context; outside pure-body protocol";
  if(pureVoid && function && reason.empty() && !function->getReturnType()->isVoidTy())reason="non-void body; measured by separate protocol";
  if(function && reason.empty() && ((!(function->getReturnType()->isIntegerTy() && function->getReturnType()->getIntegerBitWidth()<=64) && !((writes || pureVoid) && function->getReturnType()->isVoidTy())) || function->isVarArg() || function->arg_size()>5))reason="unsupported value signature";
  if(tnum && function && reason.empty() && (function->arg_size()!=3 || !function->getReturnType()->isIntegerTy(64)))reason="tnum recipe requires three scalar words and scalar result";
  if(tnum && function && reason.empty())for(auto &arg:function->args())if(!arg.getType()->isIntegerTy(64))reason="tnum recipe requires i64 words";
  if(!owned && function && reason.empty())for(auto &arg:function->args())if(arg.getType()->isPointerTy() &&
    (arg.hasNonNullAttr() || arg.getDereferenceableBytes() || arg.hasAttribute(Attribute::ByVal) || arg.hasAttribute(Attribute::StructRet) || arg.hasAttribute(Attribute::InAlloca) || arg.hasAttribute(Attribute::ByRef) || arg.hasAttribute(Attribute::Preallocated))) reason="unused pointer requires allocated object; outside NULL-word protocol";
  if(function && reason.empty()) {
   for(auto &arg:function->args())if(!arg.getType()->isPointerTy() && (!arg.getType()->isIntegerTy() || arg.getType()->getIntegerBitWidth()>64))reason="unsupported value argument";
   for(auto &block:*function)for(auto &instruction:block)if(auto *call=dyn_cast<CallBase>(&instruction))if(call->isInlineAsm() && !(tnum && tnumRegisterAssembly(*call)) && !(normalizedTime && ownedLocalAssembly(*call)))reason="assembly needs separate execution-context protocol";
  }
  report<<name<<','<<reason<<'\n';
  if(!reason.empty())continue;
  if(owned){std::map<unsigned,OwnedInput> inputs;ownedInputs(*function,inputs,writes,nullptr,sparse,tables,volatileReads,mapInputs,false,normalizedTime);for(auto &item:inputs)contracts<<name<<','<<item.first<<','<<item.second.bytes<<','<<item.second.alignment<<'\n';}
  internalizeModule(*module,[&](const GlobalValue &value){return value.getName()==name;});
  ModuleAnalysisManager analyses;GlobalDCEPass().run(*module,analyses);
  std::error_code error;raw_fd_ostream out(std::string(argv[3])+"/"+id+".bc",error,sys::fs::OF_None);if(error)return 3;WriteBitcodeToFile(*module,out);
 }
}
