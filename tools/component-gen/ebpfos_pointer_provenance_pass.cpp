#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <regex>
#include <sstream>
#include <string>
#include <sys/wait.h>
#include <unistd.h>
#include <vector>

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
LLVMValueRef LLVMGetNamedFunction(LLVMModuleRef, const char *);
LLVMValueRef LLVMAddFunction(LLVMModuleRef, const char *, LLVMTypeRef);
const char *LLVMGetValueName2(LLVMValueRef, size_t *);
LLVMBasicBlockRef LLVMGetFirstBasicBlock(LLVMValueRef);
LLVMBasicBlockRef LLVMGetNextBasicBlock(LLVMBasicBlockRef);
LLVMValueRef LLVMGetFirstInstruction(LLVMBasicBlockRef);
LLVMValueRef LLVMGetNextInstruction(LLVMValueRef);
char *LLVMPrintValueToString(LLVMValueRef);
LLVMValueRef LLVMGetOperand(LLVMValueRef, unsigned);
int LLVMGetNumOperands(LLVMValueRef);
LLVMValueRef LLVMIsAConstantInt(LLVMValueRef);
long long LLVMConstIntGetSExtValue(LLVMValueRef);
LLVMValueRef LLVMIsALoadInst(LLVMValueRef);
LLVMValueRef LLVMIsAGetElementPtrInst(LLVMValueRef);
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
LLVMValueRef LLVMGetNamedGlobal(LLVMModuleRef, const char *);
LLVMTypeRef LLVMTypeOf(LLVMValueRef);
LLVMTypeRef LLVMInt8TypeInContext(LLVMContextRef);
LLVMTypeRef LLVMInt32TypeInContext(LLVMContextRef);
LLVMTypeRef LLVMInt64TypeInContext(LLVMContextRef);
LLVMTypeRef LLVMFunctionType(LLVMTypeRef, LLVMTypeRef *, unsigned, int);
LLVMValueRef LLVMConstInt(LLVMTypeRef, unsigned long long, int);
LLVMBuilderRef LLVMCreateBuilderInContext(LLVMContextRef);
void LLVMDisposeBuilder(LLVMBuilderRef);
void LLVMPositionBuilderBefore(LLVMBuilderRef, LLVMValueRef);
LLVMValueRef LLVMBuildGEP2(LLVMBuilderRef, LLVMTypeRef, LLVMValueRef,
                           LLVMValueRef *, unsigned, const char *);
LLVMValueRef LLVMBuildCall2(LLVMBuilderRef, LLVMTypeRef, LLVMValueRef,
                            LLVMValueRef *, unsigned, const char *);
void LLVMSetOperand(LLVMValueRef, unsigned, LLVMValueRef);
void LLVMSetSection(LLVMValueRef, const char *);
void LLVMReplaceAllUsesWith(LLVMValueRef, LLVMValueRef);
void LLVMInstructionEraseFromParent(LLVMValueRef);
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

