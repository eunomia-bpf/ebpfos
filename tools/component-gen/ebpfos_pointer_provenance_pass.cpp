#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <regex>
#include <sstream>
#include <string>

extern "C" {
struct LLVMOpaqueContext;
struct LLVMOpaqueMemoryBuffer;
struct LLVMOpaqueModule;
struct LLVMOpaqueValue;
struct LLVMOpaqueBasicBlock;
struct LLVMOpaqueUse;
struct LLVMOpaqueBuilder;
struct LLVMOpaqueType;
using LLVMContextRef = LLVMOpaqueContext *;
using LLVMMemoryBufferRef = LLVMOpaqueMemoryBuffer *;
using LLVMModuleRef = LLVMOpaqueModule *;
using LLVMValueRef = LLVMOpaqueValue *;
using LLVMBasicBlockRef = LLVMOpaqueBasicBlock *;
using LLVMUseRef = LLVMOpaqueUse *;
using LLVMBuilderRef = LLVMOpaqueBuilder *;
using LLVMTypeRef = LLVMOpaqueType *;

LLVMContextRef LLVMContextCreate(void);
void LLVMContextDispose(LLVMContextRef);
int LLVMCreateMemoryBufferWithContentsOfFile(const char *,
                                             LLVMMemoryBufferRef *, char **);
void LLVMDisposeMemoryBuffer(LLVMMemoryBufferRef);
int LLVMParseIRInContext(LLVMContextRef, LLVMMemoryBufferRef, LLVMModuleRef *,
                         char **);
void LLVMDisposeModule(LLVMModuleRef);
void LLVMDisposeMessage(char *);
const char *LLVMGetModuleIdentifier(LLVMModuleRef, size_t *);
LLVMValueRef LLVMGetFirstFunction(LLVMModuleRef);
LLVMValueRef LLVMGetNextFunction(LLVMValueRef);
const char *LLVMGetValueName2(LLVMValueRef, size_t *);
LLVMBasicBlockRef LLVMGetFirstBasicBlock(LLVMValueRef);
LLVMBasicBlockRef LLVMGetNextBasicBlock(LLVMBasicBlockRef);
LLVMValueRef LLVMGetFirstInstruction(LLVMBasicBlockRef);
LLVMValueRef LLVMGetNextInstruction(LLVMValueRef);
char *LLVMPrintValueToString(LLVMValueRef);
LLVMValueRef LLVMGetOperand(LLVMValueRef, unsigned);
LLVMValueRef LLVMIsAArgument(LLVMValueRef);
LLVMValueRef LLVMIsAGlobalValue(LLVMValueRef);
LLVMValueRef LLVMIsALoadInst(LLVMValueRef);
LLVMValueRef LLVMIsAPHINode(LLVMValueRef);
LLVMValueRef LLVMIsAICmpInst(LLVMValueRef);
LLVMValueRef LLVMIsABranchInst(LLVMValueRef);
LLVMUseRef LLVMGetFirstUse(LLVMValueRef);
LLVMUseRef LLVMGetNextUse(LLVMUseRef);
LLVMValueRef LLVMGetUser(LLVMUseRef);
unsigned LLVMCountIncoming(LLVMValueRef);
LLVMValueRef LLVMGetIncomingValue(LLVMValueRef, unsigned);
LLVMBasicBlockRef LLVMGetIncomingBlock(LLVMValueRef, unsigned);
LLVMBasicBlockRef LLVMGetInstructionParent(LLVMValueRef);
LLVMValueRef LLVMGetBasicBlockTerminator(LLVMBasicBlockRef);
unsigned LLVMGetNumSuccessors(LLVMValueRef);
LLVMBasicBlockRef LLVMGetSuccessor(LLVMValueRef, unsigned);
unsigned LLVMGetICmpPredicate(LLVMValueRef);
int LLVMIsNull(LLVMValueRef);
LLVMValueRef LLVMGetFirstParam(LLVMValueRef);
LLVMValueRef LLVMGetNextParam(LLVMValueRef);
LLVMValueRef LLVMGetNamedGlobal(LLVMModuleRef, const char *);
LLVMTypeRef LLVMTypeOf(LLVMValueRef);
LLVMTypeRef LLVMFunctionType(LLVMTypeRef, LLVMTypeRef *, unsigned, int);
LLVMValueRef LLVMGetInlineAsm(LLVMTypeRef, const char *, size_t, const char *,
                              size_t, int, int, unsigned, int);
LLVMBuilderRef LLVMCreateBuilderInContext(LLVMContextRef);
void LLVMDisposeBuilder(LLVMBuilderRef);
void LLVMPositionBuilderBefore(LLVMBuilderRef, LLVMValueRef);
LLVMValueRef LLVMBuildCall2(LLVMBuilderRef, LLVMTypeRef, LLVMValueRef,
                            LLVMValueRef *, unsigned, const char *);
void LLVMSetOperand(LLVMValueRef, unsigned, LLVMValueRef);
int LLVMPrintModuleToFile(LLVMModuleRef, const char *, char **);
unsigned LLVMGetDebugLocLine(LLVMValueRef);
unsigned LLVMGetDebugLocColumn(LLVMValueRef);
}

