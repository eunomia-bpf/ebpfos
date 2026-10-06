// SPDX-License-Identifier: GPL-2.0-only
// Classify inventory forms through the same constraint binder and MC lifter as P.
#include "asm_lifter.h"
#include "asm_string_store.h"
#include "asm_stack_call.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/Base64.h"
#include "llvm/Support/Error.h"
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

using namespace llvm;

static std::string decode(StringRef encoded) {
  std::vector<char> bytes;
  if (Error error = decodeBase64(encoded, bytes)) {
    consumeError(std::move(error));
    return {};
  }
  return {bytes.begin(), bytes.end()};
}

static Type *scalarType(StringRef name, LLVMContext &context) {
  if (name == "void") return Type::getVoidTy(context);
  if (name == "ptr") return PointerType::get(context, 0);
  if (name == "i8") return Type::getInt8Ty(context);
  if (name == "i16") return Type::getInt16Ty(context);
  if (name == "i32") return Type::getInt32Ty(context);
  if (name == "i64") return Type::getInt64Ty(context);
  return nullptr;
}

// Preflight sees the inventory before U runs. Model only U's removal of
// .smp_locks metadata so the opcode probe sees the instruction P will get.
// Actual IR still passes through u-section-conventions before p-x86-lower.
static std::string afterSmpLocks(StringRef body) {
  if (!body.contains(".smp_locks")) return body.str();
  std::string result;
  bool metadata = false;
  size_t cursor = 0;
  while (cursor < body.size()) {
    size_t end = body.find('\n', cursor);
    if (end == StringRef::npos) end = body.size();
    StringRef line = body.slice(cursor, end).trim();
    if (!metadata && line.starts_with(".pushsection") &&
        line.drop_front(StringRef(".pushsection").size()).ltrim().starts_with(
            ".smp_locks")) {
      metadata = true;
    } else if (metadata && line.starts_with(".pushsection")) {
      return body.str();
    } else if (metadata && line.starts_with(".popsection")) {
      metadata = false;
    } else if (!metadata) {
      result += body.slice(cursor, end).str();
      if (end < body.size()) result += '\n';
    }
    cursor = end + (end < body.size());
  }
  return metadata ? body.str() : result;
}

