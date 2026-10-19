// SPDX-License-Identifier: GPL-2.0-only
// Actual BTF/Clang representation difference; this is a host compiler control.
#include "unit_types.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Module.h"
#include <cassert>
#include <iostream>
using namespace llvm;
int main() {
 LLVMContext context;Module module("integer-encodings",context);DIBuilder debug(module);
 auto basic=[&](unsigned bits,unsigned encoding){return debug.createBasicType("field",bits,encoding);};
 unsigned checks=0;
 for(auto a:{dwarf::DW_ATE_signed,dwarf::DW_ATE_signed_char,
             dwarf::DW_ATE_unsigned,dwarf::DW_ATE_unsigned_char,
             dwarf::DW_ATE_boolean,dwarf::DW_ATE_float,dwarf::DW_ATE_UTF})
  for(auto b:{dwarf::DW_ATE_signed,dwarf::DW_ATE_signed_char,
             dwarf::DW_ATE_unsigned,dwarf::DW_ATE_unsigned_char,
             dwarf::DW_ATE_boolean,dwarf::DW_ATE_float,dwarf::DW_ATE_UTF})
   for(unsigned width:{8,16}) {
    auto signedInteger=[](unsigned v){return v==dwarf::DW_ATE_signed||v==dwarf::DW_ATE_signed_char;};
    auto unsignedInteger=[](unsigned v){return v==dwarf::DW_ATE_unsigned||v==dwarf::DW_ATE_unsigned_char;};
    bool expected=width==8 && (a==b || (signedInteger(a)&&signedInteger(b)) ||
                                       (unsignedInteger(a)&&unsignedInteger(b)));
    std::set<std::pair<DIType*,DIType*>> seen;
    assert(component_link::sameSourceType(basic(8,a),basic(width,b),seen)==expected);++checks;
   }
 debug.finalize();std::cout<<checks<<" integer-encoding controls pass (host only)\n";
}
