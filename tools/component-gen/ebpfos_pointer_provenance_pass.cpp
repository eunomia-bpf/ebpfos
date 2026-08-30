#include <algorithm>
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
struct LLVMOpaqueTargetData;
using LLVMContextRef = LLVMOpaqueContext *;
using LLVMMemoryBufferRef = LLVMOpaqueMemoryBuffer *;
using LLVMModuleRef = LLVMOpaqueModule *;
using LLVMValueRef = LLVMOpaqueValue *;
using LLVMBasicBlockRef = LLVMOpaqueBasicBlock *;
using LLVMUseRef = LLVMOpaqueUse *;
using LLVMBuilderRef = LLVMOpaqueBuilder *;
using LLVMTypeRef = LLVMOpaqueType *;
using LLVMTargetDataRef = LLVMOpaqueTargetData *;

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
LLVMTargetDataRef LLVMGetModuleDataLayout(LLVMModuleRef);
LLVMTypeRef LLVMGetAllocatedType(LLVMValueRef);
unsigned long long LLVMABISizeOfType(LLVMTargetDataRef, LLVMTypeRef);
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
LLVMValueRef LLVMIsAAllocaInst(LLVMValueRef);
LLVMValueRef LLVMIsACallInst(LLVMValueRef);
LLVMValueRef LLVMIsAStoreInst(LLVMValueRef);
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
LLVMValueRef LLVMGetBasicBlockParent(LLVMBasicBlockRef);
LLVMValueRef LLVMGetBasicBlockTerminator(LLVMBasicBlockRef);
unsigned LLVMGetNumSuccessors(LLVMValueRef);
LLVMBasicBlockRef LLVMGetSuccessor(LLVMValueRef, unsigned);
unsigned LLVMGetICmpPredicate(LLVMValueRef);
int LLVMIsNull(LLVMValueRef);
LLVMValueRef LLVMGetNamedGlobal(LLVMModuleRef, const char *);
LLVMValueRef LLVMAddGlobal(LLVMModuleRef, LLVMTypeRef, const char *);
LLVMTypeRef LLVMTypeOf(LLVMValueRef);
LLVMTypeRef LLVMInt8TypeInContext(LLVMContextRef);
LLVMTypeRef LLVMInt32TypeInContext(LLVMContextRef);
LLVMTypeRef LLVMInt64TypeInContext(LLVMContextRef);
LLVMTypeRef LLVMFunctionType(LLVMTypeRef, LLVMTypeRef *, unsigned, int);
LLVMValueRef LLVMConstInt(LLVMTypeRef, unsigned long long, int);
LLVMBuilderRef LLVMCreateBuilderInContext(LLVMContextRef);
void LLVMDisposeBuilder(LLVMBuilderRef);
void LLVMPositionBuilderBefore(LLVMBuilderRef, LLVMValueRef);
void LLVMPositionBuilderAtEnd(LLVMBuilderRef, LLVMBasicBlockRef);
LLVMBasicBlockRef LLVMAppendBasicBlockInContext(LLVMContextRef, LLVMValueRef,
                                                const char *);
LLVMValueRef LLVMBuildGEP2(LLVMBuilderRef, LLVMTypeRef, LLVMValueRef,
                           LLVMValueRef *, unsigned, const char *);
LLVMValueRef LLVMBuildPtrToInt(LLVMBuilderRef, LLVMValueRef, LLVMTypeRef,
                               const char *);
LLVMValueRef LLVMBuildSub(LLVMBuilderRef, LLVMValueRef, LLVMValueRef,
                          const char *);
LLVMValueRef LLVMBuildICmp(LLVMBuilderRef, unsigned, LLVMValueRef,
                           LLVMValueRef, const char *);
LLVMValueRef LLVMBuildOr(LLVMBuilderRef, LLVMValueRef, LLVMValueRef,
                         const char *);
