// SPDX-License-Identifier: GPL-2.0-only
// Inspect ELF symbols and LLVM operands in the address-binding regression.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Constants.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/Format.h"
#include <cassert>
#include <fstream>
#include <map>
using namespace llvm;
int main(int argc,char **argv) {
  assert(argc==4);
  if (StringRef(argv[1])=="--symbols") {
    auto image=object::ObjectFile::createObjectFile(argv[2]);assert(image);
    std::error_code error;raw_fd_ostream output(argv[3],error);assert(!error);
    for (const auto &symbol:image->getBinary()->symbols()) {
      auto name=symbol.getName();auto value=symbol.getAddress();assert(name && value);
      if (!name->empty()) output<<*name<<'\t'<<format_hex_no_prefix(*value,16)<<'\n';
    }
    return 0;
  }
  assert(StringRef(argv[1])=="--check");
  std::ifstream input(argv[3]);std::string name,hex;std::map<std::string,uint64_t> addresses;
  while(input>>name>>hex) addresses[name]=std::stoull(hex,nullptr,16);
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);assert(module);
  assert(!module->getNamedGlobal("address_marker"));
  for (StringRef name:{"allocated_zero","allocated_full","scalar_marker","wrong_marker","undefined_marker"}) {
    auto *global=module->getNamedGlobal(name);assert(global && global->getSection()==".ksyms");
  }
  auto *function=module->getFunction("address_value");assert(function);
  auto *result=cast<ReturnInst>(function->getEntryBlock().getTerminator());
  assert(cast<ConstantInt>(result->getReturnValue())->getZExtValue()==addresses.at("address_marker"));
  for (auto name:{"read_address","write_address"}) {
    bool found=false;
    for (auto &block:*module->getFunction(name)) for(auto &instruction:block) {
      Value *pointer=nullptr;
      if(auto *load=dyn_cast<LoadInst>(&instruction)) {assert(load->isVolatile());pointer=load->getPointerOperand();}
      if(auto *store=dyn_cast<StoreInst>(&instruction)) {assert(store->isVolatile());pointer=store->getPointerOperand();}
      if(!pointer)continue;
      auto *constant=cast<ConstantExpr>(pointer);assert(constant->getOpcode()==Instruction::IntToPtr);
      assert(cast<ConstantInt>(constant->getOperand(0))->getZExtValue()==addresses.at("address_marker"));found=true;
    }
    assert(found);
  }
  outs()<<"address bound; real objects, wrong image and undefined symbols retained; volatile loads/stores visible\n";
}