std::string printed(LLVMValueRef value) {
  char *text = LLVMPrintValueToString(value);
  const std::string result = text ? text : "";
  if (text)
    LLVMDisposeMessage(text);
  return result;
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

struct Relation {
  LLVMValueRef function = nullptr;
  LLVMValueRef access = nullptr;
  LLVMValueRef origin = nullptr;
  LLVMValueRef initial_load = nullptr;
  LLVMValueRef progress_load = nullptr;
  LLVMValueRef null_compare = nullptr;
  LLVMValueRef backedge = nullptr;
  int64_t displacement = 0;
  std::string function_name;
  std::string object_type;
  std::string object_name;
  std::string allocator_cache_global;
};

bool admissible_relation(LLVMModuleRef module, LLVMValueRef function,
                         LLVMValueRef access, int64_t displacement,
                         Relation &relation) {
  LLVMValueRef origin = LLVMGetOperand(access, 0);
  if (!LLVMIsAPHINode(origin))
    return false;
  const LLVMBasicBlockRef header = LLVMGetInstructionParent(origin);
  LLVMValueRef initial_load = nullptr;
  LLVMValueRef progress_load = nullptr;
  LLVMValueRef null_compare = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned progress_matches = 0;
  for (unsigned index = 0; index < LLVMCountIncoming(origin); ++index) {
    LLVMValueRef incoming = LLVMGetIncomingValue(origin, index);
    if (!LLVMIsALoadInst(incoming))
      continue;
    if (LLVMGetOperand(incoming, 0) != origin) {
      if (initial_load)
        return false;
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
        return false;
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
          return false;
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
    return false;
  const std::string initial_pointer_ir = printed(LLVMGetOperand(initial_load, 0));
  std::smatch object_match;
  const std::regex object_pattern(
      "getelementptr[^\\n]*%(struct\\.[A-Za-z0-9$._-]+)");
  if (!std::regex_search(initial_pointer_ir, object_match, object_pattern))
    return false;
  const std::string object_type = object_match[1].str();
  const std::string object_name = object_type.substr(std::string("struct.").size());
  const std::string allocator_cache_global = "__" + object_name + "_cache";
  if (!LLVMGetNamedGlobal(module, allocator_cache_global.c_str()))
    return false;
  relation = {function, access, origin, initial_load, progress_load,
              null_compare, backedge, displacement, name(function),
              object_type, object_name, allocator_cache_global};
  return true;
}

Relation discover_relation(LLVMModuleRef module) {
  std::vector<Relation> relations;
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef instruction = LLVMGetFirstInstruction(block); instruction;
           instruction = LLVMGetNextInstruction(instruction)) {
        if (!LLVMIsAGetElementPtrInst(instruction))
          continue;
        if (LLVMGetNumOperands(instruction) != 2 ||
            !LLVMIsAConstantInt(LLVMGetOperand(instruction, 1)) ||
            LLVMConstIntGetSExtValue(LLVMGetOperand(instruction, 1)) >= 0 ||
            !LLVMIsAPHINode(LLVMGetOperand(instruction, 0)))
          continue;
        const long long displacement =
            LLVMConstIntGetSExtValue(LLVMGetOperand(instruction, 1));
        Relation relation;
        if (admissible_relation(module, function, instruction, displacement,
                                relation))
          relations.push_back(relation);
      }
    }
  }
  if (relations.size() != 1)
    fail("eBPFOS provenance relation must be unique");
  return relations.front();
}

std::string btf_dump(const std::string &bpftool, const std::string &vmlinux) {
  int descriptors[2];
  if (pipe(descriptors))
    fail("cannot create BTF inspection pipe");
  const pid_t child = fork();
  if (child < 0)
    fail("cannot start BTF inspection");
  if (child == 0) {
    close(descriptors[0]);
    if (dup2(descriptors[1], STDOUT_FILENO) < 0)
      _exit(126);
    close(descriptors[1]);
    execl(bpftool.c_str(), bpftool.c_str(), "btf", "dump", "file",
          vmlinux.c_str(), "format", "raw", static_cast<char *>(nullptr));
    _exit(127);
  }
  close(descriptors[1]);
  std::string output;
  char buffer[4096];
  for (;;) {
    const ssize_t bytes = read(descriptors[0], buffer, sizeof(buffer));
    if (bytes < 0)
      fail("cannot read BTF inspection output");
    if (!bytes)
      break;
    output.append(buffer, static_cast<size_t>(bytes));
  }
  close(descriptors[0]);
  int status = 0;
  if (waitpid(child, &status, 0) != child || !WIFEXITED(status) ||
      WEXITSTATUS(status) != 0)
    fail("bpftool could not inspect the pinned kernel BTF");
  return output;
}

uint32_t unique_btf_id(const std::string &dump, const std::string &kind,
                       const std::string &target) {
  const std::string marker = "] " + kind + " '" + target + "'";
  std::istringstream lines(dump);
  std::string line;
  uint32_t result = 0;
  unsigned matches = 0;
  while (std::getline(lines, line)) {
    if (line.empty() || line[0] != '[')
      continue;
    const size_t close = line.find(']');
    if (close == std::string::npos ||
        line.compare(close, marker.size(), marker) != 0)
      continue;
    const unsigned long value = std::stoul(line.substr(1, close - 1));
    if (!value || value > UINT32_MAX)
      fail("pinned kernel BTF identity is invalid");
    result = static_cast<uint32_t>(value);
    ++matches;
  }
  if (matches != 1)
    fail("pinned kernel BTF identity must be unique");
  return result;
}