LLVMValueRef LLVMBuildCall2(LLVMBuilderRef, LLVMTypeRef, LLVMValueRef,
                            LLVMValueRef *, unsigned, const char *);
LLVMValueRef LLVMBuildBr(LLVMBuilderRef, LLVMBasicBlockRef);
LLVMValueRef LLVMBuildPhi(LLVMBuilderRef, LLVMTypeRef, const char *);
void LLVMAddIncoming(LLVMValueRef, LLVMValueRef *, LLVMBasicBlockRef *,
                     unsigned);
void LLVMSetSuccessor(LLVMValueRef, unsigned, LLVMBasicBlockRef);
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
  LLVMValueRef initial_compare = nullptr;
  LLVMValueRef initial_branch = nullptr;
  LLVMValueRef null_compare = nullptr;
  LLVMValueRef backedge = nullptr;
  int64_t displacement = 0;
  std::string function_name;
  std::string object_type;
  std::string object_name;
  std::string allocator_cache_global;
  std::string relocation_symbol;
  uint32_t object_btf_id = 0;
  bool mutable_arena = false;
    uint64_t mutable_object_span = 0;
};

bool admissible_chain(LLVMValueRef function, LLVMValueRef origin,
                      Relation &relation) {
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
  unsigned initial_null_matches = 0;
  for (LLVMUseRef use = LLVMGetFirstUse(initial_load); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (LLVMIsAICmpInst(user) && LLVMGetICmpPredicate(user) == 32 &&
        (LLVMIsNull(LLVMGetOperand(user, 0)) ||
         LLVMIsNull(LLVMGetOperand(user, 1)))) {
      relation.initial_compare = user;
      ++initial_null_matches;
    }
  }
  if (initial_null_matches != 1)
    return false;
  for (LLVMUseRef use = LLVMGetFirstUse(relation.initial_compare); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (!LLVMIsABranchInst(user))
      continue;
    if (relation.initial_branch)
      return false;
    relation.initial_branch = user;
  }
  if (!relation.initial_branch)
    return false;
  relation.function = function;
  relation.origin = origin;
  relation.initial_load = initial_load;
  relation.progress_load = progress_load;
  relation.null_compare = null_compare;
  relation.backedge = backedge;
  relation.function_name = name(function);
  return true;
}

bool admissible_projected_relation(LLVMModuleRef module, LLVMValueRef function,
                                   LLVMValueRef access, int64_t displacement,
                                   Relation &relation) {
  LLVMValueRef origin = LLVMGetOperand(access, 0);
  if (!admissible_chain(function, origin, relation))
    return false;
  LLVMValueRef initial_load = relation.initial_load;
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
  relation.access = access;
  relation.displacement = displacement;
  relation.object_type = object_type;
  relation.object_name = object_name;
  relation.allocator_cache_global = allocator_cache_global;
  return true;
}

bool admissible_direct_relation(LLVMValueRef function, LLVMValueRef origin,
                                Relation &relation) {
  if (!admissible_chain(function, origin, relation))
    return false;
  std::string object_type;
  const std::regex object_pattern(
      "getelementptr[^\\n]*%(struct\\.[A-Za-z0-9$._-]+)");
  for (LLVMUseRef use = LLVMGetFirstUse(origin); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (!LLVMIsAGetElementPtrInst(user))
      continue;
    std::smatch object_match;
    const std::string user_ir = printed(user);
    if (!std::regex_search(user_ir, object_match, object_pattern))
      continue;
    if (!object_type.empty() && object_type != object_match[1].str())
      return false;
    object_type = object_match[1].str();
  }
  if (object_type.empty())
    return false;
  relation.displacement = 0;
  relation.object_type = object_type;
  relation.object_name = object_type.substr(std::string("struct.").size());
  relation.mutable_arena = true;
  return true;
}

