// SPDX-License-Identifier: GPL-2.0-only
// Interpret x86 metadata-only sections before the instruction lifter runs.
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Metadata.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/raw_ostream.h"
#include <cctype>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <fstream>
#include <map>
#include <optional>
#include <sstream>
#include <string>

using namespace llvm;

namespace {

// .smp_locks names an x86 boot-time patch site; the lock instruction remains
// executable. .discard.* carries objtool/annotation data, not instructions.
static bool metadataSection(StringRef statement) {
  statement = statement.trim();
  if (!statement.consume_front(".pushsection")) return false;
  statement = statement.ltrim();
  return statement.starts_with(".smp_locks") ||
         statement.starts_with(".discard.");
}

static std::string withoutMetadataSections(StringRef assembly) {
  if (!assembly.contains(".smp_locks") && !assembly.contains(".discard."))
    return assembly.str();
  std::string out;
  SmallVector<bool, 4> sectionStack;
  bool discard = false;
  size_t cursor = 0;
  while (cursor < assembly.size()) {
    size_t end = assembly.find_first_of(";\n", cursor);
    if (end == StringRef::npos) end = assembly.size();
    StringRef piece = assembly.slice(cursor, end);
    char separator = end < assembly.size() ? assembly[end] : '\0';
    StringRef statement = piece.trim();
    // A label before a same-line annotation still belongs to the text.
    size_t colon = statement.find(':');
    bool keptLabel = colon != StringRef::npos &&
        statement.take_front(colon).trim().find_first_not_of(
            "0123456789") == StringRef::npos;
    if (keptLabel) {
      if (!discard) {
        out += piece.take_front(piece.find(':') + 1).str();
        out += ' ';
      }
      statement = statement.drop_front(colon + 1).trim();
    }
    if (metadataSection(statement)) {
      sectionStack.push_back(discard);
      discard = true;
    } else if (statement.starts_with(".pushsection")) {
      sectionStack.push_back(discard);
      if (!discard) { out += piece.str(); if (separator) out += separator; }
    } else if (statement.starts_with(".popsection") && !sectionStack.empty()) {
      bool wasDiscard = discard;
      discard = sectionStack.pop_back_val();
      if (!wasDiscard) { out += piece.str(); if (separator) out += separator; }
    } else if (!discard) {
      // Preserve the executable text verbatim, including separators.
      out += keptLabel ? statement.str() : piece.str();
      if (separator) out += separator;
    }
    cursor = end + (separator != '\0');
  }
  // An unmatched section must remain untouched; dropping it could change
  // following module assembly and is therefore not a valid interpretation.
  return sectionStack.empty() ? out : assembly.str();
}

// alt_instr::ft_flags is [flags:16][cpuid:16] in alternative.h. The assembly
// expressions emitted by its macros use ordinary constant arithmetic.
class ConstantExpression {
  StringRef input;
  size_t pos = 0;

