// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_barrier.h"
#include "asm_function_lifter.h"

namespace asm_lifter {
inline std::optional<unsigned> conditionCode(StringRef code) {
  if (!code.starts_with("{@cc") || !code.ends_with("}")) return {};
  StringRef name=code.drop_front(4).drop_back();
  static const char *names[][4]={{"o","","",""},{"no","","",""},
    {"b","c","nae",""},{"ae","nb","nc",""},{"e","z","",""},{"ne","nz","",""},
    {"be","na","",""},{"a","nbe","",""},{"s","","",""},{"ns","","",""},
    {"p","pe","",""},{"np","po","",""},{"l","nge","",""},{"ge","nl","",""},
    {"le","ng","",""},{"g","nle","",""}};
  for (unsigned n=0;n<16;++n) for (auto alias:names[n]) if (!name.empty() && name==alias) return n;
  return {};
}

struct InlineBindings {
  std::vector<BoundOperand> operands;
  SmallVector<Value *> arguments;
  FunctionRegisterABI abi;
  bool memoryClobber=false;
  unsigned labels=0;
  std::string failure;
  bool bind(CallBase &call,const InlineAsm &assembly) {
    auto fail=[&](Twine why) {failure=why.str();return false;};
    auto constraints=assembly.ParseConstraints();
    unsigned argument=0,output=0;
    std::set<unsigned> reserved,allocated;
    std::map<std::string,Value *> incoming;
    std::optional<unsigned> lateOutputBank;
    auto fixed=[](StringRef code)->std::optional<MachineRegister> {
      if (!code.starts_with("{") || !code.ends_with("}")) return {};
      std::string name=code.drop_front().drop_back().upper();
      if (name=="SP") name="RSP"; // LLVM's stack constraint names the register bank.
      return machineRegister(name);
    };
    for (const auto &constraint:constraints) for (StringRef code:constraint.Codes)
      if (auto reg=fixed(code)) reserved.insert(reg->index);
    auto assign=[&](BoundOperand &bound,unsigned bank,unsigned bits) {
      bound.reg="R"+std::to_string(bank); // expansion uses the architectural bank number
      bound.text=registerText(bank,bits);
    };
    auto scratch=[&]()->std::optional<unsigned> {
      for (unsigned bank:{8U,9U,10U,11U,12U,13U,14U,15U,0U,1U,2U,3U,6U,7U})
        if (!reserved.count(bank) && allocated.insert(bank).second) return bank;
      return {};
    };
    for (const auto &constraint:constraints) {
      if (constraint.isMultipleAlternative) return fail("multiple constraint alternatives");
      if (constraint.Type==InlineAsm::isLabel) {
        auto *branch=dyn_cast<CallBrInst>(&call);
        if (!branch || constraint.isIndirect || constraint.Codes.size()!=1 ||
            constraint.Codes.front()!="i" || labels>=branch->getNumIndirectDests())
          return fail("invalid control-flow label constraint");
        BoundOperand bound;bound.label=true;
        bound.text="__inline_mc_exit_"+std::to_string(++labels);
        bound.value=branch->getIndirectDestLabel(labels-1);
        operands.push_back(std::move(bound));continue;
      }
      if (constraint.Type==InlineAsm::isClobber) {
        for (StringRef code:constraint.Codes) {
          if (code=="{memory}") memoryClobber=true;
          else if ((!ebpfos::asmPseudoClobber(code) || code == "{memory}") && !fixed(code))
            return fail(Twine("unsupported clobber ")+code);
        }
        continue;
      }
      bool result=constraint.Type==InlineAsm::isOutput && !constraint.isIndirect;
      Type *type=nullptr;Value *value=nullptr;
      if (result) {
        if (auto *structure=dyn_cast<StructType>(call.getType())) {
          if (output>=structure->getNumElements()) return fail("output count mismatch");
          type=structure->getElementType(output);
        } else {if (output || call.getType()->isVoidTy()) return fail("output count mismatch");type=call.getType();}
      } else if (constraint.hasArg()) {
        if (argument>=call.arg_size()) return fail("input count mismatch");
        value=call.getArgOperand(argument++);type=value->getType();
      } else return fail("label constraint needs callbr control flow");
      if ((!type->isIntegerTy() || type->getIntegerBitWidth()>64) && !type->isPointerTy())
        return fail("non-scalar constraint type");
      unsigned bits=type->isPointerTy()?64:type->getIntegerBitWidth();
      bits=bits<=8?8:bits<=16?16:bits<=32?32:64;
      BoundOperand bound;bound.value=value;bool selected=false;
      std::optional<unsigned> flag;
      // Prefer a constant immediate when allowed; other legal choices are
      // register allocation decisions, not instruction semantics.
      if (!result && !constraint.isIndirect)
        for (StringRef code:constraint.Codes)
          if (code=="i" || code=="n" || code=="e" || code=="I" || code=="J" || code=="K" || code=="N") {
            if (auto *integer=dyn_cast<ConstantInt>(value)) {
              if (!acceptsImmediate(code,integer->getValue())) continue;
              bool unsignedClass=code=="I" || code=="J" || code=="N";
              bound.text="$"+(unsignedClass?std::to_string(integer->getZExtValue()):
                  std::to_string(integer->getSExtValue()));selected=true;break;
            } else if (code=="i" && isa<Constant>(value)) {
              // Retain a symbolic MC operand for inventory. Translation still
              // requires the usual typed relocation binding and rejects it.
              bound.text="$__inline_operand_"+std::to_string(operands.size());selected=true;break;
            }
          }
      for (StringRef code:constraint.Codes) {
        if (selected) break;
        unsigned tied;
        if (!code.getAsInteger(10,tied)) {
          if (result || tied>=operands.size() || operands[tied].reg.empty()) return fail("invalid tied constraint");
          bound=operands[tied];bound.value=value;selected=true;
        } else if (auto condition=conditionCode(code)) {
          if (!result || !type->isIntegerTy()) return fail("invalid condition output");
          flag=*condition;selected=true;
        } else if (constraint.isIndirect && (code=="m" || code=="o" || code=="V")) {
          if (!type->isPointerTy()) return fail("memory operand is not a pointer");
          // A non-early-clobber register output may share an input address:
          // the constraints promise that inputs are consumed before it is
          // written. Bind the real incoming address, so a fault before the
          // write preserves that register rather than inventing its value.
          auto bank=constraint.Type==InlineAsm::isInput && lateOutputBank &&
              !incoming.count("R"+std::to_string(*lateOutputBank))?
              lateOutputBank:scratch();
          if (!bank) return fail("register allocation exhausted");
          assign(bound,*bank,64);bound.address=bound.text;bound.text="("+bound.text+")";selected=true;
        } else if (auto reg=fixed(code)) {
          if (reg->shift) return fail("high-byte fixed constraint");
          assign(bound,reg->index,bits);selected=true;
        } else if (code=="r" || code=="q" || code=="R" || code=="l") {
          auto bank=scratch();if (!bank) return fail("register allocation exhausted");
          assign(bound,*bank,bits);selected=true;
          if (result && !constraint.isEarlyClobber && !constraint.hasMatchingInput())
            lateOutputBank=bank;
        }
      }
      if (!selected) return fail("unsupported operand constraint");
      if (result) {
        if (flag) {abi.conditionOutputs[output]=*flag;abi.outputs.push_back("");}
        else abi.outputs.push_back(StringRef(bound.text).drop_front().upper());
        ++output;
      }
      if (value && !bound.reg.empty()) {
        if (constraint.isIndirect && bound.address.empty()) return fail("indirect register constraint");
        if (auto previous=incoming.find(bound.reg);previous!=incoming.end() && previous->second!=value)
          return fail("overlapping inputs require equal register values");
        incoming[bound.reg]=value;
        if (auto *constant=dyn_cast<ConstantInt>(value))
          abi.constantInputs[arguments.size()]=constant;
        arguments.push_back(value);
        // A memory operand binds its address, not the loaded value.
        abi.inputs.push_back(constraint.isIndirect?StringRef(bound.address).drop_front().upper():StringRef(bound.text).drop_front().upper());
      }
      operands.push_back(std::move(bound));
    }
    unsigned expected=call.getType()->isVoidTy()?0:call.getType()->isStructTy()?call.getType()->getStructNumElements():1;
    unsigned expectedLabels=isa<CallBrInst>(call)?cast<CallBrInst>(call).getNumIndirectDests():0;
    return argument==call.arg_size() && output==expected && labels==expectedLabels?
        true:fail("constraint arity mismatch");
  }
};
} // namespace asm_lifter