bool unique_successor_alloca_store(LLVMModuleRef module,
                                   Relation &relation) {
  const std::string initial_pointer = printed(
      LLVMGetOperand(relation.initial_load, 0));
  std::smatch field_match;
  const std::regex field_pattern(
      "getelementptr[^\\n]*%(struct\\.[A-Za-z0-9$._-]+)[^\\n]*i32 ([0-9]+)(?:[^0-9]|$)");
  if (!std::regex_search(initial_pointer, field_match, field_pattern))
    return false;
  const std::string owner_type = field_match[1].str();
  const std::string field_index = field_match[2].str();
  const std::regex exact_field(
      "getelementptr[^\\n]*%" + owner_type +
      "[^\\n]*i32 " + field_index + "(?:[^0-9]|$)");
  std::vector<LLVMValueRef> callers;
  for (LLVMUseRef use = LLVMGetFirstUse(relation.function); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (!LLVMIsACallInst(user))
      continue;
    LLVMValueRef caller = LLVMGetBasicBlockParent(
        LLVMGetInstructionParent(user));
    if (std::find(callers.begin(), callers.end(), caller) == callers.end())
      callers.push_back(caller);
  }
  if (callers.empty())
    return false;
  unsigned nonnull_stores = 0;
    LLVMValueRef unique_alloca = nullptr;
  for (LLVMValueRef function : callers) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
           instruction; instruction = LLVMGetNextInstruction(instruction)) {
        if (!LLVMIsAStoreInst(instruction))
          continue;
        LLVMValueRef destination = LLVMGetOperand(instruction, 1);
        if (!LLVMIsAGetElementPtrInst(destination) ||
            !std::regex_search(printed(destination), exact_field))
          continue;
        LLVMValueRef stored = LLVMGetOperand(instruction, 0);
        if (LLVMIsNull(stored))
          continue;
        if (!LLVMIsAAllocaInst(stored) ||
            printed(stored).find("%" + relation.object_type) ==
                std::string::npos)
          return false;
        ++nonnull_stores;
                unique_alloca = stored;
      }
    }
  }
    if (nonnull_stores != 1 || unique_alloca == nullptr)
        return false;
    relation.mutable_object_span = LLVMABISizeOfType(
        LLVMGetModuleDataLayout(module), LLVMGetAllocatedType(unique_alloca));
    return relation.mutable_object_span >= 8;
}

std::vector<Relation> discover_relations(LLVMModuleRef module) {
  std::vector<Relation> projected;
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
        if (admissible_projected_relation(module, function, instruction,
                                          displacement, relation))
          projected.push_back(relation);
      }
    }
  }
  if (projected.size() != 1)
    fail("eBPFOS projected provenance relation must be unique");
  std::vector<Relation> direct;
  LLVMValueRef function = projected.front().function;
  for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
       block = LLVMGetNextBasicBlock(block)) {
    for (LLVMValueRef instruction = LLVMGetFirstInstruction(block); instruction;
         instruction = LLVMGetNextInstruction(instruction)) {
      if (!LLVMIsAPHINode(instruction) ||
          instruction == projected.front().origin)
        continue;
      Relation relation;
      if (admissible_direct_relation(function, instruction, relation))
        direct.push_back(relation);
    }
  }
  if (direct.size() != 1)
    fail("eBPFOS direct provenance relation must be unique");
  if (!unique_successor_alloca_store(module, direct.front()))
    fail("eBPFOS mutable pointer chain lacks one successor-owned alloca origin");
  direct.push_back(projected.front());
  std::sort(direct.begin(), direct.end(), [](const Relation &left,
                                             const Relation &right) {
    return instruction_ordinal(left.function, left.origin) <
           instruction_ordinal(right.function, right.origin);
  });
  return direct;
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

LLVMValueRef build_arena_offset(LLVMContextRef context, LLVMBuilderRef builder,
                                LLVMValueRef raw_pointer,
                                uint64_t runtime_virtual_base,
                                const char *result_name) {
  LLVMTypeRef integer_type = LLVMInt64TypeInContext(context);
  LLVMValueRef raw = LLVMBuildPtrToInt(builder, raw_pointer, integer_type,
                                       "ebpfos.raw.successor.pointer");
  LLVMValueRef base = LLVMConstInt(integer_type, runtime_virtual_base, 0);
  return LLVMBuildSub(builder, raw, base, result_name);
}