namespace {

[[noreturn]] void fail(const std::string &message) {
  std::cerr << message << '\n';
  std::exit(1);
}

std::string name(LLVMValueRef value) {
  size_t size = 0;
  const char *data = LLVMGetValueName2(value, &size);
  return std::string(data ? data : "", size);
}

std::string escape(const std::string &value) {
  std::ostringstream out;
  for (unsigned char ch : value) {
    if (ch == '\\' || ch == '"')
      out << '\\' << ch;
    else if (ch == '\n')
      out << "\\n";
    else if (ch < 0x20)
      fail("unsupported control character in LLVM identity");
    else
      out << ch;
  }
  return out.str();
}

int64_t parse_displacement(const char *text) {
  char *end = nullptr;
  const long long value = std::strtoll(text, &end, 10);
  if (!end || *end != '\0')
    fail("invalid provenance displacement");
  return static_cast<int64_t>(value);
}

unsigned instruction_ordinal(LLVMValueRef function, LLVMValueRef selected) {
  unsigned ordinal = 0;
  for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
       block = LLVMGetNextBasicBlock(block)) {
    for (LLVMValueRef instruction = LLVMGetFirstInstruction(block); instruction;
         instruction = LLVMGetNextInstruction(instruction)) {
      ++ordinal;
      if (instruction == selected)
        return ordinal;
    }
  }
  fail("LLVM provenance instruction is outside its function");
}

bool reaches_block(LLVMValueRef terminator, LLVMBasicBlockRef target) {
  for (unsigned index = 0; index < LLVMGetNumSuccessors(terminator); ++index)
    if (LLVMGetSuccessor(terminator, index) == target)
      return true;
  return false;
}

LLVMValueRef build_arena_pointer_cast(LLVMContextRef context,
                                      LLVMValueRef loaded,
                                      const char *result_name) {
  static const std::string assembly =
      ".byte 0xBF;"
      ".ifc $0, r0;.byte 0x00;.endif;"
      ".ifc $0, r1;.byte 0x11;.endif;"
      ".ifc $0, r2;.byte 0x22;.endif;"
      ".ifc $0, r3;.byte 0x33;.endif;"
      ".ifc $0, r4;.byte 0x44;.endif;"
      ".ifc $0, r5;.byte 0x55;.endif;"
      ".ifc $0, r6;.byte 0x66;.endif;"
      ".ifc $0, r7;.byte 0x77;.endif;"
      ".ifc $0, r8;.byte 0x88;.endif;"
      ".ifc $0, r9;.byte 0x99;.endif;"
      ".short 1;.long 1";
  static const std::string constraints = "=r,0";
  LLVMTypeRef pointer_type = LLVMTypeOf(loaded);
  LLVMTypeRef parameters[] = {pointer_type};
  LLVMTypeRef function_type =
      LLVMFunctionType(pointer_type, parameters, 1, 0);
  LLVMValueRef inline_asm = LLVMGetInlineAsm(
      function_type, assembly.data(), assembly.size(), constraints.data(),
      constraints.size(), 1, 0, 0, 0);
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMPositionBuilderBefore(builder, LLVMGetNextInstruction(loaded));
  LLVMValueRef arguments[] = {loaded};
  LLVMValueRef cast = LLVMBuildCall2(builder, function_type, inline_asm,
                                     arguments, 1, result_name);
  LLVMDisposeBuilder(builder);
  return cast;
}

} // namespace