LLVMValueRef build_byte_gep(LLVMContextRef context, LLVMBuilderRef builder,
                            LLVMValueRef pointer, int64_t displacement,
                            const char *result_name) {
  LLVMTypeRef index_type = LLVMInt64TypeInContext(context);
  LLVMValueRef index = LLVMConstInt(index_type,
                                    static_cast<uint64_t>(displacement), 1);
  return LLVMBuildGEP2(builder, LLVMInt8TypeInContext(context), pointer,
                       &index, 1, result_name);
}

LLVMValueRef build_rdonly_cast(LLVMContextRef context, LLVMBuilderRef builder,
                               LLVMValueRef function, LLVMTypeRef function_type,
                               LLVMValueRef pointer, uint32_t object_btf_id,
                               const char *result_name) {
  LLVMValueRef arguments[] = {
      pointer,
      LLVMConstInt(LLVMInt32TypeInContext(context), object_btf_id, 0),
  };
  return LLVMBuildCall2(builder, function_type, function, arguments, 2,
                        result_name);
}

} // namespace

int main(int argc, char **argv) {
  if (argc != 6)
    fail("usage: provenance-pass INPUT VMLINUX BPFTOOL TRANSFORMED_IR SIDECAR");
  const std::string input = argv[1];
  const std::string vmlinux = argv[2];
  const std::string bpftool = argv[3];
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

  Relation relation = discover_relation(module);
  const std::string dump = btf_dump(bpftool, vmlinux);
  const uint32_t object_btf_id = unique_btf_id(
      dump, "STRUCT", relation.object_name);
  const uint32_t kfunc_btf_id = unique_btf_id(
      dump, "FUNC", "bpf_rdonly_cast");

  LLVMTypeRef pointer_type = LLVMTypeOf(relation.initial_load);
  LLVMTypeRef parameters[] = {pointer_type, LLVMInt32TypeInContext(context)};
  LLVMTypeRef cast_type = LLVMFunctionType(pointer_type, parameters, 2, 0);
  LLVMValueRef cast_function = LLVMGetNamedFunction(module, "bpf_rdonly_cast");
  if (cast_function)
    fail("LLVM provenance kfunc declaration is ambiguous");
  cast_function = LLVMAddFunction(module, "bpf_rdonly_cast", cast_type);
  LLVMSetSection(cast_function, ".ksyms");

  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMValueRef initial_next = LLVMGetNextInstruction(relation.initial_load);
  LLVMValueRef progress_next = LLVMGetNextInstruction(relation.progress_load);
  if (!initial_next || !progress_next)
    fail("LLVM provenance load placement is invalid");
  LLVMPositionBuilderBefore(builder, initial_next);
  LLVMValueRef initial_base = build_byte_gep(
      context, builder, relation.initial_load, relation.displacement,
      "ebpfos.initial.object.base");
  LLVMValueRef initial_cast = build_rdonly_cast(
      context, builder, cast_function, cast_type, initial_base, object_btf_id,
      "ebpfos.initial.object");

  LLVMPositionBuilderBefore(builder, relation.progress_load);
  LLVMValueRef progress_field = build_byte_gep(
      context, builder, relation.origin, -relation.displacement,
      "ebpfos.progress.field");
  LLVMSetOperand(relation.progress_load, 0, progress_field);
  LLVMPositionBuilderBefore(builder, progress_next);
  LLVMValueRef progress_base = build_byte_gep(
      context, builder, relation.progress_load, relation.displacement,
      "ebpfos.progress.object.base");
  LLVMValueRef progress_cast = build_rdonly_cast(
      context, builder, cast_function, cast_type, progress_base, object_btf_id,
      "ebpfos.progress.object");
  LLVMDisposeBuilder(builder);

  unsigned replaced_initial = 0;
  unsigned replaced_progress = 0;
  for (unsigned index = 0; index < LLVMCountIncoming(relation.origin); ++index) {
    LLVMValueRef incoming = LLVMGetIncomingValue(relation.origin, index);
    if (incoming == relation.initial_load) {
      LLVMSetOperand(relation.origin, index, initial_cast);
      ++replaced_initial;
    } else if (incoming == relation.progress_load) {
      LLVMSetOperand(relation.origin, index, progress_cast);
      ++replaced_progress;
    }
  }
  if (replaced_initial != 1 || replaced_progress != 1)
    fail("eBPFOS pointer-chain phi replacement is ambiguous");
  LLVMReplaceAllUsesWith(relation.access, relation.origin);
  LLVMInstructionEraseFromParent(relation.access);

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
  const unsigned selected_ordinal =
      instruction_ordinal(relation.function, relation.origin);
  const unsigned initial_ordinal =
      instruction_ordinal(relation.function, relation.initial_load);
  const unsigned progress_ordinal =
      instruction_ordinal(relation.function, relation.progress_load);
  const unsigned compare_ordinal =
      instruction_ordinal(relation.function, relation.null_compare);
  const unsigned backedge_ordinal =
      instruction_ordinal(relation.function, relation.backedge);
  const unsigned line = LLVMGetDebugLocLine(relation.origin);
  const unsigned column = LLVMGetDebugLocColumn(relation.origin);
  const std::string identity =
      "llvm-pointer-chain:" + relation.function_name + ":" +
      std::to_string(selected_ordinal) + ":" + std::to_string(progress_ordinal);

  std::ofstream sidecar(sidecar_output, std::ios::binary | std::ios::trunc);
  if (!sidecar)
    fail("cannot write provenance sidecar");
  sidecar << "{\n"
          << "  \"artifact_kind\": \"ebpfos-llvm-pointer-provenance-v4\",\n"
          << "  \"module\": \"" << escape(module_name) << "\",\n"
          << "  \"records\": [\n"
          << "    {\n"
          << "      \"allocator_cache_global\": \""
          << escape(relation.allocator_cache_global) << "\",\n"
          << "      \"backedge_instruction_ordinal\": " << backedge_ordinal
          << ",\n"
          << "      \"backedge_on_nonnull\": true,\n"
          << "      \"canonical_access_offset\": " << relation.displacement
          << ",\n"
          << "      \"comparison_instruction_ordinal\": " << compare_ordinal
          << ",\n"
          << "      \"comparison_predicate\": \"eq-null\",\n"
          << "      \"debug_column\": " << column << ",\n"
          << "      \"debug_line\": " << line << ",\n"
          << "      \"emitted_access_offset\": 0,\n"
          << "      \"function\": \"" << escape(relation.function_name)
          << "\",\n"
          << "      \"identity\": \"" << escape(identity) << "\",\n"
          << "      \"initial_cast\": \"bpf-rdonly-cast-btf\",\n"
          << "      \"initial_load_instruction_ordinal\": " << initial_ordinal
          << ",\n"
          << "      \"instruction_ordinal\": " << selected_ordinal << ",\n"
          << "      \"kfunc_btf_id\": " << kfunc_btf_id << ",\n"
          << "      \"kfunc_call_count\": 2,\n"
          << "      \"kfunc_symbol\": \"bpf_rdonly_cast\",\n"
          << "      \"object_btf_id\": " << object_btf_id << ",\n"
          << "      \"object_type\": \"" << escape(relation.object_type)
          << "\",\n"
          << "      \"origin_kind\": \"phi\",\n"
          << "      \"progress_cast\": \"bpf-rdonly-cast-btf\",\n"
          << "      \"progress_load_instruction_ordinal\": "
          << progress_ordinal << ",\n"
          << "      \"progress_source_offset\": " << -relation.displacement
          << ",\n"
          << "      \"projection_offset\": " << -relation.displacement
          << ",\n"
          << "      \"relation_kind\": \"null-terminated-pointer-chain\",\n"
          << "      \"representation\": \"embedded-node-to-object-base\",\n"
          << "      \"verifier_object_span\": "
          << -relation.displacement + 8 << "\n"
          << "    }\n"
          << "  ]\n"
          << "}\n";
  sidecar.close();

  LLVMDisposeModule(module);
  LLVMContextDispose(context);
  return 0;
}
