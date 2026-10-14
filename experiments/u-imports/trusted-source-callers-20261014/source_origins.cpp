// SPDX-License-Identifier: GPL-2.0-only
// Read-only diagnostic of the operands at WK's recorded rejected call.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
static json::Value origin(Value *value,const DataLayout &layout,unsigned depth=0) {
 json::Object out{{"value",value->hasName() ? value->getName().str() : ""}};
 if(depth>20){out["kind"]="unresolved";return out;}
 if(auto *argument=dyn_cast<Argument>(value)) {
  out["kind"]="formal";out["index"]=argument->getArgNo();
 } else if(auto *gep=dyn_cast<GEPOperator>(value)) {
  APInt offset(layout.getIndexTypeSizeInBits(gep->getType()),0);
  out["kind"]="address";
  if(gep->accumulateConstantOffset(layout,offset) && offset.isSignedIntN(64))out["offset"]=offset.getSExtValue();
  out["base"]=origin(gep->getPointerOperand(),layout,depth+1);
 } else if(auto *load=dyn_cast<LoadInst>(value)) {
  out["kind"]="reload";out["atomic"]=load->isAtomic();out["volatile"]=load->isVolatile();
  out["cell"]=origin(load->getPointerOperand(),layout,depth+1);
 } else if(auto *call=dyn_cast<CallBase>(value)) {
  out["kind"]=call->isInlineAsm() ? "assembly_result" : "call_result";
  if(auto *function=call->getCalledFunction())out["callee"]=function->getName().str();
  else if(auto *constant=dyn_cast<ConstantExpr>(call->getCalledOperand());constant && constant->getOpcode()==Instruction::IntToPtr)
   if(auto *number=dyn_cast<ConstantInt>(constant->getOperand(0)))out["helper"]=number->getZExtValue();
 } else if(auto *cast=dyn_cast<CastInst>(value)) {
  out["kind"]="cast";out["opcode"]=cast->getOpcodeName();out["base"]=origin(cast->getOperand(0),layout,depth+1);
 } else if(auto *extract=dyn_cast<ExtractValueInst>(value)) {
  out["kind"]="aggregate_result";out["base"]=origin(extract->getAggregateOperand(),layout,depth+1);
 } else if(auto *global=dyn_cast<GlobalValue>(value)) {
  out["kind"]="global";out["symbol"]=global->getName().str();
 } else out["kind"]="unresolved";
 return out;
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 auto *root=module->getFunction(argv[2]);if(!root || root->isDeclaration())return 4;
 unsigned index=unsigned(std::stoul(argv[4]));json::Array matches;
 for(Instruction &instruction:instructions(root))if(auto *call=dyn_cast<CallBase>(&instruction)) {
  auto *callee=call->getCalledFunction();
  if(!callee || callee->getName()!=argv[3] || index>=call->arg_size())continue;
  json::Object row{{"callee",callee->getName().str()},{"argument",index},{"origin",origin(call->getArgOperand(index),module->getDataLayout())}};
  std::string printed;raw_string_ostream stream(printed);call->print(stream);row["call"]=stream.str();matches.push_back(std::move(row));
 }
 outs()<<json::Value(json::Object{{"function",root->getName().str()},{"matches",std::move(matches)}})<<'\n';
}