LLVMValueRef build_mutable_arena_pointer(LLVMContextRef context,
                                         LLVMBuilderRef builder,
                                         LLVMValueRef arena_root,
                                         LLVMValueRef offset,
                                         const char *result_name) {
  return LLVMBuildGEP2(builder, LLVMInt8TypeInContext(context), arena_root,
                       &offset, 1, result_name);
}

void guard_arena_offset(LLVMContextRef context, LLVMBuilderRef builder,
                        LLVMValueRef raw_compare, LLVMValueRef branch,
                        LLVMValueRef offset, uint64_t maximum_offset) {
  LLVMPositionBuilderBefore(builder, branch);
  LLVMValueRef limit = LLVMConstInt(LLVMInt64TypeInContext(context),
                                    maximum_offset, 0);
  LLVMValueRef outside = LLVMBuildICmp(builder, 34, offset, limit,
                                       "ebpfos.pointer.outside.arena");
  LLVMValueRef invalid = LLVMBuildOr(builder, raw_compare, outside,
                                     "ebpfos.pointer.invalid");
  LLVMSetOperand(branch, 0, invalid);
}

} // namespace

int main(int argc, char **argv) {
  if (argc != 8)
    fail("usage: provenance-pass INPUT VMLINUX BPFTOOL RUNTIME_BASE RUNTIME_BYTES TRANSFORMED_IR SIDECAR");
  const std::string input = argv[1];
  const std::string vmlinux = argv[2];
  const std::string bpftool = argv[3];
  const uint64_t runtime_virtual_base = std::stoull(argv[4], nullptr, 0);
  const uint64_t runtime_bytes = std::stoull(argv[5], nullptr, 0);
  const std::string transformed_output = argv[6];
  const std::string sidecar_output = argv[7];
  if (runtime_bytes < 8 || runtime_bytes > UINT32_MAX)
    fail("successor mutable arena boundary is invalid");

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

  std::vector<Relation> relations = discover_relations(module);
  const std::string dump = btf_dump(bpftool, vmlinux);
  const uint32_t kfunc_btf_id = unique_btf_id(
      dump, "FUNC", "bpf_rdonly_cast");
  for (Relation &relation : relations)
    relation.object_btf_id = unique_btf_id(
        dump, "STRUCT", relation.object_name);

  LLVMTypeRef pointer_type = LLVMTypeOf(relations.front().initial_load);
  LLVMTypeRef parameters[] = {pointer_type, LLVMInt32TypeInContext(context)};
  LLVMTypeRef cast_type = LLVMFunctionType(pointer_type, parameters, 2, 0);
  const std::string arena_root_symbol =
      "__ebpfos_successor_mutable_arena_root";
  if (LLVMGetNamedGlobal(module, arena_root_symbol.c_str()))
    fail("successor mutable arena root identity is ambiguous");
  LLVMValueRef arena_root = LLVMAddGlobal(
      module, LLVMInt8TypeInContext(context), arena_root_symbol.c_str());
  for (Relation &relation : relations) {
    relation.relocation_symbol = relation.mutable_arena
        ? arena_root_symbol
        : "__ebpfos_bpf_rdonly_cast_" + relation.object_name;
        if (relation.mutable_arena &&
            (relation.mutable_object_span < 8 ||
             relation.mutable_object_span > runtime_bytes))
            fail("successor mutable arena object extent is invalid");
    std::replace_if(relation.relocation_symbol.begin(),
                    relation.relocation_symbol.end(),
                    [](unsigned char value) {
                      return !(value == '_' ||
                               (value >= 'a' && value <= 'z') ||
                               (value >= 'A' && value <= 'Z') ||
                               (value >= '0' && value <= '9'));
                    }, '_');
    if (!relation.mutable_arena &&
        LLVMGetNamedFunction(module, relation.relocation_symbol.c_str()))
      fail("LLVM provenance relocation identity is ambiguous");
    LLVMValueRef cast_function = nullptr;
    if (!relation.mutable_arena) {
      cast_function = LLVMAddFunction(
          module, relation.relocation_symbol.c_str(), cast_type);
      LLVMSetSection(cast_function, ".ksyms");
    }
    LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
    LLVMValueRef initial_cast = nullptr;
    LLVMValueRef initial_offset = nullptr;
    if (relation.mutable_arena) {
      LLVMPositionBuilderBefore(builder, relation.initial_compare);
      initial_offset = build_arena_offset(
          context, builder, relation.initial_load, runtime_virtual_base,
          "ebpfos.initial.arena.offset");
guard_arena_offset(context, builder, relation.initial_compare,
                         relation.initial_branch, initial_offset,
                         runtime_bytes - relation.mutable_object_span);
      LLVMBasicBlockRef initial_block = nullptr;
      for (unsigned index = 0; index < LLVMCountIncoming(relation.origin);
           ++index)
        if (LLVMGetIncomingValue(relation.origin, index) ==
            relation.initial_load)
          initial_block = LLVMGetIncomingBlock(relation.origin, index);
      if (!initial_block)
        fail("successor mutable arena initial edge is ambiguous");
      LLVMPositionBuilderBefore(
          builder, LLVMGetBasicBlockTerminator(initial_block));
      initial_cast = build_mutable_arena_pointer(
          context, builder, arena_root, initial_offset,
          "ebpfos.initial.mutable.object");
    } else {
      LLVMValueRef initial_next = LLVMGetNextInstruction(relation.initial_load);
      if (!initial_next)
        fail("LLVM provenance load placement is invalid");
      LLVMPositionBuilderBefore(builder, initial_next);
      LLVMValueRef initial_base = relation.initial_load;
      if (relation.displacement)
        initial_base = build_byte_gep(
            context, builder, relation.initial_load, relation.displacement,
            "ebpfos.initial.object.base");
      initial_cast = build_rdonly_cast(
          context, builder, cast_function, cast_type, initial_base,
          relation.object_btf_id, "ebpfos.initial.object");
    }

    LLVMPositionBuilderBefore(builder, relation.progress_load);
    if (relation.displacement) {
      LLVMValueRef progress_field = build_byte_gep(
          context, builder, relation.origin, -relation.displacement,
          "ebpfos.progress.field");
      LLVMSetOperand(relation.progress_load, 0, progress_field);
    }
    const LLVMBasicBlockRef header = LLVMGetInstructionParent(relation.origin);
    LLVMValueRef progress_offset = nullptr;
    if (relation.mutable_arena) {
      LLVMPositionBuilderBefore(builder, relation.null_compare);
      progress_offset = build_arena_offset(
          context, builder, relation.progress_load, runtime_virtual_base,
          "ebpfos.progress.arena.offset");
guard_arena_offset(context, builder, relation.null_compare,
                         relation.backedge, progress_offset,
                         runtime_bytes - relation.mutable_object_span);
    }
    LLVMBasicBlockRef cast_block = LLVMAppendBasicBlockInContext(
        context, relation.function, "ebpfos.pointer.progress");
    LLVMPositionBuilderAtEnd(builder, cast_block);
    LLVMValueRef progress_cast = nullptr;
    if (relation.mutable_arena) {
      progress_cast = build_mutable_arena_pointer(
          context, builder, arena_root, progress_offset,
          "ebpfos.progress.mutable.object");
    } else {
      LLVMValueRef progress_base = relation.progress_load;
      if (relation.displacement)
        progress_base = build_byte_gep(
            context, builder, relation.progress_load, relation.displacement,
            "ebpfos.progress.object.base");
      progress_cast = build_rdonly_cast(
          context, builder, cast_function, cast_type, progress_base,
          relation.object_btf_id, "ebpfos.progress.object");
    }
    LLVMBuildBr(builder, header);

    unsigned header_successors = 0;
    for (unsigned index = 0; index < LLVMGetNumSuccessors(relation.backedge);
         ++index) {
      if (LLVMGetSuccessor(relation.backedge, index) != header)
        continue;
      LLVMSetSuccessor(relation.backedge, index, cast_block);
      ++header_successors;
    }
    if (header_successors != 1)
      fail("eBPFOS pointer-chain backedge is ambiguous");

    LLVMBasicBlockRef progress_block = nullptr;
    for (unsigned index = 0; index < LLVMCountIncoming(relation.origin);
         ++index) {
      if (LLVMGetIncomingValue(relation.origin, index) == relation.progress_load)
        progress_block = LLVMGetIncomingBlock(relation.origin, index);
    }
    if (!progress_block)
      fail("eBPFOS pointer-chain phi replacement is ambiguous");

    std::vector<LLVMValueRef> header_phis;
    for (LLVMValueRef instruction = LLVMGetFirstInstruction(header);
         instruction && LLVMIsAPHINode(instruction);
         instruction = LLVMGetNextInstruction(instruction))
      header_phis.push_back(instruction);
    LLVMValueRef typed_origin = nullptr;
    for (LLVMValueRef old_phi : header_phis) {
      LLVMPositionBuilderBefore(builder, old_phi);
      LLVMValueRef new_phi = LLVMBuildPhi(
          builder, LLVMTypeOf(old_phi),
          old_phi == relation.origin ? "ebpfos.pointer.object"
                                     : "ebpfos.pointer.carried");
      std::vector<LLVMValueRef> incoming_values;
      std::vector<LLVMBasicBlockRef> incoming_blocks;
      unsigned replaced_initial = 0;
      unsigned replaced_progress = 0;
      for (unsigned index = 0; index < LLVMCountIncoming(old_phi); ++index) {
        LLVMValueRef incoming = LLVMGetIncomingValue(old_phi, index);
        LLVMBasicBlockRef incoming_block = LLVMGetIncomingBlock(old_phi, index);
        if (old_phi == relation.origin && incoming == relation.initial_load) {
          incoming = initial_cast;
          ++replaced_initial;
        } else if (old_phi == relation.origin &&
                   incoming == relation.progress_load) {
          incoming = progress_cast;
          ++replaced_progress;
        }
        if (incoming_block == progress_block)
          incoming_block = cast_block;
        incoming_values.push_back(incoming);
        incoming_blocks.push_back(incoming_block);
      }
      if (old_phi == relation.origin &&
          (replaced_initial != 1 || replaced_progress != 1))
        fail("eBPFOS pointer-chain phi replacement is ambiguous");
      LLVMAddIncoming(new_phi, incoming_values.data(), incoming_blocks.data(),
                      static_cast<unsigned>(incoming_values.size()));
      LLVMReplaceAllUsesWith(old_phi, new_phi);
      if (old_phi == relation.origin)
        typed_origin = new_phi;
      LLVMInstructionEraseFromParent(old_phi);
    }
    if (!typed_origin)
      fail("eBPFOS pointer-chain typed origin is absent");
    relation.origin = typed_origin;
    if (relation.access) {
      LLVMReplaceAllUsesWith(relation.access, relation.origin);
      LLVMInstructionEraseFromParent(relation.access);
    }
    LLVMDisposeBuilder(builder);
  }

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
  std::ofstream sidecar(sidecar_output, std::ios::binary | std::ios::trunc);
  if (!sidecar)
    fail("cannot write provenance sidecar");
  sidecar << "{\n"
          << "  \"artifact_kind\": \"ebpfos-llvm-pointer-provenance-v6\",\n"
          << "  \"module\": \"" << escape(module_name) << "\",\n"
          << "  \"records\": [\n";
  for (size_t index = 0; index < relations.size(); ++index) {
    const Relation &relation = relations[index];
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
        std::to_string(selected_ordinal) + ":" +
        std::to_string(progress_ordinal);
    sidecar << "    {\n"
            << "      \"arena_root_symbol\": ";
    if (relation.mutable_arena)
      sidecar << "\"" << arena_root_symbol << "\",\n";
    else
      sidecar << "null,\n";
    sidecar
            << "      \"allocator_cache_global\": ";
    if (relation.allocator_cache_global.empty())
      sidecar << "null,\n";
    else
      sidecar << "\"" << escape(relation.allocator_cache_global) << "\",\n";
    sidecar << "      \"backedge_instruction_ordinal\": " << backedge_ordinal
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
            << "      \"initial_cast\": \""
            << (relation.mutable_arena ? "successor-mutable-map-value"
                                       : "bpf-rdonly-cast-btf")
            << "\",\n"
            << "      \"initial_load_instruction_ordinal\": "
            << initial_ordinal << ",\n"
            << "      \"instruction_ordinal\": " << selected_ordinal << ",\n"
            << "      \"kfunc_btf_id\": " << kfunc_btf_id << ",\n"
            << "      \"kfunc_call_count\": "
            << (relation.mutable_arena ? 0 : 2) << ",\n"
            << "      \"kfunc_symbol\": ";
    if (relation.mutable_arena)
      sidecar << "null,\n";
    else
      sidecar << "\"bpf_rdonly_cast\",\n";
    sidecar
            << "      \"mutability\": \""
            << (relation.mutable_arena ? "successor-owned-writable-arena"
                                       : "read-only-kernel-btf")
            << "\",\n"
            << "      \"object_btf_id\": " << relation.object_btf_id << ",\n"
            << "      \"object_type\": \"" << escape(relation.object_type)
            << "\",\n"
            << "      \"origin_kind\": \"phi\",\n"
            << "      \"ownership_proof\": \""
            << (relation.mutable_arena ? "unique-successor-stack-alloca-store"
                                       : "allocator-cache-object")
            << "\",\n"
            << "      \"progress_cast\": \""
            << (relation.mutable_arena ? "successor-mutable-map-value"
                                       : "bpf-rdonly-cast-btf")
            << "\",\n"
            << "      \"progress_load_instruction_ordinal\": "
            << progress_ordinal << ",\n"
            << "      \"progress_source_offset\": "
            << -relation.displacement << ",\n"
            << "      \"projection_offset\": " << -relation.displacement
            << ",\n"
            << "      \"relocation_symbol\": \""
            << escape(relation.relocation_symbol) << "\",\n"
            << "      \"relation_kind\": \"null-terminated-pointer-chain\",\n"
            << "      \"representation\": \""
            << (relation.displacement ? "embedded-node-to-object-base"
                                      : "typed-object-chain")
            << "\",\n"
            << "      \"runtime_arena_bytes\": ";
    if (relation.mutable_arena)
      sidecar << runtime_bytes << ",\n";
    else
      sidecar << "null,\n";
    sidecar << "      \"runtime_virtual_base\": ";
    if (relation.mutable_arena)
      sidecar << runtime_virtual_base << ",\n";
    else
      sidecar << "null,\n";
    sidecar << "      \"verifier_object_span\": "
            << (relation.mutable_arena ? relation.mutable_object_span
                                        : -relation.displacement + 8) << ",\n"
            << "      \"write_effect\": \""
            << (relation.mutable_arena ? "callee-mutates-embedded-object"
                                       : "read-only")
            << "\"\n"
            << "    }" << (index + 1 == relations.size() ? "\n" : ",\n");
  }
  sidecar << "  ]\n"
          << "}\n";
  sidecar.close();

  LLVMDisposeModule(module);
  LLVMContextDispose(context);
  return 0;
}