int main(int argc, char **argv) {
  if (argc != 6)
    fail("usage: provenance-pass INPUT FUNCTION DISPLACEMENT TRANSFORMED_IR SIDECAR");
  const std::string input = argv[1];
  const std::string function_name = argv[2];
  const int64_t displacement = parse_displacement(argv[3]);
  const std::string transformed_output = argv[4];
  const std::string sidecar_output = argv[5];

  LLVMContextRef context = LLVMContextCreate();
  LLVMMemoryBufferRef buffer = nullptr;
  char *message = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(input.c_str(), &buffer,
                                               &message)) {
    const std::string detail = message ? message : "cannot read LLVM input";
    if (message)
      LLVMDisposeMessage(message);
    LLVMContextDispose(context);
    fail(detail);
  }
  LLVMModuleRef module = nullptr;
  if (LLVMParseIRInContext(context, buffer, &module, &message)) {
    const std::string detail = message ? message : "cannot parse LLVM input";
    if (message)
      LLVMDisposeMessage(message);
    LLVMContextDispose(context);
    fail(detail);
  }

  LLVMValueRef selected = nullptr;
  LLVMValueRef selected_function = nullptr;
  unsigned selected_ordinal = 0;
  unsigned matches = 0;
  const std::regex offset_pattern(
      "getelementptr[^\\n]*i(?:32|64) " + std::to_string(displacement) +
      "(?:,|$)");

  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function)) {
    if (name(function) != function_name)
      continue;
    unsigned ordinal = 0;
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
           instruction; instruction = LLVMGetNextInstruction(instruction)) {
        ++ordinal;
        char *printed = LLVMPrintValueToString(instruction);
        const std::string ir = printed ? printed : "";
        if (printed)
          LLVMDisposeMessage(printed);
        if (!std::regex_search(ir, offset_pattern))
          continue;
        selected = instruction;
        selected_function = function;
        selected_ordinal = ordinal;
        ++matches;
      }
    }
  }
  if (matches != 1)
    fail("eBPFOS provenance relation must be unique");

  LLVMValueRef origin = LLVMGetOperand(selected, 0);
  if (!LLVMIsAPHINode(origin))
    fail("eBPFOS pointer-chain access does not originate at a phi");
  const LLVMBasicBlockRef header = LLVMGetInstructionParent(origin);
  LLVMValueRef progress_load = nullptr;
  LLVMValueRef initial_load = nullptr;
  LLVMValueRef null_compare = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned progress_matches = 0;
  for (unsigned index = 0; index < LLVMCountIncoming(origin); ++index) {
    LLVMValueRef incoming = LLVMGetIncomingValue(origin, index);
    if (!LLVMIsALoadInst(incoming))
      continue;
    if (LLVMGetOperand(incoming, 0) != origin) {
      if (initial_load)
        fail("eBPFOS pointer-chain initial identity is ambiguous");
      initial_load = incoming;
      continue;
    }
    const LLVMBasicBlockRef incoming_block = LLVMGetIncomingBlock(origin, index);
    LLVMValueRef terminator = LLVMGetBasicBlockTerminator(incoming_block);
    if (LLVMGetInstructionParent(incoming) != incoming_block || !terminator ||
        !reaches_block(terminator, header))
      continue;
    LLVMValueRef comparison = nullptr;
    for (LLVMUseRef use = LLVMGetFirstUse(incoming); use;
         use = LLVMGetNextUse(use)) {
      LLVMValueRef user = LLVMGetUser(use);
      if (!LLVMIsAICmpInst(user) || LLVMGetICmpPredicate(user) != 32)
        continue;
      if (!LLVMIsNull(LLVMGetOperand(user, 0)) &&
          !LLVMIsNull(LLVMGetOperand(user, 1)))
        continue;
      if (comparison)
        fail("eBPFOS pointer-chain null comparison is ambiguous");
      comparison = user;
    }
    if (!comparison)
      continue;
    LLVMValueRef branch = nullptr;
    for (LLVMUseRef use = LLVMGetFirstUse(comparison); use;
         use = LLVMGetNextUse(use)) {
      LLVMValueRef user = LLVMGetUser(use);
      if (LLVMIsABranchInst(user) && reaches_block(user, header)) {
        if (branch)
          fail("eBPFOS pointer-chain backedge is ambiguous");
        branch = user;
      }
    }
    if (!branch)
      continue;
    progress_load = incoming;
    null_compare = comparison;
    backedge = branch;
    ++progress_matches;
  }
  if (progress_matches != 1 || !initial_load)
    fail("eBPFOS pointer-chain progress relation must be unique");
  char *initial_pointer_text =
      LLVMPrintValueToString(LLVMGetOperand(initial_load, 0));
  const std::string initial_pointer_ir =
      initial_pointer_text ? initial_pointer_text : "";
  if (initial_pointer_text)
    LLVMDisposeMessage(initial_pointer_text);
  std::smatch object_match;
  const std::regex object_pattern(
      "getelementptr[^\\n]*%(struct\\.[A-Za-z0-9$._-]+)");
  if (!std::regex_search(initial_pointer_ir, object_match, object_pattern))
    fail("eBPFOS pointer-chain object type is unavailable");
  const std::string object_type = object_match[1].str();
  const std::string object_name = object_type.substr(std::string("struct.").size());
  const std::string allocator_cache_global = "__" + object_name + "_cache";
  if (!LLVMGetNamedGlobal(module, allocator_cache_global.c_str()))
    fail("eBPFOS pointer-chain allocator cache identity is unavailable");

  LLVMValueRef initial_cast =
      build_arena_pointer_cast(context, initial_load, "ebpfos.initial.arena");
  LLVMValueRef progress_cast =
      build_arena_pointer_cast(context, progress_load, "ebpfos.progress.arena");
  unsigned replaced_initial = 0;
  unsigned replaced_progress = 0;
  for (unsigned index = 0; index < LLVMCountIncoming(origin); ++index) {
    LLVMValueRef incoming = LLVMGetIncomingValue(origin, index);
    if (incoming == initial_load) {
      LLVMSetOperand(origin, index, initial_cast);
      ++replaced_initial;
    } else if (incoming == progress_load) {
      LLVMSetOperand(origin, index, progress_cast);
      ++replaced_progress;
    }
  }
  if (replaced_initial != 1 || replaced_progress != 1)
    fail("eBPFOS pointer-chain phi replacement is ambiguous");

  if (LLVMPrintModuleToFile(module, transformed_output.c_str(), &message)) {
    const std::string detail =
        message ? message : "cannot write transformed LLVM IR";
    if (message)
      LLVMDisposeMessage(message);
    fail(detail);
  }

  size_t module_size = 0;
  const char *module_data = LLVMGetModuleIdentifier(module, &module_size);
  const std::string module_name(module_data ? module_data : "", module_size);
  const unsigned line = LLVMGetDebugLocLine(selected);
  const unsigned column = LLVMGetDebugLocColumn(selected);
  const unsigned initial_ordinal =
      instruction_ordinal(selected_function, initial_load);
  const unsigned progress_ordinal =
      instruction_ordinal(selected_function, progress_load);
  const unsigned compare_ordinal =
      instruction_ordinal(selected_function, null_compare);
  const unsigned backedge_ordinal =
      instruction_ordinal(selected_function, backedge);
  const std::string identity = "llvm-pointer-chain:" + function_name + ":" +
                               std::to_string(selected_ordinal) + ":" +
                               std::to_string(progress_ordinal);

  std::ofstream sidecar(sidecar_output, std::ios::binary | std::ios::trunc);
  if (!sidecar)
    fail("cannot write provenance sidecar");
  sidecar << "{\n"
          << "  \"artifact_kind\": \"ebpfos-llvm-pointer-provenance-v3\",\n"
          << "  \"module\": \"" << escape(module_name) << "\",\n"
          << "  \"records\": [\n"
          << "    {\n"
          << "      \"allocator_cache_global\": \""
          << escape(allocator_cache_global) << "\",\n"
          << "      \"canonical_access_offset\": " << displacement << ",\n"
          << "      \"backedge_instruction_ordinal\": " << backedge_ordinal
          << ",\n"
          << "      \"backedge_on_nonnull\": true,\n"
          << "      \"comparison_instruction_ordinal\": " << compare_ordinal
          << ",\n"
          << "      \"comparison_predicate\": \"eq-null\",\n"
          << "      \"debug_column\": " << column << ",\n"
          << "      \"debug_line\": " << line << ",\n"
          << "      \"function\": \"" << escape(function_name) << "\",\n"
          << "      \"identity\": \"" << escape(identity) << "\",\n"
          << "      \"initial_cast\": \"bpf-addr-space-cast-1-to-0\",\n"
          << "      \"initial_load_instruction_ordinal\": " << initial_ordinal
          << ",\n"
          << "      \"instruction_ordinal\": " << selected_ordinal << ",\n"
          << "      \"origin_kind\": \"phi\",\n"
          << "      \"object_type\": \"" << escape(object_type) << "\",\n"
          << "      \"progress_load_instruction_ordinal\": "
          << progress_ordinal << ",\n"
          << "      \"progress_cast\": \"bpf-addr-space-cast-1-to-0\",\n"
          << "      \"progress_load_rank_after_initial\": 1,\n"
          << "      \"projection_offset\": " << -displacement << ",\n"
          << "      \"relation_kind\": \"null-terminated-pointer-chain\",\n"
          << "      \"verifier_object_span\": " << -displacement + 8 << "\n"
          << "    }\n"
          << "  ]\n"
          << "}\n";
  sidecar.close();

  LLVMDisposeModule(module);
  LLVMContextDispose(context);
  return 0;
}
