// SPDX-License-Identifier: GPL-2.0-only
// Read the original complete image; write only the selected derived units.
#include "idioms/closed_image_nonnull.h"
#include "whole_kernel/btf_function_names.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/IntrinsicInst.h"
using namespace llvm;
static DILocalVariable *parameter(Function &function,unsigned index) {
  auto *scope=function.getSubprogram();if(!scope)return nullptr;
  DILocalVariable *found=nullptr;bool conflict=false;
  auto inspect=[&](DILocalVariable *variable) {
    if(variable->getScope()==scope && variable->getArg()==index+1) {
      if(found && found!=variable)conflict=true;found=variable;
    }
  };
  for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
    inspect(variable);
  for(Instruction &instruction:instructions(function)) {
    if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(debug->getVariable());
    for(DPValue &debug:instruction.getDbgValueRange())inspect(debug.getVariable());
  }
  return conflict ? nullptr : found;
}
int main(int argc,char **argv) {
  if(argc!=4)return 1;
  LLVMContext context;SMDiagnostic error;auto image=parseIRFile(argv[1],error,context);
  auto input=MemoryBuffer::getFile(argv[2]);if(!image || !input)return 2;
  auto selection=json::parse(input.get()->getBuffer());
  if(!selection || !selection->getAsArray())return 3;
  auto facts=ebpfos::retainClosedImageNonnullArguments(*image);
  json::Array records;
  for(auto &row:*selection->getAsArray()) {
    auto *object=row.getAsObject();auto name=object->getString("function");auto id=object->getInteger("id");
    if(!name || !id)return 4;
    auto *source=image->getFunction(*name);if(!source || source->isDeclaration())return 5;
    std::string directory=std::string(argv[3])+"/"+std::to_string(*id);
    LLVMContext unitContext;auto unit=parseIRFile(directory+"/before-prefix.bc",error,unitContext);
    auto *target=unit ? unit->getFunction(*name) : nullptr;if(!target || target->isDeclaration())return 6;
    for(Argument &argument:source->args()) {
      unsigned index=argument.getArgNo();
      if(!source->getAttributes().hasParamAttr(index,ebpfos::ClosedImageNonnullAttribute))continue;
      auto *original=parameter(*source,index);
      auto *current=index<target->arg_size() ? parameter(*target,index) : nullptr;
      // Diagnostic replay only where the original physical pointer parameter
      // and its retained source debug identity survived preparation unchanged.
      bool mapped=source->arg_size()==target->arg_size() && original && current &&
          original->getName()==current->getName() && original->getLine()==current->getLine() &&
          (source->getSubprogram()->getName()==target->getSubprogram()->getName() ||
           target->getSubprogram()->getName()==wk::btfFunctionName(*name)) &&
          source->getSubprogram()->getFile()->getFilename()==target->getSubprogram()->getFile()->getFilename() &&
          argument.getType()->isPointerTy() && target->getArg(index)->getType()->isPointerTy() &&
          argument.getType()->getPointerAddressSpace()==target->getArg(index)->getType()->getPointerAddressSpace();
      if(mapped)target->addParamAttr(index,Attribute::get(unitContext,ebpfos::ClosedImageNonnullAttribute));
      records.push_back(json::Object{{"function",name->str()},{"argument",index},{"mapped",mapped},
          {"source_parameter",original ? original->getName().str() : "missing"},
          {"target_parameter",current ? current->getName().str() : "missing"},
          {"source_scope",source->getSubprogram()->getName().str()},
          {"target_scope",target->getSubprogram()->getName().str()}});
    }
    std::error_code failure;raw_fd_ostream output(directory+"/after-prefix.bc",failure);if(failure)return 7;
    WriteBitcodeToFile(*unit,output);
  }
  outs()<<json::Value(json::Object{{"inferred",facts.inferred},{"rounds",facts.rounds},{"selected",std::move(records)}})<<'\n';
}