static void probe(const std::vector<std::string> &fields) {
  const std::string &id = fields[0];
  auto reject = [&] { std::cout << id << "\tno\t\n"; };
  if (fields[5] != "call") { reject(); return; }
  std::string body = afterSmpLocks(decode(fields[1]));
  std::string constraints = decode(fields[2]);
  std::string signature = decode(fields[3]);
  size_t open = signature.find(" (");
  if (open == std::string::npos || signature.back() != ')') {
    reject(); return;
  }
  LLVMContext context;
  Module module("mc-form-probe", context);
  // Typed effect declarations need the same debug compile-unit context as
  // real linked IR. This probe still uses synthetic operands; P repeats its
  // operand/provenance checks on the real source before emitting BPF.
  DIBuilder debug(module);
  auto *file = debug.createFile("mc-form-probe", "");
  debug.createCompileUnit(dwarf::DW_LANG_C11, file, "mc-form-probe", false, "", 0);
  debug.finalize();
  GlobalVariable *gsGlobal = nullptr;
  if (StringRef(body).contains("%gs:")) {
    // Probe the MC opcode with a valid per-CPU memory operand. The real pass
    // repeats this provenance check at every IR site before lifting it.
    gsGlobal = new GlobalVariable(module, Type::getInt64Ty(context), false,
        GlobalValue::ExternalLinkage, nullptr, "probe_percpu");
    gsGlobal->setSection(".data..percpu");
    gsGlobal->setAlignment(Align(8));
  }
  StringRef resultText = StringRef(signature).take_front(open);
  Type *result = scalarType(resultText, context);
  if (resultText == "{ i8, i64 }")
    result = StructType::get(Type::getInt8Ty(context),
                             Type::getInt64Ty(context));
  if (resultText == "{ i8, i32 }")
    result = StructType::get(Type::getInt8Ty(context),
                             Type::getInt32Ty(context));
  if (resultText == "{ i64, i64 }")
    result = StructType::get(Type::getInt64Ty(context),
                             Type::getInt64Ty(context));
  if (resultText == "{ i64, ptr }")
    result = StructType::get(Type::getInt64Ty(context),
                             PointerType::get(context, 0));
  if (resultText == "{ i64, ptr, i64 }")
    result = StructType::get(Type::getInt64Ty(context),
                             PointerType::get(context, 0),
                             Type::getInt64Ty(context));
  for (unsigned bits : {8U, 16U, 32U, 64U})
    if (resultText == "{ ptr, i" + std::to_string(bits) + ", i64 }")
      result = StructType::get(PointerType::get(context, 0),
                               IntegerType::get(context, bits),
                               Type::getInt64Ty(context));
  if (!result) { reject(); return; }
  StringRef argumentsText = StringRef(signature).drop_front(open + 2).drop_back();
  SmallVector<Type *> types;
  if (!argumentsText.empty()) {
    SmallVector<StringRef> parts;
    argumentsText.split(parts, ", ");
    for (StringRef part : parts) {
      Type *type = scalarType(part, context);
      if (!type) { reject(); return; }
      types.push_back(type);
    }
  }
  auto *type = FunctionType::get(result, types, false);
  auto *function = Function::Create(type, GlobalValue::ExternalLinkage,
                                    "probe", module);
  auto *block = BasicBlock::Create(context, "entry", function);
  IRBuilder<> builder(block);
  auto *assembly = InlineAsm::get(type, body, constraints, fields[4] == "1");
  SmallVector<Value *> arguments;
  auto current = function->arg_begin();
  Value *firstMemory = nullptr;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (!constraint.hasArg()) continue;
    if (current == function->arg_end()) { reject(); return; }
    Value *value = &*current++;
    if (constraint.isIndirect && constraint.Codes.size() == 1 &&
        constraint.Codes[0] == "m") {
      if (gsGlobal) value = gsGlobal;
      if (constraint.Type == InlineAsm::isOutput && !firstMemory)
        firstMemory = value;
      else if (constraint.Type == InlineAsm::isInput && firstMemory)
        value = firstMemory;
    }
    // An immediate is a real compile-time constant at an inventory site.
    // Use one to test whether the same opcode can be lifted.
    if (constraint.Type == InlineAsm::isInput &&
        constraint.Codes.size() == 1 &&
        (constraint.Codes[0] == "i" || constraint.Codes[0] == "I" ||
         constraint.Codes[0] == "n") && value->getType()->isIntegerTy())
      value = ConstantInt::get(value->getType(),
          result->isStructTy() && result->getStructNumElements() == 3 &&
          result->getStructElementType(1)->isIntegerTy() ?
          result->getStructElementType(1)->getIntegerBitWidth() / 8 : 1);
    arguments.push_back(value);
  }
  if (arguments.size() != types.size()) { reject(); return; }
  auto *call = builder.CreateCall(assembly, arguments);
  if (result->isVoidTy()) builder.CreateRetVoid();
  // The inventory does not record value uses. Probe a no-input scalar as
  // dead; the production pass checks every actual use before dropping LEA.
  else if (result->isIntegerTy(64) && arguments.empty())
    builder.CreateRet(PoisonValue::get(result));
  else builder.CreateRet(call);
  std::string callTarget;
  if (asm_lifter::stackCallTarget(call, callTarget)) {
    // The inventory records neither wrapper bytes nor its native prototype.
    // Name the opcode for ranking, without claiming the ABI proof is ready.
    std::cout << id << "\tno\tCALL64pcrel32\n";
    return;
  }
  std::string memoryOpcode;
  if (asm_lifter::liftStringStore(call, assembly, &memoryOpcode)) {
    std::cout << id << "\tyes\t" << memoryOpcode << '\n';
    return;
  }
  if (asm_lifter::liftUserRead(call, assembly)) {
    std::cout << id << "\tyes\tCALL64pcrel32\n";
    return;
  }
  if (asm_lifter::liftDeadLea(call, assembly, &memoryOpcode)) {
    std::cout << id << "\tyes\t" << memoryOpcode << '\n';
    return;
  }
  if (asm_lifter::liftWideMultiply(call, assembly, &memoryOpcode)) {
    std::cout << id << "\tyes\t" << memoryOpcode << '\n';
    return;
  }
  if (asm_lifter::liftCmpxchg(call, assembly, &memoryOpcode)) {
    std::cout << id << "\tyes\t" << memoryOpcode << '\n';
    return;
  }
  if (asm_lifter::liftXadd(call, assembly, &memoryOpcode)) {
    std::cout << id << "\tyes\t" << memoryOpcode << '\n';
    return;
  }
  if (asm_lifter::liftMemoryRmw(call, assembly, &memoryOpcode)) {
    std::cout << id << "\tyes\t" << memoryOpcode << '\n';
    return;
  }
  if (asm_lifter::liftMemoryMove(call, assembly, &memoryOpcode)) {
    std::cout << id << "\tyes\t" << memoryOpcode << '\n';
    return;
  }
  if (asm_lifter::liftMemoryLoad(call, assembly, &memoryOpcode)) {
    std::cout << id << "\tyes\t" << memoryOpcode << '\n';
    return;
  }

  std::vector<asm_lifter::BoundOperand> bound;
  std::map<std::string, Value *> registers;
  std::string expanded;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!asm_lifter::bindOperands(*assembly, *call, bound, registers) ||
      !asm_lifter::expand(body, bound, expanded) ||
      !asm_lifter::parse(expanded, instructions, registerInfo, instructionInfo)) {
    reject(); return;
  }
  std::string opcodes;
  for (const MCInst &instruction : instructions) {
    if (!opcodes.empty()) opcodes += ',';
    opcodes += instructionInfo->getName(instruction.getOpcode());
  }
  bool lifted = asm_lifter::lift(call, assembly);
  std::cout << id << '\t' << (lifted ? "yes" : "no") << '\t'
            << opcodes << '\n';
}

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::vector<std::string> fields;
    std::stringstream input(line);
    std::string field;
    while (std::getline(input, field, '\t')) fields.push_back(field);
    if (fields.size() == 6) probe(fields);
  }
}
