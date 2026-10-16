// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// One checked descriptor parser for compiler packet joins and native exports.
#include <llvm/IR/Function.h>
#include <llvm/ADT/SmallVector.h>
#include <string>
namespace component_link::compiled_import {
using namespace llvm;
struct PacketImport {
 SmallVector<unsigned,5> registers,indices,widths;
 SmallVector<std::string,5> flags;
};
static bool packetLayout(const Function &old,unsigned count,PacketImport &plan) {
 auto attr=old.getFnAttribute("ebpfos.scalar-tail");
 if(old.isVarArg())return false;
 if(!attr.isStringAttribute()){
  if(old.arg_size()!=count)return false;
  for(unsigned i=0;i<count;++i)plan.registers.push_back(i);
  return true;
 }
 StringRef text=attr.getValueAsString();if(!text.consume_front("r") || !text.contains(';'))return false;
 auto first=text.split(';');text=first.second;
 SmallVector<StringRef,5> registers;first.first.split(registers,',',-1,false);
 SmallVector<bool,5> seen(count,false);
 for(auto item:registers){
  unsigned index;if(item.getAsInteger(10,index) || index>=seen.size() || seen[index])return false;
  seen[index]=true;plan.registers.push_back(index);
 }
 while(!text.empty()){
  if(!text.contains(';'))return false;
  auto field=text.split(';');text=field.second;auto item=field.first.split(':');
  unsigned index,width;StringRef bits=item.second;
  if(item.first.getAsInteger(10,index) || index>=seen.size() || seen[index] || !bits.consume_front("i"))return false;
  auto digits=bits.take_while([](char c){return c>='0'&&c<='9';});
  if(digits.getAsInteger(10,width) || !width || width>64)return false;
  bits=bits.drop_front(digits.size());StringRef remaining=bits;
  remaining.consume_front("s");remaining.consume_front("z");remaining.consume_front("r");
  if(!remaining.empty() || (bits.contains('s') && bits.contains('z')))return false;
  seen[index]=true;plan.indices.push_back(index);plan.widths.push_back(width);plan.flags.push_back(bits.str());
 }
 if(plan.indices.empty() || old.arg_size()!=plan.registers.size()+1 ||
    llvm::any_of(seen,[](bool value){return !value;}))return false;
 return true;
}
}