  void space() {
    while (pos < input.size() && std::isspace(input[pos])) ++pos;
  }
  bool take(StringRef token) {
    space();
    if (!input.substr(pos).starts_with(token)) return false;
    pos += token.size();
    return true;
  }
  std::optional<uint32_t> atom() {
    space();
    if (take("(")) {
      auto value = bitOr();
      return value && take(")") ? value : std::nullopt;
    }
    size_t start = pos;
    while (pos < input.size() && std::isdigit(input[pos])) ++pos;
    if (start == pos) return std::nullopt;
    uint64_t value = 0;
    if (input.slice(start, pos).getAsInteger(10, value) || value > UINT32_MAX)
      return std::nullopt;
    return static_cast<uint32_t>(value);
  }
  std::optional<uint32_t> multiply() {
    auto value = atom();
    while (value && take("*")) {
      auto rhs = atom();
      if (!rhs || uint64_t(*value) * *rhs > UINT32_MAX) return std::nullopt;
      value = *value * *rhs;
    }
    return value;
  }
  std::optional<uint32_t> add() {
    auto value = multiply();
    while (value && take("+")) {
      auto rhs = multiply();
      if (!rhs || uint64_t(*value) + *rhs > UINT32_MAX) return std::nullopt;
      value = *value + *rhs;
    }
    return value;
  }
  std::optional<uint32_t> shift() {
    auto value = add();
    while (value && take("<<")) {
      auto rhs = add();
      if (!rhs || *rhs >= 32 || *value > (UINT32_MAX >> *rhs))
        return std::nullopt;
      value = *value << *rhs;
    }
    return value;
  }
  std::optional<uint32_t> bitOr() {
    auto value = shift();
    while (value && (take("|") || take("$|"))) {
      auto rhs = shift();
      if (!rhs) return std::nullopt;
      value = *value | *rhs;
    }
    return value;
  }

public:
  explicit ConstantExpression(StringRef text) : input(text) {}
  std::optional<uint32_t> value() {
    auto result = bitOr();
    space();
    return result && pos == input.size() ? result : std::nullopt;
  }
};

static std::map<unsigned, bool> cpuFeatures() {
  std::map<unsigned, bool> bits{{117, true}}; // X86_FEATURE_ALWAYS
  const char *path = std::getenv("U_SECTION_FEATURES");
  if (!path) return bits;
  std::ifstream file(path);
  if (!file) report_fatal_error(Twine("cannot read CPU feature vector: ") + path);
  std::string line;
  while (std::getline(file, line)) {
    if (line.empty() || line[0] == '#') continue;
    std::istringstream row(line);
    unsigned bit, present;
    if (!(row >> bit >> present) || present > 1 || bit >= 65536)
      report_fatal_error("invalid CPU feature vector row");
    if (bit == 117 && present != 1)
      report_fatal_error("X86_FEATURE_ALWAYS must be present");
    bits[bit] = present;
  }
  return bits;
}

// Interpret a single alt_instr entry only when both instruction ranges and
// its feature value are explicit. Nested entries and symbolic operands are
// left for a later pass revision, rather than guessing a selected variant.
static std::optional<std::string> selectAlternative(
    StringRef body, const std::map<unsigned, bool> &features) {
  if (body.count(".pushsection .altinstructions") != 1 ||
      body.count(".pushsection .altinstr_replacement") != 1 ||
      body.contains(".altinstr_aux") || body.contains("__ex_table"))
    return std::nullopt;
  constexpr StringLiteral oldMarker("# ALT: oldinstr\n");
  if (!body.starts_with(oldMarker)) return std::nullopt;
  size_t oldLabel = body.find("771:", oldMarker.size());
  if (oldLabel == StringRef::npos) return std::nullopt;
  size_t oldStart = body.find('\n', oldLabel);
  if (oldStart == StringRef::npos) return std::nullopt;
  size_t oldEnd = body.find("\n772:", oldStart);
  if (oldEnd == StringRef::npos) return std::nullopt;
  size_t newComment = body.find("# ALT: replacement", oldEnd);
  if (newComment == StringRef::npos) return std::nullopt;
  size_t newLabel = body.find("774:", newComment);
  if (newLabel == StringRef::npos) return std::nullopt;
  size_t newStart = body.find('\n', newLabel);
  if (newStart == StringRef::npos) return std::nullopt;
  size_t newEnd = body.find("\n775:", newStart);
  if (newEnd == StringRef::npos) return std::nullopt;
  size_t finalPop = body.find(".popsection", newEnd);
  if (finalPop == StringRef::npos ||
      !body.drop_front(finalPop + strlen(".popsection")).trim().empty())
    return std::nullopt;
  if (!body.slice(oldLabel + strlen("771:"), oldStart).trim().empty() ||
      !body.slice(newLabel + strlen("774:"), newStart).trim().empty() ||
      !body.slice(newEnd + strlen("\n775:"), finalPop).trim().empty())
    return std::nullopt;
  size_t tableStart = body.find(".pushsection .altinstructions", oldEnd);
  size_t tableEnd = body.find(".popsection", tableStart);
  if (tableStart == StringRef::npos || tableEnd == StringRef::npos ||
      tableEnd > newStart) return std::nullopt;
  StringRef entry = body.slice(tableStart, tableEnd);
  if (!entry.contains(".long 771b - .") ||
      !entry.contains(".long 774f - .")) return std::nullopt;
  size_t valueStart = entry.find(".4byte ");
  if (valueStart == StringRef::npos) return std::nullopt;
  valueStart += strlen(".4byte ");
  size_t valueEnd = entry.find('\n', valueStart);
  if (valueEnd == StringRef::npos) return std::nullopt;
  auto encoded = ConstantExpression(entry.slice(valueStart, valueEnd)).value();
  if (!encoded) return std::nullopt;
  unsigned bit = *encoded & 0xffff, flags = *encoded >> 16;
  if (flags & ~1U) return std::nullopt; // only ALT_FLAG_NOT is understood
  auto present = features.find(bit);
  if (present == features.end()) return std::nullopt;
  bool replace = present->second ^ bool(flags & 1);
  StringRef selected = replace ?
      body.slice(newStart + 1, newEnd) :
      body.slice(oldStart + 1, oldEnd);
  return selected.trim().str();
}

// An outer exception entry may span a single alternative. Keep its from/to
// labels and data unchanged: boot patching changes the instruction at label
// 1, while the exception handler still owns the fault edge to label 2.
static std::optional<std::string> selectAlternativeWithExceptionTable(
    StringRef body, const std::map<unsigned, bool> &features) {
  if (!body.ltrim().starts_with("1:") ||
      body.count(".pushsection __ex_table") != 1 ||
      body.count(".pushsection .altinstructions") != 1) return std::nullopt;
  size_t tableStart = body.find(".pushsection __ex_table");
  StringRef before = body.take_front(tableStart).trim();
  if (!before.consume_front("1:") || !before.consume_back("2:"))
    return std::nullopt;
  StringRef table = body.drop_front(tableStart);
  size_t tableEnd = table.find(".popsection");
  if (tableEnd == StringRef::npos ||
      !table.drop_front(tableEnd + strlen(".popsection")).trim().empty() ||
      table.count(".long ") != 3 ||
      !table.contains(".long (1b) - .") ||
      !table.contains(".long (2b) - .")) return std::nullopt;
  auto selected = selectAlternative(before.trim(), features);
  if (!selected) return std::nullopt;
  return "1:\n\t" + *selected + "\n2:\n" + table.str();
}

// ALTERNATIVE_2 expands to two descriptors for one text site. The pinned
// kernel's analyze_patch_site() chooses the last eligible descriptor, so a
// known second feature can decide the result even when the first is unknown.
static std::optional<std::string> selectNestedAlternative(
    StringRef body, const std::map<unsigned, bool> &features) {
  if (!body.starts_with("# ALT: oldinstr\n") ||
      body.count(".pushsection .altinstructions") != 2 ||
      body.count(".pushsection .altinstr_replacement") != 2 ||
      body.contains(".altinstr_aux") || body.contains("__ex_table"))
    return std::nullopt;
  size_t firstLabel = body.find("771:");
  size_t innerLabel = body.find("771:", firstLabel + strlen("771:"));
  size_t oldEnd = body.find("\n772:", innerLabel);
  if (firstLabel == StringRef::npos || innerLabel == StringRef::npos ||
      oldEnd == StringRef::npos ||
      !body.slice(firstLabel + strlen("771:"), innerLabel).trim().equals(
          "# ALT: oldinstr")) return std::nullopt;
  std::string selected = body.slice(innerLabel + strlen("771:"), oldEnd).trim().str();
  bool uncertain = false;
  size_t cursor = oldEnd;
  for (unsigned entryIndex = 0; entryIndex < 2; ++entryIndex) {
    size_t tableStart = body.find(".pushsection .altinstructions", cursor);
    size_t tableEnd = body.find(".popsection", tableStart);
    size_t replacement = body.find(".pushsection .altinstr_replacement", tableEnd);
    size_t marker = body.find("# ALT: replacement", replacement);
    size_t label = body.find("774:", marker);
    size_t newStart = body.find('\n', label);
    if (newStart != StringRef::npos) ++newStart;
    size_t newEnd = body.find("\n775:", newStart);
    size_t end = body.find(".popsection", newEnd);
    if (tableStart == StringRef::npos || tableEnd == StringRef::npos ||
        replacement == StringRef::npos || marker == StringRef::npos ||
        label == StringRef::npos || newStart == StringRef::npos ||
        newEnd == StringRef::npos || end == StringRef::npos ||
        tableStart > tableEnd || tableEnd > replacement || replacement > marker ||
        marker > label || label > newEnd || newEnd > end) return std::nullopt;
    StringRef table = body.slice(tableStart, tableEnd);
    if (!table.contains(".long 771b - .") ||
        !table.contains(".long 774f - .")) return std::nullopt;
    size_t valueStart = table.find(".4byte ");
    if (valueStart == StringRef::npos || table.count(".4byte ") != 1)
      return std::nullopt;
    valueStart += strlen(".4byte ");
    size_t valueEnd = table.find('\n', valueStart);
    if (valueEnd == StringRef::npos) return std::nullopt;
    auto encoded = ConstantExpression(table.slice(valueStart, valueEnd)).value();
    if (!encoded || (*encoded >> 16 & ~1U)) return std::nullopt;
    unsigned bit = *encoded & 0xffff, flags = *encoded >> 16;
    auto present = features.find(bit);
    if (present == features.end()) {
      uncertain = true;
    } else if (present->second ^ bool(flags & 1)) {
      selected = body.slice(newStart, newEnd).trim().str();
      uncertain = false;
    }
    cursor = end + strlen(".popsection");
  }
  return !uncertain && body.drop_front(cursor).trim().empty() ?
      std::optional<std::string>(selected) : std::nullopt;
}

// _static_cpu_has()'s ALTERNATIVE_TERNARY has an auxiliary fallback test.
// When the feature operand is a constant covered by the target CPU vector,
// the boot-patched text is either empty (fallthrough) or jumps to t_no.
static bool lowerAuxFeature(CallBrInst *branch, StringRef body,
                            const std::map<unsigned, bool> &features) {
  if (!branch->getType()->isVoidTy() || branch->arg_size() != 3 ||
      branch->getNumIndirectDests() != 2 ||
      body.count(".pushsection .altinstructions") != 2 ||
      body.count(".pushsection .altinstr_replacement") != 2 ||
      body.count(".pushsection .altinstr_aux") != 1 ||
      body.contains("__ex_table") || body.count("jmp 6f") != 1 ||
      body.count("jmp ${4:l}") != 2 ||
      !body.contains("testb $1, ${2:a}") ||
      !body.contains("jnz ${3:l}")) return false;
  auto *feature = dyn_cast<ConstantInt>(branch->getArgOperand(0));
  if (!feature || feature->getValue().ugt(65535)) return false;
  auto present = features.find(feature->getZExtValue());
  if (present == features.end()) return false;

  SmallVector<StringRef, 2> entries;
  size_t cursor = 0;
  for (unsigned i = 0; i < 2; ++i) {
    size_t start = body.find(".pushsection .altinstructions", cursor);
    size_t end = body.find(".popsection", start);
    if (start == StringRef::npos || end == StringRef::npos) return false;
    entries.push_back(body.slice(start, end));
    cursor = end + strlen(".popsection");
  }
  auto entryValue = [](StringRef entry) -> std::optional<StringRef> {
    size_t start = entry.find(".4byte ");
    if (start == StringRef::npos || entry.count(".4byte ") != 1)
      return std::nullopt;
    start += strlen(".4byte ");
    size_t end = entry.find('\n', start);
    return end == StringRef::npos ? std::nullopt :
        std::optional<StringRef>(entry.slice(start, end).trim());
  };
  auto inner = entryValue(entries[0]), outer = entryValue(entries[1]);
  if (!inner || !outer || ConstantExpression(*inner).value() != 117 ||
      *outer != "${0:c}") return false; // X86_FEATURE_ALWAYS, feature operand
  size_t first = body.find("# ALT: replacement");
  size_t second = body.find("# ALT: replacement", first + 1);
  size_t firstLabel = body.find("774:", first);
  size_t secondLabel = body.find("774:", second);
  size_t firstEnd = body.find("\n775:", firstLabel);
  size_t secondEnd = body.find("\n775:", secondLabel);
  if (first == StringRef::npos || second == StringRef::npos ||
      firstLabel == StringRef::npos || secondLabel == StringRef::npos ||
      firstEnd == StringRef::npos || secondEnd == StringRef::npos ||
      body.slice(firstLabel + 4, firstEnd).trim() != "jmp ${4:l}" ||
      !body.slice(secondLabel + 4, secondEnd).trim().empty()) return false;

  BasicBlock *source = branch->getParent();
  BasicBlock *chosen = present->second ? branch->getDefaultDest() :
                                          branch->getIndirectDest(1);
  SmallVector<BasicBlock *, 3> oldDestinations{
      branch->getDefaultDest(), branch->getIndirectDest(0),
      branch->getIndirectDest(1)};
  // Multiple callbr edges may reach the same block. Preserve one incoming
  // PHI value for the chosen edge only when duplicates have equal values.
  for (BasicBlock *destination : oldDestinations)
    for (PHINode &phi : destination->phis()) {
      Value *value = nullptr;
      for (unsigned i = 0; i < phi.getNumIncomingValues(); ++i)
        if (phi.getIncomingBlock(i) == source) {
          if (value && value != phi.getIncomingValue(i)) return false;
          value = phi.getIncomingValue(i);
        }
    }
  IRBuilder<> builder(branch);
  builder.CreateBr(chosen);
  branch->eraseFromParent();
  bool keptChosen = false;
  for (BasicBlock *destination : oldDestinations) {
    if (destination == chosen && !keptChosen) {
      keptChosen = true;
      continue;
    }
    for (auto it = destination->begin(); it != destination->end() &&
                                           isa<PHINode>(*it); ) {
      PHINode *phi = cast<PHINode>(&*it++);
      phi->removeIncomingValue(source);
    }
  }
  return true;
}

// Machine imports may lower an alternative branch before this pass runs.
// The declared effect reads the same boot CPU bits as the alternatives, so
// preserve image specialization after that lowering as well.
static bool lowerFeatureEffect(CallBase *call,
                               const std::map<unsigned, bool> &features) {
  auto *plain = dyn_cast<CallInst>(call);
  Function *callee = call->getCalledFunction();
  if (!plain || !callee || !callee->isDeclaration() ||
      callee->getName() != "bpf_ebpfos_effect_cpu_feature" ||
      !call->getType()->isIntegerTy(32) || call->arg_size() != 1)
    return false;
  auto *feature = dyn_cast<ConstantInt>(call->getArgOperand(0));
  if (!feature || !feature->getType()->isIntegerTy(32)) return false;
  auto present = features.find(feature->getZExtValue());
  if (present == features.end()) return false;
  call->replaceAllUsesWith(ConstantInt::get(call->getType(), present->second));
  call->eraseFromParent();
  return true;
}

// EX_TYPE_UACCESS identifies the exception handler, not the address space:
// copy_from_kernel_nofault also uses it. A raw scalar load can address either
// domain, so try both stock nofault readers and take the entry's fixup only
// when neither succeeds.
static std::optional<unsigned> faultLoadWidth(StringRef body) {
  size_t section = body.find(".pushsection __ex_table");
  if (section == StringRef::npos || body.count(".pushsection __ex_table") != 1 ||
      body.contains(".altinstructions")) return std::nullopt;
  StringRef code = body.take_front(section).trim();
  if (!code.consume_front("1:")) return std::nullopt;
  code = code.trim();
  if (!code.consume_front("mov") || code.empty()) return std::nullopt;
  unsigned width;
  switch (code.front()) {
  case 'b': width = 8; break;
  case 'w': width = 16; break;
  case 'l': width = 32; break;
  case 'q': width = 64; break;
  default: return std::nullopt;
  }
  if (code.drop_front().trim() != "$1,$0") return std::nullopt;
  StringRef table = body.drop_front(section);
  size_t end = table.find(".popsection");
  if (end == StringRef::npos ||
      !table.drop_front(end + strlen(".popsection")).trim().empty())
    return std::nullopt;
  SmallVector<StringRef, 4> words;
  SmallVector<StringRef, 12> lines;
  table.take_front(end).split(lines, '\n');
  for (StringRef line : lines) {
    line = line.trim();
    if (line.consume_front(".long")) words.push_back(line.trim());
  }
  if (words.size() != 3 || words[0] != "(1b) - ." ||
      words[1] != "(${2:l}) - ." ||
      ConstantExpression(words[2]).value() != 3)
    return std::nullopt;
  return width;
}

static bool lowerFaultLoad(CallBrInst *branch, StringRef body) {
  if (branch->getNumIndirectDests() != 1 || branch->arg_size() != 1 ||
      !branch->getType()->isIntegerTy() ||
      !branch->getArgOperand(0)->getType()->isPointerTy() ||
      branch->getDefaultDest() == branch->getIndirectDest(0)) return false;
  auto width = faultLoadWidth(body);
  if (!width || branch->getType()->getIntegerBitWidth() != *width)
    return false;
  IRBuilder<> slots(&*branch->getFunction()->getEntryBlock().getFirstInsertionPt());
  Value *userSlot = slots.CreateAlloca(branch->getType());
  Value *kernelSlot = slots.CreateAlloca(branch->getType());
  slots.CreateStore(Constant::getNullValue(branch->getType()), userSlot);
  slots.CreateStore(Constant::getNullValue(branch->getType()), kernelSlot);
  Function *function = branch->getFunction();
  BasicBlock *original = branch->getParent();
  BasicBlock *normal = branch->getDefaultDest();
  BasicBlock *fixup = branch->getIndirectDest(0);
  BasicBlock *kernelRead = BasicBlock::Create(function->getContext(),
      "u.kernel.read", function, normal);
  BasicBlock *done = BasicBlock::Create(function->getContext(),
      "u.read.done", function, normal);
  IRBuilder<> userBuilder(branch);
  FunctionType *helper = FunctionType::get(userBuilder.getInt64Ty(),
      {userBuilder.getPtrTy(), userBuilder.getInt32Ty(),
       userBuilder.getPtrTy()}, false);
  Value *source = branch->getArgOperand(0);
  Value *length = userBuilder.getInt32(*width / 8);
  Value *user = ConstantExpr::getIntToPtr(userBuilder.getInt64(112),
                                          userBuilder.getPtrTy());
  Value *userError = userBuilder.CreateCall(helper, user,
                                            {userSlot, length, source});
  Value *userSucceeded = userBuilder.CreateICmpEQ(userError,
                                                   userBuilder.getInt64(0));
  Value *userValue = userBuilder.CreateLoad(branch->getType(), userSlot);
  userBuilder.CreateCondBr(userSucceeded, done, kernelRead);
  IRBuilder<> kernelBuilder(kernelRead);
  Value *kernel = ConstantExpr::getIntToPtr(kernelBuilder.getInt64(113),
                                            kernelBuilder.getPtrTy());
  Value *kernelError = kernelBuilder.CreateCall(helper, kernel,
                                                {kernelSlot, length, source});
  Value *kernelSucceeded = kernelBuilder.CreateICmpEQ(kernelError,
                                                       kernelBuilder.getInt64(0));
  Value *kernelValue = kernelBuilder.CreateLoad(branch->getType(), kernelSlot);
  kernelBuilder.CreateBr(done);
  IRBuilder<> doneBuilder(done);
  PHINode *result = doneBuilder.CreatePHI(branch->getType(), 2);
  result->addIncoming(userValue, original);
  result->addIncoming(kernelValue, kernelRead);
  PHINode *succeeded = doneBuilder.CreatePHI(doneBuilder.getInt1Ty(), 2);
  succeeded->addIncoming(doneBuilder.getTrue(), original);
  succeeded->addIncoming(kernelSucceeded, kernelRead);
  doneBuilder.CreateCondBr(succeeded, normal, fixup);
  for (PHINode &phi : normal->phis())
    phi.replaceIncomingBlockWith(original, done);
  for (PHINode &phi : fixup->phis())
    phi.replaceIncomingBlockWith(original, done);
  branch->replaceAllUsesWith(result);
  branch->eraseFromParent();
  return true;
}

struct SectionConventions : PassInfoMixin<SectionConventions> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    unsigned exceptionLoads = 0;
    bool early = std::getenv("U_SECTION_EARLY") != nullptr;
    const auto features = cpuFeatures();
    std::string moduleAsm = early ? module.getModuleInlineAsm() :
        withoutMetadataSections(module.getModuleInlineAsm());
    if (moduleAsm != module.getModuleInlineAsm()) {
      module.setModuleInlineAsm(moduleAsm);
      changed = true;
    }
    for (Function &function : module)
      for (BasicBlock &block : function)
        for (Instruction &instruction : make_early_inc_range(block)) {
          auto *call = dyn_cast<CallBase>(&instruction);
          if (!call) continue;
          if (!early && lowerFeatureEffect(call, features)) {
            changed = true;
            continue;
          }
          auto *old = dyn_cast<InlineAsm>(call->getCalledOperand());
          if (!old) continue;
          if (auto *branch = dyn_cast<CallBrInst>(call))
            if (lowerFaultLoad(branch, old->getAsmString())) {
              changed = true;
              ++exceptionLoads;
              continue;
            }
          if (early) continue;
          std::string body = withoutMetadataSections(old->getAsmString());
          if (auto *branch = dyn_cast<CallBrInst>(call))
            if (lowerAuxFeature(branch, body, features)) {
              changed = true;
              continue;
            }
          auto selected = selectAlternative(body, features);
          if (!selected)
            selected = selectAlternativeWithExceptionTable(body, features);
          if (!selected) selected = selectNestedAlternative(body, features);
          if (selected)
            body = *selected;
          if (body == old->getAsmString()) continue;
          // Existing whole-form lowerings implement the same operation for
          // either variant (for example, a prefetch hint). Preserve their
          // lookup key; the selected body remains available to P's lifter
          // when no such whole-form rule applies.
          call->setMetadata("u.original.asm", MDNode::get(
              module.getContext(), MDString::get(module.getContext(),
                                                  old->getAsmString())));
          call->setCalledOperand(InlineAsm::get(
              old->getFunctionType(), body, old->getConstraintString(),
              old->hasSideEffects(), old->isAlignStack(), old->getDialect(),
              old->canThrow()));
          changed = true;
        }
    if (early) errs() << "U_SECTION_EX_LOWERED=" << exceptionLoads << '\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-section-conventions", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "u-section-conventions") return false;
                  manager.addPass(SectionConventions());
                  return true;
                });
          }};
}
