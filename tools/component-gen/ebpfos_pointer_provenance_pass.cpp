#include <algorithm>
#include <cctype>
#include <functional>
#include <map>
#include <set>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <regex>
#include <sstream>
#include <string>
#include <sys/wait.h>
#include <tuple>
#include <unistd.h>
#include <utility>
#include <unordered_set>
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
struct LLVMOpaqueAttribute;
using LLVMContextRef = LLVMOpaqueContext *;
using LLVMMemoryBufferRef = LLVMOpaqueMemoryBuffer *;
using LLVMModuleRef = LLVMOpaqueModule *;
using LLVMValueRef = LLVMOpaqueValue *;
using LLVMBasicBlockRef = LLVMOpaqueBasicBlock *;
using LLVMUseRef = LLVMOpaqueUse *;
using LLVMBuilderRef = LLVMOpaqueBuilder *;
using LLVMTypeRef = LLVMOpaqueType *;
using LLVMTargetDataRef = LLVMOpaqueTargetData *;
using LLVMAttributeRef = LLVMOpaqueAttribute *;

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
unsigned LLVMABIAlignmentOfType(LLVMTargetDataRef, LLVMTypeRef);
unsigned long long LLVMOffsetOfElement(LLVMTargetDataRef, LLVMTypeRef,
                                      unsigned);
LLVMValueRef LLVMGetFirstGlobal(LLVMModuleRef);
LLVMValueRef LLVMGetNextGlobal(LLVMValueRef);
LLVMValueRef LLVMGetInitializer(LLVMValueRef);
const char *LLVMGetSection(LLVMValueRef);
int LLVMIsGlobalConstant(LLVMValueRef);
char *LLVMPrintTypeToString(LLVMTypeRef);
LLVMValueRef LLVMGetFirstFunction(LLVMModuleRef);
LLVMValueRef LLVMGetNextFunction(LLVMValueRef);
LLVMValueRef LLVMGetNamedFunction(LLVMModuleRef, const char *);
LLVMValueRef LLVMAddFunction(LLVMModuleRef, const char *, LLVMTypeRef);
LLVMTypeRef LLVMGlobalGetValueType(LLVMValueRef);
unsigned LLVMGetFunctionCallConv(LLVMValueRef);
const char *LLVMGetValueName2(LLVMValueRef, size_t *);
LLVMBasicBlockRef LLVMGetFirstBasicBlock(LLVMValueRef);
LLVMBasicBlockRef LLVMGetNextBasicBlock(LLVMBasicBlockRef);
LLVMValueRef LLVMGetFirstInstruction(LLVMBasicBlockRef);
LLVMValueRef LLVMGetNextInstruction(LLVMValueRef);
char *LLVMPrintValueToString(LLVMValueRef);
LLVMValueRef LLVMGetOperand(LLVMValueRef, unsigned);
int LLVMGetNumOperands(LLVMValueRef);
unsigned LLVMGetNumArgOperands(LLVMValueRef);
LLVMValueRef LLVMGetArgOperand(LLVMValueRef, unsigned);
LLVMValueRef LLVMGetCalledValue(LLVMValueRef);
unsigned LLVMLookupIntrinsicID(const char *, size_t);
LLVMValueRef LLVMGetIntrinsicDeclaration(LLVMModuleRef, unsigned, LLVMTypeRef *, size_t);
unsigned LLVMGetInstructionCallConv(LLVMValueRef);
LLVMValueRef LLVMIsAFunction(LLVMValueRef);
unsigned LLVMGetEnumAttributeKindForName(const char *, size_t);
LLVMAttributeRef LLVMCreateEnumAttribute(LLVMContextRef, unsigned,
                                         uint64_t);
LLVMAttributeRef LLVMGetEnumAttributeAtIndex(LLVMValueRef, unsigned, unsigned);
LLVMAttributeRef LLVMGetCallSiteEnumAttribute(LLVMValueRef, unsigned,
                                              unsigned);
uint64_t LLVMGetEnumAttributeValue(LLVMAttributeRef);
void LLVMAddAttributeAtIndex(LLVMValueRef, unsigned, LLVMAttributeRef);
void LLVMAddCallSiteAttribute(LLVMValueRef, unsigned, LLVMAttributeRef);
unsigned LLVMGetCallSiteAttributeCount(LLVMValueRef, unsigned);
void LLVMGetCallSiteAttributes(LLVMValueRef, unsigned, LLVMAttributeRef *);
int LLVMIsTailCall(LLVMValueRef);
void LLVMSetTailCall(LLVMValueRef, int);
unsigned LLVMGetTailCallKind(LLVMValueRef);
void LLVMSetTailCallKind(LLVMValueRef, unsigned);
void LLVMSetInstructionCallConv(LLVMValueRef, unsigned);
LLVMValueRef LLVMIsAInvokeInst(LLVMValueRef);
int LLVMVerifyModule(LLVMModuleRef, int, char **);
unsigned LLVMCountIncoming(LLVMValueRef);
LLVMBasicBlockRef LLVMGetIncomingBlock(LLVMValueRef, unsigned);
void LLVMInstructionEraseFromParent(LLVMValueRef);
unsigned LLVMGetNumSuccessors(LLVMValueRef);
LLVMBasicBlockRef LLVMGetSuccessor(LLVMValueRef, unsigned);
using LLVMMetadataRef = struct LLVMOpaqueMetadata *;
LLVMMetadataRef LLVMInstructionGetDebugLoc(LLVMValueRef);
void LLVMInstructionSetDebugLoc(LLVMValueRef, LLVMMetadataRef);
void LLVMRemoveEnumAttributeAtIndex(LLVMValueRef, unsigned, unsigned);
void LLVMRemoveCallSiteEnumAttribute(LLVMValueRef, unsigned, unsigned);
unsigned LLVMCountParams(LLVMValueRef);
LLVMValueRef LLVMGetParam(LLVMValueRef, unsigned);
LLVMValueRef LLVMIsAConstantInt(LLVMValueRef);
LLVMValueRef LLVMIsAConstantExpr(LLVMValueRef);
LLVMValueRef LLVMIsAGlobalVariable(LLVMValueRef);
LLVMValueRef LLVMIsAInstruction(LLVMValueRef);
LLVMTypeRef LLVMGetCalledFunctionType(LLVMValueRef);
LLVMValueRef LLVMIsAAllocaInst(LLVMValueRef);
LLVMValueRef LLVMIsACallInst(LLVMValueRef);
LLVMValueRef LLVMIsAStoreInst(LLVMValueRef);
long long LLVMConstIntGetSExtValue(LLVMValueRef);
unsigned long long LLVMConstIntGetZExtValue(LLVMValueRef);
LLVMValueRef LLVMIsALoadInst(LLVMValueRef);
LLVMValueRef LLVMIsAGetElementPtrInst(LLVMValueRef);
LLVMValueRef LLVMIsAPHINode(LLVMValueRef);
LLVMValueRef LLVMIsAReturnInst(LLVMValueRef);
LLVMValueRef LLVMIsASelectInst(LLVMValueRef);
LLVMValueRef LLVMIsAICmpInst(LLVMValueRef);
LLVMValueRef LLVMIsABranchInst(LLVMValueRef);
LLVMValueRef LLVMIsAAtomicCmpXchgInst(LLVMValueRef);
LLVMValueRef LLVMIsAAtomicRMWInst(LLVMValueRef);
LLVMValueRef LLVMIsAFenceInst(LLVMValueRef);
LLVMValueRef LLVMIsAUnreachableInst(LLVMValueRef);
LLVMValueRef LLVMIsAIntToPtrInst(LLVMValueRef);
LLVMValueRef LLVMIsAPtrToIntInst(LLVMValueRef);
LLVMValueRef LLVMIsAZExtInst(LLVMValueRef);
LLVMValueRef LLVMIsABinaryOperator(LLVMValueRef);
unsigned LLVMGetInstructionOpcode(LLVMValueRef);
unsigned LLVMGetConstOpcode(LLVMValueRef);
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
LLVMContextRef LLVMGetModuleContext(LLVMModuleRef);
unsigned LLVMGetMDKindIDInContext(LLVMContextRef, const char *, unsigned);
LLVMValueRef LLVMGetMetadata(LLVMValueRef, unsigned);
LLVMValueRef LLVMIsAMDNode(LLVMValueRef);
LLVMValueRef LLVMIsAMDString(LLVMValueRef);
unsigned LLVMGetMDNodeNumOperands(LLVMValueRef);
void LLVMGetMDNodeOperands(LLVMValueRef, LLVMValueRef *);
const char *LLVMGetMDString(LLVMValueRef, unsigned *);
unsigned LLVMGetICmpPredicate(LLVMValueRef);
int LLVMIsNull(LLVMValueRef);
LLVMValueRef LLVMGetNamedGlobal(LLVMModuleRef, const char *);
LLVMValueRef LLVMAddGlobal(LLVMModuleRef, LLVMTypeRef, const char *);
LLVMTypeRef LLVMTypeOf(LLVMValueRef);
int LLVMGetTypeKind(LLVMTypeRef);
unsigned LLVMGetIntTypeWidth(LLVMTypeRef);
int LLVMIsFunctionVarArg(LLVMTypeRef);
LLVMTypeRef LLVMGetReturnType(LLVMTypeRef);
unsigned LLVMCountParamTypes(LLVMTypeRef);
void LLVMGetParamTypes(LLVMTypeRef, LLVMTypeRef *);
unsigned LLVMCountStructElementTypes(LLVMTypeRef);
LLVMTypeRef LLVMStructGetTypeAtIndex(LLVMTypeRef, unsigned);
LLVMTypeRef LLVMGetElementType(LLVMTypeRef);
unsigned long long LLVMGetArrayLength2(LLVMTypeRef);
  LLVMTypeRef LLVMGetGEPSourceElementType(LLVMValueRef);
  const char *LLVMGetStructName(LLVMTypeRef);
  LLVMTypeRef LLVMGetTypeByName2(LLVMContextRef, const char *);
  int LLVMIsAConstant(LLVMValueRef);
  LLVMTypeRef LLVMInt8TypeInContext(LLVMContextRef);
LLVMTypeRef LLVMInt32TypeInContext(LLVMContextRef);
LLVMTypeRef LLVMInt64TypeInContext(LLVMContextRef);
LLVMTypeRef LLVMVoidTypeInContext(LLVMContextRef);
LLVMTypeRef LLVMFunctionType(LLVMTypeRef, LLVMTypeRef *, unsigned, int);
LLVMTypeRef LLVMPointerTypeInContext(LLVMContextRef, unsigned);
unsigned LLVMCountParamTypes(LLVMTypeRef);
void LLVMGetParamTypes(LLVMTypeRef, LLVMTypeRef *);
void LLVMSetLinkage(LLVMValueRef, unsigned);
LLVMValueRef LLVMBuildUnreachable(LLVMBuilderRef);
LLVMValueRef LLVMBuildRet(LLVMBuilderRef, LLVMValueRef);
int LLVMIsGlobalConstant(LLVMValueRef);
unsigned LLVMGetLinkage(LLVMValueRef);
LLVMUseRef LLVMGetFirstUse(LLVMValueRef);
LLVMUseRef LLVMGetNextUse(LLVMUseRef);
LLVMValueRef LLVMGetUser(LLVMUseRef);
char *LLVMPrintTypeToString(LLVMTypeRef);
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
LLVMValueRef LLVMBuildAdd(LLVMBuilderRef, LLVMValueRef, LLVMValueRef,
                          const char *);
LLVMValueRef LLVMBuildTrunc(LLVMBuilderRef, LLVMValueRef, LLVMTypeRef,
                            const char *);
LLVMValueRef LLVMBuildIntToPtr(LLVMBuilderRef, LLVMValueRef, LLVMTypeRef,
                               const char *);
LLVMValueRef LLVMBuildICmp(LLVMBuilderRef, unsigned, LLVMValueRef,
                           LLVMValueRef, const char *);
LLVMValueRef LLVMBuildOr(LLVMBuilderRef, LLVMValueRef, LLVMValueRef,
                         const char *);
LLVMValueRef LLVMBuildAnd(LLVMBuilderRef, LLVMValueRef, LLVMValueRef,
                          const char *);
LLVMValueRef LLVMBuildCall2(LLVMBuilderRef, LLVMTypeRef, LLVMValueRef,
                            LLVMValueRef *, unsigned, const char *);
LLVMValueRef LLVMBuildBr(LLVMBuilderRef, LLVMBasicBlockRef);
LLVMValueRef LLVMBuildCondBr(LLVMBuilderRef, LLVMValueRef, LLVMBasicBlockRef,
                             LLVMBasicBlockRef);
LLVMValueRef LLVMBuildRetVoid(LLVMBuilderRef);
LLVMValueRef LLVMBuildSelect(LLVMBuilderRef, LLVMValueRef, LLVMValueRef,
                             LLVMValueRef, const char *);
LLVMValueRef LLVMBuildAlloca(LLVMBuilderRef, LLVMTypeRef, const char *);
LLVMValueRef LLVMBuildStore(LLVMBuilderRef, LLVMValueRef, LLVMValueRef);
LLVMValueRef LLVMBuildLoad2(LLVMBuilderRef, LLVMTypeRef, LLVMValueRef,
                            const char *);
void LLVMSetVolatile(LLVMValueRef, int);
int LLVMGetVolatile(LLVMValueRef);
unsigned LLVMGetOrdering(LLVMValueRef);
unsigned LLVMGetAlignment(LLVMValueRef);
unsigned LLVMGetPointerAddressSpace(LLVMTypeRef);
LLVMAttributeRef LLVMGetStringAttributeAtIndex(LLVMValueRef, unsigned, const char *, unsigned);
const char *LLVMGetStringAttributeValue(LLVMAttributeRef, unsigned *);
void LLVMSetAlignment(LLVMValueRef, unsigned);
LLVMValueRef LLVMConstNull(LLVMTypeRef);
LLVMValueRef LLVMBuildPhi(LLVMBuilderRef, LLVMTypeRef, const char *);
void LLVMAddIncoming(LLVMValueRef, LLVMValueRef *, LLVMBasicBlockRef *,
                     unsigned);
void LLVMSetSuccessor(LLVMValueRef, unsigned, LLVMBasicBlockRef);
void LLVMSetOperand(LLVMValueRef, unsigned, LLVMValueRef);
unsigned long long LLVMConstIntGetZExtValue(LLVMValueRef);
void LLVMSetSection(LLVMValueRef, const char *);
void LLVMReplaceAllUsesWith(LLVMValueRef, LLVMValueRef);
void LLVMInstructionRemoveFromParent(LLVMValueRef);
void LLVMInsertIntoBuilder(LLVMBuilderRef, LLVMValueRef);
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

std::string join_strings(const std::vector<std::string> &values,
                         const std::string &delimiter) {
    std::ostringstream out;
    for (size_t index = 0; index < values.size(); ++index) {
        if (index)
            out << delimiter;
        out << values[index];
    }
    return out.str();
}

std::string json_string_array(const std::vector<std::string> &values) {
    std::ostringstream out;
    out << "[";
    for (size_t index = 0; index < values.size(); ++index) {
        if (index)
            out << ",";
        out << "\"" << escape(values[index]) << "\"";
    }
    out << "]";
    return out.str();
}

std::string json_uint_array(const std::vector<unsigned> &values) {
    std::ostringstream out;
    out << "[";
    for (size_t index = 0; index < values.size(); ++index) {
        if (index)
            out << ",";
        out << values[index];
    }
    out << "]";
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

// A loop-carried value is not always an instruction: a header phi may take a
// constant (a null pointer, a constant expression) on its back edge. Such a
// value has no defining instruction, and 0 says exactly that rather than
// pretending to an ordinal it does not have.
unsigned value_instruction_ordinal(LLVMValueRef function, LLVMValueRef value) {
  if (!value || !LLVMIsAInstruction(value))
    return 0;
  return instruction_ordinal(function, value);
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
    std::vector<std::string> progress_callers;
    LLVMValueRef terminating_condition_function = nullptr;
    uint32_t terminating_condition_call_count = 0;
    uint32_t terminating_condition_progress_edge_count = 0;
    std::string progress_inline_caller;
    uint32_t progress_function_call_count = 0;
    uint32_t lowered_instance_count = 0;
};

struct TerminalEffectCall {
  LLVMValueRef function = nullptr;
  LLVMValueRef callee = nullptr;
  LLVMValueRef entry_branch = nullptr;
  LLVMValueRef call = nullptr;
  LLVMValueRef backedge = nullptr;
  std::string descriptor_identity;
  unsigned caller_parameter_count = 0;
};

struct QuiescentRetryChunk {
  LLVMValueRef function = nullptr;
  LLVMBasicBlockRef header = nullptr;
  LLVMBasicBlockRef initial = nullptr;
  LLVMBasicBlockRef latch = nullptr;
  LLVMValueRef header_instruction = nullptr;
  LLVMValueRef source_condition_call = nullptr;
  LLVMValueRef retry_acquire_call = nullptr;
  LLVMValueRef retry_acquire_branch = nullptr;
  LLVMValueRef retry_gate = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned retry_successor_index = 0;
  unsigned exit_successor_index = 0;
  unsigned retry_acquire_successor_index = 0;
  unsigned retry_acquire_failure_successor_index = 0;
  unsigned retry_effect_instruction_count = 0;
  unsigned retry_effect_block_count = 0;
  unsigned retry_acquire_call_count = 0;
  unsigned retry_state_store_count = 0;
  unsigned latch_state_store_count = 0;
  uint64_t loop_control_flow_branches = 0;
  uint64_t maximum_loop_retries = 0;
};

struct PointerTraversalLoop {
  LLVMValueRef function = nullptr;
  LLVMValueRef induction = nullptr;
  LLVMValueRef progress_address = nullptr;
  LLVMValueRef progress_load = nullptr;
  LLVMValueRef progress_call = nullptr;
  LLVMValueRef progress_callee = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned backedge_successor_index = 0;
  unsigned progress_state_argument_index = 0;
  unsigned caller_state_parameter_index = 0;
  uint64_t progress_access_bytes = 0;
  uint64_t progress_load_offset_bytes = 0;
  uint64_t progress_object_span_bytes = 0;
};

struct KOperationInductionLoop {
  LLVMValueRef function = nullptr;
  LLVMValueRef induction = nullptr;
  LLVMValueRef progress_call = nullptr;
  LLVMValueRef progress_increment = nullptr;
  LLVMValueRef progress_normalization = nullptr;
  LLVMValueRef bound_compare = nullptr;
  LLVMValueRef backedge = nullptr;
  std::string descriptor_identity;
  unsigned backedge_successor_index = 0;
  uint64_t initial_value = 0;
  uint64_t progress_increment_value = 0;
  uint64_t progress_normalization_mask = 0;
  uint64_t inclusive_upper_bound = 0;
};

struct ConstantCountdownLoop {
  LLVMValueRef function = nullptr;
  LLVMValueRef induction = nullptr;
  LLVMValueRef decrement = nullptr;
  LLVMValueRef body_call = nullptr;
  LLVMValueRef exit_compare = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned backedge_successor_index = 0;
  uint64_t initial_value = 0;
  uint64_t decrement_value = 0;
  uint64_t body_call_argument = 0;
  unsigned body_call_source_instruction_count = 0;
  unsigned caller_callee_call_count = 0;
  LLVMBasicBlockRef enclosing_header = nullptr;
  LLVMValueRef enclosing_backedge = nullptr;
  unsigned enclosing_backedge_successor_index = 0;
  unsigned enclosing_loop_block_count = 0;
  unsigned enclosing_loop_entry_edge_count = 0;
  unsigned enclosing_loop_exit_edge_count = 0;
  std::string enclosing_backedge_kind = "none";
  bool enclosing_cycle = false;
  bool body_call_inlined = false;
};

struct BoundedByteScanLoop {
  LLVMValueRef function = nullptr;
  LLVMValueRef pointer_induction = nullptr;
  LLVMValueRef countdown_induction = nullptr;
  LLVMValueRef byte_load = nullptr;
  LLVMValueRef sentinel_compare = nullptr;
  LLVMValueRef pointer_increment = nullptr;
  LLVMValueRef countdown_decrement = nullptr;
  LLVMValueRef bound_compare = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned pointer_parameter_index = 0;
  unsigned bound_parameter_index = 0;
  unsigned backedge_successor_index = 0;
};

struct BoundedKOperationWordScanLoop {
  LLVMValueRef function = nullptr;
  LLVMValueRef word_induction = nullptr;
  LLVMValueRef remaining_induction = nullptr;
  LLVMValueRef offset_induction = nullptr;
  LLVMValueRef sentinel_compare = nullptr;
  LLVMValueRef remaining_decrement = nullptr;
  LLVMValueRef offset_increment = nullptr;
  LLVMValueRef bound_compare = nullptr;
  LLVMValueRef progress_call = nullptr;
  LLVMValueRef progress_load = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned bound_parameter_index = 0;
  unsigned backedge_successor_index = 0;
};

// One value a source loop iteration carries across its back edge.  A
// continuation boundary is admitted only when every crossing value is a
// scalar, an arena-relative offset, or a sealed linear token; anything else --
// a live page reference, a local mapping address -- is recorded as an
// unresolved obligation rather than assumed transportable.
struct ContinuationCrossingValue {
  std::string role;
  std::string value_kind;
  std::string provenance;
  unsigned definition_ordinal = 0;
  unsigned incoming_index = 0;
  uint64_t scalar_bits = 0;
  bool pointer_typed = false;
  bool scalar_recurrence = false;
  bool arena_relative = false;
  bool sealed_linear_token = false;
  bool unresolved = false;
  std::vector<std::string> relations;
};

// An ordered effect the loop body performs, with its source multiplicity.  The
// multiplicity is the number of distinct call sites in the loop body, never a
// count invented from a bound.
struct ContinuationOrderedEffect {
  std::string effect_kind;
  std::string callee;
  unsigned first_instruction_ordinal = 0;
  unsigned site_count = 0;
  bool mapping_ownership = false;
  bool resource_release = false;
  bool unresolved = false;
};

struct ContinuationBoundary {
  LLVMValueRef function = nullptr;
  LLVMBasicBlockRef header = nullptr;
  LLVMValueRef induction = nullptr;
  LLVMBasicBlockRef latch = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned header_ordinal = 0;
  unsigned latch_ordinal = 0;
  unsigned backedge_ordinal = 0;
  unsigned backedge_successor_index = 0;
  unsigned loop_block_count = 0;
  unsigned loop_instruction_count = 0;
  unsigned entry_edge_count = 0;
  unsigned early_exit_count = 0;
  bool enclosing_cycle = false;
  std::string enclosing_backedge_kind = "none";
  std::vector<unsigned> early_exit_ordinals;
  // "sealed-linear-token" only when every crossing value is transportable and
  // no effect is unresolved; otherwise the live mapping or resource this loop
  // holds is named as unresolved rather than assumed movable.
  std::string resource_ownership = "unresolved-live-resource";
  bool verified_transportable = false;
  std::vector<unsigned> exiting_terminator_ordinals;
  std::vector<unsigned> exit_target_ordinals;
  std::vector<ContinuationCrossingValue> transition_values;
  std::vector<ContinuationOrderedEffect> ordered_effects;
};

struct NumericIteratorLowering {
  LLVMValueRef function = nullptr;
  unsigned header_ordinal = 0;
  unsigned backedge_ordinal = 0;
  unsigned scalar_bits = 0;
  uint64_t minimum_progress = 0;
  unsigned exit_edge_count = 0;
};


struct TerminalSinkLoop {
  LLVMValueRef function = nullptr;
  LLVMBasicBlockRef header = nullptr;
  LLVMBasicBlockRef latch = nullptr;
  LLVMValueRef header_instruction = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned loop_block_count = 0;
  unsigned loop_instruction_count = 0;
  unsigned entry_edge_count = 0;
  unsigned nested_mustprogress_backedge_count = 0;
};

struct ReadConsistencyRetryLoop {
  LLVMValueRef function = nullptr;
  LLVMBasicBlockRef header = nullptr;
  LLVMBasicBlockRef latch = nullptr;
  LLVMValueRef header_instruction = nullptr;
  LLVMValueRef guard_load = nullptr;
  LLVMValueRef guard_compare = nullptr;
  LLVMValueRef backedge = nullptr;
  unsigned retry_successor_index = 0;
  unsigned exit_successor_index = 0;
  unsigned loop_block_count = 0;
  unsigned loop_instruction_count = 0;
  unsigned entry_edge_count = 0;
  unsigned exit_edge_count = 0;
  unsigned volatile_load_count = 0;
  unsigned stack_store_count = 0;
  unsigned koperation_call_count = 0;
  unsigned function_return_bits = 0;
  unsigned guard_load_bits = 0;
  bool loop_metadata_present = false;
};

struct MaskedPointerIndex {
  LLVMValueRef function = nullptr;
  LLVMValueRef count_load = nullptr;
  LLVMValueRef mask_shift = nullptr;
  LLVMValueRef mask_invert = nullptr;
  LLVMValueRef masked_index = nullptr;
  LLVMValueRef base_load = nullptr;
  LLVMValueRef indexed_pointer = nullptr;
  unsigned root_parameter_index = 0;
  uint64_t count_field_offset_bytes = 0;
  uint64_t base_pointer_field_offset_bytes = 0;
  uint64_t element_bytes = 0;
};

 struct ScalarPointerOffset {
   LLVMValueRef function = nullptr;
   LLVMValueRef load = nullptr;
   LLVMValueRef address_add = nullptr;
   LLVMValueRef pointer_cast = nullptr;
   LLVMValueRef scalar_source_global = nullptr;
   LLVMValueRef pointer_base_global = nullptr;
   unsigned pointer_operand_index = 0;
 };

 struct SlabOffsetGuard {
   LLVMValueRef function = nullptr;
   LLVMValueRef compare = nullptr;
   LLVMValueRef branch = nullptr;
   LLVMValueRef offset = nullptr;
   unsigned offset_field = 0;
   unsigned bound_field = 0;
   unsigned branch_ordinal = 0;
 };

std::string generated_koperation_descriptor_identity(
    LLVMValueRef function) {
  static constexpr char prefix[] = "__ebpfos_koperation_";
  const std::string symbol = name(function);
  if (symbol.size() != sizeof(prefix) - 1 + 64 ||
      symbol.compare(0, sizeof(prefix) - 1, prefix) != 0)
    return "";
  const std::string digest = symbol.substr(sizeof(prefix) - 1);
  if (!std::all_of(digest.begin(), digest.end(), [](unsigned char value) {
        return (value >= '0' && value <= '9') ||
               (value >= 'a' && value <= 'f');
      }))
    return "";
  return "sha256:" + digest;
}

unsigned block_instruction_count(LLVMBasicBlockRef block) {
  unsigned count = 0;
  for (LLVMValueRef instruction = LLVMGetFirstInstruction(block); instruction;
       instruction = LLVMGetNextInstruction(instruction))
    ++count;
  return count;
}

std::vector<TerminalEffectCall> discover_terminal_effect_calls(
    LLVMModuleRef module) {
  static constexpr char noreturn_name[] = "noreturn";
  const unsigned noreturn_kind = LLVMGetEnumAttributeKindForName(
      noreturn_name, sizeof(noreturn_name) - 1);
  if (!noreturn_kind)
    fail("LLVM noreturn attribute is unavailable");

  std::vector<TerminalEffectCall> relations;
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function)) {
    LLVMTypeRef function_type = LLVMGlobalGetValueType(function);
    if (!function_type || LLVMGetTypeKind(function_type) != 9 ||
        LLVMIsFunctionVarArg(function_type) ||
        LLVMGetTypeKind(LLVMGetReturnType(function_type)) != 0 ||
        !LLVMGetEnumAttributeAtIndex(function, ~0U, noreturn_kind))
      continue;

    LLVMBasicBlockRef entry = LLVMGetFirstBasicBlock(function);
    if (!entry)
      continue;
    LLVMBasicBlockRef loop = LLVMGetNextBasicBlock(entry);
    if (!loop || LLVMGetNextBasicBlock(loop) ||
        block_instruction_count(entry) != 1 ||
        block_instruction_count(loop) != 2)
      continue;

    LLVMValueRef entry_branch = LLVMGetFirstInstruction(entry);
    LLVMValueRef call = LLVMGetFirstInstruction(loop);
    LLVMValueRef backedge = LLVMGetNextInstruction(call);
    if (!LLVMIsABranchInst(entry_branch) ||
        LLVMGetBasicBlockTerminator(entry) != entry_branch ||
        LLVMGetNumSuccessors(entry_branch) != 1 ||
        LLVMGetSuccessor(entry_branch, 0) != loop ||
        !LLVMIsACallInst(call) ||
        !LLVMIsABranchInst(backedge) ||
        LLVMGetBasicBlockTerminator(loop) != backedge ||
        LLVMGetNumSuccessors(backedge) != 1 ||
        LLVMGetSuccessor(backedge, 0) != loop)
      continue;

    LLVMValueRef callee = LLVMGetCalledValue(call);
    if (!callee || !LLVMIsAFunction(callee) ||
        LLVMGetFirstBasicBlock(callee) || LLVMGetNumArgOperands(call) != 0 ||
        LLVMGetFunctionCallConv(callee) != LLVMGetInstructionCallConv(call) ||
        LLVMGetTypeKind(LLVMTypeOf(call)) != 0 || LLVMGetFirstUse(call))
      continue;
    LLVMTypeRef callee_type = LLVMGlobalGetValueType(callee);
    if (!callee_type || LLVMGetTypeKind(callee_type) != 9 ||
        LLVMIsFunctionVarArg(callee_type) ||
        LLVMGetTypeKind(LLVMGetReturnType(callee_type)) != 0 ||
        LLVMCountParamTypes(callee_type) != 0 || LLVMCountParams(callee) != 0)
      continue;
    const std::string descriptor_identity =
        generated_koperation_descriptor_identity(callee);
    if (descriptor_identity.empty())
      continue;

    TerminalEffectCall relation;
    relation.function = function;
    relation.callee = callee;
    relation.entry_branch = entry_branch;
    relation.call = call;
    relation.backedge = backedge;
    relation.descriptor_identity = descriptor_identity;
    relation.caller_parameter_count = LLVMCountParamTypes(function_type);
    relations.push_back(std::move(relation));
  }
  std::sort(relations.begin(), relations.end(),
            [](const TerminalEffectCall &left,
               const TerminalEffectCall &right) {
              if (name(left.function) != name(right.function))
                return name(left.function) < name(right.function);
              if (instruction_ordinal(left.function, left.call) !=
                  instruction_ordinal(right.function, right.call))
                return instruction_ordinal(left.function, left.call) <
                       instruction_ordinal(right.function, right.call);
              return name(left.callee) < name(right.callee);
            });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].function == relations[index].function &&
        relations[index - 1].call == relations[index].call)
      fail("LLVM terminal-effect KOperation relation is ambiguous");
  return relations;
}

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

bool call_uses_progress_value(LLVMValueRef call, LLVMValueRef value) {
    const int operands = LLVMGetNumOperands(call);
    for (int index = 0; index < operands; ++index) {
        LLVMValueRef operand = LLVMGetOperand(
            call, static_cast<unsigned>(index));
        if (operand == value)
            return true;
        if (!LLVMIsAPHINode(operand))
            continue;
        const unsigned incoming = LLVMCountIncoming(operand);
        for (unsigned incoming_index = 0; incoming_index < incoming;
             ++incoming_index) {
            if (LLVMGetIncomingValue(operand, incoming_index) == value)
                return true;
        }
    }
    return false;
}

LLVMValueRef call_progress_operand(LLVMValueRef call, LLVMValueRef value) {
    LLVMValueRef result = nullptr;
    const int operands = LLVMGetNumOperands(call);
    for (int index = 0; index < operands; ++index) {
        LLVMValueRef operand = LLVMGetOperand(
            call, static_cast<unsigned>(index));
        bool matches = operand == value;
        if (!matches && LLVMIsAPHINode(operand)) {
            for (unsigned incoming = 0; incoming < LLVMCountIncoming(operand);
                 ++incoming)
                if (LLVMGetIncomingValue(operand, incoming) == value)
                    matches = true;
        }
        if (!matches)
            continue;
        if (result && result != operand)
            fail("eBPFOS terminating condition progress operand is ambiguous");
        result = operand;
    }
    return result;
}

bool call_controls_conditional_branch(LLVMValueRef call) {
    for (LLVMUseRef use = LLVMGetFirstUse(call); use;
         use = LLVMGetNextUse(use)) {
        LLVMValueRef user = LLVMGetUser(use);
        if (LLVMIsABranchInst(user) && LLVMGetNumOperands(user) == 3 &&
            LLVMGetOperand(user, 0) == call)
            return true;
    }
    return false;
}

struct TerminatingConditionCandidate {
    LLVMValueRef caller = nullptr;
    LLVMValueRef function = nullptr;
    LLVMValueRef progress_call = nullptr;
    LLVMValueRef condition_call = nullptr;
    LLVMValueRef condition_value = nullptr;
};

struct ProgressControl {
    LLVMValueRef function = nullptr;
    LLVMValueRef caller = nullptr;
    LLVMValueRef progress_call = nullptr;
    LLVMValueRef condition_call = nullptr;
    LLVMValueRef condition_value = nullptr;
    LLVMValueRef condition_branch = nullptr;
    LLVMValueRef induction_load = nullptr;
    LLVMValueRef root_compare = nullptr;
    LLVMValueRef root_branch = nullptr;
    LLVMBasicBlockRef root_block = nullptr;
    LLVMBasicBlockRef nonroot_block = nullptr;
    LLVMTypeRef object_type = nullptr;
    std::string object_type_name;
    uint64_t object_span = 0;
};

struct MutablePointerLink {
    LLVMValueRef function = nullptr;
    LLVMValueRef load = nullptr;
    LLVMValueRef object_gep = nullptr;
    LLVMValueRef effect_call = nullptr;
    LLVMBasicBlockRef source_block = nullptr;
    LLVMBasicBlockRef continuation_block = nullptr;
    LLVMTypeRef object_type = nullptr;
    std::string source_object_type_name;
    std::string object_type_name;
    std::string relocation_symbol;
    uint64_t object_span = 0;
    uint32_t lowered_instance_count = 0;
    std::vector<LLVMValueRef> moved_instructions;
};

struct MutableObjectPropagation {
    LLVMValueRef function = nullptr;
    LLVMValueRef load = nullptr;
    LLVMBasicBlockRef source_block = nullptr;
    LLVMTypeRef object_type = nullptr;
    std::string source_object_type_name;
    std::string object_type_name;
    std::string relocation_symbol;
    uint64_t object_span = 0;
    std::vector<std::string> consumer_functions;
    std::vector<LLVMValueRef> consumer_values;
    std::vector<LLVMValueRef> consumer_calls;
    std::string consumer_inline_function;
    uint32_t consumer_inline_call_count = 0;
    std::vector<std::string> loop_progress_functions;
    std::vector<LLVMValueRef> loop_progress_values;
    LLVMValueRef loop_progress_consumer = nullptr;
    LLVMValueRef loop_progress_call = nullptr;
    LLVMValueRef loop_progress_branch = nullptr;
    uint32_t loop_progress_call_count = 0;
    uint64_t loop_control_flow_branches = 0;
    uint64_t maximum_loop_retries = 0;
    std::vector<LLVMValueRef> users;
    std::vector<LLVMValueRef> moved_instructions;
};

struct CallDepthReduction {
    LLVMValueRef caller = nullptr;
    LLVMValueRef callee = nullptr;
    LLVMValueRef call = nullptr;
    unsigned tracked_parameter_index = 0;
    unsigned call_instruction_ordinal = 0;
    unsigned source_instruction_count = 0;
};

int direct_parameter_index(LLVMValueRef function, LLVMValueRef value);
std::string parameter_object_type_name(LLVMValueRef parameter);

struct ReadOnlyPointerReturn {
    LLVMValueRef caller = nullptr;
    LLVMValueRef callee = nullptr;
    LLVMValueRef call = nullptr;
    LLVMTypeRef object_type = nullptr;
    std::string object_type_name;
    std::string object_name;
    std::string relocation_symbol;
    uint64_t object_span = 0;
    uint32_t object_btf_id = 0;
    unsigned call_instruction_ordinal = 0;
    unsigned load_use_count = 0;
    unsigned null_comparison_count = 0;
    std::vector<LLVMValueRef> direct_users;
};

struct StackLocalInitializer {
    LLVMValueRef caller = nullptr;
    LLVMValueRef callee = nullptr;
    LLVMValueRef call = nullptr;
    uint64_t alloca_object_span = 0;
    unsigned call_instruction_ordinal = 0;
    unsigned koperation_call_count = 0;
    unsigned self_reference_store_count = 0;
    unsigned source_instruction_count = 0;
};

struct StackLocalFill {
    LLVMValueRef caller = nullptr;
    LLVMValueRef callee = nullptr;
    LLVMValueRef call = nullptr;
    LLVMValueRef alloca = nullptr;
    uint64_t alloca_object_span = 0;
    uint64_t slice_offset = 0;
    uint64_t slice_length = 0;
    uint64_t fill_value = 0;
    unsigned slice_alignment = 0;
    unsigned store_count = 0;
    unsigned call_instruction_ordinal = 0;
};

struct StackLocalCopy {
    LLVMValueRef caller = nullptr;
    LLVMValueRef callee = nullptr;
    LLVMValueRef call = nullptr;
    LLVMValueRef alloca = nullptr;
    LLVMValueRef source = nullptr;
    uint64_t alloca_object_span = 0;
    uint64_t slice_offset = 0;
    uint64_t slice_length = 0;
    unsigned destination_alignment = 0;
    unsigned source_alignment = 0;
    unsigned load_count = 0;
    unsigned store_count = 0;
    unsigned call_instruction_ordinal = 0;
};

struct ExactAlignedCopy {
    struct PointerField {
      uint64_t offset = 0;
      uint64_t width = 0;
      unsigned address_space = 0;
      bool operator==(const PointerField &other) const {
        return offset == other.offset && width == other.width &&
            address_space == other.address_space;
      }
    };
    LLVMValueRef caller = nullptr;
    LLVMValueRef callee = nullptr;
    LLVMValueRef call = nullptr;
    LLVMValueRef destination = nullptr;
    LLVMValueRef source = nullptr;
    uint64_t copy_length = 0;
    uint64_t destination_dereferenceable_bytes = 0;
    uint64_t source_dereferenceable_bytes = 0;
    unsigned destination_alignment = 0;
    unsigned source_alignment = 0;
    unsigned load_count = 0;
    unsigned store_count = 0;
    unsigned call_instruction_ordinal = 0;
    int output_parameter_index = -1;
    std::vector<PointerField> pointer_fields;
    std::string aggregate_type_name;
};

struct TypedAggregateCallOutput {
  LLVMValueRef caller = nullptr;
  LLVMValueRef callee = nullptr;
  unsigned call_instruction_ordinal = 0;
  unsigned source_copy_instruction_ordinal = 0;
  unsigned output_parameter_index = 0;
  uint64_t copy_length = 0;
  std::string aggregate_type_name;
  std::vector<ExactAlignedCopy::PointerField> pointer_fields;
};

struct BoundedScalarAddressOffset {
  LLVMValueRef caller = nullptr;
  LLVMValueRef length_callee = nullptr;
  LLVMValueRef length_call = nullptr;
  LLVMValueRef length_increment = nullptr;
  LLVMValueRef allocation_callee = nullptr;
  LLVMValueRef allocation_call = nullptr;
  LLVMValueRef allocation_null_compare = nullptr;
  LLVMValueRef allocation_null_branch = nullptr;
  LLVMValueRef allocation_success_phi = nullptr;
  LLVMValueRef allocation_success_return = nullptr;
  LLVMValueRef copy_callee = nullptr;
  LLVMValueRef copy_call = nullptr;
  LLVMValueRef terminator_gep = nullptr;
  LLVMValueRef terminator_store = nullptr;
  std::string length_contract;
  std::string allocation_contract;
  unsigned allocation_size_argument_index = 0;
  unsigned length_call_instruction_ordinal = 0;
  unsigned length_increment_instruction_ordinal = 0;
  unsigned allocation_call_instruction_ordinal = 0;
  unsigned allocation_null_compare_instruction_ordinal = 0;
  unsigned allocation_null_branch_instruction_ordinal = 0;
  unsigned allocation_success_phi_instruction_ordinal = 0;
  unsigned allocation_success_return_instruction_ordinal = 0;
  unsigned copy_call_instruction_ordinal = 0;
  unsigned terminator_gep_instruction_ordinal = 0;
  unsigned terminator_store_instruction_ordinal = 0;
  uint64_t runtime_arena_bytes = 0;
};

struct SizedAllocatorContract {
  unsigned size_argument_index = 0;
  const char *identity = "llvm-allocsize-noalias-return-v1";
};

static constexpr char canonical_strlen_contract[] =
    "pinned-linux-strlen-valid-nul-object-byte-distance-v1";

struct ArenaPointerIdentity {
    LLVMValueRef caller = nullptr;
    LLVMValueRef callee = nullptr;
    LLVMValueRef call = nullptr;
    unsigned source_parameter_index = 0;
    unsigned call_instruction_ordinal = 0;
    unsigned identity_consumer_instruction_count = 0;
    std::string object_type_name;
    std::string relocation_symbol;
    std::vector<std::string> source_functions;
};

struct ArenaMemberPointer {
    LLVMValueRef function = nullptr;
    LLVMValueRef load = nullptr;
    LLVMValueRef parent_load = nullptr;
    LLVMValueRef failure_effect = nullptr;
    LLVMBasicBlockRef failure_block = nullptr;
    LLVMTypeRef object_type = nullptr;
    unsigned member_pointer_depth = 0;
    unsigned source_parameter_index = 0;
    unsigned load_instruction_ordinal = 0;
    std::string source_object_type_name;
    std::string object_type_name;
    std::string relocation_symbol;
    uint64_t object_span = 0;
    std::vector<std::string> source_functions;
    std::vector<LLVMValueRef> typed_geps;
};

static constexpr unsigned
    identity_bound_pointer_projection_instruction_budget = 16;
static constexpr unsigned stack_local_initializer_instruction_budget = 32;
static constexpr uint64_t maximum_stack_local_fill_span = 512;
static constexpr unsigned stack_local_fill_store_width = 8;
static constexpr uint64_t maximum_stack_local_copy_span = 512;
static constexpr unsigned stack_local_copy_word_width = 8;
static constexpr uint64_t maximum_exact_aligned_copy_span = 512;
static constexpr unsigned exact_aligned_copy_word_width = 8;

uint32_t unique_btf_id(const std::string &dump, const std::string &kind,
                       const std::string &type_name);

bool debug_intrinsic_call(LLVMValueRef value) {
    if (!LLVMIsACallInst(value))
        return false;
    LLVMValueRef callee = LLVMGetCalledValue(value);
    return callee && name(callee).rfind("llvm.dbg.", 0) == 0;
}

MutablePointerLink discover_mutable_pointer_link(
    LLVMModuleRef module, const ProgressControl &control,
    uint32_t lowered_instance_count) {
    LLVMValueRef parameter = LLVMGetParam(control.function, 0);
    const std::regex object_pattern(
        "getelementptr[^\\n]*%(struct\\.[A-Za-z0-9$._-]+)");
    std::vector<MutablePointerLink> matches;
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(control.function);
         block; block = LLVMGetNextBasicBlock(block)) {
        for (LLVMValueRef load = LLVMGetFirstInstruction(block); load;
             load = LLVMGetNextInstruction(load)) {
            if (!LLVMIsALoadInst(load) || LLVMTypeOf(load) != LLVMTypeOf(parameter))
                continue;
            LLVMValueRef address = LLVMGetOperand(load, 0);
            if (!LLVMIsAGetElementPtrInst(address) ||
                LLVMGetOperand(address, 0) != parameter)
                continue;
            std::smatch source_match;
            const std::string address_ir = printed(address);
            if (!std::regex_search(address_ir, source_match, object_pattern))
                continue;
            std::vector<LLVMValueRef> object_geps;
            bool admissible = true;
            for (LLVMUseRef use = LLVMGetFirstUse(load); use;
                 use = LLVMGetNextUse(use)) {
                LLVMValueRef user = LLVMGetUser(use);
                if (debug_intrinsic_call(user))
                    continue;
                if (!LLVMIsAGetElementPtrInst(user) ||
                    LLVMGetOperand(user, 0) != load) {
                    admissible = false;
                    break;
                }
                object_geps.push_back(user);
            }
            if (!admissible || object_geps.size() != 1)
                continue;
            LLVMValueRef object_gep = object_geps.front();
            std::smatch object_match;
            const std::string object_gep_ir = printed(object_gep);
            if (!std::regex_search(object_gep_ir, object_match,
                                   object_pattern) ||
                object_match[1].str() == source_match[1].str())
                continue;
            LLVMValueRef effect_call = nullptr;
            for (LLVMUseRef use = LLVMGetFirstUse(object_gep); use;
                 use = LLVMGetNextUse(use)) {
                LLVMValueRef user = LLVMGetUser(use);
                if (debug_intrinsic_call(user))
                    continue;
                if (!LLVMIsACallInst(user) || !LLVMGetCalledValue(user) ||
                    !LLVMIsAFunction(LLVMGetCalledValue(user)) || effect_call) {
                    admissible = false;
                    break;
                }
                effect_call = user;
            }
            if (!admissible || !effect_call || LLVMGetFirstUse(effect_call) ||
                LLVMGetInstructionParent(object_gep) != block ||
                LLVMGetInstructionParent(effect_call) != block)
                continue;
            LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
            if (!terminator || !LLVMIsABranchInst(terminator) ||
                LLVMGetNumSuccessors(terminator) != 1)
                continue;
            std::vector<LLVMValueRef> moved;
            bool saw_gep = false;
            bool saw_call = false;
            for (LLVMValueRef instruction = LLVMGetNextInstruction(load);
                 instruction; instruction = LLVMGetNextInstruction(instruction)) {
                moved.push_back(instruction);
                saw_gep = saw_gep || instruction == object_gep;
                saw_call = saw_call || instruction == effect_call;
            }
            if (!saw_gep || !saw_call || moved.empty() ||
                moved.back() != terminator)
                continue;
            for (LLVMValueRef instruction : moved) {
                if (instruction == terminator)
                    continue;
                for (LLVMUseRef use = LLVMGetFirstUse(instruction); use;
                     use = LLVMGetNextUse(use)) {
                    LLVMValueRef user = LLVMGetUser(use);
                    if (debug_intrinsic_call(user))
                        continue;
                    if (std::find(moved.begin(), moved.end(), user) == moved.end())
                        admissible = false;
                }
            }
            if (!admissible)
                continue;
            MutablePointerLink match;
            match.function = control.function;
            match.load = load;
            match.object_gep = object_gep;
            match.effect_call = effect_call;
            match.source_block = block;
            match.continuation_block = LLVMGetSuccessor(terminator, 0);
            match.object_type = LLVMGetGEPSourceElementType(object_gep);
            match.source_object_type_name = source_match[1].str();
            match.object_type_name = object_match[1].str();
            match.object_span = LLVMABISizeOfType(
                LLVMGetModuleDataLayout(module), match.object_type);
            match.lowered_instance_count = lowered_instance_count;
            match.moved_instructions = std::move(moved);
            if (match.object_span < 8)
                fail("eBPFOS mutable pointer-link object extent is invalid");
            matches.push_back(std::move(match));
        }
    }
    if (matches.size() != 1)
        fail("eBPFOS source mutable pointer link must be unique");
    return std::move(matches.front());
}

MutableObjectPropagation discover_mutable_object_propagation(
    LLVMModuleRef module, const ProgressControl &control) {
    std::vector<LLVMValueRef> callees;
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(control.function);
         block; block = LLVMGetNextBasicBlock(block)) {
        for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
             instruction; instruction = LLVMGetNextInstruction(instruction)) {
            if (!LLVMIsACallInst(instruction))
                continue;
            LLVMValueRef callee = LLVMGetCalledValue(instruction);
            if (!callee || !LLVMIsAFunction(callee) ||
                !LLVMGetFirstBasicBlock(callee) ||
                std::find(callees.begin(), callees.end(), callee) !=
                    callees.end())
                continue;
            callees.push_back(callee);
        }
    }
    const std::regex object_pattern(
        "getelementptr[^\\n]*%(struct\\.[A-Za-z0-9$._-]+)");
    std::vector<MutableObjectPropagation> matches;
    for (LLVMValueRef function : callees) {
        if (LLVMCountParams(function) != 1)
            continue;
        LLVMValueRef parameter = LLVMGetParam(function, 0);
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block)) {
            for (LLVMValueRef load = LLVMGetFirstInstruction(block); load;
                 load = LLVMGetNextInstruction(load)) {
                if (!LLVMIsALoadInst(load) ||
                    LLVMTypeOf(load) != LLVMTypeOf(parameter))
                    continue;
                LLVMValueRef address = LLVMGetOperand(load, 0);
                if (!LLVMIsAGetElementPtrInst(address) ||
                    LLVMGetOperand(address, 0) != parameter)
                    continue;
                std::smatch source_match;
                const std::string address_ir = printed(address);
                if (!std::regex_search(address_ir, source_match,
                                       object_pattern))
                    continue;
                LLVMTypeRef object_type = nullptr;
                std::string object_type_name;
                std::vector<std::string> consumers;
                std::vector<LLVMValueRef> consumer_values;
                std::vector<LLVMValueRef> consumer_calls;
                std::vector<LLVMValueRef> users;
                bool admissible = true;
                for (LLVMUseRef use = LLVMGetFirstUse(load); use;
                     use = LLVMGetNextUse(use)) {
                    LLVMValueRef user = LLVMGetUser(use);
                    users.push_back(user);
                    if (debug_intrinsic_call(user))
                        continue;
                    if (LLVMIsAGetElementPtrInst(user) &&
                        LLVMGetOperand(user, 0) == load) {
                        std::smatch object_match;
                        const std::string user_ir = printed(user);
                        if (!std::regex_search(user_ir, object_match,
                                               object_pattern) ||
                            object_match[1].str() == source_match[1].str()) {
                            admissible = false;
                            break;
                        }
                        LLVMTypeRef candidate_type =
                            LLVMGetGEPSourceElementType(user);
                        if (object_type && object_type != candidate_type) {
                            admissible = false;
                            break;
                        }
                        object_type = candidate_type;
                        object_type_name = object_match[1].str();
                        continue;
                    }
                    if (LLVMIsACallInst(user)) {
                        LLVMValueRef callee = LLVMGetCalledValue(user);
                        if (callee && LLVMIsAFunction(callee)) {
                            consumers.push_back(name(callee));
                            consumer_values.push_back(callee);
                            consumer_calls.push_back(user);
                        }
                        continue;
                    }
                    admissible = false;
                    break;
                }
                std::sort(consumers.begin(), consumers.end());
                consumers.erase(std::unique(consumers.begin(), consumers.end()),
                                consumers.end());
                if (!admissible || !object_type || consumers.empty() ||
                    block != LLVMGetFirstBasicBlock(function))
                    continue;
                bool returns_void = true;
                for (LLVMBasicBlockRef candidate =
                         LLVMGetFirstBasicBlock(function);
                     candidate; candidate = LLVMGetNextBasicBlock(candidate)) {
                    LLVMValueRef terminator =
                        LLVMGetBasicBlockTerminator(candidate);
                    if (terminator && LLVMIsAReturnInst(terminator) &&
                        LLVMGetNumOperands(terminator) != 0)
                        returns_void = false;
                }
                if (!returns_void)
                    continue;
                std::vector<LLVMValueRef> moved;
                for (LLVMValueRef instruction = LLVMGetNextInstruction(load);
                     instruction;
                     instruction = LLVMGetNextInstruction(instruction))
                    moved.push_back(instruction);
                if (moved.empty() ||
                    moved.back() != LLVMGetBasicBlockTerminator(block))
                    continue;
                MutableObjectPropagation match;
                match.function = function;
                match.load = load;
                match.source_block = block;
                match.object_type = object_type;
                match.source_object_type_name = source_match[1].str();
                match.object_type_name = object_type_name;
                match.object_span = LLVMABISizeOfType(
                    LLVMGetModuleDataLayout(module), object_type);
                match.consumer_functions = std::move(consumers);
                std::sort(consumer_values.begin(), consumer_values.end());
                consumer_values.erase(
                    std::unique(consumer_values.begin(), consumer_values.end()),
                    consumer_values.end());
                match.consumer_values = std::move(consumer_values);
                match.consumer_calls = std::move(consumer_calls);
                match.users = std::move(users);
                match.moved_instructions = std::move(moved);
                if (match.object_span < 8)
                    fail("eBPFOS propagated mutable object extent is invalid");
                matches.push_back(std::move(match));
            }
        }
    }
    if (matches.size() != 1)
        fail("eBPFOS mutable object propagation must be unique");
    return std::move(matches.front());
}

bool block_reaches(LLVMBasicBlockRef start, LLVMBasicBlockRef target) {
    std::vector<LLVMBasicBlockRef> pending{start};
    std::vector<LLVMBasicBlockRef> seen;
    while (!pending.empty()) {
        LLVMBasicBlockRef block = pending.back();
        pending.pop_back();
        if (block == target)
            return true;
        if (std::find(seen.begin(), seen.end(), block) != seen.end())
            continue;
        seen.push_back(block);
        LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
        if (!terminator)
            continue;
        for (unsigned index = 0; index < LLVMGetNumSuccessors(terminator);
             ++index)
            pending.push_back(LLVMGetSuccessor(terminator, index));
    }
    return false;
}

uint64_t block_distance(LLVMBasicBlockRef start, LLVMBasicBlockRef target) {
    struct Pending {
        LLVMBasicBlockRef block;
        uint64_t distance;
    };
    std::vector<Pending> pending{{start, 0}};
    std::vector<LLVMBasicBlockRef> seen;
    for (size_t index = 0; index < pending.size(); ++index) {
        Pending current = pending[index];
        if (current.block == target)
            return current.distance;
        if (std::find(seen.begin(), seen.end(), current.block) != seen.end())
            continue;
        seen.push_back(current.block);
        LLVMValueRef terminator =
            LLVMGetBasicBlockTerminator(current.block);
        if (!terminator)
            continue;
        for (unsigned successor = 0;
             successor < LLVMGetNumSuccessors(terminator); ++successor)
            pending.push_back(
                {LLVMGetSuccessor(terminator, successor),
                 current.distance + 1});
    }
    return UINT64_MAX;
}

bool block_reaches_avoiding(LLVMBasicBlockRef start,
                            LLVMBasicBlockRef target,
                            LLVMBasicBlockRef avoided) {
    std::vector<LLVMBasicBlockRef> pending{start};
    std::vector<LLVMBasicBlockRef> seen;
    while (!pending.empty()) {
        LLVMBasicBlockRef block = pending.back();
        pending.pop_back();
        if (block == avoided)
            continue;
        if (block == target)
            return true;
        if (std::find(seen.begin(), seen.end(), block) != seen.end())
            continue;
        seen.push_back(block);
        LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
        if (!terminator)
            continue;
        for (unsigned index = 0; index < LLVMGetNumSuccessors(terminator);
             ++index)
            pending.push_back(LLVMGetSuccessor(terminator, index));
    }
    return false;
}

bool reaches_unique_void_return_without_loop(LLVMBasicBlockRef start,
                                             LLVMBasicBlockRef header,
                                             LLVMBasicBlockRef latch) {
    std::vector<LLVMBasicBlockRef> pending{start};
    std::vector<LLVMBasicBlockRef> seen;
    LLVMValueRef unique_return = nullptr;
    while (!pending.empty()) {
        LLVMBasicBlockRef block = pending.back();
        pending.pop_back();
        if (block == header || block == latch)
            return false;
        if (std::find(seen.begin(), seen.end(), block) != seen.end())
            continue;
        seen.push_back(block);
        LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
        if (!terminator)
            return false;
        const unsigned successor_count = LLVMGetNumSuccessors(terminator);
        if (!successor_count) {
            if (!LLVMIsAReturnInst(terminator) ||
                LLVMGetNumOperands(terminator) != 0)
                return false;
            if (unique_return && unique_return != terminator)
                return false;
            unique_return = terminator;
            continue;
        }
        for (unsigned index = 0; index < successor_count; ++index)
            pending.push_back(LLVMGetSuccessor(terminator, index));
    }
    return unique_return != nullptr;
}

uint64_t branch_instruction_count(LLVMValueRef function);
bool exact_value_users(LLVMValueRef value,
                       std::vector<LLVMValueRef> expected);
bool constant_gep_byte_offset(LLVMModuleRef module, LLVMValueRef gep,
                              uint64_t &offset);
bool constant_alloca_slice(LLVMModuleRef module, LLVMValueRef value,
                           LLVMValueRef &alloca, uint64_t &offset,
                           std::vector<LLVMValueRef> &seen);

bool metadata_contains_mustprogress(LLVMValueRef metadata, unsigned depth,
                                    std::vector<LLVMValueRef> &seen) {
    static constexpr unsigned maximum_loop_metadata_depth = 2;
    if (!metadata ||
        std::find(seen.begin(), seen.end(), metadata) != seen.end())
        return false;
    seen.push_back(metadata);
    if (LLVMIsAMDString(metadata)) {
        unsigned length = 0;
        const char *text = LLVMGetMDString(metadata, &length);
        return text && std::string(text, length) ==
                           "llvm.loop.mustprogress";
    }
    if (!LLVMIsAMDNode(metadata) || depth >= maximum_loop_metadata_depth)
        return false;
    const unsigned operand_count = LLVMGetMDNodeNumOperands(metadata);
    std::vector<LLVMValueRef> operands(operand_count);
    if (operand_count)
        LLVMGetMDNodeOperands(metadata, operands.data());
    for (LLVMValueRef operand : operands)
        if (metadata_contains_mustprogress(operand, depth + 1, seen))
            return true;
    return false;
}

bool has_mustprogress_loop_metadata(LLVMModuleRef module,
                                    LLVMValueRef backedge) {
    static constexpr char loop_kind_name[] = "llvm.loop";
    LLVMContextRef context = LLVMGetModuleContext(module);
    const unsigned loop_kind = LLVMGetMDKindIDInContext(
        context, loop_kind_name, sizeof(loop_kind_name) - 1);
    LLVMValueRef metadata = LLVMGetMetadata(backedge, loop_kind);
    std::vector<LLVMValueRef> seen;
    return metadata_contains_mustprogress(metadata, 0, seen);
}

bool has_loop_metadata(LLVMModuleRef module, LLVMValueRef backedge) {
    static constexpr char loop_kind_name[] = "llvm.loop";
    LLVMContextRef context = LLVMGetModuleContext(module);
    const unsigned loop_kind = LLVMGetMDKindIDInContext(
        context, loop_kind_name, sizeof(loop_kind_name) - 1);
    return LLVMGetMetadata(backedge, loop_kind) != nullptr;
}

std::vector<TerminalSinkLoop> discover_terminal_sink_loops(
    LLVMModuleRef module) {
    static constexpr char noreturn_name[] = "noreturn";
    const unsigned noreturn_kind = LLVMGetEnumAttributeKindForName(
        noreturn_name, sizeof(noreturn_name) - 1);
    if (!noreturn_kind)
        fail("LLVM noreturn attribute is unavailable");

    std::vector<TerminalSinkLoop> relations;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        LLVMTypeRef function_type = LLVMGlobalGetValueType(function);
        if (!function_type || LLVMGetTypeKind(function_type) != 9 ||
            LLVMIsFunctionVarArg(function_type) ||
            LLVMGetTypeKind(LLVMGetReturnType(function_type)) != 0 ||
            !LLVMGetEnumAttributeAtIndex(function, ~0U, noreturn_kind))
            continue;
        std::vector<LLVMBasicBlockRef> blocks;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block))
            blocks.push_back(block);
        if (blocks.empty())
            continue;
        auto block_index = [&](LLVMBasicBlockRef selected) {
            auto position = std::find(blocks.begin(), blocks.end(), selected);
            return position == blocks.end()
                       ? blocks.size()
                       : static_cast<size_t>(position - blocks.begin());
        };
        std::vector<std::vector<size_t>> successors(blocks.size());
        std::vector<std::vector<size_t>> predecessors(blocks.size());
        for (size_t index = 0; index < blocks.size(); ++index) {
            LLVMValueRef terminator =
                LLVMGetBasicBlockTerminator(blocks[index]);
            if (!terminator)
                continue;
            for (unsigned edge = 0; edge < LLVMGetNumSuccessors(terminator);
                 ++edge) {
                const size_t target =
                    block_index(LLVMGetSuccessor(terminator, edge));
                if (target == blocks.size())
                    fail("LLVM terminal sink successor leaves its function");
                successors[index].push_back(target);
                predecessors[target].push_back(index);
            }
        }
        std::vector<bool> function_reachable(blocks.size(), false);
        std::vector<size_t> pending{0};
        function_reachable[0] = true;
        for (size_t cursor = 0; cursor < pending.size(); ++cursor)
            for (size_t successor : successors[pending[cursor]])
                if (!function_reachable[successor]) {
                    function_reachable[successor] = true;
                    pending.push_back(successor);
                }

        for (size_t latch_index = 0; latch_index < blocks.size();
             ++latch_index) {
            LLVMValueRef backedge =
                LLVMGetBasicBlockTerminator(blocks[latch_index]);
            if (!function_reachable[latch_index] || !backedge ||
                !LLVMIsABranchInst(backedge) ||
                LLVMGetNumSuccessors(backedge) != 1 ||
                !has_loop_metadata(module, backedge) ||
                has_mustprogress_loop_metadata(module, backedge))
                continue;
            LLVMBasicBlockRef header = LLVMGetSuccessor(backedge, 0);
            const size_t header_index = block_index(header);
            if (header_index == blocks.size() || header_index == latch_index ||
                !function_reachable[header_index])
                continue;

            std::vector<bool> from_header(blocks.size(), false);
            pending.assign(1, header_index);
            from_header[header_index] = true;
            for (size_t cursor = 0; cursor < pending.size(); ++cursor)
                for (size_t successor : successors[pending[cursor]])
                    if (!from_header[successor]) {
                        from_header[successor] = true;
                        pending.push_back(successor);
                    }
            std::vector<bool> to_header(blocks.size(), false);
            pending.assign(1, header_index);
            to_header[header_index] = true;
            for (size_t cursor = 0; cursor < pending.size(); ++cursor)
                for (size_t predecessor : predecessors[pending[cursor]])
                    if (!to_header[predecessor]) {
                        to_header[predecessor] = true;
                        pending.push_back(predecessor);
                    }
            std::vector<bool> member(blocks.size(), false);
            unsigned member_count = 0;
            for (size_t index = 0; index < blocks.size(); ++index) {
                member[index] = from_header[index] && to_header[index];
                member_count += member[index];
            }
            if (member_count < 2 || !member[latch_index])
                continue;

            bool sink = true;
            unsigned entry_edges = 0;
            unsigned instructions = 0;
            unsigned terminal_backedges = 0;
            unsigned nested_mustprogress = 0;
            for (size_t index = 0; index < blocks.size(); ++index) {
                if (!member[index])
                    continue;
                instructions += block_instruction_count(blocks[index]);
                for (size_t successor : successors[index])
                    if (!member[successor])
                        sink = false;
                for (size_t predecessor : predecessors[index])
                    if (!member[predecessor] && function_reachable[predecessor])
                        ++entry_edges;
                LLVMValueRef terminator =
                    LLVMGetBasicBlockTerminator(blocks[index]);
                if (!terminator || !has_loop_metadata(module, terminator))
                    continue;
                if (has_mustprogress_loop_metadata(module, terminator)) {
                    ++nested_mustprogress;
                    continue;
                }
                if (LLVMIsABranchInst(terminator) &&
                    LLVMGetNumSuccessors(terminator) == 1 &&
                    member[block_index(LLVMGetSuccessor(terminator, 0))])
                    ++terminal_backedges;
            }
            if (!sink || !entry_edges || terminal_backedges != 1)
                continue;
            LLVMValueRef header_instruction = LLVMGetFirstInstruction(header);
            if (!header_instruction)
                continue;
            relations.push_back({function, header, blocks[latch_index],
                                 header_instruction, backedge, member_count,
                                 instructions, entry_edges,
                                 nested_mustprogress});
        }
    }
    std::sort(relations.begin(), relations.end(),
              [](const TerminalSinkLoop &left,
                 const TerminalSinkLoop &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function, left.backedge) <
                         instruction_ordinal(right.function, right.backedge);
              });
    for (size_t index = 1; index < relations.size(); ++index)
        if (relations[index - 1].function == relations[index].function &&
            relations[index - 1].backedge == relations[index].backedge)
            fail("LLVM terminal sink loop relation is ambiguous");
    return relations;
}

std::vector<ReadConsistencyRetryLoop>
discover_read_consistency_retry_loops(LLVMModuleRef module) {
    std::vector<ReadConsistencyRetryLoop> relations;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        LLVMTypeRef function_type = LLVMGlobalGetValueType(function);
        if (!function_type || LLVMGetTypeKind(function_type) != 9 ||
            LLVMIsFunctionVarArg(function_type))
            continue;
        LLVMTypeRef return_type = LLVMGetReturnType(function_type);
        if (!return_type || LLVMGetTypeKind(return_type) != 8)
            continue;
        const unsigned function_return_bits =
            LLVMGetIntTypeWidth(return_type);
        if (!function_return_bits || function_return_bits > 64)
            continue;

        std::vector<LLVMBasicBlockRef> blocks;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block))
            blocks.push_back(block);
        if (blocks.empty())
            continue;
        auto block_index = [&](LLVMBasicBlockRef selected) {
            auto position = std::find(blocks.begin(), blocks.end(), selected);
            return position == blocks.end()
                       ? blocks.size()
                       : static_cast<size_t>(position - blocks.begin());
        };
        std::vector<std::vector<size_t>> successors(blocks.size());
        std::vector<std::vector<size_t>> predecessors(blocks.size());
        for (size_t index = 0; index < blocks.size(); ++index) {
            LLVMValueRef terminator =
                LLVMGetBasicBlockTerminator(blocks[index]);
            if (!terminator)
                continue;
            for (unsigned edge = 0; edge < LLVMGetNumSuccessors(terminator);
                 ++edge) {
                const size_t target =
                    block_index(LLVMGetSuccessor(terminator, edge));
                if (target == blocks.size())
                    fail("LLVM read-consistency retry successor leaves its function");
                successors[index].push_back(target);
                predecessors[target].push_back(index);
            }
        }
        std::vector<bool> function_reachable(blocks.size(), false);
        std::vector<size_t> pending{0};
        function_reachable[0] = true;
        for (size_t cursor = 0; cursor < pending.size(); ++cursor)
            for (size_t successor : successors[pending[cursor]])
                if (!function_reachable[successor]) {
                    function_reachable[successor] = true;
                    pending.push_back(successor);
                }

        for (size_t latch_index = 0; latch_index < blocks.size();
             ++latch_index) {
            LLVMValueRef backedge =
                LLVMGetBasicBlockTerminator(blocks[latch_index]);
            if (!function_reachable[latch_index] || !backedge ||
                !LLVMIsABranchInst(backedge) ||
                LLVMGetNumSuccessors(backedge) != 2 ||
                has_mustprogress_loop_metadata(module, backedge))
                continue;
            LLVMValueRef guard_compare = LLVMGetOperand(backedge, 0);
            if (!guard_compare || !LLVMIsAICmpInst(guard_compare) ||
                !exact_value_users(guard_compare, {backedge}))
                continue;
            const unsigned predicate = LLVMGetICmpPredicate(guard_compare);
            if (predicate != 32 && predicate != 33)
                continue;
            LLVMValueRef left = LLVMGetOperand(guard_compare, 0);
            LLVMValueRef right = LLVMGetOperand(guard_compare, 1);
            LLVMValueRef guard_load = nullptr;
            LLVMValueRef zero = nullptr;
            if (LLVMIsALoadInst(left) && LLVMIsAConstantInt(right)) {
                guard_load = left;
                zero = right;
            } else if (LLVMIsALoadInst(right) && LLVMIsAConstantInt(left)) {
                guard_load = right;
                zero = left;
            }
            if (!guard_load || !zero || LLVMConstIntGetZExtValue(zero) ||
                !LLVMGetVolatile(guard_load) ||
                LLVMGetOrdering(guard_load) != 0 ||
                LLVMGetTypeKind(LLVMTypeOf(guard_load)) != 8)
                continue;
            const unsigned guard_load_bits =
                LLVMGetIntTypeWidth(LLVMTypeOf(guard_load));
            if (!guard_load_bits || guard_load_bits > 64)
                continue;

            const unsigned retry_index = predicate == 32 ? 1 : 0;
            const unsigned exit_index = retry_index ^ 1U;
            LLVMBasicBlockRef header =
                LLVMGetSuccessor(backedge, retry_index);
            LLVMBasicBlockRef exit = LLVMGetSuccessor(backedge, exit_index);
            const size_t header_index = block_index(header);
            const size_t exit_block_index = block_index(exit);
            if (header_index == blocks.size() ||
                exit_block_index == blocks.size() ||
                header_index == latch_index ||
                !function_reachable[header_index] ||
                LLVMGetInstructionParent(guard_load) != header)
                continue;
            LLVMValueRef header_instruction = LLVMGetFirstInstruction(header);
            if (header_instruction != guard_load)
                continue;

            std::vector<bool> from_header(blocks.size(), false);
            pending.assign(1, header_index);
            from_header[header_index] = true;
            for (size_t cursor = 0; cursor < pending.size(); ++cursor)
                for (size_t successor : successors[pending[cursor]])
                    if (!from_header[successor]) {
                        from_header[successor] = true;
                        pending.push_back(successor);
                    }
            std::vector<bool> to_header(blocks.size(), false);
            pending.assign(1, header_index);
            to_header[header_index] = true;
            for (size_t cursor = 0; cursor < pending.size(); ++cursor)
                for (size_t predecessor : predecessors[pending[cursor]])
                    if (!to_header[predecessor]) {
                        to_header[predecessor] = true;
                        pending.push_back(predecessor);
                    }
            std::vector<bool> member(blocks.size(), false);
            unsigned member_count = 0;
            for (size_t index = 0; index < blocks.size(); ++index) {
                member[index] = function_reachable[index] &&
                                from_header[index] && to_header[index];
                member_count += member[index];
            }
            if (member_count < 2 || !member[latch_index] ||
                member[exit_block_index])
                continue;

            unsigned entry_edges = 0;
            unsigned exit_edges = 0;
            unsigned header_backedges = 0;
            unsigned instructions = 0;
            unsigned volatile_loads = 0;
            unsigned stack_stores = 0;
            unsigned koperation_calls = 0;
            bool exact_read_only_retry = true;
            for (size_t index = 0; index < blocks.size(); ++index) {
                if (!member[index])
                    continue;
                instructions += block_instruction_count(blocks[index]);
                for (size_t predecessor : predecessors[index]) {
                    if (member[predecessor] ||
                        !function_reachable[predecessor])
                        continue;
                    ++entry_edges;
                    if (index != header_index)
                        exact_read_only_retry = false;
                }
                for (size_t successor : successors[index]) {
                    if (!member[successor])
                        ++exit_edges;
                    if (successor == header_index)
                        ++header_backedges;
                }
                for (LLVMValueRef instruction =
                         LLVMGetFirstInstruction(blocks[index]);
                     instruction;
                     instruction = LLVMGetNextInstruction(instruction)) {
                    if (LLVMIsALoadInst(instruction)) {
                        volatile_loads += LLVMGetVolatile(instruction) != 0;
                        continue;
                    }
                    if (LLVMIsAStoreInst(instruction)) {
                        LLVMValueRef alloca = nullptr;
                        uint64_t offset = 0;
                        std::vector<LLVMValueRef> seen;
                        if (!constant_alloca_slice(
                                module, LLVMGetOperand(instruction, 1),
                                alloca, offset, seen) ||
                            LLVMGetBasicBlockParent(
                                LLVMGetInstructionParent(alloca)) != function) {
                            exact_read_only_retry = false;
                            break;
                        }
                        ++stack_stores;
                        continue;
                    }
                    if (LLVMIsACallInst(instruction)) {
                        LLVMValueRef callee = LLVMGetCalledValue(instruction);
                        if (!callee || !LLVMIsAFunction(callee) ||
                            generated_koperation_descriptor_identity(callee)
                                .empty()) {
                            exact_read_only_retry = false;
                            break;
                        }
                        ++koperation_calls;
                        continue;
                    }
                    if (LLVMIsAAtomicCmpXchgInst(instruction) ||
                        LLVMIsAAtomicRMWInst(instruction) ||
                        LLVMIsAFenceInst(instruction)) {
                        exact_read_only_retry = false;
                        break;
                    }
                }
                if (!exact_read_only_retry)
                    break;
            }
            if (!exact_read_only_retry || entry_edges != 1 ||
                exit_edges < 1 || header_backedges != 1 ||
                !volatile_loads || !stack_stores || !koperation_calls)
                continue;

            relations.push_back(
                {function, header, blocks[latch_index], header_instruction,
                 guard_load, guard_compare, backedge, retry_index, exit_index,
                 member_count, instructions, entry_edges, exit_edges,
                 volatile_loads, stack_stores, koperation_calls,
                 function_return_bits, guard_load_bits,
                 has_loop_metadata(module, backedge)});
        }
    }
    std::sort(relations.begin(), relations.end(),
              [](const ReadConsistencyRetryLoop &left,
                 const ReadConsistencyRetryLoop &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function, left.backedge) <
                         instruction_ordinal(right.function, right.backedge);
              });
    for (size_t index = 1; index < relations.size(); ++index)
        if (relations[index - 1].function == relations[index].function &&
            relations[index - 1].header == relations[index].header)
            fail("LLVM read-consistency retry relation is ambiguous");
    return relations;
}

std::vector<QuiescentRetryChunk> discover_quiescent_retry_chunks(
    LLVMModuleRef module) {
    struct GateCandidate {
        LLVMValueRef branch;
        LLVMValueRef source_condition_call;
        LLVMValueRef retry_acquire_call;
        LLVMValueRef retry_acquire_branch;
        unsigned retry_successor_index;
        unsigned exit_successor_index;
        unsigned retry_acquire_successor_index;
        unsigned retry_acquire_failure_successor_index;
        unsigned retry_effect_instruction_count;
        unsigned retry_effect_block_count;
        unsigned retry_acquire_call_count;
        unsigned retry_state_store_count;
        uint64_t distance;
    };
    struct AcquireCandidate {
        LLVMValueRef call;
        LLVMValueRef branch;
        unsigned success_successor_index;
        unsigned failure_successor_index;
    };
    std::vector<QuiescentRetryChunk> chunks;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        LLVMTypeRef function_type = LLVMGlobalGetValueType(function);
        if (!function_type || LLVMGetTypeKind(function_type) != 9 ||
            LLVMGetTypeKind(LLVMGetReturnType(function_type)) != 0)
            continue;
        std::vector<LLVMBasicBlockRef> blocks;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block))
            blocks.push_back(block);
        if (blocks.empty())
            continue;
        auto block_index = [&](LLVMBasicBlockRef selected) {
            auto position = std::find(blocks.begin(), blocks.end(), selected);
            return position == blocks.end()
                       ? blocks.size()
                       : static_cast<size_t>(position - blocks.begin());
        };
        std::vector<std::vector<size_t>> successors(blocks.size());
        std::vector<std::vector<size_t>> predecessors(blocks.size());
        for (size_t index = 0; index < blocks.size(); ++index) {
            LLVMValueRef terminator =
                LLVMGetBasicBlockTerminator(blocks[index]);
            if (!terminator)
                continue;
            for (unsigned successor = 0;
                 successor < LLVMGetNumSuccessors(terminator); ++successor) {
                const size_t target =
                    block_index(LLVMGetSuccessor(terminator, successor));
                if (target == blocks.size())
                    fail("LLVM quiescent retry successor leaves its function");
                successors[index].push_back(target);
                if (std::find(predecessors[target].begin(),
                              predecessors[target].end(), index) ==
                    predecessors[target].end())
                    predecessors[target].push_back(index);
            }
        }
        for (size_t latch_index = 0; latch_index < blocks.size();
             ++latch_index) {
            LLVMBasicBlockRef latch = blocks[latch_index];
            LLVMValueRef backedge = LLVMGetBasicBlockTerminator(latch);
            if (!backedge || !LLVMIsABranchInst(backedge) ||
                LLVMGetNumSuccessors(backedge) != 1)
                continue;
            LLVMBasicBlockRef header = LLVMGetSuccessor(backedge, 0);
            const size_t header_index = block_index(header);
            if (header_index == blocks.size() || header_index >= latch_index)
                continue;
            unsigned latch_state_stores = 0;
            bool latch_is_state_store_path = true;
            for (LLVMValueRef instruction = LLVMGetFirstInstruction(latch);
                 instruction && instruction != backedge;
                 instruction = LLVMGetNextInstruction(instruction)) {
                if (!LLVMIsAStoreInst(instruction)) {
                    latch_is_state_store_path = false;
                    break;
                }
                ++latch_state_stores;
            }
            if (!latch_is_state_store_path || !latch_state_stores)
                continue;
            LLVMValueRef header_instruction = LLVMGetFirstInstruction(header);
            if (!header_instruction || LLVMIsAPHINode(header_instruction))
                continue;
            if (predecessors[header_index].size() != 2 ||
                std::find(predecessors[header_index].begin(),
                          predecessors[header_index].end(), latch_index) ==
                    predecessors[header_index].end())
                continue;
            const size_t initial_index =
                predecessors[header_index][0] == latch_index
                    ? predecessors[header_index][1]
                    : predecessors[header_index][0];
            if (!has_mustprogress_loop_metadata(module, backedge))
                continue;

            std::vector<bool> can_reach_latch(blocks.size(), false);
            std::vector<size_t> pending{latch_index};
            can_reach_latch[latch_index] = true;
            for (size_t pending_index = 0;
                 pending_index < pending.size(); ++pending_index) {
                const size_t current = pending[pending_index];
                for (size_t predecessor : predecessors[current]) {
                    if (can_reach_latch[predecessor])
                        continue;
                    can_reach_latch[predecessor] = true;
                    pending.push_back(predecessor);
                }
            }
            std::vector<uint64_t> distance(blocks.size(), UINT64_MAX);
            pending.assign(1, header_index);
            distance[header_index] = 0;
            for (size_t pending_index = 0;
                 pending_index < pending.size(); ++pending_index) {
                const size_t current = pending[pending_index];
                for (size_t successor : successors[current]) {
                    if (distance[successor] != UINT64_MAX)
                        continue;
                    distance[successor] = distance[current] + 1;
                    pending.push_back(successor);
                }
            }
            auto reaches_latch_avoiding = [&](size_t avoided) {
                std::vector<bool> seen(blocks.size(), false);
                std::vector<size_t> work{header_index};
                seen[header_index] = true;
                for (size_t work_index = 0; work_index < work.size();
                     ++work_index) {
                    const size_t current = work[work_index];
                    if (current == latch_index)
                        return true;
                    for (size_t successor : successors[current]) {
                        if (successor == avoided || seen[successor])
                            continue;
                        seen[successor] = true;
                        work.push_back(successor);
                    }
                }
                return false;
            };

            std::vector<GateCandidate> gates;
            for (size_t block_index_value = 0;
                 block_index_value < blocks.size(); ++block_index_value) {
                LLVMValueRef branch = LLVMGetBasicBlockTerminator(
                    blocks[block_index_value]);
                LLVMValueRef source_condition_call =
                    branch && LLVMGetNumSuccessors(branch) == 2
                        ? LLVMGetOperand(branch, 0)
                        : nullptr;
                if (!branch || !LLVMIsABranchInst(branch) ||
                    LLVMGetNumSuccessors(branch) != 2 ||
                    !LLVMIsACallInst(source_condition_call) ||
                    distance[block_index_value] == UINT64_MAX ||
                    !can_reach_latch[block_index_value] ||
                    reaches_latch_avoiding(block_index_value))
                    continue;
                unsigned source_uses = 0;
                for (LLVMUseRef use = LLVMGetFirstUse(source_condition_call);
                     use; use = LLVMGetNextUse(use))
                    if (LLVMGetUser(use) == branch)
                        ++source_uses;
                    else
                        source_uses += 2;
                if (source_uses != 1)
                    continue;
                for (unsigned retry_index = 0; retry_index < 2;
                     ++retry_index) {
                    const unsigned exit_index = retry_index ^ 1U;
                    LLVMBasicBlockRef retry =
                        LLVMGetSuccessor(branch, retry_index);
                    LLVMBasicBlockRef exit =
                        LLVMGetSuccessor(branch, exit_index);
                    const size_t retry_block_index = block_index(retry);
                    const size_t exit_block_index = block_index(exit);
                    if (retry_block_index == blocks.size() ||
                        exit_block_index == blocks.size() ||
                        !can_reach_latch[retry_block_index] ||
                        can_reach_latch[exit_block_index] ||
                        !reaches_unique_void_return_without_loop(
                            exit, header, latch))
                        continue;
                    std::vector<bool> retry_reachable(blocks.size(), false);
                    std::vector<size_t> retry_pending{retry_block_index};
                    retry_reachable[retry_block_index] = true;
                    for (size_t retry_pending_index = 0;
                         retry_pending_index < retry_pending.size();
                         ++retry_pending_index) {
                        const size_t current =
                            retry_pending[retry_pending_index];
                        for (size_t successor : successors[current]) {
                            if (retry_reachable[successor] ||
                                !can_reach_latch[successor])
                                continue;
                            retry_reachable[successor] = true;
                            retry_pending.push_back(successor);
                        }
                    }
                    unsigned effect_instructions = 0;
                    unsigned effect_blocks = 0;
                    unsigned acquire_calls = 0;
                    unsigned state_stores = 0;
                    for (size_t retry_block = 0;
                         retry_block < blocks.size(); ++retry_block) {
                        if (!retry_reachable[retry_block])
                            continue;
                        unsigned block_effects = 0;
                        for (LLVMValueRef instruction =
                                 LLVMGetFirstInstruction(blocks[retry_block]);
                             instruction;
                             instruction = LLVMGetNextInstruction(
                                 instruction)) {
                            if (LLVMIsACallInst(instruction)) {
                                ++acquire_calls;
                                ++block_effects;
                            } else if (LLVMIsAStoreInst(instruction)) {
                                ++state_stores;
                                ++block_effects;
                            }
                        }
                        if (block_effects)
                            ++effect_blocks;
                        effect_instructions += block_effects;
                    }
                    if (!acquire_calls || !state_stores)
                        continue;
                    std::vector<AcquireCandidate> acquire_candidates;
                    for (size_t retry_block = 0;
                         retry_block < blocks.size(); ++retry_block) {
                        if (!retry_reachable[retry_block])
                            continue;
                        for (LLVMValueRef call =
                                 LLVMGetFirstInstruction(blocks[retry_block]);
                             call; call = LLVMGetNextInstruction(call)) {
                            if (!LLVMIsACallInst(call) ||
                                LLVMGetTypeKind(LLVMTypeOf(call)) != 8)
                                continue;
                            LLVMValueRef callee = LLVMGetCalledValue(call);
                            if (!callee || !LLVMIsAFunction(callee))
                                continue;
                            LLVMValueRef comparison = nullptr;
                            unsigned call_uses = 0;
                            for (LLVMUseRef use = LLVMGetFirstUse(call); use;
                                 use = LLVMGetNextUse(use)) {
                                LLVMValueRef user = LLVMGetUser(use);
                                ++call_uses;
                                if (LLVMIsAICmpInst(user))
                                    comparison = user;
                            }
                            if (call_uses != 1 || !comparison ||
                                (LLVMGetICmpPredicate(comparison) != 32 &&
                                 LLVMGetICmpPredicate(comparison) != 33))
                                continue;
                            LLVMValueRef left = LLVMGetOperand(comparison, 0);
                            LLVMValueRef right = LLVMGetOperand(comparison, 1);
                            LLVMValueRef constant =
                                left == call ? right : right == call ? left
                                                                      : nullptr;
                            if (!constant || !LLVMIsAConstantInt(constant) ||
                                LLVMConstIntGetZExtValue(constant) != 0)
                                continue;
                            LLVMValueRef acquire_branch = nullptr;
                            unsigned comparison_uses = 0;
                            for (LLVMUseRef use = LLVMGetFirstUse(comparison);
                                 use; use = LLVMGetNextUse(use)) {
                                ++comparison_uses;
                                LLVMValueRef user = LLVMGetUser(use);
                                if (LLVMIsABranchInst(user) &&
                                    LLVMGetNumSuccessors(user) == 2)
                                    acquire_branch = user;
                            }
                            if (comparison_uses != 1 || !acquire_branch)
                                continue;
                            const unsigned success_index =
                                LLVMGetICmpPredicate(comparison) == 32 ? 0 : 1;
                            const unsigned failure_index = success_index ^ 1U;
                            LLVMBasicBlockRef success = LLVMGetSuccessor(
                                acquire_branch, success_index);
                            LLVMBasicBlockRef failure = LLVMGetSuccessor(
                                acquire_branch, failure_index);
                            if (!block_reaches(failure, exit) ||
                                block_reaches(failure, latch))
                                continue;
                            std::vector<LLVMBasicBlockRef> success_pending{
                                success};
                            std::vector<LLVMBasicBlockRef> success_seen;
                            bool reached_latch = false;
                            unsigned success_store_count = 0;
                            bool explicit_state_path = true;
                            for (size_t success_pending_index = 0;
                                 success_pending_index < success_pending.size();
                                 ++success_pending_index) {
                                LLVMBasicBlockRef current =
                                    success_pending[success_pending_index];
                                if (current == latch) {
                                    LLVMValueRef latch_terminator =
                                        LLVMGetBasicBlockTerminator(latch);
                                    for (LLVMValueRef instruction =
                                             LLVMGetFirstInstruction(latch);
                                         instruction &&
                                         instruction != latch_terminator;
                                         instruction = LLVMGetNextInstruction(
                                             instruction)) {
                                        if (!LLVMIsAStoreInst(instruction)) {
                                            explicit_state_path = false;
                                            break;
                                        }
                                        ++success_store_count;
                                    }
                                    reached_latch = true;
                                    continue;
                                }
                                if (current == exit ||
                                    std::find(success_seen.begin(),
                                              success_seen.end(), current) !=
                                        success_seen.end()) {
                                    explicit_state_path = false;
                                    break;
                                }
                                success_seen.push_back(current);
                                LLVMValueRef terminator =
                                    LLVMGetBasicBlockTerminator(current);
                                if (!terminator ||
                                    !LLVMIsABranchInst(terminator)) {
                                    explicit_state_path = false;
                                    break;
                                }
                                for (LLVMValueRef instruction =
                                         LLVMGetFirstInstruction(current);
                                     instruction &&
                                     instruction != terminator;
                                     instruction = LLVMGetNextInstruction(
                                         instruction)) {
                                    if (!LLVMIsAStoreInst(instruction)) {
                                        explicit_state_path = false;
                                        break;
                                    }
                                    ++success_store_count;
                                }
                                if (!explicit_state_path)
                                    break;
                                for (unsigned successor = 0;
                                     successor <
                                         LLVMGetNumSuccessors(terminator);
                                     ++successor)
                                    success_pending.push_back(
                                        LLVMGetSuccessor(terminator,
                                                         successor));
                            }
                            if (!explicit_state_path || !reached_latch ||
                                !success_store_count)
                                continue;
                            acquire_candidates.push_back(
                                {call, acquire_branch, success_index,
                                 failure_index});
                        }
                    }
                    if (acquire_candidates.size() != 1)
                        continue;
                    const AcquireCandidate &acquire =
                        acquire_candidates.front();
                    gates.push_back(
                        {branch, source_condition_call, acquire.call,
                         acquire.branch, retry_index, exit_index,
                         acquire.success_successor_index,
                         acquire.failure_successor_index,
                         effect_instructions, effect_blocks, acquire_calls,
                         state_stores,
                         distance[block_index_value]});
                }
            }
            if (gates.empty())
                continue;
            const uint64_t earliest =
                std::min_element(
                    gates.begin(), gates.end(),
                    [](const GateCandidate &left,
                       const GateCandidate &right) {
                        return left.distance < right.distance;
                    })->distance;
            gates.erase(
                std::remove_if(gates.begin(), gates.end(),
                               [&](const GateCandidate &candidate) {
                                   return candidate.distance != earliest;
                               }),
                gates.end());
            if (gates.size() != 1)
                continue;
            const uint64_t branches = branch_instruction_count(function);
            static constexpr uint64_t retry_jump_sequence_budget = 4096;
            if (!branches || branches > retry_jump_sequence_budget)
                continue;
            QuiescentRetryChunk chunk;
            chunk.function = function;
            chunk.header = header;
            chunk.initial = blocks[initial_index];
            chunk.latch = latch;
            chunk.header_instruction = header_instruction;
            chunk.source_condition_call =
                gates.front().source_condition_call;
            chunk.retry_acquire_call = gates.front().retry_acquire_call;
            chunk.retry_acquire_branch = gates.front().retry_acquire_branch;
            chunk.retry_gate = gates.front().branch;
            chunk.backedge = backedge;
            chunk.retry_successor_index =
                gates.front().retry_successor_index;
            chunk.exit_successor_index = gates.front().exit_successor_index;
            chunk.retry_acquire_successor_index =
                gates.front().retry_acquire_successor_index;
            chunk.retry_acquire_failure_successor_index =
                gates.front().retry_acquire_failure_successor_index;
            chunk.retry_effect_instruction_count =
                gates.front().retry_effect_instruction_count;
            chunk.retry_effect_block_count =
                gates.front().retry_effect_block_count;
            chunk.retry_acquire_call_count =
                gates.front().retry_acquire_call_count;
            chunk.retry_state_store_count =
                gates.front().retry_state_store_count;
            chunk.latch_state_store_count = latch_state_stores;
            chunk.loop_control_flow_branches = branches;
            chunk.maximum_loop_retries = std::max<uint64_t>(
                1, std::min<uint64_t>(
                       256, retry_jump_sequence_budget / branches));
            chunks.push_back(std::move(chunk));
        }
    }
    std::sort(chunks.begin(), chunks.end(),
              [](const QuiescentRetryChunk &left,
                 const QuiescentRetryChunk &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function, left.backedge) <
                         instruction_ordinal(right.function, right.backedge);
              });
    for (size_t index = 1; index < chunks.size(); ++index)
        if (chunks[index - 1].function == chunks[index].function &&
            chunks[index - 1].header == chunks[index].header)
            fail("LLVM quiescent retry chunk identity is ambiguous");
    return chunks;
}

bool function_writes_parameter(LLVMValueRef function,
                               unsigned parameter_index);

std::vector<PointerTraversalLoop> discover_pointer_traversal_loops(
    LLVMModuleRef module,
    const std::vector<std::string> &arena_owned_pointer_returns) {
    std::vector<PointerTraversalLoop> loops;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        for (LLVMBasicBlockRef header = LLVMGetFirstBasicBlock(function); header;
             header = LLVMGetNextBasicBlock(header)) {
            std::vector<PointerTraversalLoop> candidates;
            for (LLVMValueRef induction = LLVMGetFirstInstruction(header);
                 induction && LLVMIsAPHINode(induction);
                 induction = LLVMGetNextInstruction(induction)) {
                if (LLVMGetTypeKind(LLVMTypeOf(induction)) != 12 ||
                    LLVMCountIncoming(induction) != 2)
                    continue;
                for (unsigned incoming = 0; incoming < 2; ++incoming) {
                    LLVMValueRef progress =
                        LLVMGetIncomingValue(induction, incoming);
                    LLVMBasicBlockRef latch =
                        LLVMGetIncomingBlock(induction, incoming);
                    if (!progress ||
                        LLVMGetTypeKind(LLVMTypeOf(progress)) != 12)
                        continue;
                    LLVMValueRef backedge =
                        LLVMGetBasicBlockTerminator(latch);
                    if (!backedge || !LLVMIsABranchInst(backedge) ||
                        !has_mustprogress_loop_metadata(module, backedge))
                        continue;
                    unsigned header_edges = 0;
                    unsigned successor_index = 0;
                    for (unsigned successor = 0;
                         successor < LLVMGetNumSuccessors(backedge);
                         ++successor) {
                        if (LLVMGetSuccessor(backedge, successor) != header)
                            continue;
                        successor_index = successor;
                        ++header_edges;
                    }
                    if (header_edges != 1)
                        continue;
                    if (LLVMIsACallInst(progress)) {
                        LLVMValueRef callee = LLVMGetCalledValue(progress);
                        if (!callee || !LLVMIsAFunction(callee) ||
                            !std::binary_search(
                                arena_owned_pointer_returns.begin(),
                                arena_owned_pointer_returns.end(),
                                name(callee)))
                            continue;
                        unsigned matched_arguments = 0;
                        unsigned state_argument_index = 0;
                        unsigned caller_parameter_index = 0;
                        for (unsigned argument = 0;
                             argument < LLVMGetNumArgOperands(progress);
                             ++argument) {
                            LLVMValueRef value =
                                LLVMGetArgOperand(progress, argument);
                            for (unsigned parameter = 0;
                                 parameter < LLVMCountParams(function);
                                 ++parameter) {
                                if (value != LLVMGetParam(function, parameter) ||
                                    !function_writes_parameter(callee,
                                                               argument))
                                    continue;
                                state_argument_index = argument;
                                caller_parameter_index = parameter;
                                ++matched_arguments;
                            }
                        }
                        if (matched_arguments != 1)
                            continue;
                        candidates.push_back(
                            {function, induction, nullptr, nullptr, progress,
                             callee, backedge, successor_index,
                             state_argument_index, caller_parameter_index,
                             0, 0, 0});
                        continue;
                    }
                    if (!LLVMIsALoadInst(progress) ||
                        LLVMGetNumOperands(progress) != 1)
                        continue;
                    LLVMValueRef progress_address =
                        LLVMGetOperand(progress, 0);
                    const uint64_t progress_access_bytes =
                        LLVMABISizeOfType(
                            LLVMGetModuleDataLayout(module),
                            LLVMTypeOf(progress));
                    if (progress_access_bytes != 8)
                        continue;
                    uint64_t progress_load_offset_bytes = 0;
                    uint64_t progress_object_span_bytes =
                        progress_access_bytes;
                    if (progress_address == induction) {
                        if (!LLVMGetVolatile(progress))
                            continue;
                    } else {
                        if (!LLVMIsAGetElementPtrInst(progress_address) ||
                            LLVMGetInstructionParent(progress_address) !=
                                LLVMGetInstructionParent(progress) ||
                            LLVMGetOperand(progress_address, 0) != induction ||
                            !exact_value_users(progress_address, {progress}) ||
                            !constant_gep_byte_offset(
                                module, progress_address,
                                progress_load_offset_bytes) ||
                            !progress_load_offset_bytes)
                            continue;
                        progress_object_span_bytes = LLVMABISizeOfType(
                            LLVMGetModuleDataLayout(module),
                            LLVMGetGEPSourceElementType(progress_address));
                        if (progress_access_bytes >
                                progress_object_span_bytes ||
                            progress_load_offset_bytes >
                                progress_object_span_bytes -
                                    progress_access_bytes)
                            continue;
                    }
                    candidates.push_back(
                        {function, induction, progress_address, progress,
                         nullptr, nullptr, backedge, successor_index, 0, 0,
                         progress_access_bytes, progress_load_offset_bytes,
                         progress_object_span_bytes});
                }
            }
            if (candidates.size() == 1)
                loops.push_back(candidates.front());
        }
    }
    std::sort(loops.begin(), loops.end(),
              [](const PointerTraversalLoop &left,
                 const PointerTraversalLoop &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function, left.backedge) <
                         instruction_ordinal(right.function, right.backedge);
              });
    for (size_t index = 1; index < loops.size(); ++index)
        if (loops[index - 1].function == loops[index].function &&
            loops[index - 1].backedge == loops[index].backedge)
            fail("LLVM pointer traversal loop identity is ambiguous");
    return loops;
}

bool instruction_value_depends_on(LLVMValueRef value, LLVMValueRef target,
                                  std::vector<LLVMValueRef> &seen,
                                  unsigned depth = 0) {
    static constexpr unsigned maximum_dependency_depth = 16;
    if (value == target)
        return true;
    if (!value || depth >= maximum_dependency_depth ||
        std::find(seen.begin(), seen.end(), value) != seen.end())
        return false;
    seen.push_back(value);
    if (!LLVMIsABinaryOperator(value) && !LLVMIsAPHINode(value) &&
        !LLVMIsASelectInst(value))
        return false;
    const unsigned operands = LLVMGetNumOperands(value);
    for (unsigned index = 0; index < operands; ++index)
        if (instruction_value_depends_on(LLVMGetOperand(value, index), target,
                                         seen, depth + 1))
            return true;
    return false;
}

std::vector<KOperationInductionLoop> discover_koperation_induction_loops(
    LLVMModuleRef module) {
    static constexpr unsigned llvm_add_opcode = 8;
    static constexpr unsigned llvm_and_opcode = 23;
    static constexpr unsigned llvm_integer_type_kind = 8;
    static constexpr unsigned llvm_function_type_kind = 9;
    static constexpr unsigned llvm_int_ugt_predicate = 34;
    static constexpr uint64_t u32_normalization_mask = 0xffffffffULL;
    std::vector<KOperationInductionLoop> loops;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        for (LLVMBasicBlockRef header = LLVMGetFirstBasicBlock(function); header;
             header = LLVMGetNextBasicBlock(header)) {
            std::vector<KOperationInductionLoop> candidates;
            for (LLVMValueRef induction = LLVMGetFirstInstruction(header);
                 induction && LLVMIsAPHINode(induction);
                 induction = LLVMGetNextInstruction(induction)) {
                if (LLVMGetTypeKind(LLVMTypeOf(induction)) !=
                        llvm_integer_type_kind ||
                    LLVMGetIntTypeWidth(LLVMTypeOf(induction)) != 64 ||
                    LLVMCountIncoming(induction) != 2)
                    continue;
                for (unsigned progress_index = 0; progress_index < 2;
                     ++progress_index) {
                    const unsigned initial_index = 1 - progress_index;
                    LLVMValueRef initial =
                        LLVMGetIncomingValue(induction, initial_index);
                    LLVMValueRef normalization =
                        LLVMGetIncomingValue(induction, progress_index);
                    LLVMBasicBlockRef initial_block =
                        LLVMGetIncomingBlock(induction, initial_index);
                    LLVMBasicBlockRef latch =
                        LLVMGetIncomingBlock(induction, progress_index);
                    if (!LLVMIsAConstantInt(initial) ||
                        LLVMConstIntGetZExtValue(initial) != 0 ||
                        initial_block == latch ||
                        !LLVMIsABinaryOperator(normalization) ||
                        LLVMGetInstructionOpcode(normalization) !=
                            llvm_and_opcode ||
                        LLVMGetInstructionParent(normalization) != latch ||
                        LLVMGetNumOperands(normalization) != 2)
                        continue;
                    LLVMValueRef increment = nullptr;
                    LLVMValueRef mask = nullptr;
                    for (unsigned operand = 0; operand < 2; ++operand) {
                        LLVMValueRef value =
                            LLVMGetOperand(normalization, operand);
                        if (LLVMIsAConstantInt(value) &&
                            LLVMConstIntGetZExtValue(value) ==
                                u32_normalization_mask)
                            mask = value;
                        else
                            increment = value;
                    }
                    if (!mask || !increment ||
                        !LLVMIsABinaryOperator(increment) ||
                        LLVMGetInstructionOpcode(increment) !=
                            llvm_add_opcode ||
                        LLVMGetNumOperands(increment) != 2)
                        continue;
                    LLVMValueRef progress_call = nullptr;
                    LLVMValueRef increment_constant = nullptr;
                    for (unsigned operand = 0; operand < 2; ++operand) {
                        LLVMValueRef value = LLVMGetOperand(increment, operand);
                        if (LLVMIsAConstantInt(value) &&
                            LLVMConstIntGetZExtValue(value) == 1)
                            increment_constant = value;
                        else
                            progress_call = value;
                    }
                    if (!increment_constant || !progress_call ||
                        !LLVMIsACallInst(progress_call) ||
                        LLVMGetNumArgOperands(progress_call) != 1 ||
                        LLVMGetTypeKind(LLVMTypeOf(progress_call)) !=
                            llvm_integer_type_kind ||
                        LLVMGetIntTypeWidth(LLVMTypeOf(progress_call)) != 64)
                        continue;
                    LLVMValueRef callee = LLVMGetCalledValue(progress_call);
                    LLVMTypeRef callee_type =
                        callee ? LLVMGlobalGetValueType(callee) : nullptr;
                    LLVMTypeRef parameter_types[1] = {nullptr};
                    if (!callee || !LLVMIsAFunction(callee) ||
                        LLVMGetFirstBasicBlock(callee) || !callee_type ||
                        LLVMGetTypeKind(callee_type) !=
                            llvm_function_type_kind ||
                        LLVMIsFunctionVarArg(callee_type) ||
                        LLVMCountParamTypes(callee_type) != 1 ||
                        LLVMGetTypeKind(LLVMGetReturnType(callee_type)) !=
                            llvm_integer_type_kind ||
                        LLVMGetIntTypeWidth(LLVMGetReturnType(callee_type)) !=
                            64)
                        continue;
                    LLVMGetParamTypes(callee_type, parameter_types);
                    if (!parameter_types[0] ||
                        LLVMGetTypeKind(parameter_types[0]) !=
                            llvm_integer_type_kind ||
                        LLVMGetIntTypeWidth(parameter_types[0]) != 64)
                        continue;
                    const std::string descriptor_identity =
                        generated_koperation_descriptor_identity(callee);
                    std::vector<LLVMValueRef> dependency_seen;
                    if (descriptor_identity.empty() ||
                        !instruction_value_depends_on(
                            LLVMGetArgOperand(progress_call, 0), induction,
                            dependency_seen))
                        continue;
                    LLVMValueRef bound_compare = nullptr;
                    uint64_t inclusive_upper_bound = 0;
                    unsigned bound_compare_count = 0;
                    for (LLVMUseRef use = LLVMGetFirstUse(normalization); use;
                         use = LLVMGetNextUse(use)) {
                        LLVMValueRef user = LLVMGetUser(use);
                        if (!LLVMIsAICmpInst(user) ||
                            LLVMGetICmpPredicate(user) !=
                                llvm_int_ugt_predicate ||
                            LLVMGetOperand(user, 0) != normalization ||
                            !LLVMIsAConstantInt(LLVMGetOperand(user, 1)))
                            continue;
                        bound_compare = user;
                        inclusive_upper_bound = LLVMConstIntGetZExtValue(
                            LLVMGetOperand(user, 1));
                        ++bound_compare_count;
                    }
                    if (bound_compare_count != 1 || !bound_compare ||
                        inclusive_upper_bound >=
                            u32_normalization_mask ||
                        !exact_value_users(increment, {normalization}) ||
                        !exact_value_users(
                            normalization, {induction, bound_compare}))
                        continue;
                    LLVMValueRef backedge = nullptr;
                    unsigned backedge_count = 0;
                    for (LLVMUseRef use = LLVMGetFirstUse(bound_compare); use;
                         use = LLVMGetNextUse(use)) {
                        LLVMValueRef user = LLVMGetUser(use);
                        if (LLVMIsABranchInst(user) &&
                            LLVMGetNumSuccessors(user) == 2 &&
                            LLVMGetOperand(user, 0) == bound_compare) {
                            backedge = user;
                            ++backedge_count;
                        }
                    }
                    if (backedge_count != 1 || !backedge ||
                        LLVMGetInstructionParent(backedge) != latch ||
                        !exact_value_users(bound_compare, {backedge}) ||
                        !has_mustprogress_loop_metadata(module, backedge))
                        continue;
                    unsigned header_edges = 0;
                    unsigned backedge_successor_index = 0;
                    for (unsigned successor = 0; successor < 2; ++successor) {
                        if (LLVMGetSuccessor(backedge, successor) != header)
                            continue;
                        backedge_successor_index = successor;
                        ++header_edges;
                    }
                    if (header_edges != 1 || backedge_successor_index != 1)
                        continue;
                    candidates.push_back({
                        function, induction, progress_call, increment,
                        normalization, bound_compare, backedge,
                        descriptor_identity, backedge_successor_index, 0, 1,
                        u32_normalization_mask, inclusive_upper_bound});
                }
            }
            if (candidates.size() == 1)
                loops.push_back(candidates.front());
        }
    }
    std::sort(loops.begin(), loops.end(),
              [](const KOperationInductionLoop &left,
                 const KOperationInductionLoop &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function,
                                             left.progress_call) <
                         instruction_ordinal(right.function,
                                             right.progress_call);
              });
    for (size_t index = 1; index < loops.size(); ++index)
        if (loops[index - 1].function == loops[index].function &&
            loops[index - 1].progress_call == loops[index].progress_call)
            fail("LLVM KOperation induction loop identity is ambiguous");
    return loops;
}

std::vector<BoundedByteScanLoop> discover_bounded_byte_scan_loops(
    LLVMModuleRef module) {
    static constexpr unsigned llvm_add_opcode = 8;
    static constexpr unsigned llvm_integer_type_kind = 8;
    static constexpr unsigned llvm_pointer_type_kind = 12;
    static constexpr unsigned llvm_int_eq_predicate = 32;
    std::vector<BoundedByteScanLoop> loops;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        for (LLVMBasicBlockRef header = LLVMGetFirstBasicBlock(function); header;
             header = LLVMGetNextBasicBlock(header)) {
            for (LLVMValueRef pointer_phi = LLVMGetFirstInstruction(header);
                 pointer_phi && LLVMIsAPHINode(pointer_phi);
                 pointer_phi = LLVMGetNextInstruction(pointer_phi)) {
                if (LLVMGetTypeKind(LLVMTypeOf(pointer_phi)) !=
                        llvm_pointer_type_kind ||
                    LLVMCountIncoming(pointer_phi) != 2)
                    continue;
                for (LLVMValueRef countdown_phi = LLVMGetFirstInstruction(header);
                     countdown_phi && LLVMIsAPHINode(countdown_phi);
                     countdown_phi = LLVMGetNextInstruction(countdown_phi)) {
                    if (LLVMGetTypeKind(LLVMTypeOf(countdown_phi)) !=
                            llvm_integer_type_kind ||
                        LLVMGetIntTypeWidth(LLVMTypeOf(countdown_phi)) != 64 ||
                        LLVMCountIncoming(countdown_phi) != 2)
                        continue;
                    for (unsigned progress_index = 0; progress_index < 2;
                         ++progress_index) {
                        const unsigned initial_index = 1 - progress_index;
                        LLVMValueRef pointer_initial = LLVMGetIncomingValue(
                            pointer_phi, initial_index);
                        LLVMValueRef pointer_increment = LLVMGetIncomingValue(
                            pointer_phi, progress_index);
                        LLVMValueRef bound_initial = LLVMGetIncomingValue(
                            countdown_phi, initial_index);
                        LLVMValueRef countdown_decrement = LLVMGetIncomingValue(
                            countdown_phi, progress_index);
                        LLVMBasicBlockRef latch = LLVMGetIncomingBlock(
                            pointer_phi, progress_index);
                        if (LLVMGetIncomingBlock(countdown_phi, progress_index) !=
                                latch ||
                            LLVMGetIncomingBlock(pointer_phi, initial_index) !=
                                LLVMGetIncomingBlock(countdown_phi,
                                                     initial_index) ||
                            !LLVMIsAGetElementPtrInst(pointer_increment) ||
                            LLVMGetInstructionParent(pointer_increment) != latch ||
                            LLVMGetNumOperands(pointer_increment) != 2 ||
                            LLVMGetOperand(pointer_increment, 0) != pointer_phi ||
                            !LLVMIsAConstantInt(
                                LLVMGetOperand(pointer_increment, 1)) ||
                            LLVMConstIntGetSExtValue(
                                LLVMGetOperand(pointer_increment, 1)) != 1 ||
                            !LLVMIsABinaryOperator(countdown_decrement) ||
                            LLVMGetInstructionOpcode(countdown_decrement) !=
                                llvm_add_opcode ||
                            LLVMGetInstructionParent(countdown_decrement) !=
                                latch ||
                            LLVMGetNumOperands(countdown_decrement) != 2)
                            continue;
                        LLVMValueRef decrement_operand = nullptr;
                        LLVMValueRef decrement_constant = nullptr;
                        for (unsigned operand = 0; operand < 2; ++operand) {
                            LLVMValueRef value = LLVMGetOperand(
                                countdown_decrement, operand);
                            if (LLVMIsAConstantInt(value) &&
                                LLVMConstIntGetSExtValue(value) == -1)
                                decrement_constant = value;
                            else
                                decrement_operand = value;
                        }
                        if (!decrement_constant ||
                            decrement_operand != countdown_phi)
                            continue;
                        LLVMValueRef byte_load = nullptr;
                        LLVMValueRef sentinel_compare = nullptr;
                        for (LLVMValueRef instruction =
                                 LLVMGetFirstInstruction(header);
                             instruction;
                             instruction = LLVMGetNextInstruction(instruction)) {
                            if (LLVMIsALoadInst(instruction) &&
                                LLVMGetNumOperands(instruction) == 1 &&
                                LLVMGetOperand(instruction, 0) == pointer_phi &&
                                LLVMGetTypeKind(LLVMTypeOf(instruction)) ==
                                    llvm_integer_type_kind &&
                                LLVMGetIntTypeWidth(LLVMTypeOf(instruction)) == 8)
                                byte_load = byte_load ? nullptr : instruction;
                        }
                        if (!byte_load)
                            continue;
                        for (LLVMUseRef use = LLVMGetFirstUse(byte_load); use;
                             use = LLVMGetNextUse(use)) {
                            LLVMValueRef user = LLVMGetUser(use);
                            if (!LLVMIsAICmpInst(user) ||
                                LLVMGetICmpPredicate(user) !=
                                    llvm_int_eq_predicate)
                                continue;
                            LLVMValueRef other = LLVMGetOperand(user, 0) ==
                                byte_load ? LLVMGetOperand(user, 1) :
                                            LLVMGetOperand(user, 0);
                            if (LLVMIsAConstantInt(other) &&
                                LLVMConstIntGetZExtValue(other) == 0)
                                sentinel_compare = sentinel_compare ? nullptr :
                                    user;
                        }
                        if (!sentinel_compare)
                            continue;
                        LLVMValueRef bound_compare = nullptr;
                        for (LLVMUseRef use =
                                 LLVMGetFirstUse(countdown_decrement);
                             use; use = LLVMGetNextUse(use)) {
                            LLVMValueRef user = LLVMGetUser(use);
                            if (!LLVMIsAICmpInst(user) ||
                                LLVMGetICmpPredicate(user) !=
                                    llvm_int_eq_predicate)
                                continue;
                            LLVMValueRef other = LLVMGetOperand(user, 0) ==
                                countdown_decrement ? LLVMGetOperand(user, 1) :
                                                      LLVMGetOperand(user, 0);
                            if (LLVMIsAConstantInt(other) &&
                                LLVMConstIntGetZExtValue(other) == 0)
                                bound_compare = bound_compare ? nullptr : user;
                        }
                        LLVMValueRef backedge =
                            LLVMGetBasicBlockTerminator(latch);
                        if (!bound_compare || !backedge ||
                            !LLVMIsABranchInst(backedge) ||
                            LLVMGetNumSuccessors(backedge) != 2 ||
                            LLVMGetOperand(backedge, 0) != bound_compare ||
                            !has_mustprogress_loop_metadata(module, backedge))
                            continue;
                        unsigned header_edges = 0;
                        unsigned successor_index = 0;
                        for (unsigned successor = 0; successor < 2;
                             ++successor) {
                            if (LLVMGetSuccessor(backedge, successor) == header) {
                                successor_index = successor;
                                ++header_edges;
                            }
                        }
                        if (header_edges != 1)
                            continue;
                        unsigned pointer_parameter_index = 0;
                        unsigned bound_parameter_index = 0;
                        bool pointer_found = false;
                        bool bound_found = false;
                        for (unsigned parameter = 0;
                             parameter < LLVMCountParams(function); ++parameter) {
                            pointer_found |= LLVMGetParam(function, parameter) ==
                                pointer_initial;
                            if (LLVMGetParam(function, parameter) == pointer_initial)
                                pointer_parameter_index = parameter;
                            bound_found |= LLVMGetParam(function, parameter) ==
                                bound_initial;
                            if (LLVMGetParam(function, parameter) == bound_initial)
                                bound_parameter_index = parameter;
                        }
                        if (!pointer_found || !bound_found ||
                            pointer_parameter_index == bound_parameter_index)
                            continue;
                        loops.push_back({
                            function, pointer_phi, countdown_phi, byte_load,
                            sentinel_compare, pointer_increment,
                            countdown_decrement, bound_compare, backedge,
                            pointer_parameter_index, bound_parameter_index,
                            successor_index});
                    }
                }
            }
        }
    }
    std::sort(loops.begin(), loops.end(),
              [](const BoundedByteScanLoop &left,
                 const BoundedByteScanLoop &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function, left.backedge) <
                         instruction_ordinal(right.function, right.backedge);
              });
    for (size_t index = 1; index < loops.size(); ++index)
        if (loops[index - 1].function == loops[index].function &&
            loops[index - 1].backedge == loops[index].backedge)
            fail("LLVM bounded byte scan identity is ambiguous");
    return loops;
}

std::vector<BoundedKOperationWordScanLoop>
discover_bounded_koperation_word_scan_loops(LLVMModuleRef module) {
    static constexpr unsigned llvm_add_opcode = 8;
    static constexpr unsigned llvm_and_opcode = 23;
    static constexpr unsigned llvm_xor_opcode = 25;
    static constexpr unsigned llvm_integer_type_kind = 8;
    static constexpr unsigned llvm_int_eq_predicate = 32;
    static constexpr unsigned llvm_int_ult_predicate = 36;
    static constexpr uint64_t low_bytes = 0xfefefefefefefeffULL;
    static constexpr uint64_t high_bits = 0x8080808080808080ULL;
    std::vector<BoundedKOperationWordScanLoop> loops;

    auto constant_is = [](LLVMValueRef value, uint64_t expected) {
        return LLVMIsAConstantInt(value) &&
               LLVMConstIntGetZExtValue(value) == expected;
    };
    auto binary_with_constant = [&](LLVMValueRef value, unsigned opcode,
                                    uint64_t expected,
                                    LLVMValueRef required) {
        if (!LLVMIsABinaryOperator(value) ||
            LLVMGetInstructionOpcode(value) != opcode ||
            LLVMGetNumOperands(value) != 2)
            return false;
        return ((LLVMGetOperand(value, 0) == required &&
                 constant_is(LLVMGetOperand(value, 1), expected)) ||
                (LLVMGetOperand(value, 1) == required &&
                 constant_is(LLVMGetOperand(value, 0), expected)));
    };
    auto depends_on = [](LLVMValueRef value, LLVMValueRef source) {
        std::vector<LLVMValueRef> seen;
        return instruction_value_depends_on(value, source, seen);
    };

    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        for (LLVMBasicBlockRef header = LLVMGetFirstBasicBlock(function); header;
             header = LLVMGetNextBasicBlock(header)) {
            for (LLVMValueRef word = LLVMGetFirstInstruction(header);
                 word && LLVMIsAPHINode(word);
                 word = LLVMGetNextInstruction(word)) {
                if (LLVMGetTypeKind(LLVMTypeOf(word)) !=
                        llvm_integer_type_kind ||
                    LLVMGetIntTypeWidth(LLVMTypeOf(word)) != 64 ||
                    LLVMCountIncoming(word) != 2)
                    continue;

                LLVMValueRef sentinel_compare = nullptr;
                for (LLVMUseRef use = LLVMGetFirstUse(word); use;
                     use = LLVMGetNextUse(use)) {
                    LLVMValueRef add = LLVMGetUser(use);
                    if (!binary_with_constant(add, llvm_add_opcode,
                                              low_bytes, word))
                        continue;
                    for (LLVMUseRef add_use = LLVMGetFirstUse(add); add_use;
                         add_use = LLVMGetNextUse(add_use)) {
                        LLVMValueRef final_and = LLVMGetUser(add_use);
                        if (!LLVMIsABinaryOperator(final_and) ||
                            LLVMGetInstructionOpcode(final_and) !=
                                llvm_and_opcode)
                            continue;
                        LLVMValueRef other = LLVMGetOperand(final_and, 0) == add
                            ? LLVMGetOperand(final_and, 1)
                            : LLVMGetOperand(final_and, 0);
                        if (!LLVMIsABinaryOperator(other) ||
                            LLVMGetInstructionOpcode(other) != llvm_xor_opcode)
                            continue;
                        LLVMValueRef masked = nullptr;
                        if (constant_is(LLVMGetOperand(other, 0), high_bits))
                            masked = LLVMGetOperand(other, 1);
                        else if (constant_is(LLVMGetOperand(other, 1),
                                             high_bits))
                            masked = LLVMGetOperand(other, 0);
                        if (!masked || !binary_with_constant(
                                masked, llvm_and_opcode, high_bits, word))
                            continue;
                        for (LLVMUseRef and_use = LLVMGetFirstUse(final_and);
                             and_use; and_use = LLVMGetNextUse(and_use)) {
                            LLVMValueRef compare = LLVMGetUser(and_use);
                            if (!LLVMIsAICmpInst(compare) ||
                                LLVMGetICmpPredicate(compare) !=
                                    llvm_int_eq_predicate)
                                continue;
                            LLVMValueRef zero = LLVMGetOperand(compare, 0) ==
                                final_and ? LLVMGetOperand(compare, 1) :
                                            LLVMGetOperand(compare, 0);
                            if (constant_is(zero, 0))
                                sentinel_compare = sentinel_compare ? nullptr :
                                    compare;
                        }
                    }
                }
                if (!sentinel_compare)
                    continue;

                for (unsigned progress_index = 0; progress_index < 2;
                     ++progress_index) {
                    LLVMValueRef progress_load = LLVMGetIncomingValue(
                        word, progress_index);
                    LLVMBasicBlockRef progress_block = LLVMGetIncomingBlock(
                        word, progress_index);
                    if (!LLVMIsALoadInst(progress_load) ||
                        LLVMGetInstructionParent(progress_load) != progress_block)
                        continue;
                    LLVMValueRef progress_call = nullptr;
                    for (LLVMValueRef instruction =
                             LLVMGetFirstInstruction(progress_block);
                         instruction; instruction =
                             LLVMGetNextInstruction(instruction)) {
                        if (!LLVMIsACallInst(instruction) ||
                            LLVMGetNumArgOperands(instruction) < 2 ||
                            generated_koperation_descriptor_identity(
                                LLVMGetCalledValue(instruction)).empty())
                            continue;
                        LLVMValueRef output = LLVMGetOperand(progress_load, 0);
                        if (LLVMIsAGetElementPtrInst(output) &&
                            LLVMGetNumOperands(output) >= 1 &&
                            LLVMGetOperand(output, 0) ==
                                LLVMGetOperand(instruction, 0))
                            progress_call = progress_call ? nullptr : instruction;
                    }
                    if (!progress_call)
                        continue;
                    LLVMValueRef backedge =
                        LLVMGetBasicBlockTerminator(progress_block);
                    unsigned successor_index = 0;
                    unsigned header_edges = 0;
                    for (unsigned successor = 0;
                         backedge && successor < LLVMGetNumSuccessors(backedge);
                         ++successor)
                        if (LLVMGetSuccessor(backedge, successor) == header) {
                            successor_index = successor;
                            ++header_edges;
                        }
                    if (header_edges != 1)
                        continue;

                    LLVMValueRef remaining = nullptr, decrement = nullptr;
                    LLVMValueRef offset = nullptr, increment = nullptr;
                    LLVMValueRef bound_compare = nullptr;
                    unsigned bound_parameter = 0;
                    for (LLVMValueRef phi = LLVMGetFirstInstruction(header);
                         phi && LLVMIsAPHINode(phi);
                         phi = LLVMGetNextInstruction(phi)) {
                        if (phi == word ||
                            LLVMGetTypeKind(LLVMTypeOf(phi)) !=
                                llvm_integer_type_kind ||
                            LLVMGetIntTypeWidth(LLVMTypeOf(phi)) != 64 ||
                            LLVMCountIncoming(phi) != 2)
                            continue;
                        LLVMValueRef progress = LLVMGetIncomingValue(
                            phi, progress_index);
                        if (binary_with_constant(progress, llvm_add_opcode,
                                                 uint64_t(-8), phi)) {
                            LLVMValueRef initial = LLVMGetIncomingValue(
                                phi, 1 - progress_index);
                            unsigned matches = 0;
                            for (unsigned parameter = 0;
                                 parameter < LLVMCountParams(function);
                                 ++parameter)
                                if (depends_on(
                                        initial,
                                        LLVMGetParam(function, parameter))) {
                                    bound_parameter = parameter;
                                    ++matches;
                                }
                            if (matches == 1) {
                                remaining = phi;
                                decrement = progress;
                            }
                        } else if (binary_with_constant(
                                       progress, llvm_add_opcode, 8, phi) &&
                                   constant_is(LLVMGetIncomingValue(
                                                   phi, 1 - progress_index),
                                               0)) {
                            offset = phi;
                            increment = progress;
                        }
                    }
                    LLVMValueRef progress_address =
                        LLVMGetOperand(progress_call, 1);
                    if (!remaining || !offset ||
                        !LLVMIsAGetElementPtrInst(progress_address) ||
                        LLVMGetNumOperands(progress_address) != 2 ||
                        LLVMGetOperand(progress_address, 1) != increment)
                        continue;
                    for (LLVMUseRef use = LLVMGetFirstUse(remaining); use;
                         use = LLVMGetNextUse(use)) {
                        LLVMValueRef compare = LLVMGetUser(use);
                        if (!LLVMIsAICmpInst(compare) ||
                            LLVMGetICmpPredicate(compare) !=
                                llvm_int_ult_predicate)
                            continue;
                        LLVMValueRef other = LLVMGetOperand(compare, 0) ==
                            remaining ? LLVMGetOperand(compare, 1) :
                                        LLVMGetOperand(compare, 0);
                        if (!constant_is(other, 9))
                            continue;
                        LLVMValueRef branch = LLVMGetNextInstruction(compare);
                        if (branch && LLVMIsABranchInst(branch) &&
                            LLVMGetNumSuccessors(branch) == 2 &&
                            (LLVMGetSuccessor(branch, 0) == progress_block ||
                             LLVMGetSuccessor(branch, 1) == progress_block))
                            bound_compare = bound_compare ? nullptr : compare;
                    }
                    if (!bound_compare)
                        continue;
                    loops.push_back({
                        function, word, remaining, offset, sentinel_compare,
                        decrement, increment, bound_compare, progress_call,
                        progress_load, backedge, bound_parameter,
                        successor_index});
                }
            }
        }
    }
    std::sort(loops.begin(), loops.end(),
              [](const BoundedKOperationWordScanLoop &left,
                 const BoundedKOperationWordScanLoop &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function, left.backedge) <
                         instruction_ordinal(right.function, right.backedge);
              });
    for (size_t index = 1; index < loops.size(); ++index)
        if (loops[index - 1].function == loops[index].function &&
            loops[index - 1].backedge == loops[index].backedge)
            fail("LLVM bounded KOperation word scan identity is ambiguous");
    return loops;
}

std::vector<ConstantCountdownLoop> discover_constant_countdown_loops(
    LLVMModuleRef module) {
    static constexpr unsigned llvm_add_opcode = 8;
    static constexpr unsigned llvm_integer_type_kind = 8;
    static constexpr unsigned llvm_function_type_kind = 9;
    static constexpr unsigned llvm_void_type_kind = 0;
    static constexpr unsigned llvm_int_eq_predicate = 32;
    static constexpr uint64_t maximum_initial_value = 4096;
    std::vector<ConstantCountdownLoop> loops;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        for (LLVMBasicBlockRef header = LLVMGetFirstBasicBlock(function); header;
             header = LLVMGetNextBasicBlock(header)) {
            if (block_instruction_count(header) != 5)
                continue;
            std::vector<ConstantCountdownLoop> candidates;
            for (LLVMValueRef induction = LLVMGetFirstInstruction(header);
                 induction && LLVMIsAPHINode(induction);
                 induction = LLVMGetNextInstruction(induction)) {
                if (LLVMGetTypeKind(LLVMTypeOf(induction)) !=
                        llvm_integer_type_kind ||
                    LLVMGetIntTypeWidth(LLVMTypeOf(induction)) != 64 ||
                    LLVMCountIncoming(induction) != 2)
                    continue;
                for (unsigned progress_index = 0; progress_index < 2;
                     ++progress_index) {
                    const unsigned initial_index = 1 - progress_index;
                    LLVMValueRef initial =
                        LLVMGetIncomingValue(induction, initial_index);
                    LLVMValueRef decrement =
                        LLVMGetIncomingValue(induction, progress_index);
                    LLVMBasicBlockRef initial_block =
                        LLVMGetIncomingBlock(induction, initial_index);
                    LLVMBasicBlockRef latch =
                        LLVMGetIncomingBlock(induction, progress_index);
                    if (!LLVMIsAConstantInt(initial) ||
                        LLVMGetTypeKind(LLVMTypeOf(initial)) !=
                            llvm_integer_type_kind ||
                        LLVMGetIntTypeWidth(LLVMTypeOf(initial)) != 64 ||
                        !LLVMConstIntGetZExtValue(initial) ||
                        LLVMConstIntGetZExtValue(initial) >
                            maximum_initial_value ||
                        initial_block == header || latch != header ||
                        !LLVMIsABinaryOperator(decrement) ||
                        LLVMGetInstructionOpcode(decrement) !=
                            llvm_add_opcode ||
                        LLVMGetInstructionParent(decrement) != header ||
                        LLVMGetNumOperands(decrement) != 2 ||
                        LLVMGetNextInstruction(induction) != decrement)
                        continue;
                    LLVMValueRef decrement_constant = nullptr;
                    LLVMValueRef decrement_induction = nullptr;
                    for (unsigned operand = 0; operand < 2; ++operand) {
                        LLVMValueRef value = LLVMGetOperand(decrement, operand);
                        if (LLVMIsAConstantInt(value) &&
                            LLVMConstIntGetSExtValue(value) == -1)
                            decrement_constant = value;
                        else
                            decrement_induction = value;
                    }
                    if (!decrement_constant ||
                        decrement_induction != induction ||
                        !exact_value_users(induction, {decrement}))
                        continue;
                    LLVMValueRef body_call =
                        LLVMGetNextInstruction(decrement);
                    LLVMValueRef exit_compare = body_call
                        ? LLVMGetNextInstruction(body_call) : nullptr;
                    LLVMValueRef backedge = exit_compare
                        ? LLVMGetNextInstruction(exit_compare) : nullptr;
                    if (!body_call || !LLVMIsACallInst(body_call) ||
                        LLVMGetNumArgOperands(body_call) != 1 ||
                        LLVMGetTypeKind(LLVMTypeOf(body_call)) !=
                            llvm_void_type_kind ||
                        !exit_compare || !LLVMIsAICmpInst(exit_compare) ||
                        LLVMGetICmpPredicate(exit_compare) !=
                            llvm_int_eq_predicate ||
                        !backedge || !LLVMIsABranchInst(backedge) ||
                        LLVMGetNextInstruction(backedge) ||
                        LLVMGetBasicBlockTerminator(header) != backedge ||
                        LLVMGetNumSuccessors(backedge) != 2 ||
                        LLVMGetOperand(backedge, 0) != exit_compare ||
                        !has_mustprogress_loop_metadata(module, backedge))
                        continue;
                    LLVMValueRef zero = nullptr;
                    LLVMValueRef compared_decrement = nullptr;
                    for (unsigned operand = 0; operand < 2; ++operand) {
                        LLVMValueRef value =
                            LLVMGetOperand(exit_compare, operand);
                        if (LLVMIsAConstantInt(value) &&
                            LLVMConstIntGetZExtValue(value) == 0)
                            zero = value;
                        else
                            compared_decrement = value;
                    }
                    if (!zero || compared_decrement != decrement ||
                        !exact_value_users(
                            decrement, {induction, exit_compare}) ||
                        !exact_value_users(exit_compare, {backedge}))
                        continue;
                    LLVMValueRef callee = LLVMGetCalledValue(body_call);
                    LLVMTypeRef callee_type =
                        callee ? LLVMGlobalGetValueType(callee) : nullptr;
                    LLVMTypeRef parameter_types[1] = {nullptr};
                    LLVMValueRef call_argument =
                        LLVMGetArgOperand(body_call, 0);
                    if (!callee || !LLVMIsAFunction(callee) || !callee_type ||
                        LLVMGetTypeKind(callee_type) !=
                            llvm_function_type_kind ||
                        LLVMIsFunctionVarArg(callee_type) ||
                        LLVMCountParamTypes(callee_type) != 1 ||
                        LLVMGetTypeKind(LLVMGetReturnType(callee_type)) !=
                            llvm_void_type_kind ||
                        !LLVMIsAConstantInt(call_argument) ||
                        LLVMGetTypeKind(LLVMTypeOf(call_argument)) !=
                            llvm_integer_type_kind ||
                        LLVMGetIntTypeWidth(LLVMTypeOf(call_argument)) != 64)
                        continue;
                    LLVMGetParamTypes(callee_type, parameter_types);
                    if (!parameter_types[0] ||
                        LLVMGetTypeKind(parameter_types[0]) !=
                            llvm_integer_type_kind ||
                        LLVMGetIntTypeWidth(parameter_types[0]) != 64)
                        continue;
                    unsigned header_edges = 0;
                    unsigned backedge_successor_index = 0;
                    LLVMBasicBlockRef exit_block = nullptr;
                    for (unsigned successor = 0; successor < 2; ++successor) {
                        if (LLVMGetSuccessor(backedge, successor) != header) {
                            exit_block = LLVMGetSuccessor(backedge, successor);
                            continue;
                        }
                        backedge_successor_index = successor;
                        ++header_edges;
                    }
                    if (header_edges != 1 || backedge_successor_index != 1 ||
                        !exit_block)
                        continue;
                    unsigned body_call_source_instruction_count = 0;
                    for (LLVMBasicBlockRef block =
                             LLVMGetFirstBasicBlock(callee);
                         block; block = LLVMGetNextBasicBlock(block))
                        for (LLVMValueRef instruction =
                                 LLVMGetFirstInstruction(block);
                             instruction;
                             instruction = LLVMGetNextInstruction(instruction))
                            if (!debug_intrinsic_call(instruction))
                                ++body_call_source_instruction_count;
                    ConstantCountdownLoop candidate{
                        function, induction, decrement, body_call,
                        exit_compare, backedge, backedge_successor_index,
                        LLVMConstIntGetZExtValue(initial), 1,
                        LLVMConstIntGetZExtValue(call_argument),
                        body_call_source_instruction_count};
                    LLVMValueRef enclosing_backedge =
                        LLVMGetBasicBlockTerminator(exit_block);
                    const unsigned enclosing_successors = enclosing_backedge
                        ? LLVMGetNumSuccessors(enclosing_backedge) : 0;
                    unsigned cycle_successors = 0;
                    for (unsigned successor = 0;
                         successor < enclosing_successors; ++successor) {
                        LLVMBasicBlockRef selected =
                            LLVMGetSuccessor(enclosing_backedge, successor);
                        if (!block_reaches(selected, header))
                            continue;
                        candidate.enclosing_header = selected;
                        candidate.enclosing_backedge_successor_index =
                            successor;
                        ++cycle_successors;
                    }
                    if (cycle_successors == 1 &&
                        (enclosing_successors == 1 ||
                         enclosing_successors == 2) &&
                        LLVMIsABranchInst(enclosing_backedge) &&
                        has_loop_metadata(module, enclosing_backedge)) {
                        std::vector<LLVMBasicBlockRef> function_blocks;
                        std::vector<LLVMBasicBlockRef> members;
                        for (LLVMBasicBlockRef block =
                                 LLVMGetFirstBasicBlock(function);
                             block; block = LLVMGetNextBasicBlock(block)) {
                            function_blocks.push_back(block);
                            if (block_reaches(candidate.enclosing_header,
                                              block) &&
                                block_reaches(block,
                                              candidate.enclosing_header))
                                members.push_back(block);
                        }
                        if (std::find(members.begin(), members.end(), header) !=
                                members.end() &&
                            std::find(members.begin(), members.end(),
                                      exit_block) != members.end()) {
                            auto is_member = [&](LLVMBasicBlockRef block) {
                                return std::find(members.begin(), members.end(),
                                                 block) != members.end();
                            };
                            for (LLVMBasicBlockRef block : function_blocks) {
                                LLVMValueRef terminator =
                                    LLVMGetBasicBlockTerminator(block);
                                if (!terminator)
                                    continue;
                                for (unsigned successor = 0;
                                     successor <
                                         LLVMGetNumSuccessors(terminator);
                                     ++successor) {
                                    LLVMBasicBlockRef target =
                                        LLVMGetSuccessor(terminator, successor);
                                    if (!is_member(block) && is_member(target))
                                        ++candidate
                                              .enclosing_loop_entry_edge_count;
                                    if (is_member(block) && !is_member(target))
                                        ++candidate
                                              .enclosing_loop_exit_edge_count;
                                }
                            }
                            if (candidate.enclosing_loop_entry_edge_count) {
                                candidate.enclosing_backedge =
                                    enclosing_backedge;
                                candidate.enclosing_loop_block_count =
                                    members.size();
                                candidate.enclosing_backedge_kind =
                                    enclosing_successors == 1
                                        ? "unconditional"
                                        : "conditional";
                                candidate.enclosing_cycle = true;
                            }
                        }
                    }
                    candidates.push_back(std::move(candidate));
                }
            }
            if (candidates.size() == 1)
                loops.push_back(candidates.front());
        }
    }
    std::sort(loops.begin(), loops.end(),
              [](const ConstantCountdownLoop &left,
                 const ConstantCountdownLoop &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function, left.backedge) <
                         instruction_ordinal(right.function, right.backedge);
              });
    for (size_t index = 1; index < loops.size(); ++index)
        if (loops[index - 1].function == loops[index].function &&
            loops[index - 1].backedge == loops[index].backedge)
            fail("LLVM constant countdown loop identity is ambiguous");
    return loops;
}

void inline_nested_constant_countdown_body_calls(
    LLVMContextRef context, std::vector<ConstantCountdownLoop> &loops) {
    static constexpr unsigned inline_instruction_budget = 32;
    static constexpr char alwaysinline_name[] = "alwaysinline";
    const unsigned alwaysinline_kind = LLVMGetEnumAttributeKindForName(
        alwaysinline_name, sizeof(alwaysinline_name) - 1);
    if (!alwaysinline_kind)
        fail("LLVM alwaysinline attribute is unavailable");
    static constexpr char noinline_name[] = "noinline";
    const unsigned noinline_kind = LLVMGetEnumAttributeKindForName(
        noinline_name, sizeof(noinline_name) - 1);

    for (ConstantCountdownLoop &relation : loops) {
        LLVMValueRef callee = LLVMGetCalledValue(relation.body_call);
        unsigned direct_calls = 0;
        for (LLVMBasicBlockRef block =
                 LLVMGetFirstBasicBlock(relation.function);
             block; block = LLVMGetNextBasicBlock(block))
            for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
                 instruction;
                 instruction = LLVMGetNextInstruction(instruction))
                direct_calls += LLVMIsACallInst(instruction) &&
                                !debug_intrinsic_call(instruction) &&
                                LLVMGetCalledValue(instruction) == callee;
        relation.caller_callee_call_count = direct_calls;
    }

    for (size_t index = 0; index < loops.size(); ++index) {
        ConstantCountdownLoop &relation = loops[index];
        if (relation.body_call_inlined || !relation.enclosing_cycle ||
            !relation.body_call_source_instruction_count ||
            relation.body_call_source_instruction_count >
                inline_instruction_budget)
            continue;
        LLVMValueRef callee = LLVMGetCalledValue(relation.body_call);
        std::vector<size_t> group;
        for (size_t candidate = 0; candidate < loops.size(); ++candidate)
            if (loops[candidate].function == relation.function &&
                LLVMGetCalledValue(loops[candidate].body_call) == callee)
                group.push_back(candidate);
        if (group.size() != relation.caller_callee_call_count ||
            std::any_of(group.begin(), group.end(), [&](size_t candidate) {
                return !loops[candidate].enclosing_cycle ||
                       !loops[candidate].body_call_source_instruction_count ||
                       loops[candidate].body_call_source_instruction_count >
                           inline_instruction_budget;
            }))
            continue;
        if (noinline_kind)
            LLVMRemoveEnumAttributeAtIndex(callee, ~0U, noinline_kind);
        for (size_t candidate : group) {
            LLVMAddCallSiteAttribute(
                loops[candidate].body_call, ~0U,
                LLVMCreateEnumAttribute(context, alwaysinline_kind, 0));
            loops[candidate].body_call_inlined = true;
        }
    }
}

bool parameter_pointer_address(LLVMModuleRef module, LLVMValueRef function,
                               LLVMValueRef address,
                               unsigned &parameter_index,
                               uint64_t &offset, unsigned depth = 0) {
    static constexpr unsigned maximum_address_depth = 4;
    if (!address || depth > maximum_address_depth)
        return false;
    for (unsigned index = 0; index < LLVMCountParams(function); ++index) {
        if (address != LLVMGetParam(function, index))
            continue;
        if (LLVMGetTypeKind(LLVMTypeOf(address)) != 12)
            return false;
        parameter_index = index;
        offset = 0;
        return true;
    }
    if (!LLVMIsAGetElementPtrInst(address))
        return false;
    uint64_t local_offset = 0;
    uint64_t base_offset = 0;
    if (!constant_gep_byte_offset(module, address, local_offset) ||
        !parameter_pointer_address(
            module, function, LLVMGetOperand(address, 0), parameter_index,
            base_offset, depth + 1) ||
        local_offset > UINT64_MAX - base_offset)
        return false;
    offset = base_offset + local_offset;
    return true;
}

std::vector<MaskedPointerIndex> discover_masked_pointer_indices(
    LLVMModuleRef module) {
    static constexpr unsigned llvm_shl_opcode = 20;
    static constexpr unsigned llvm_and_opcode = 23;
    static constexpr unsigned llvm_xor_opcode = 25;
    static constexpr unsigned llvm_zext_opcode = 31;
    static constexpr unsigned llvm_integer_type_kind = 8;
    static constexpr unsigned llvm_struct_type_kind = 10;
    std::vector<MaskedPointerIndex> relations;
    LLVMTargetDataRef layout = LLVMGetModuleDataLayout(module);
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block)) {
            for (LLVMValueRef indexed_pointer = LLVMGetFirstInstruction(block);
                 indexed_pointer;
                 indexed_pointer = LLVMGetNextInstruction(indexed_pointer)) {
                if (!LLVMIsAGetElementPtrInst(indexed_pointer) ||
                    LLVMGetNumOperands(indexed_pointer) != 2)
                    continue;
                LLVMTypeRef element_type =
                    LLVMGetGEPSourceElementType(indexed_pointer);
                if (!element_type ||
                    LLVMGetTypeKind(element_type) != llvm_struct_type_kind)
                    continue;
                const uint64_t element_bytes =
                    LLVMABISizeOfType(layout, element_type);
                LLVMValueRef base_load = LLVMGetOperand(indexed_pointer, 0);
                LLVMValueRef masked_index = LLVMGetOperand(indexed_pointer, 1);
                if (!element_bytes || element_bytes > 4096 ||
                    !LLVMIsALoadInst(base_load) ||
                    LLVMGetTypeKind(LLVMTypeOf(base_load)) != 12 ||
                    !LLVMIsABinaryOperator(masked_index) ||
                    LLVMGetInstructionOpcode(masked_index) !=
                        llvm_and_opcode ||
                    LLVMGetTypeKind(LLVMTypeOf(masked_index)) !=
                        llvm_integer_type_kind ||
                    LLVMGetIntTypeWidth(LLVMTypeOf(masked_index)) != 64 ||
                    LLVMGetNumOperands(masked_index) != 2)
                    continue;
                LLVMValueRef mask_invert = nullptr;
                for (unsigned operand = 0; operand < 2; ++operand) {
                    LLVMValueRef value = LLVMGetOperand(masked_index, operand);
                    if (LLVMIsABinaryOperator(value) &&
                        LLVMGetInstructionOpcode(value) == llvm_xor_opcode)
                        mask_invert = value;
                }
                if (!mask_invert || LLVMGetNumOperands(mask_invert) != 2)
                    continue;
                LLVMValueRef mask_shift = nullptr;
                LLVMValueRef inverse_constant = nullptr;
                for (unsigned operand = 0; operand < 2; ++operand) {
                    LLVMValueRef value = LLVMGetOperand(mask_invert, operand);
                    if (LLVMIsAConstantInt(value) &&
                        LLVMConstIntGetSExtValue(value) == -1)
                        inverse_constant = value;
                    else
                        mask_shift = value;
                }
                if (!inverse_constant || !mask_shift ||
                    !LLVMIsABinaryOperator(mask_shift) ||
                    LLVMGetInstructionOpcode(mask_shift) != llvm_shl_opcode ||
                    LLVMGetNumOperands(mask_shift) != 2)
                    continue;
                LLVMValueRef shift_constant = nullptr;
                LLVMValueRef count_value = nullptr;
                for (unsigned operand = 0; operand < 2; ++operand) {
                    LLVMValueRef value = LLVMGetOperand(mask_shift, operand);
                    if (LLVMIsAConstantInt(value) &&
                        LLVMConstIntGetSExtValue(value) == -1)
                        shift_constant = value;
                    else
                        count_value = value;
                }
                if (!shift_constant || !count_value)
                    continue;
                LLVMValueRef count_load = count_value;
                if (LLVMIsAZExtInst(count_value) &&
                    LLVMGetInstructionOpcode(count_value) == llvm_zext_opcode &&
                    LLVMGetNumOperands(count_value) == 1)
                    count_load = LLVMGetOperand(count_value, 0);
                if (!LLVMIsALoadInst(count_load) ||
                    LLVMGetTypeKind(LLVMTypeOf(count_load)) !=
                        llvm_integer_type_kind ||
                    LLVMGetIntTypeWidth(LLVMTypeOf(count_load)) != 32)
                    continue;
                unsigned count_parameter = 0;
                unsigned base_parameter = 0;
                uint64_t count_offset = 0;
                uint64_t base_offset = 0;
                if (!parameter_pointer_address(
                        module, function, LLVMGetOperand(count_load, 0),
                        count_parameter, count_offset) ||
                    !parameter_pointer_address(
                        module, function, LLVMGetOperand(base_load, 0),
                        base_parameter, base_offset) ||
                    count_parameter != base_parameter ||
                    count_offset == base_offset)
                    continue;
                relations.push_back({
                    function, count_load, mask_shift, mask_invert,
                    masked_index, base_load, indexed_pointer, count_parameter,
                    count_offset, base_offset, element_bytes});
            }
        }
    }
    std::sort(relations.begin(), relations.end(),
              [](const MaskedPointerIndex &left,
                 const MaskedPointerIndex &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function,
                                             left.indexed_pointer) <
                         instruction_ordinal(right.function,
                                             right.indexed_pointer);
              });
    for (size_t index = 1; index < relations.size(); ++index)
        if (relations[index - 1].function == relations[index].function &&
            relations[index - 1].indexed_pointer ==
                relations[index].indexed_pointer)
            fail("LLVM masked pointer-index relation is ambiguous");
    return relations;
}

LLVMValueRef pointer_root_global(LLVMValueRef value, unsigned depth = 0) {
    static constexpr unsigned maximum_pointer_root_depth = 8;
    if (!value || depth > maximum_pointer_root_depth)
        return nullptr;
    if (LLVMIsAGlobalVariable(value))
        return value;
    if (LLVMIsAGetElementPtrInst(value))
        return pointer_root_global(LLVMGetOperand(value, 0), depth + 1);
    if (LLVMIsAConstantExpr(value)) {
        const unsigned opcode = LLVMGetConstOpcode(value);
        if (opcode == 29 || opcode == 41 || opcode == 60)
            return pointer_root_global(LLVMGetOperand(value, 0), depth + 1);
    }
    return nullptr;
}

LLVMValueRef ptrtoint_global(LLVMValueRef value) {
    static constexpr unsigned llvm_ptrtoint_opcode = 39;
    if (LLVMIsAPtrToIntInst(value) ||
        (LLVMIsAConstantExpr(value) &&
         LLVMGetConstOpcode(value) == llvm_ptrtoint_opcode)) {
        if (LLVMGetNumOperands(value) != 1)
            return nullptr;
        return pointer_root_global(LLVMGetOperand(value, 0));
    }
    return nullptr;
}

std::vector<ScalarPointerOffset> discover_scalar_pointer_offsets(
    LLVMModuleRef module) {
    static constexpr unsigned llvm_add_opcode = 8;
    std::vector<ScalarPointerOffset> relations;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block)) {
            for (LLVMValueRef pointer_cast = LLVMGetFirstInstruction(block);
                 pointer_cast;
                 pointer_cast = LLVMGetNextInstruction(pointer_cast)) {
                if (!LLVMIsAIntToPtrInst(pointer_cast) ||
                    LLVMGetNumOperands(pointer_cast) != 1 ||
                    LLVMGetTypeKind(LLVMTypeOf(pointer_cast)) != 12)
                    continue;
                LLVMValueRef address_add = LLVMGetOperand(pointer_cast, 0);
                if (!LLVMIsABinaryOperator(address_add) ||
                    LLVMGetInstructionOpcode(address_add) !=
                        llvm_add_opcode ||
                    LLVMGetNumOperands(address_add) != 2 ||
                    LLVMGetTypeKind(LLVMTypeOf(address_add)) != 8 ||
                    LLVMGetIntTypeWidth(LLVMTypeOf(address_add)) != 64 ||
                    !exact_value_users(address_add, {pointer_cast}))
                    continue;
                std::vector<ScalarPointerOffset> candidates;
                for (unsigned pointer_index = 0; pointer_index < 2;
                     ++pointer_index) {
                    LLVMValueRef pointer_base = ptrtoint_global(
                        LLVMGetOperand(address_add, pointer_index));
                    LLVMValueRef load = LLVMGetOperand(
                        address_add, pointer_index ^ 1U);
                    if (!pointer_base || !LLVMIsALoadInst(load) ||
                        LLVMGetNumOperands(load) != 1 ||
                        LLVMGetTypeKind(LLVMTypeOf(load)) != 8 ||
                        LLVMGetIntTypeWidth(LLVMTypeOf(load)) != 64 ||
                        LLVMGetVolatile(load) || LLVMGetOrdering(load) != 0 ||
                        !exact_value_users(load, {address_add}))
                        continue;
                    LLVMValueRef scalar_source = pointer_root_global(
                        LLVMGetOperand(load, 0));
                    if (!scalar_source || name(scalar_source).empty() ||
                        name(pointer_base).empty())
                        continue;
                    const unsigned load_ordinal =
                        instruction_ordinal(function, load);
                    const unsigned add_ordinal =
                        instruction_ordinal(function, address_add);
                    const unsigned cast_ordinal =
                        instruction_ordinal(function, pointer_cast);
                    if (!(load_ordinal < add_ordinal &&
                          add_ordinal < cast_ordinal))
                        continue;
                    candidates.push_back(
                        {function, load, address_add, pointer_cast,
                         scalar_source, pointer_base, pointer_index});
                }
                if (candidates.size() == 1)
                    relations.push_back(candidates.front());
            }
        }
    }
    std::sort(relations.begin(), relations.end(),
              [](const ScalarPointerOffset &left,
                 const ScalarPointerOffset &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  return instruction_ordinal(left.function, left.load) <
                         instruction_ordinal(right.function, right.load);
              });
    for (size_t index = 1; index < relations.size(); ++index)
        if (relations[index - 1].function == relations[index].function &&
            relations[index - 1].load == relations[index].load)
            fail("LLVM scalar pointer-offset identity is ambiguous");
    return relations;
}

LLVMValueRef branch_using_condition(LLVMValueRef condition) {
  for (LLVMUseRef use = LLVMGetFirstUse(condition); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (LLVMIsABranchInst(user) && LLVMGetNumOperands(user) == 3 &&
        LLVMGetOperand(user, 0) == condition)
      return user;
  }
  return nullptr;
}

LLVMValueRef kmem_cache_field_base(LLVMValueRef load, unsigned *field) {
  if (!LLVMIsALoadInst(load) || LLVMGetNumOperands(load) != 1 ||
      LLVMGetTypeKind(LLVMTypeOf(load)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(load)) != 32 ||
      LLVMGetVolatile(load) != 0 || LLVMGetOrdering(load) != 0)
    return nullptr;
  LLVMValueRef source = LLVMGetOperand(load, 0);
  if (!LLVMIsAGetElementPtrInst(source) || LLVMGetNumOperands(source) != 3)
    return nullptr;
  LLVMTypeRef element = LLVMGetGEPSourceElementType(source);
  const char *element_name = element ? LLVMGetStructName(element) : nullptr;
  if (!element || LLVMGetTypeKind(element) != 10)
    return nullptr;
  if (!element_name)
    return nullptr;
  std::string struct_name(element_name);
  if (struct_name.rfind("struct.", 0) == 0)
    struct_name = struct_name.substr(7);
  if (struct_name != "kmem_cache")
    return nullptr;
  LLVMValueRef zero = LLVMGetOperand(source, 1);
  LLVMValueRef field_constant = LLVMGetOperand(source, 2);
  if (!LLVMIsAConstant(zero) || !LLVMIsAConstant(field_constant) ||
      LLVMConstIntGetZExtValue(zero) != 0)
    return nullptr;
  if (field)
    *field = static_cast<unsigned>(LLVMConstIntGetZExtValue(field_constant));
  return LLVMGetOperand(source, 0);
}

bool value_used_as_memory_offset(LLVMValueRef value) {
  for (LLVMUseRef use = LLVMGetFirstUse(value); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (LLVMIsAGetElementPtrInst(user))
      return true;
    if (!LLVMIsAZExtInst(user))
      continue;
    for (LLVMUseRef zext_use = LLVMGetFirstUse(user); zext_use;
         zext_use = LLVMGetNextUse(zext_use))
      if (LLVMIsAGetElementPtrInst(LLVMGetUser(zext_use)))
        return true;
  }
  return false;
}

std::vector<SlabOffsetGuard> discover_slab_offset_guards(LLVMModuleRef module) {
  std::vector<SlabOffsetGuard> guards;
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
        for (LLVMValueRef icmp = LLVMGetFirstInstruction(block); icmp;
             icmp = LLVMGetNextInstruction(icmp)) {
          if (!LLVMIsAICmpInst(icmp) ||
             LLVMGetICmpPredicate(icmp) != 36 ||
             LLVMGetNumOperands(icmp) != 2 ||
             LLVMGetTypeKind(LLVMTypeOf(icmp)) != 8 ||
             LLVMGetIntTypeWidth(LLVMTypeOf(icmp)) != 1)
           continue;
        LLVMValueRef lhs = LLVMGetOperand(icmp, 0);
        LLVMValueRef rhs = LLVMGetOperand(icmp, 1);
        if (LLVMGetTypeKind(LLVMTypeOf(lhs)) != 8 ||
            LLVMGetIntTypeWidth(LLVMTypeOf(lhs)) != 32 ||
            LLVMGetTypeKind(LLVMTypeOf(rhs)) != 8 ||
            LLVMGetIntTypeWidth(LLVMTypeOf(rhs)) != 32)
          continue;
         unsigned lhs_field = 0;
         unsigned rhs_field = 0;
         LLVMValueRef lhs_base = kmem_cache_field_base(lhs, &lhs_field);
         LLVMValueRef rhs_base = kmem_cache_field_base(rhs, &rhs_field);
         if (!lhs_base || !rhs_base || lhs_base != rhs_base ||
             lhs_field == rhs_field)
           continue;
        LLVMValueRef offset = nullptr;
        if (value_used_as_memory_offset(lhs))
          offset = lhs;
        else if (value_used_as_memory_offset(rhs))
          offset = rhs;
        if (!offset)
          continue;
        const unsigned offset_field =
            (offset == lhs) ? lhs_field : rhs_field;
        const unsigned bound_field =
            (offset == lhs) ? rhs_field : lhs_field;
        LLVMValueRef branch = branch_using_condition(icmp);
        if (!branch)
          continue;
        SlabOffsetGuard guard;
        guard.function = function;
        guard.compare = icmp;
        guard.branch = branch;
        guard.offset = offset;
        guard.offset_field = offset_field;
        guard.bound_field = bound_field;
        guard.branch_ordinal = instruction_ordinal(function, branch);
        guards.push_back(guard);
      }
    }
  }
  std::sort(guards.begin(), guards.end(),
            [](const SlabOffsetGuard &left, const SlabOffsetGuard &right) {
              if (name(left.function) != name(right.function))
                return name(left.function) < name(right.function);
              return left.branch_ordinal < right.branch_ordinal;
            });
  for (size_t index = 1; index < guards.size(); ++index)
    if (guards[index - 1].branch == guards[index].branch)
      fail("LLVM slab offset-guard identity is ambiguous");
  return guards;
}

void materialize_quiescent_retry_chunks(
    LLVMContextRef context,
    const std::vector<QuiescentRetryChunk> &chunks) {
    LLVMTypeRef counter_type = LLVMInt32TypeInContext(context);
    for (const QuiescentRetryChunk &chunk : chunks) {
        if (!chunk.function || !chunk.header || !chunk.initial ||
            !chunk.latch || !chunk.header_instruction || !chunk.retry_gate ||
            !chunk.source_condition_call || !chunk.retry_acquire_call ||
            !chunk.retry_acquire_branch || !chunk.backedge ||
            !chunk.retry_effect_instruction_count ||
            !chunk.retry_effect_block_count ||
            !chunk.retry_acquire_call_count ||
            !chunk.retry_state_store_count ||
            !chunk.latch_state_store_count ||
            !chunk.maximum_loop_retries ||
            chunk.maximum_loop_retries > UINT32_MAX ||
            chunk.retry_successor_index > 1 ||
            chunk.exit_successor_index != (chunk.retry_successor_index ^ 1U) ||
            chunk.retry_acquire_successor_index > 1 ||
            chunk.retry_acquire_failure_successor_index !=
                (chunk.retry_acquire_successor_index ^ 1U))
            fail("eBPFOS quiescent retry chunk identity is incomplete");
        LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
        LLVMPositionBuilderBefore(builder, chunk.header_instruction);
        LLVMValueRef iterations = LLVMBuildPhi(
            builder, counter_type, "ebpfos.quiescent.retry.iterations");
        LLVMPositionBuilderBefore(builder, chunk.backedge);
        LLVMValueRef next = LLVMBuildAdd(
            builder, iterations, LLVMConstInt(counter_type, 1, 0),
            "ebpfos.quiescent.retry.next");
        LLVMValueRef incoming_values[] = {
            LLVMConstInt(counter_type, 0, 0), next};
        LLVMBasicBlockRef incoming_blocks[] = {chunk.initial, chunk.latch};
        LLVMAddIncoming(iterations, incoming_values, incoming_blocks, 2);

        LLVMPositionBuilderBefore(builder, chunk.retry_gate);
        LLVMValueRef source_condition = LLVMGetOperand(chunk.retry_gate, 0);
        LLVMValueRef last_retry = LLVMConstInt(
            counter_type, chunk.maximum_loop_retries - 1, 0);
        LLVMValueRef bounded_condition = nullptr;
        if (chunk.retry_successor_index == 0) {
            LLVMValueRef available = LLVMBuildICmp(
                builder, 36, iterations, last_retry,
                "ebpfos.quiescent.retry.available");
            bounded_condition = LLVMBuildAnd(
                builder, source_condition, available,
                "ebpfos.quiescent.retry.condition");
        } else {
            LLVMValueRef exhausted = LLVMBuildICmp(
                builder, 35, iterations, last_retry,
                "ebpfos.quiescent.retry.exhausted");
            bounded_condition = LLVMBuildOr(
                builder, source_condition, exhausted,
                "ebpfos.quiescent.retry.condition");
        }
        LLVMSetOperand(chunk.retry_gate, 0, bounded_condition);
        LLVMDisposeBuilder(builder);
    }
}

bool pointer_derived_from(LLVMValueRef value, LLVMValueRef root,
                          std::vector<LLVMValueRef> &seen) {
    if (value == root)
        return true;
    if (std::find(seen.begin(), seen.end(), value) != seen.end())
        return false;
    seen.push_back(value);
    if (LLVMIsAGetElementPtrInst(value))
        return pointer_derived_from(LLVMGetOperand(value, 0), root, seen);
    if (LLVMIsAPHINode(value)) {
        for (unsigned index = 0; index < LLVMCountIncoming(value); ++index)
            if (pointer_derived_from(LLVMGetIncomingValue(value, index), root,
                                     seen))
                return true;
    }
    if (LLVMIsASelectInst(value)) {
        for (unsigned index = 1; index < 3; ++index)
            if (pointer_derived_from(LLVMGetOperand(value, index), root, seen))
                return true;
    }
    return false;
}

bool read_only_pointer_projection(LLVMValueRef function,
                                  unsigned tracked_parameter_index,
                                  unsigned &source_instruction_count) {
    if (!LLVMGetFirstBasicBlock(function) ||
        tracked_parameter_index >= LLVMCountParams(function))
        return false;
    LLVMValueRef parameter = LLVMGetParam(function, tracked_parameter_index);
    unsigned instructions = 0;
    unsigned loads = 0;
    unsigned parameter_geps = 0;
    unsigned returns = 0;
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
        for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
             instruction; instruction = LLVMGetNextInstruction(instruction)) {
            if (debug_intrinsic_call(instruction))
                continue;
            ++instructions;
            if (LLVMIsALoadInst(instruction)) {
                ++loads;
                continue;
            }
            if (LLVMIsAGetElementPtrInst(instruction)) {
                std::vector<LLVMValueRef> seen;
                if (pointer_derived_from(instruction, parameter, seen))
                    ++parameter_geps;
                continue;
            }
            if (LLVMIsAICmpInst(instruction) ||
                LLVMIsABranchInst(instruction) ||
                LLVMIsAPHINode(instruction) ||
                LLVMIsASelectInst(instruction))
                continue;
            if (LLVMIsAReturnInst(instruction)) {
                if (LLVMGetNumOperands(instruction) != 1 ||
                    LLVMTypeOf(LLVMGetOperand(instruction, 0)) !=
                        LLVMTypeOf(parameter))
                    return false;
                ++returns;
                continue;
            }
            return false;
        }
    }
    source_instruction_count = instructions;
    return instructions > 0 &&
           instructions <=
               identity_bound_pointer_projection_instruction_budget &&
           loads > 0 && parameter_geps > 0 && returns > 0;
}

std::vector<CallDepthReduction> inline_identity_bound_pointer_projections(
    LLVMContextRef context, const MutableObjectPropagation &propagation) {
    if (!propagation.loop_progress_consumer ||
        LLVMCountParams(propagation.loop_progress_consumer) != 1)
        fail("eBPFOS mutable propagation call-depth root is invalid");
    std::vector<std::pair<LLVMValueRef, unsigned>> pending{
        {propagation.loop_progress_consumer, 0}};
    std::vector<std::pair<LLVMValueRef, unsigned>> seen;
    std::vector<CallDepthReduction> reductions;
    for (size_t pending_index = 0; pending_index < pending.size();
         ++pending_index) {
        const auto current = pending[pending_index];
        if (std::find(seen.begin(), seen.end(), current) != seen.end())
            continue;
        seen.push_back(current);
        LLVMValueRef function = current.first;
        LLVMValueRef parameter = LLVMGetParam(function, current.second);
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block)) {
            for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
                 call = LLVMGetNextInstruction(call)) {
                if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
                    continue;
                LLVMValueRef callee = LLVMGetCalledValue(call);
                if (!callee || !LLVMIsAFunction(callee) ||
                    !LLVMGetFirstBasicBlock(callee))
                    continue;
                const unsigned parameters = LLVMCountParams(callee);
                for (unsigned parameter_index = 0;
                     parameter_index < parameters; ++parameter_index) {
                    if (parameter_index >=
                            static_cast<unsigned>(LLVMGetNumOperands(call)) ||
                        LLVMGetOperand(call, parameter_index) != parameter)
                        continue;
                    unsigned source_instruction_count = 0;
                    if (read_only_pointer_projection(
                            callee, parameter_index,
                            source_instruction_count)) {
                        reductions.push_back(
                            {function, callee, call, parameter_index,
                             instruction_ordinal(function, call),
                             source_instruction_count});
                    } else {
                        pending.push_back({callee, parameter_index});
                    }
                }
            }
        }
    }
    if (reductions.empty())
        fail("eBPFOS identity-bound pointer projection is absent");
    std::sort(reductions.begin(), reductions.end(),
              [](const CallDepthReduction &left,
                 const CallDepthReduction &right) {
                  if (name(left.caller) != name(right.caller))
                      return name(left.caller) < name(right.caller);
                  if (left.call_instruction_ordinal !=
                      right.call_instruction_ordinal)
                      return left.call_instruction_ordinal <
                             right.call_instruction_ordinal;
                  return name(left.callee) < name(right.callee);
              });
    for (size_t index = 1; index < reductions.size(); ++index)
        if (reductions[index - 1].call == reductions[index].call)
            fail("eBPFOS identity-bound pointer projection is ambiguous");
    static constexpr char alwaysinline_name[] = "alwaysinline";
    const unsigned alwaysinline_kind = LLVMGetEnumAttributeKindForName(
        alwaysinline_name, sizeof(alwaysinline_name) - 1);
    if (!alwaysinline_kind)
        fail("LLVM alwaysinline attribute is unavailable");
    static constexpr char noinline_name[] = "noinline";
    const unsigned noinline_kind = LLVMGetEnumAttributeKindForName(
        noinline_name, sizeof(noinline_name) - 1);
    for (const CallDepthReduction &reduction : reductions) {
        if (noinline_kind)
            LLVMRemoveEnumAttributeAtIndex(reduction.callee, ~0U,
                                           noinline_kind);
        LLVMAddCallSiteAttribute(
            reduction.call, ~0U,
            LLVMCreateEnumAttribute(context, alwaysinline_kind, 0));
    }
    return reductions;
}

bool analyze_read_only_pointer_return(
    LLVMModuleRef module, LLVMValueRef caller, LLVMValueRef callee,
    LLVMValueRef call, ReadOnlyPointerReturn &relation) {
  const std::regex object_pattern(
      "getelementptr[^\\n]*%(struct\\.[A-Za-z0-9$._-]+)");
  std::vector<LLVMValueRef> pending{call};
  std::vector<LLVMValueRef> seen;
  LLVMTypeRef object_type = nullptr;
  std::string object_type_name;
  unsigned loads = 0;
  unsigned null_comparisons = 0;
  std::vector<LLVMValueRef> direct_users;
  for (size_t index = 0; index < pending.size(); ++index) {
    LLVMValueRef value = pending[index];
    if (std::find(seen.begin(), seen.end(), value) != seen.end())
      continue;
    seen.push_back(value);
    for (LLVMUseRef use = LLVMGetFirstUse(value); use;
         use = LLVMGetNextUse(use)) {
      LLVMValueRef user = LLVMGetUser(use);
      if (debug_intrinsic_call(user))
        continue;
      if (value == call &&
          std::find(direct_users.begin(), direct_users.end(), user) ==
              direct_users.end())
        direct_users.push_back(user);
      if (LLVMIsAGetElementPtrInst(user) &&
          LLVMGetOperand(user, 0) == value) {
        if (value == call) {
          std::smatch object_match;
          const std::string user_ir = printed(user);
          if (!std::regex_search(user_ir, object_match, object_pattern))
            return false;
          LLVMTypeRef candidate_type = LLVMGetGEPSourceElementType(user);
          const std::string candidate_name = object_match[1].str();
          if ((object_type && object_type != candidate_type) ||
              (!object_type_name.empty() &&
               object_type_name != candidate_name))
            return false;
          object_type = candidate_type;
          object_type_name = candidate_name;
        }
        pending.push_back(user);
        continue;
      }
      if (LLVMIsALoadInst(user) && LLVMGetOperand(user, 0) == value) {
        ++loads;
        continue;
      }
      if (LLVMIsAICmpInst(user) && value == call &&
          LLVMGetNumOperands(user) == 2 &&
          ((LLVMGetOperand(user, 0) == value &&
            LLVMIsNull(LLVMGetOperand(user, 1))) ||
           (LLVMGetOperand(user, 1) == value &&
            LLVMIsNull(LLVMGetOperand(user, 0))))) {
        ++null_comparisons;
        continue;
      }
      return false;
    }
  }
  if (!object_type || object_type_name.rfind("struct.", 0) != 0 ||
      !loads || direct_users.empty())
    return false;
  relation.caller = caller;
  relation.callee = callee;
  relation.call = call;
  relation.object_type = object_type;
  relation.object_type_name = object_type_name;
  relation.object_name = object_type_name.substr(7);
  relation.object_span = LLVMABISizeOfType(
      LLVMGetModuleDataLayout(module), object_type);
  relation.call_instruction_ordinal = instruction_ordinal(caller, call);
  relation.load_use_count = loads;
  relation.null_comparison_count = null_comparisons;
  relation.direct_users = std::move(direct_users);
  return relation.object_span >= 8 && relation.call_instruction_ordinal > 0;
}

std::vector<ReadOnlyPointerReturn> discover_read_only_pointer_returns(
    LLVMModuleRef module,
    const std::vector<CallDepthReduction> &call_depth_reductions) {
  std::vector<std::pair<LLVMValueRef, unsigned>> projections;
  for (const CallDepthReduction &reduction : call_depth_reductions) {
    const std::pair<LLVMValueRef, unsigned> projection{
        reduction.callee, reduction.tracked_parameter_index};
    if (std::find(projections.begin(), projections.end(), projection) ==
        projections.end())
      projections.push_back(projection);
  }
  std::vector<ReadOnlyPointerReturn> relations;
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
          continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        if (!callee || !LLVMIsAFunction(callee))
          continue;
        const auto projection = std::find_if(
            projections.begin(), projections.end(),
            [callee](const std::pair<LLVMValueRef, unsigned> &candidate) {
              return candidate.first == callee;
            });
        if (projection == projections.end())
          continue;
        if (std::count_if(
                projections.begin(), projections.end(),
                [callee](const std::pair<LLVMValueRef, unsigned> &candidate) {
                  return candidate.first == callee;
                }) != 1)
          fail("eBPFOS read-only pointer-return parameter is ambiguous");
        ReadOnlyPointerReturn relation;
        if (analyze_read_only_pointer_return(
                module, caller, callee, call, relation))
          relations.push_back(std::move(relation));
      }
    }
  }
  if (relations.empty())
    fail("eBPFOS identity-bound read-only pointer return is absent");
  std::sort(relations.begin(), relations.end(),
            [](const ReadOnlyPointerReturn &left,
               const ReadOnlyPointerReturn &right) {
              if (name(left.caller) != name(right.caller))
                return name(left.caller) < name(right.caller);
              if (left.call_instruction_ordinal !=
                  right.call_instruction_ordinal)
                return left.call_instruction_ordinal <
                       right.call_instruction_ordinal;
              return name(left.callee) < name(right.callee);
            });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].call == relations[index].call)
      fail("eBPFOS identity-bound read-only pointer return is ambiguous");
  return relations;
}

void materialize_read_only_pointer_returns(
    LLVMContextRef context, LLVMModuleRef module, LLVMTypeRef pointer_type,
    uint32_t kfunc_btf_id, const std::string &btf_dump,
    std::vector<ReadOnlyPointerReturn> &relations) {
  LLVMTypeRef parameters[] = {pointer_type, LLVMInt32TypeInContext(context)};
  LLVMTypeRef cast_type = LLVMFunctionType(pointer_type, parameters, 2, 0);
  for (ReadOnlyPointerReturn &relation : relations) {
    relation.object_btf_id = unique_btf_id(
        btf_dump, "STRUCT", relation.object_name);
    relation.relocation_symbol =
        "__ebpfos_bpf_rdonly_cast_return_" + name(relation.caller) + "_" +
        std::to_string(relation.call_instruction_ordinal) + "_" +
        relation.object_name;
    std::replace_if(relation.relocation_symbol.begin(),
                    relation.relocation_symbol.end(),
                    [](unsigned char value) {
                      return !(value == '_' ||
                               (value >= 'a' && value <= 'z') ||
                               (value >= 'A' && value <= 'Z') ||
                               (value >= '0' && value <= '9'));
                    }, '_');
    if (LLVMGetNamedFunction(module, relation.relocation_symbol.c_str()))
      fail("LLVM read-only pointer-return relocation identity is ambiguous");
    LLVMValueRef cast_function = LLVMAddFunction(
        module, relation.relocation_symbol.c_str(), cast_type);
    LLVMSetSection(cast_function, ".ksyms");
    LLVMValueRef next = LLVMGetNextInstruction(relation.call);
    if (!next)
      fail("LLVM read-only pointer-return insertion point is absent");
    LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
    LLVMPositionBuilderBefore(builder, next);
    LLVMValueRef arguments[] = {
        relation.call,
        LLVMConstInt(LLVMInt32TypeInContext(context),
                     relation.object_btf_id, 0)};
    LLVMValueRef cast = LLVMBuildCall2(
        builder, cast_type, cast_function, arguments, 2,
        "ebpfos.readonly.return");
    unsigned replacements = 0;
    for (LLVMValueRef user : relation.direct_users) {
      for (unsigned operand = 0;
           operand < static_cast<unsigned>(LLVMGetNumOperands(user));
           ++operand) {
        if (LLVMGetOperand(user, operand) != relation.call)
          continue;
        LLVMSetOperand(user, operand, cast);
        ++replacements;
      }
    }
    LLVMDisposeBuilder(builder);
    if (!replacements)
      fail("LLVM read-only pointer-return identity was not consumed");
  }
}

bool stack_local_self_reference_initializer(
    LLVMValueRef callee,
    unsigned &source_instruction_count,
    unsigned &koperation_call_count,
    unsigned &self_reference_store_count) {
  if (!LLVMGetFirstBasicBlock(callee) ||
      LLVMGetNextBasicBlock(LLVMGetFirstBasicBlock(callee)) ||
      !LLVMCountParams(callee))
    return false;
  LLVMValueRef parameter = LLVMGetParam(callee, 0);
  unsigned instructions = 0;
  unsigned stores = 0;
  unsigned koperations = 0;
  unsigned self_references = 0;
  for (LLVMValueRef instruction =
           LLVMGetFirstInstruction(LLVMGetFirstBasicBlock(callee));
       instruction; instruction = LLVMGetNextInstruction(instruction)) {
    if (debug_intrinsic_call(instruction))
      continue;
    ++instructions;
    if (instructions > stack_local_initializer_instruction_budget)
      return false;
    if (LLVMIsAGetElementPtrInst(instruction)) {
      std::vector<LLVMValueRef> seen;
      if (!pointer_derived_from(instruction, parameter, seen))
        return false;
      continue;
    }
    if (LLVMIsAStoreInst(instruction)) {
      std::vector<LLVMValueRef> address_seen;
      if (!pointer_derived_from(
              LLVMGetOperand(instruction, 1), parameter, address_seen))
        return false;
      ++stores;
      std::vector<LLVMValueRef> value_seen;
      if (pointer_derived_from(
              LLVMGetOperand(instruction, 0), parameter, value_seen))
        ++self_references;
      continue;
    }
    if (LLVMIsACallInst(instruction)) {
      LLVMValueRef target = LLVMGetCalledValue(instruction);
      if (!target || !LLVMIsAFunction(target) ||
          name(target).rfind("__ebpfos_koperation_", 0) != 0)
        return false;
      ++koperations;
      continue;
    }
    if (LLVMIsAIntToPtrInst(instruction))
      continue;
    if (LLVMIsAReturnInst(instruction)) {
      if (LLVMGetNumOperands(instruction) != 0)
        return false;
      continue;
    }
    return false;
  }
  source_instruction_count = instructions;
  koperation_call_count = koperations;
  self_reference_store_count = self_references;
  return instructions > 0 && stores > 0 && self_references > 0;
}

std::vector<StackLocalInitializer> inline_stack_local_initializers(
    LLVMContextRef context, LLVMModuleRef module) {
  std::vector<StackLocalInitializer> relations;
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call) ||
            LLVMGetNumOperands(call) < 1)
          continue;
        LLVMValueRef alloca = LLVMGetOperand(call, 0);
        LLVMValueRef callee = LLVMGetCalledValue(call);
        if (!LLVMIsAAllocaInst(alloca) || !callee ||
            !LLVMIsAFunction(callee))
          continue;
        unsigned source_instructions = 0;
        unsigned koperation_calls = 0;
        unsigned self_reference_stores = 0;
        if (!stack_local_self_reference_initializer(
                callee, source_instructions, koperation_calls,
                self_reference_stores))
          continue;
        const uint64_t object_span = LLVMABISizeOfType(
            LLVMGetModuleDataLayout(module), LLVMGetAllocatedType(alloca));
        if (object_span < 8 || object_span > 512)
          continue;
        StackLocalInitializer relation;
        relation.caller = caller;
        relation.callee = callee;
        relation.call = call;
        relation.alloca_object_span = object_span;
        relation.call_instruction_ordinal = instruction_ordinal(caller, call);
        relation.koperation_call_count = koperation_calls;
        relation.self_reference_store_count = self_reference_stores;
        relation.source_instruction_count = source_instructions;
        if (!relation.call_instruction_ordinal)
          fail("eBPFOS stack-local initializer call identity is absent");
        relations.push_back(std::move(relation));
      }
    }
  }
  if (relations.empty())
    fail("eBPFOS stack-local self-reference initializer is absent");
  std::sort(relations.begin(), relations.end(),
            [](const StackLocalInitializer &left,
               const StackLocalInitializer &right) {
              if (name(left.caller) != name(right.caller))
                return name(left.caller) < name(right.caller);
              if (left.call_instruction_ordinal !=
                  right.call_instruction_ordinal)
                return left.call_instruction_ordinal <
                       right.call_instruction_ordinal;
              return name(left.callee) < name(right.callee);
            });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].call == relations[index].call)
      fail("eBPFOS stack-local initializer identity is ambiguous");
  static constexpr char alwaysinline_name[] = "alwaysinline";
  const unsigned alwaysinline_kind = LLVMGetEnumAttributeKindForName(
      alwaysinline_name, sizeof(alwaysinline_name) - 1);
  if (!alwaysinline_kind)
    fail("LLVM alwaysinline attribute is unavailable");
  static constexpr char noinline_name[] = "noinline";
  const unsigned noinline_kind = LLVMGetEnumAttributeKindForName(
      noinline_name, sizeof(noinline_name) - 1);
  for (const StackLocalInitializer &relation : relations) {
    if (noinline_kind)
      LLVMRemoveEnumAttributeAtIndex(
          relation.callee, ~0U, noinline_kind);
    LLVMAddCallSiteAttribute(
        relation.call, ~0U,
        LLVMCreateEnumAttribute(context, alwaysinline_kind, 0));
  }
  return relations;
}

bool checked_stack_local_offset_add(uint64_t left, uint64_t right,
                                    uint64_t &result) {
  if (right > UINT64_MAX - left)
    return false;
  result = left + right;
  return true;
}

bool checked_stack_local_offset_scale(uint64_t index, uint64_t stride,
                                      uint64_t &result) {
  if (index && stride > UINT64_MAX / index)
    return false;
  result = index * stride;
  return true;
}

bool constant_gep_byte_offset(LLVMModuleRef module, LLVMValueRef gep,
                              uint64_t &offset) {
  if (!LLVMIsAGetElementPtrInst(gep) || LLVMGetNumOperands(gep) < 2)
    return false;
  LLVMTargetDataRef layout = LLVMGetModuleDataLayout(module);
  LLVMTypeRef indexed_type = LLVMGetGEPSourceElementType(gep);
  uint64_t result = 0;
  for (unsigned operand_index = 1;
       operand_index < static_cast<unsigned>(LLVMGetNumOperands(gep));
       ++operand_index) {
    LLVMValueRef index_value = LLVMGetOperand(gep, operand_index);
    if (!LLVMIsAConstantInt(index_value))
      return false;
    const int64_t signed_index = LLVMConstIntGetSExtValue(index_value);
    if (signed_index < 0)
      return false;
    const uint64_t index = static_cast<uint64_t>(signed_index);
    uint64_t displacement = 0;
    if (operand_index == 1) {
      if (!checked_stack_local_offset_scale(
              index, LLVMABISizeOfType(layout, indexed_type),
              displacement))
        return false;
    } else if (LLVMGetTypeKind(indexed_type) == 10) {
      const unsigned elements = LLVMCountStructElementTypes(indexed_type);
      if (index >= elements)
        return false;
      displacement = LLVMOffsetOfElement(
          layout, indexed_type, static_cast<unsigned>(index));
      indexed_type = LLVMStructGetTypeAtIndex(
          indexed_type, static_cast<unsigned>(index));
    } else if (LLVMGetTypeKind(indexed_type) == 11) {
      const uint64_t elements = LLVMGetArrayLength2(indexed_type);
      if (index >= elements)
        return false;
      indexed_type = LLVMGetElementType(indexed_type);
      if (!checked_stack_local_offset_scale(
              index, LLVMABISizeOfType(layout, indexed_type),
              displacement))
        return false;
    } else {
      return false;
    }
    if (!checked_stack_local_offset_add(result, displacement, result))
      return false;
  }
  offset = result;
  return true;
}

bool constant_alloca_slice(LLVMModuleRef module, LLVMValueRef value,
                           LLVMValueRef &alloca, uint64_t &offset,
                           std::vector<LLVMValueRef> &seen) {
  if (std::find(seen.begin(), seen.end(), value) != seen.end())
    return false;
  seen.push_back(value);
  if (LLVMIsAAllocaInst(value)) {
    if (LLVMGetNumOperands(value) != 1 ||
        !LLVMIsAConstantInt(LLVMGetOperand(value, 0)) ||
        LLVMConstIntGetSExtValue(LLVMGetOperand(value, 0)) != 1)
      return false;
    alloca = value;
    offset = 0;
    return true;
  }
  if (!LLVMIsAGetElementPtrInst(value))
    return false;
  LLVMValueRef base_alloca = nullptr;
  uint64_t base_offset = 0;
  if (!constant_alloca_slice(
          module, LLVMGetOperand(value, 0), base_alloca, base_offset, seen))
    return false;
  uint64_t gep_offset = 0;
  if (!constant_gep_byte_offset(module, value, gep_offset) ||
      !checked_stack_local_offset_add(base_offset, gep_offset, offset))
    return false;
  alloca = base_alloca;
  return true;
}

unsigned alloca_slice_alignment(LLVMModuleRef module, LLVMValueRef alloca,
                                uint64_t offset) {
  unsigned alignment = LLVMGetAlignment(alloca);
  if (!alignment)
    alignment = LLVMABIAlignmentOfType(
        LLVMGetModuleDataLayout(module), LLVMGetAllocatedType(alloca));
  if (offset) {
    uint64_t offset_alignment = offset & (~offset + 1);
    while (offset_alignment > UINT32_MAX)
      offset_alignment >>= 1;
    alignment = std::min<unsigned>(
        alignment, static_cast<unsigned>(offset_alignment));
  }
  return alignment;
}

bool canonical_component_memset_signature(LLVMValueRef callee,
                                          LLVMValueRef call) {
  LLVMTypeRef function_type = LLVMGlobalGetValueType(callee);
  if (!function_type || LLVMGetTypeKind(function_type) != 9 ||
      LLVMIsFunctionVarArg(function_type) ||
      LLVMGetTypeKind(LLVMGetReturnType(function_type)) != 0 ||
      LLVMCountParamTypes(function_type) != 4 ||
      LLVMGetFunctionCallConv(callee) != 0 ||
      LLVMGetInstructionCallConv(call) != 0 ||
      LLVMGetTypeKind(LLVMTypeOf(call)) != 0 || LLVMGetFirstUse(call))
    return false;
  LLVMTypeRef parameters[4] = {};
  LLVMGetParamTypes(function_type, parameters);
  return LLVMGetTypeKind(parameters[0]) == 12 &&
         LLVMGetTypeKind(parameters[1]) == 8 &&
         LLVMGetIntTypeWidth(parameters[1]) == 8 &&
         LLVMGetTypeKind(parameters[2]) == 8 &&
         LLVMGetIntTypeWidth(parameters[2]) == 64 &&
         LLVMGetTypeKind(parameters[3]) == 8 &&
         LLVMGetIntTypeWidth(parameters[3]) == 1;
}

bool analyze_exact_stack_local_fill(LLVMModuleRef module,
                                    LLVMValueRef caller,
                                    LLVMValueRef call,
                                    StackLocalFill &relation) {
  static constexpr char memset_name[] =
      "__ebpfos_component_llvm_memset_p0_i64";
  LLVMValueRef callee = LLVMGetCalledValue(call);
  if (!callee || !LLVMIsAFunction(callee) || name(callee) != memset_name ||
      !canonical_component_memset_signature(callee, call) ||
      LLVMCountParams(callee) != 4 || LLVMGetNumArgOperands(call) != 4)
    return false;
  LLVMValueRef destination = LLVMGetArgOperand(call, 0);
  LLVMValueRef value = LLVMGetArgOperand(call, 1);
  LLVMValueRef length = LLVMGetArgOperand(call, 2);
  LLVMValueRef is_volatile = LLVMGetArgOperand(call, 3);
  if (!LLVMIsAConstantInt(value) || !LLVMIsAConstantInt(length) ||
      !LLVMIsAConstantInt(is_volatile) ||
      LLVMGetTypeKind(LLVMTypeOf(destination)) != 12 ||
      LLVMGetTypeKind(LLVMTypeOf(value)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(value)) != 8 ||
      LLVMGetTypeKind(LLVMTypeOf(length)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(length)) != 64 ||
      LLVMGetTypeKind(LLVMTypeOf(is_volatile)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(is_volatile)) != 1 ||
      LLVMConstIntGetZExtValue(is_volatile) != 0)
    return false;
  const uint64_t fill_length = LLVMConstIntGetZExtValue(length);
  if (!fill_length || fill_length > maximum_stack_local_fill_span ||
      fill_length % stack_local_fill_store_width)
    return false;
  LLVMValueRef alloca = nullptr;
  uint64_t slice_offset = 0;
  std::vector<LLVMValueRef> seen;
  if (!constant_alloca_slice(
          module, destination, alloca, slice_offset, seen))
    return false;
  const uint64_t object_span = LLVMABISizeOfType(
      LLVMGetModuleDataLayout(module), LLVMGetAllocatedType(alloca));
  if (object_span < stack_local_fill_store_width ||
      object_span > maximum_stack_local_fill_span ||
      slice_offset > object_span ||
      (!slice_offset && fill_length == object_span) ||
      fill_length > object_span - slice_offset)
    return false;
  const unsigned alignment =
      alloca_slice_alignment(module, alloca, slice_offset);
  if (alignment < stack_local_fill_store_width)
    return false;
  relation.caller = caller;
  relation.callee = callee;
  relation.call = call;
  relation.alloca = alloca;
  relation.alloca_object_span = object_span;
  relation.slice_offset = slice_offset;
  relation.slice_length = fill_length;
  relation.fill_value = LLVMConstIntGetZExtValue(value);
  relation.slice_alignment = alignment;
  relation.store_count =
      static_cast<unsigned>(fill_length / stack_local_fill_store_width);
  relation.call_instruction_ordinal = instruction_ordinal(caller, call);
  return relation.call_instruction_ordinal > 0 && relation.store_count > 0;
}

std::vector<StackLocalFill> lower_exact_stack_local_fills(
    LLVMContextRef context, LLVMModuleRef module) {
  std::vector<StackLocalFill> relations;
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
          continue;
        StackLocalFill relation;
        if (analyze_exact_stack_local_fill(
                module, caller, call, relation))
          relations.push_back(std::move(relation));
      }
    }
  }
  if (relations.empty())
    fail("eBPFOS exact stack-local subobject fill is absent");
  std::sort(relations.begin(), relations.end(),
            [](const StackLocalFill &left, const StackLocalFill &right) {
              if (name(left.caller) != name(right.caller))
                return name(left.caller) < name(right.caller);
              if (left.call_instruction_ordinal !=
                  right.call_instruction_ordinal)
                return left.call_instruction_ordinal <
                       right.call_instruction_ordinal;
              return name(left.callee) < name(right.callee);
            });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].call == relations[index].call)
      fail("eBPFOS exact stack-local subobject fill identity is ambiguous");
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMTypeRef i64_type = LLVMInt64TypeInContext(context);
  LLVMTypeRef i8_type = LLVMInt8TypeInContext(context);
  const uint64_t repeated_value = 0x0101010101010101ULL;
  for (const StackLocalFill &relation : relations) {
    LLVMPositionBuilderBefore(builder, relation.call);
    for (unsigned index = 0; index < relation.store_count; ++index) {
      const uint64_t offset = relation.slice_offset +
          static_cast<uint64_t>(index) * stack_local_fill_store_width;
      LLVMValueRef indices[] = {LLVMConstInt(i64_type, offset, 0)};
      LLVMValueRef address = LLVMBuildGEP2(
          builder, i8_type, relation.alloca, indices, 1,
          "ebpfos.stack.fill.address");
      LLVMValueRef store = LLVMBuildStore(
          builder,
          LLVMConstInt(i64_type,
                       relation.fill_value * repeated_value, 0),
          address);
      LLVMSetAlignment(store, stack_local_fill_store_width);
      LLVMSetVolatile(store, 1);
    }
    LLVMInstructionEraseFromParent(relation.call);
  }
  LLVMDisposeBuilder(builder);
  return relations;
}

std::vector<LLVMValueRef> value_users(LLVMValueRef value) {
  std::vector<LLVMValueRef> users;
  for (LLVMUseRef use = LLVMGetFirstUse(value); use;
       use = LLVMGetNextUse(use))
    users.push_back(LLVMGetUser(use));
  return users;
}

bool exact_value_users(LLVMValueRef value,
                       std::vector<LLVMValueRef> expected) {
  std::vector<LLVMValueRef> users = value_users(value);
  if (users.size() != expected.size())
    return false;
  for (LLVMValueRef user : users) {
    auto match = std::find(expected.begin(), expected.end(), user);
    if (match == expected.end())
      return false;
    expected.erase(match);
  }
  return expected.empty();
}

LLVMValueRef next_semantic_instruction(LLVMValueRef instruction) {
  LLVMValueRef next = LLVMGetNextInstruction(instruction);
  while (next && debug_intrinsic_call(next))
    next = LLVMGetNextInstruction(next);
  return next;
}

bool exact_i64_constant(LLVMValueRef value, uint64_t expected) {
  return LLVMIsAConstantInt(value) &&
         LLVMGetTypeKind(LLVMTypeOf(value)) == 8 &&
         LLVMGetIntTypeWidth(LLVMTypeOf(value)) == 64 &&
         LLVMConstIntGetZExtValue(value) == expected;
}

bool canonical_strlen_signature(LLVMValueRef callee, LLVMValueRef call) {
  LLVMTypeRef function_type = LLVMGlobalGetValueType(callee);
  if (!function_type || LLVMGetTypeKind(function_type) != 9 ||
      LLVMIsFunctionVarArg(function_type) ||
      LLVMGetTypeKind(LLVMGetReturnType(function_type)) != 8 ||
      LLVMGetIntTypeWidth(LLVMGetReturnType(function_type)) != 64 ||
      LLVMCountParamTypes(function_type) != 1 ||
      LLVMGetFunctionCallConv(callee) != 0 ||
      LLVMGetInstructionCallConv(call) != 0 ||
      LLVMGetTypeKind(LLVMTypeOf(call)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(call)) != 64 ||
      LLVMCountParams(callee) != 1 || LLVMGetNumArgOperands(call) != 1)
    return false;
  LLVMTypeRef parameter = nullptr;
  LLVMGetParamTypes(function_type, &parameter);
  return LLVMGetTypeKind(parameter) == 12 &&
         LLVMGetTypeKind(LLVMTypeOf(LLVMGetArgOperand(call, 0))) == 12;
}

bool canonical_component_memcpy_signature(LLVMValueRef callee,
                                          LLVMValueRef call) {
  LLVMTypeRef function_type = LLVMGlobalGetValueType(callee);
  if (!function_type || LLVMGetTypeKind(function_type) != 9 ||
      LLVMIsFunctionVarArg(function_type) ||
      LLVMGetTypeKind(LLVMGetReturnType(function_type)) != 0 ||
      LLVMCountParamTypes(function_type) != 4 ||
      LLVMGetFunctionCallConv(callee) != 0 ||
      LLVMGetInstructionCallConv(call) != 0 ||
      LLVMGetTypeKind(LLVMTypeOf(call)) != 0 || LLVMGetFirstUse(call) ||
      LLVMCountParams(callee) != 4 || LLVMGetNumArgOperands(call) != 4)
    return false;
  LLVMTypeRef parameters[4] = {};
  LLVMGetParamTypes(function_type, parameters);
  return LLVMGetTypeKind(parameters[0]) == 12 &&
         LLVMGetTypeKind(parameters[1]) == 12 &&
         LLVMGetTypeKind(parameters[2]) == 8 &&
         LLVMGetIntTypeWidth(parameters[2]) == 64 &&
         LLVMGetTypeKind(parameters[3]) == 8 &&
         LLVMGetIntTypeWidth(parameters[3]) == 1;
}

unsigned callsite_argument_alignment(LLVMValueRef call,
                                     unsigned argument_index) {
  static constexpr char alignment_name[] = "align";
  const unsigned alignment_kind = LLVMGetEnumAttributeKindForName(
      alignment_name, sizeof(alignment_name) - 1);
  if (!alignment_kind)
    return 0;
  LLVMAttributeRef attribute = LLVMGetCallSiteEnumAttribute(
      call, argument_index + 1, alignment_kind);
  if (!attribute)
    return 0;
  const uint64_t alignment = LLVMGetEnumAttributeValue(attribute);
  if (!alignment || alignment > UINT32_MAX ||
      (alignment & (alignment - 1)))
    return 0;
  return static_cast<unsigned>(alignment);
}

uint64_t callsite_argument_dereferenceable_bytes(
    LLVMValueRef call, unsigned argument_index) {
  static constexpr char dereferenceable_name[] = "dereferenceable";
  const unsigned dereferenceable_kind = LLVMGetEnumAttributeKindForName(
      dereferenceable_name, sizeof(dereferenceable_name) - 1);
  if (!dereferenceable_kind)
    return 0;
  LLVMAttributeRef attribute = LLVMGetCallSiteEnumAttribute(
      call, argument_index + 1, dereferenceable_kind);
  return attribute ? LLVMGetEnumAttributeValue(attribute) : 0;
}

// Restore the source memory-copy operation without guessing pointee layouts.
void restore_exact_memcpy(LLVMModuleRef module, LLVMValueRef call) {
  const char intrinsic_name[] = "llvm.memcpy";
  const unsigned intrinsic_id = LLVMLookupIntrinsicID(
      intrinsic_name, sizeof(intrinsic_name) - 1);
  if (!intrinsic_id) fail("upstream LLVM memcpy intrinsic is unavailable");
  LLVMTypeRef types[] = {LLVMTypeOf(LLVMGetArgOperand(call, 0)),
                        LLVMTypeOf(LLVMGetArgOperand(call, 1)),
                        LLVMTypeOf(LLVMGetArgOperand(call, 2))};
  LLVMValueRef intrinsic = LLVMGetIntrinsicDeclaration(module, intrinsic_id, types, 3);
  if (!intrinsic || LLVMGlobalGetValueType(intrinsic) !=
                        LLVMGlobalGetValueType(LLVMGetCalledValue(call)))
    fail("upstream LLVM memcpy signature differs from source copy");
  // Retargeting preserves source operands, attributes, metadata and volatility.
  LLVMSetOperand(call, LLVMGetNumOperands(call) - 1, intrinsic);
}

bool analyze_exact_stack_local_copy(LLVMModuleRef module,
                                    LLVMValueRef caller,
                                    LLVMValueRef call,
                                    StackLocalCopy &relation) {
  static constexpr char memcpy_name[] =
      "__ebpfos_component_llvm_memcpy_p0_p0_i64";
  LLVMValueRef callee = LLVMGetCalledValue(call);
  if (!callee || !LLVMIsAFunction(callee) || name(callee) != memcpy_name ||
      !canonical_component_memcpy_signature(callee, call))
    return false;
  LLVMValueRef destination = LLVMGetArgOperand(call, 0);
  LLVMValueRef source = LLVMGetArgOperand(call, 1);
  LLVMValueRef length = LLVMGetArgOperand(call, 2);
  LLVMValueRef is_volatile = LLVMGetArgOperand(call, 3);
  if (!LLVMIsAConstantInt(length) || !LLVMIsAConstantInt(is_volatile) ||
      LLVMGetTypeKind(LLVMTypeOf(destination)) != 12 ||
      LLVMGetTypeKind(LLVMTypeOf(source)) != 12 ||
      LLVMGetPointerAddressSpace(LLVMTypeOf(destination)) ||
      LLVMGetPointerAddressSpace(LLVMTypeOf(source)) ||
      LLVMGetTypeKind(LLVMTypeOf(length)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(length)) != 64 ||
      LLVMGetTypeKind(LLVMTypeOf(is_volatile)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(is_volatile)) != 1 ||
      LLVMConstIntGetZExtValue(is_volatile) != 0)
    return false;
  const uint64_t copy_length = LLVMConstIntGetZExtValue(length);
  if (!copy_length || copy_length > maximum_stack_local_copy_span ||
      copy_length % stack_local_copy_word_width)
    return false;
  LLVMValueRef alloca = nullptr;
  uint64_t slice_offset = 0;
  std::vector<LLVMValueRef> seen;
  if (!constant_alloca_slice(
          module, destination, alloca, slice_offset, seen))
    return false;
  const uint64_t object_span = LLVMABISizeOfType(
      LLVMGetModuleDataLayout(module), LLVMGetAllocatedType(alloca));
  if (object_span < stack_local_copy_word_width ||
      object_span > maximum_stack_local_copy_span ||
      slice_offset > object_span || copy_length > object_span - slice_offset)
    return false;
  const unsigned destination_alignment =
      alloca_slice_alignment(module, alloca, slice_offset);
  const unsigned source_alignment = callsite_argument_alignment(call, 1);
  if (destination_alignment < stack_local_copy_word_width ||
      source_alignment < stack_local_copy_word_width)
    return false;
  relation.caller = caller;
  relation.callee = callee;
  relation.call = call;
  relation.alloca = alloca;
  relation.source = source;
  relation.alloca_object_span = object_span;
  relation.slice_offset = slice_offset;
  relation.slice_length = copy_length;
  relation.destination_alignment = destination_alignment;
  relation.source_alignment = source_alignment;
  relation.load_count =
      static_cast<unsigned>(copy_length / stack_local_copy_word_width);
  relation.store_count = relation.load_count;
  relation.call_instruction_ordinal = instruction_ordinal(caller, call);
  return relation.call_instruction_ordinal > 0 && relation.load_count > 0;
}

std::vector<StackLocalCopy> lower_exact_stack_local_copies(
    LLVMContextRef context, LLVMModuleRef module) {
  std::vector<StackLocalCopy> relations;
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
          continue;
        StackLocalCopy relation;
        if (analyze_exact_stack_local_copy(module, caller, call, relation))
          relations.push_back(std::move(relation));
      }
    }
  }
  if (relations.empty())
    fail("eBPFOS exact aligned stack-local copy is absent");
  std::sort(relations.begin(), relations.end(),
            [](const StackLocalCopy &left, const StackLocalCopy &right) {
              if (name(left.caller) != name(right.caller))
                return name(left.caller) < name(right.caller);
              if (left.call_instruction_ordinal !=
                  right.call_instruction_ordinal)
                return left.call_instruction_ordinal <
                       right.call_instruction_ordinal;
              return name(left.callee) < name(right.callee);
            });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].call == relations[index].call)
      fail("eBPFOS exact aligned stack-local copy identity is ambiguous");
  const unsigned align_kind = LLVMGetEnumAttributeKindForName("align", 5);
  if (!align_kind) fail("LLVM alignment attribute is unavailable");
  for (StackLocalCopy &relation : relations) {
    restore_exact_memcpy(module, relation.call);
    // The destination alignment is proved by the original alloca and constant
    // subobject offset. Retain that fact for backend copy-width selection.
    if (callsite_argument_alignment(relation.call, 0) < relation.destination_alignment)
      LLVMAddCallSiteAttribute(relation.call, 1, LLVMCreateEnumAttribute(
          context, align_kind, relation.destination_alignment));
    relation.load_count = relation.store_count = 0;
  }
  return relations;
}

LLVMTypeRef exact_aggregate_pointer_type(LLVMValueRef pointer) {
  if (LLVMIsAAllocaInst(pointer))
    return LLVMGetAllocatedType(pointer);
  if (!LLVMIsAGetElementPtrInst(pointer) || LLVMGetNumOperands(pointer) < 2)
    return nullptr;
  LLVMTypeRef type = LLVMGetGEPSourceElementType(pointer);
  for (unsigned operand_index = 2;
       operand_index < static_cast<unsigned>(LLVMGetNumOperands(pointer));
       ++operand_index) {
    LLVMValueRef index_value = LLVMGetOperand(pointer, operand_index);
    if (!LLVMIsAConstantInt(index_value))
      return nullptr;
    const uint64_t index = LLVMConstIntGetZExtValue(index_value);
    if (LLVMGetTypeKind(type) == 10) {
      if (index >= LLVMCountStructElementTypes(type))
        return nullptr;
      type = LLVMStructGetTypeAtIndex(type, static_cast<unsigned>(index));
    } else if (LLVMGetTypeKind(type) == 11) {
      if (index >= LLVMGetArrayLength2(type))
        return nullptr;
      type = LLVMGetElementType(type);
    } else {
      return nullptr;
    }
  }
  return type;
}

bool collect_pointer_fields(
    LLVMTargetDataRef layout, LLVMTypeRef type, uint64_t base,
    std::vector<ExactAlignedCopy::PointerField> &fields,
    unsigned depth = 0) {
  static constexpr unsigned maximum_depth = 16;
  static constexpr unsigned maximum_fields = 512;
  if (!type || depth >= maximum_depth || fields.size() >= maximum_fields)
    return false;
  const int kind = LLVMGetTypeKind(type);
  if (kind == 12) {
    const uint64_t width = LLVMABISizeOfType(layout, type);
    if (!width)
      return false;
    fields.push_back({base, width, LLVMGetPointerAddressSpace(type)});
    return true;
  }
  if (kind == 10) {
    const unsigned count = LLVMCountStructElementTypes(type);
    for (unsigned index = 0; index < count; ++index) {
      const uint64_t offset = LLVMOffsetOfElement(layout, type, index);
      if (offset > UINT64_MAX - base ||
          !collect_pointer_fields(layout,
              LLVMStructGetTypeAtIndex(type, index), base + offset,
              fields, depth + 1))
        return false;
    }
    return true;
  }
  if (kind == 11) {
    LLVMTypeRef element = LLVMGetElementType(type);
    const uint64_t stride = LLVMABISizeOfType(layout, element);
    const uint64_t count = LLVMGetArrayLength2(type);
    if (count > maximum_fields)
      return false;
    for (uint64_t index = 0; index < count; ++index) {
      uint64_t offset = 0;
      if (!checked_stack_local_offset_scale(index, stride, offset) ||
          offset > UINT64_MAX - base ||
          !collect_pointer_fields(layout, element, base + offset,
                                  fields, depth + 1))
        return false;
    }
  }
  // Scalar and padding-bearing leaves do not contribute pointer fields.
  return true;
}

std::string aggregate_layout_identity(
    LLVMTargetDataRef layout, LLVMTypeRef type,
    const std::vector<ExactAlignedCopy::PointerField> &fields) {
  // LLVM may merge distinct source structs with identical storage (for
  // example, struct path and struct list_head).  A merged IR type name is not
  // an authenticated source type.  Bind the relation to the actual ABI layout
  // instead: total extent plus every recursively discovered pointer field.
  std::ostringstream identity;
  identity << "llvm-abi-aggregate-v1:size=" << LLVMABISizeOfType(layout, type)
           << ";pointers=";
  for (size_t index = 0; index < fields.size(); ++index) {
    if (index)
      identity << ',';
    identity << fields[index].offset << ':' << fields[index].width << ':'
             << fields[index].address_space;
  }
  return identity.str();
}

bool analyze_exact_aligned_copy(LLVMModuleRef module, LLVMValueRef caller,
                                LLVMValueRef call,
                                ExactAlignedCopy &relation) {
  static constexpr char memcpy_name[] =
      "__ebpfos_component_llvm_memcpy_p0_p0_i64";
  LLVMValueRef callee = LLVMGetCalledValue(call);
  const std::string callee_name = callee && LLVMIsAFunction(callee)
      ? name(callee) : "";
  if (!callee || !LLVMIsAFunction(callee) ||
      (callee_name != memcpy_name &&
       callee_name != "llvm.memcpy.p0.p0.i64") ||
      !canonical_component_memcpy_signature(callee, call))
    return false;
  LLVMValueRef destination = LLVMGetArgOperand(call, 0);
  LLVMValueRef source = LLVMGetArgOperand(call, 1);
  LLVMValueRef length = LLVMGetArgOperand(call, 2);
  LLVMValueRef is_volatile = LLVMGetArgOperand(call, 3);
  if (!LLVMIsAConstantInt(length) || !LLVMIsAConstantInt(is_volatile) ||
      LLVMGetTypeKind(LLVMTypeOf(destination)) != 12 ||
      LLVMGetTypeKind(LLVMTypeOf(source)) != 12 ||
      LLVMGetPointerAddressSpace(LLVMTypeOf(destination)) ||
      LLVMGetPointerAddressSpace(LLVMTypeOf(source)) ||
      LLVMGetTypeKind(LLVMTypeOf(length)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(length)) != 64 ||
      LLVMGetTypeKind(LLVMTypeOf(is_volatile)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(is_volatile)) != 1 ||
      LLVMConstIntGetZExtValue(is_volatile) != 0)
    return false;
  const uint64_t copy_length = LLVMConstIntGetZExtValue(length);
  if (!copy_length || copy_length > maximum_exact_aligned_copy_span ||
      copy_length % exact_aligned_copy_word_width)
    return false;
  const unsigned destination_alignment =
      callsite_argument_alignment(call, 0);
  const unsigned source_alignment = callsite_argument_alignment(call, 1);
  const uint64_t destination_dereferenceable_bytes =
      callsite_argument_dereferenceable_bytes(call, 0);
  const uint64_t source_dereferenceable_bytes =
      callsite_argument_dereferenceable_bytes(call, 1);
  if (destination_alignment < exact_aligned_copy_word_width ||
      source_alignment < exact_aligned_copy_word_width ||
      destination_dereferenceable_bytes < copy_length ||
      source_dereferenceable_bytes < copy_length)
    return false;
  relation.caller = caller;
  relation.callee = callee;
  relation.call = call;
  relation.destination = destination;
  relation.source = source;
  relation.copy_length = copy_length;
  relation.destination_alignment = destination_alignment;
  relation.destination_dereferenceable_bytes =
      destination_dereferenceable_bytes;
  relation.source_alignment = source_alignment;
  relation.source_dereferenceable_bytes = source_dereferenceable_bytes;
  relation.load_count =
      static_cast<unsigned>(copy_length / exact_aligned_copy_word_width);
  relation.store_count = relation.load_count;
  relation.call_instruction_ordinal = instruction_ordinal(caller, call);
  LLVMTargetDataRef layout = LLVMGetModuleDataLayout(module);
  LLVMTypeRef destination_type = exact_aggregate_pointer_type(destination);
  LLVMTypeRef source_type = exact_aggregate_pointer_type(source);
  const int output_parameter_index =
      direct_parameter_index(caller, destination);
  std::string output_parameter_type_name;
  if (!destination_type && output_parameter_index >= 0) {
    output_parameter_type_name = parameter_object_type_name(
        LLVMGetParam(caller, static_cast<unsigned>(output_parameter_index)));
    if (!output_parameter_type_name.empty())
      destination_type = LLVMGetTypeByName2(
          LLVMGetModuleContext(module), output_parameter_type_name.c_str());
  }
  std::vector<ExactAlignedCopy::PointerField> destination_fields;
  std::vector<ExactAlignedCopy::PointerField> source_fields;
  const bool destination_exact = destination_type &&
      LLVMABISizeOfType(layout, destination_type) == copy_length &&
      collect_pointer_fields(layout, destination_type, 0,
                             destination_fields);
  const bool source_exact = source_type &&
      LLVMABISizeOfType(layout, source_type) == copy_length &&
      collect_pointer_fields(layout, source_type, 0, source_fields);
  if (destination_exact && source_exact &&
      destination_fields != source_fields)
    return false;
  if (destination_exact && !destination_fields.empty()) {
    relation.pointer_fields = std::move(destination_fields);
    relation.aggregate_type_name = aggregate_layout_identity(
        layout, destination_type, relation.pointer_fields);
  } else if (source_exact && !source_fields.empty()) {
    relation.pointer_fields = std::move(source_fields);
    relation.aggregate_type_name = aggregate_layout_identity(
        layout, source_type, relation.pointer_fields);
  }
  relation.output_parameter_index = output_parameter_index;
  return relation.call_instruction_ordinal > 0 && relation.load_count > 0;
}

std::vector<ExactAlignedCopy> lower_exact_aligned_copies(
    LLVMContextRef context, LLVMModuleRef module) {
  std::vector<ExactAlignedCopy> relations;
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
          continue;
        ExactAlignedCopy relation;
        if (analyze_exact_aligned_copy(module, caller, call, relation))
          relations.push_back(std::move(relation));
      }
    }
  }
  if (relations.empty())
    fail("eBPFOS exact aligned copy is absent");
  std::sort(relations.begin(), relations.end(),
            [](const ExactAlignedCopy &left,
               const ExactAlignedCopy &right) {
              if (name(left.caller) != name(right.caller))
                return name(left.caller) < name(right.caller);
              if (left.call_instruction_ordinal !=
                  right.call_instruction_ordinal)
                return left.call_instruction_ordinal <
                       right.call_instruction_ordinal;
              return name(left.callee) < name(right.callee);
            });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].call == relations[index].call)
      fail("eBPFOS exact aligned copy identity is ambiguous");
  for (ExactAlignedCopy &relation : relations) {
    restore_exact_memcpy(module, relation.call);
    // No load/store instructions are emitted by this pass. The upstream backend
    // chooses their widths and scheduling; do not report source-length guesses.
    relation.load_count = relation.store_count = 0;
  }
  return relations;
}

std::vector<ExactAlignedCopy> discover_typed_aggregate_copies(
    LLVMModuleRef module) {
  std::vector<ExactAlignedCopy> relations;
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller))
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block))
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
          continue;
        ExactAlignedCopy relation;
        if (analyze_exact_aligned_copy(module, caller, call, relation) &&
            !relation.pointer_fields.empty())
          relations.push_back(std::move(relation));
      }
  std::sort(relations.begin(), relations.end(),
            [](const ExactAlignedCopy &left,
               const ExactAlignedCopy &right) {
              if (name(left.caller) != name(right.caller))
                return name(left.caller) < name(right.caller);
              if (left.call_instruction_ordinal !=
                  right.call_instruction_ordinal)
                return left.call_instruction_ordinal <
                       right.call_instruction_ordinal;
              return name(left.callee) < name(right.callee);
            });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].caller == relations[index].caller &&
        relations[index - 1].call_instruction_ordinal ==
            relations[index].call_instruction_ordinal)
      fail("eBPFOS typed aggregate copy identity is ambiguous");
  return relations;
}

std::vector<TypedAggregateCallOutput> discover_typed_aggregate_call_outputs(
    LLVMModuleRef module) {
  struct OutputCopy {
    LLVMValueRef callee;
    unsigned parameter_index;
    unsigned instruction_ordinal;
    uint64_t length;
  };
  std::vector<OutputCopy> outputs;
  for (LLVMValueRef callee = LLVMGetFirstFunction(module); callee;
       callee = LLVMGetNextFunction(callee))
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(callee); block;
         block = LLVMGetNextBasicBlock(block))
      for (LLVMValueRef copy = LLVMGetFirstInstruction(block); copy;
           copy = LLVMGetNextInstruction(copy)) {
        if (!LLVMIsACallInst(copy) || LLVMGetNumArgOperands(copy) != 4)
          continue;
        LLVMValueRef memcpy = LLVMGetCalledValue(copy);
        const std::string memcpy_name =
            memcpy && LLVMIsAFunction(memcpy) ? name(memcpy) : "";
        if (memcpy_name != "__ebpfos_component_llvm_memcpy_p0_p0_i64" &&
            memcpy_name != "llvm.memcpy.p0.p0.i64")
          continue;
        LLVMValueRef extent = LLVMGetArgOperand(copy, 2);
        LLVMValueRef is_volatile = LLVMGetArgOperand(copy, 3);
        const int parameter = direct_parameter_index(
            callee, LLVMGetArgOperand(copy, 0));
        if (parameter < 0 || !LLVMIsAConstantInt(extent) ||
            !LLVMIsAConstantInt(is_volatile) ||
            LLVMConstIntGetZExtValue(is_volatile))
          continue;
        const uint64_t length = LLVMConstIntGetZExtValue(extent);
        if (length < 8 || length > 512 || length % 8 ||
            callsite_argument_alignment(copy, 0) < 8 ||
            callsite_argument_alignment(copy, 1) < 8 ||
            callsite_argument_dereferenceable_bytes(copy, 0) < length ||
            callsite_argument_dereferenceable_bytes(copy, 1) < length)
          continue;
        outputs.push_back({callee, static_cast<unsigned>(parameter),
                           instruction_ordinal(callee, copy), length});
      }
  std::vector<TypedAggregateCallOutput> relations;
  LLVMTargetDataRef layout = LLVMGetModuleDataLayout(module);
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller))
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block))
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
          continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        for (const OutputCopy &output : outputs) {
          if (callee != output.callee ||
              output.parameter_index >= LLVMGetNumArgOperands(call))
            continue;
          LLVMTypeRef type = exact_aggregate_pointer_type(
              LLVMGetArgOperand(call, output.parameter_index));
          std::vector<ExactAlignedCopy::PointerField> fields;
          if (!type || LLVMABISizeOfType(layout, type) != output.length ||
              !collect_pointer_fields(layout, type, 0, fields) ||
              fields.empty())
            continue;
          relations.push_back({
              caller, callee, instruction_ordinal(caller, call),
              output.instruction_ordinal, output.parameter_index,
              output.length, aggregate_layout_identity(layout, type, fields),
              std::move(fields)});
        }
      }
  std::sort(relations.begin(), relations.end(),
            [](const TypedAggregateCallOutput &left,
               const TypedAggregateCallOutput &right) {
              if (name(left.caller) != name(right.caller))
                return name(left.caller) < name(right.caller);
              if (left.call_instruction_ordinal !=
                  right.call_instruction_ordinal)
                return left.call_instruction_ordinal <
                       right.call_instruction_ordinal;
              if (left.output_parameter_index != right.output_parameter_index)
                return left.output_parameter_index <
                       right.output_parameter_index;
              return left.source_copy_instruction_ordinal <
                     right.source_copy_instruction_ordinal;
            });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].caller == relations[index].caller &&
        relations[index - 1].call_instruction_ordinal ==
            relations[index].call_instruction_ordinal &&
        relations[index - 1].output_parameter_index ==
            relations[index].output_parameter_index &&
        relations[index - 1].source_copy_instruction_ordinal ==
            relations[index].source_copy_instruction_ordinal)
      fail("eBPFOS typed aggregate call-output identity is ambiguous");
  return relations;
}

bool sized_allocator_contract(LLVMValueRef callee, LLVMValueRef call,
                              SizedAllocatorContract &contract) {
  if (!callee || !LLVMIsAFunction(callee) || !LLVMIsACallInst(call) ||
      LLVMGetCalledValue(call) != callee) return false;
  LLVMTypeRef function_type = LLVMGlobalGetValueType(callee);
  if (!function_type || LLVMGetTypeKind(function_type) != 9 ||
      LLVMIsFunctionVarArg(function_type) ||
      LLVMGetTypeKind(LLVMGetReturnType(function_type)) != 12 ||
      LLVMGetPointerAddressSpace(LLVMGetReturnType(function_type)) ||
      LLVMGetFunctionCallConv(callee) != 0 ||
      LLVMGetInstructionCallConv(call) != 0 ||
      LLVMTypeOf(call) != LLVMGetReturnType(function_type)) return false;
  const unsigned count = LLVMCountParamTypes(function_type);
  if (!count || LLVMGetNumArgOperands(call) != count) return false;
  const unsigned noalias = LLVMGetEnumAttributeKindForName("noalias", 7);
  const unsigned allocsize = LLVMGetEnumAttributeKindForName("allocsize", 9);
  if (!noalias || !allocsize ||
      (!LLVMGetCallSiteEnumAttribute(call, 0, noalias) &&
       !LLVMGetEnumAttributeAtIndex(callee, 0, noalias))) return false;
  LLVMAttributeRef function_attribute = LLVMGetEnumAttributeAtIndex(callee, ~0U, allocsize);
  LLVMAttributeRef call_attribute = LLVMGetCallSiteEnumAttribute(call, ~0U, allocsize);
  if (!function_attribute && !call_attribute) return false;
  const uint64_t encoded = LLVMGetEnumAttributeValue(
      function_attribute ? function_attribute : call_attribute);
  if (call_attribute && LLVMGetEnumAttributeValue(call_attribute) != encoded) return false;
  // LLVM encodes element-size index in the high word and optional element-count
  // index in the low word. Product-size contracts need separate overflow proof.
  const unsigned index = encoded >> 32;
  if (static_cast<uint32_t>(encoded) != UINT32_MAX || index >= count) return false;
  std::vector<LLVMTypeRef> parameters(count);
  LLVMGetParamTypes(function_type, parameters.data());
  for (unsigned argument = 0; argument < count; ++argument)
    if (LLVMTypeOf(LLVMGetArgOperand(call, argument)) != parameters[argument])
      return false;
  if (LLVMGetTypeKind(parameters[index]) != 8 ||
      LLVMGetIntTypeWidth(parameters[index]) != 64 ||
      LLVMTypeOf(LLVMGetArgOperand(call, index)) != parameters[index]) return false;
  contract.size_argument_index = index;
  return true;
}

bool unique_block_predecessor(LLVMValueRef function,
                              LLVMBasicBlockRef target,
                              LLVMValueRef expected_terminator) {
  unsigned predecessors = 0;
  for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
       block = LLVMGetNextBasicBlock(block)) {
    LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
    if (!terminator)
      continue;
    for (unsigned index = 0; index < LLVMGetNumSuccessors(terminator);
         ++index) {
      if (LLVMGetSuccessor(terminator, index) != target)
        continue;
      if (terminator != expected_terminator)
        return false;
      ++predecessors;
    }
  }
  return predecessors == 1;
}

// An array GEP's static extent does not bound its index, even with `inbounds`:
// LLVM allows one-past pointers and indexes into larger allocations. Every
// defined dereference through a `[N x T]` array has an index in [0, N); the
// only defined exception is the one-past address `arr[N]`, which is not
// dereferenced. Masking the index with `N - 1` (N a power of two) leaves every
// defined dereference unchanged and makes the bound visible to the BPF
// verifier as arithmetic on the index.
//
// A derived pointer is transformed only when every use of it is a direct load
// or store, so a masked index can never escape as a bounded-looking address.
// The four-operand form indexes a struct field; it is accepted only when that
// field is a power-of-two-length array at the struct's tail, which is the
// `array[count]` shape of a counted batch and the only shape whose one-past
// index stays within the enclosing object.
size_t bound_fixed_extent_array_indexes(LLVMContextRef context,
                                        LLVMModuleRef module) {
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMTargetDataRef layout = LLVMGetModuleDataLayout(module);
  size_t bounded = 0;
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
           instruction;) {
        LLVMValueRef current = instruction;
        instruction = LLVMGetNextInstruction(instruction);
        if (!LLVMIsAGetElementPtrInst(current))
          continue;
        LLVMTypeRef source = LLVMGetGEPSourceElementType(current);
        if (!source)
          continue;
        unsigned index_operand = 0;
        LLVMTypeRef extent_type = nullptr;
        LLVMValueRef outer = LLVMGetOperand(current, 1);
        if (!outer || !LLVMIsAConstantInt(outer) ||
            LLVMConstIntGetZExtValue(outer) != 0)
          continue;
        // 11 is LLVMArrayTypeKind, 10 is LLVMStructTypeKind.
        if (LLVMGetTypeKind(source) == 11) {
          // `[N x T]` is indexed as (pointer, 0, element): anything else is a
          // different shape and is left alone rather than guessed at.
          if (LLVMGetNumOperands(current) != 3)
            continue;
          index_operand = 2;
          extent_type = source;
        } else if (LLVMGetTypeKind(source) == 10) {
          if (LLVMGetNumOperands(current) != 4)
            continue;
          LLVMValueRef field = LLVMGetOperand(current, 2);
          if (!field || !LLVMIsAConstantInt(field))
            continue;
          unsigned field_index = (unsigned)LLVMConstIntGetZExtValue(field);
          if (field_index >= LLVMCountStructElementTypes(source))
            continue;
          LLVMTypeRef field_type =
              LLVMStructGetTypeAtIndex(source, field_index);
          if (!field_type || LLVMGetTypeKind(field_type) != 11)
            continue;
          if (LLVMOffsetOfElement(layout, source, field_index) +
                  LLVMABISizeOfType(layout, field_type) !=
              LLVMABISizeOfType(layout, source))
            continue;
          index_operand = 3;
          extent_type = field_type;
        } else {
          continue;
        }
        unsigned long long extent = LLVMGetArrayLength2(extent_type);
        if (extent < 2 || (extent & (extent - 1)))
          continue;
        LLVMValueRef element = LLVMGetOperand(current, index_operand);
        // A constant index already carries its own bound.
        if (!element || LLVMIsAConstant(element))
          continue;
        LLVMTypeRef element_type = LLVMTypeOf(element);
        if (!element_type || LLVMGetTypeKind(element_type) != 8)
          continue;
        bool only_direct_access = false;
        for (LLVMUseRef use = LLVMGetFirstUse(current); use;
             use = LLVMGetNextUse(use)) {
          LLVMValueRef user = LLVMGetUser(use);
          bool load = LLVMIsALoadInst(user) && LLVMGetOperand(user, 0) == current;
          bool store =
              LLVMIsAStoreInst(user) && LLVMGetOperand(user, 1) == current;
          if (!load && !store) {
            only_direct_access = false;
            break;
          }
          only_direct_access = true;
        }
        if (!only_direct_access)
          continue;
        LLVMPositionBuilderBefore(builder, current);
        LLVMValueRef mask = LLVMConstInt(element_type, extent - 1, 0);
        LLVMValueRef masked =
            LLVMBuildAnd(builder, element, mask, "ebpfos.extent.index");
        LLVMSetOperand(current, index_operand, masked);
        ++bounded;
      }
    }
  }
  LLVMDisposeBuilder(builder);
  return bounded;
}

bool analyze_bounded_scalar_address_offset(
    LLVMValueRef caller, LLVMValueRef length_call, uint64_t runtime_bytes,
    BoundedScalarAddressOffset &relation) {
  static constexpr char strlen_name[] = "strlen";
  static constexpr char memcpy_name[] =
      "__ebpfos_component_llvm_memcpy_p0_p0_i64";
  LLVMValueRef length_callee = LLVMGetCalledValue(length_call);
  if (!length_callee || !LLVMIsAFunction(length_callee) ||
      name(length_callee) != strlen_name ||
      !canonical_strlen_signature(length_callee, length_call))
    return false;

  std::vector<LLVMValueRef> length_users = value_users(length_call);
  if (length_users.size() != 3)
    return false;
  LLVMValueRef length_increment = nullptr;
  LLVMValueRef copy_call = nullptr;
  LLVMValueRef terminator_gep = nullptr;
  for (LLVMValueRef user : length_users) {
    if (LLVMIsABinaryOperator(user) &&
        LLVMGetInstructionOpcode(user) == 8 &&
        LLVMGetNumOperands(user) == 2 &&
        LLVMGetOperand(user, 0) == length_call &&
        exact_i64_constant(LLVMGetOperand(user, 1), 1)) {
      if (length_increment)
        return false;
      length_increment = user;
      continue;
    }
    if (LLVMIsACallInst(user) && LLVMGetNumArgOperands(user) == 4 &&
        LLVMGetArgOperand(user, 2) == length_call) {
      LLVMValueRef callee = LLVMGetCalledValue(user);
      if (!callee || !LLVMIsAFunction(callee) ||
          name(callee) != memcpy_name ||
          !canonical_component_memcpy_signature(callee, user) || copy_call)
        return false;
      copy_call = user;
      continue;
    }
    if (LLVMIsAGetElementPtrInst(user) &&
        LLVMGetNumOperands(user) == 2 &&
        LLVMGetOperand(user, 1) == length_call &&
        LLVMGetTypeKind(LLVMGetGEPSourceElementType(user)) == 8 &&
        LLVMGetIntTypeWidth(LLVMGetGEPSourceElementType(user)) == 8) {
      if (terminator_gep)
        return false;
      terminator_gep = user;
      continue;
    }
    return false;
  }
  if (!length_increment || !copy_call || !terminator_gep ||
      !exact_value_users(length_call,
                         {length_increment, copy_call, terminator_gep}))
    return false;

  std::vector<LLVMValueRef> increment_users = value_users(length_increment);
  if (increment_users.size() != 1 ||
      !LLVMIsACallInst(increment_users.front()))
    return false;
  LLVMValueRef allocation_call = increment_users.front();
  LLVMValueRef allocation_callee = LLVMGetCalledValue(allocation_call);
  if (!allocation_callee || !LLVMIsAFunction(allocation_callee))
    return false;
  SizedAllocatorContract contract;
  if (!sized_allocator_contract(allocation_callee, allocation_call, contract) ||
      LLVMGetArgOperand(allocation_call,
                        contract.size_argument_index) != length_increment ||
      !exact_value_users(length_increment, {allocation_call}))
    return false;

  LLVMValueRef copy_callee = LLVMGetCalledValue(copy_call);
  LLVMValueRef copy_destination = LLVMGetArgOperand(copy_call, 0);
  LLVMValueRef copy_source = LLVMGetArgOperand(copy_call, 1);
  LLVMValueRef copy_volatile = LLVMGetArgOperand(copy_call, 3);
  if (copy_destination != allocation_call ||
      copy_source != LLVMGetArgOperand(length_call, 0) ||
      !LLVMIsAConstantInt(copy_volatile) ||
      LLVMGetTypeKind(LLVMTypeOf(copy_volatile)) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(copy_volatile)) != 1 ||
      LLVMConstIntGetZExtValue(copy_volatile) != 0 ||
      LLVMGetOperand(terminator_gep, 0) != allocation_call)
    return false;

  LLVMValueRef terminator_store = next_semantic_instruction(terminator_gep);
  if (next_semantic_instruction(copy_call) != terminator_gep ||
      !terminator_store || !LLVMIsAStoreInst(terminator_store) ||
      LLVMGetNumOperands(terminator_store) != 2 ||
      LLVMGetOperand(terminator_store, 1) != terminator_gep ||
      LLVMGetVolatile(terminator_store) ||
      LLVMGetOrdering(terminator_store) != 0 ||
      !LLVMIsAConstantInt(LLVMGetOperand(terminator_store, 0)) ||
      LLVMGetTypeKind(LLVMTypeOf(LLVMGetOperand(terminator_store, 0))) != 8 ||
      LLVMGetIntTypeWidth(LLVMTypeOf(LLVMGetOperand(terminator_store, 0))) !=
          8 ||
      LLVMConstIntGetZExtValue(LLVMGetOperand(terminator_store, 0)) != 0 ||
      !exact_value_users(terminator_gep, {terminator_store}))
    return false;

  LLVMBasicBlockRef source_block = LLVMGetInstructionParent(length_call);
  LLVMBasicBlockRef allocation_block =
      LLVMGetInstructionParent(allocation_call);
  LLVMBasicBlockRef copy_block = LLVMGetInstructionParent(copy_call);
  if (!source_block || source_block != LLVMGetInstructionParent(
                                    length_increment) ||
      source_block != allocation_block || !copy_block ||
      copy_block != LLVMGetInstructionParent(terminator_gep) ||
      copy_block != LLVMGetInstructionParent(terminator_store))
    return false;

  LLVMValueRef null_compare = nullptr;
  for (LLVMUseRef use = LLVMGetFirstUse(allocation_call); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (!LLVMIsAICmpInst(user) || LLVMGetICmpPredicate(user) != 32 ||
        LLVMGetNumOperands(user) != 2 ||
        !((LLVMGetOperand(user, 0) == allocation_call &&
           LLVMIsNull(LLVMGetOperand(user, 1))) ||
          (LLVMGetOperand(user, 1) == allocation_call &&
           LLVMIsNull(LLVMGetOperand(user, 0)))))
      continue;
    if (null_compare)
      return false;
    null_compare = user;
  }
  if (!null_compare || LLVMGetInstructionParent(null_compare) !=
                           allocation_block ||
      next_semantic_instruction(allocation_call) != null_compare)
    return false;
  std::vector<LLVMValueRef> null_users = value_users(null_compare);
  if (null_users.size() != 1 || !LLVMIsABranchInst(null_users.front()))
    return false;
  LLVMValueRef null_branch = null_users.front();
  if (LLVMGetInstructionParent(null_branch) != allocation_block ||
      next_semantic_instruction(null_compare) != null_branch ||
      LLVMGetBasicBlockTerminator(allocation_block) != null_branch ||
      LLVMGetNumOperands(null_branch) != 3 ||
      LLVMGetOperand(null_branch, 0) != null_compare ||
      LLVMGetNumSuccessors(null_branch) != 2 ||
      LLVMGetSuccessor(null_branch, 1) != copy_block ||
      !unique_block_predecessor(caller, copy_block, null_branch))
    return false;

  LLVMValueRef success_phi = nullptr;
  for (LLVMUseRef use = LLVMGetFirstUse(allocation_call); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (!LLVMIsAPHINode(user))
      continue;
    if (success_phi)
      return false;
    success_phi = user;
  }
  if (!success_phi ||
      !exact_value_users(allocation_call,
                         {null_compare, copy_call, terminator_gep,
                          success_phi}))
    return false;
  unsigned success_incoming_count = 0;
  for (unsigned index = 0; index < LLVMCountIncoming(success_phi); ++index)
    if (LLVMGetIncomingValue(success_phi, index) == allocation_call) {
      if (LLVMGetIncomingBlock(success_phi, index) != copy_block)
        return false;
      ++success_incoming_count;
    }
  if (success_incoming_count != 1)
    return false;
  LLVMBasicBlockRef return_block = LLVMGetInstructionParent(success_phi);
  LLVMValueRef copy_branch = LLVMGetBasicBlockTerminator(copy_block);
  std::vector<LLVMValueRef> success_users = value_users(success_phi);
  LLVMValueRef success_return = success_users.size() == 1
      ? success_users.front()
      : nullptr;
  if (!return_block || !copy_branch ||
      next_semantic_instruction(terminator_store) != copy_branch ||
      !LLVMIsABranchInst(copy_branch) ||
      LLVMGetNumSuccessors(copy_branch) != 1 ||
      LLVMGetSuccessor(copy_branch, 0) != return_block ||
      !success_return || !LLVMIsAReturnInst(success_return) ||
      LLVMGetInstructionParent(success_return) != return_block ||
      LLVMGetNumOperands(success_return) != 1 ||
      LLVMGetOperand(success_return, 0) != success_phi ||
      !exact_value_users(success_phi, {success_return}))
    return false;

  const unsigned length_ordinal = instruction_ordinal(caller, length_call);
  const unsigned increment_ordinal =
      instruction_ordinal(caller, length_increment);
  const unsigned allocation_ordinal =
      instruction_ordinal(caller, allocation_call);
  const unsigned compare_ordinal = instruction_ordinal(caller, null_compare);
  const unsigned branch_ordinal = instruction_ordinal(caller, null_branch);
  const unsigned success_phi_ordinal =
      instruction_ordinal(caller, success_phi);
  const unsigned success_return_ordinal =
      instruction_ordinal(caller, success_return);
  const unsigned copy_ordinal = instruction_ordinal(caller, copy_call);
  const unsigned gep_ordinal = instruction_ordinal(caller, terminator_gep);
  const unsigned store_ordinal = instruction_ordinal(caller, terminator_store);
  if (!(length_ordinal < increment_ordinal &&
        increment_ordinal < allocation_ordinal &&
        allocation_ordinal < compare_ordinal &&
        compare_ordinal < branch_ordinal && branch_ordinal < copy_ordinal &&
        copy_ordinal < gep_ordinal && gep_ordinal < store_ordinal &&
        store_ordinal < success_phi_ordinal &&
        success_phi_ordinal < success_return_ordinal))
    return false;

  relation.caller = caller;
  relation.length_callee = length_callee;
  relation.length_call = length_call;
  relation.length_increment = length_increment;
  relation.allocation_callee = allocation_callee;
  relation.allocation_call = allocation_call;
  relation.allocation_null_compare = null_compare;
  relation.allocation_null_branch = null_branch;
  relation.allocation_success_phi = success_phi;
  relation.allocation_success_return = success_return;
  relation.copy_callee = copy_callee;
  relation.copy_call = copy_call;
  relation.terminator_gep = terminator_gep;
  relation.terminator_store = terminator_store;
  relation.length_contract = canonical_strlen_contract;
  relation.allocation_contract = contract.identity;
  relation.allocation_size_argument_index = contract.size_argument_index;
  relation.length_call_instruction_ordinal = length_ordinal;
  relation.length_increment_instruction_ordinal = increment_ordinal;
  relation.allocation_call_instruction_ordinal = allocation_ordinal;
  relation.allocation_null_compare_instruction_ordinal = compare_ordinal;
  relation.allocation_null_branch_instruction_ordinal = branch_ordinal;
  relation.allocation_success_phi_instruction_ordinal = success_phi_ordinal;
  relation.allocation_success_return_instruction_ordinal =
      success_return_ordinal;
  relation.copy_call_instruction_ordinal = copy_ordinal;
  relation.terminator_gep_instruction_ordinal = gep_ordinal;
  relation.terminator_store_instruction_ordinal = store_ordinal;
  relation.runtime_arena_bytes = runtime_bytes;
  return true;
}

std::vector<BoundedScalarAddressOffset>
discover_bounded_scalar_address_offsets(LLVMModuleRef module,
                                        uint64_t runtime_bytes) {
  std::vector<BoundedScalarAddressOffset> relations;
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller))
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block))
      for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
           instruction; instruction = LLVMGetNextInstruction(instruction)) {
        if (!LLVMIsACallInst(instruction) || debug_intrinsic_call(instruction))
          continue;
        BoundedScalarAddressOffset relation;
        if (analyze_bounded_scalar_address_offset(
                caller, instruction, runtime_bytes, relation))
          relations.push_back(std::move(relation));
      }
  if (relations.empty())
    fail("eBPFOS bounded scalar address-offset relation is absent");
  std::sort(
      relations.begin(), relations.end(),
      [](const BoundedScalarAddressOffset &left,
         const BoundedScalarAddressOffset &right) {
        if (name(left.caller) != name(right.caller))
          return name(left.caller) < name(right.caller);
        if (left.length_call_instruction_ordinal !=
            right.length_call_instruction_ordinal)
          return left.length_call_instruction_ordinal <
                 right.length_call_instruction_ordinal;
        return name(left.length_callee) < name(right.length_callee);
      });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].length_call == relations[index].length_call)
      fail("eBPFOS bounded scalar address-offset identity is ambiguous");
  return relations;
}

bool function_writes_parameter(LLVMValueRef function, unsigned parameter_index) {
    if (LLVMCountParams(function) <= parameter_index)
        return false;
    LLVMValueRef parameter = LLVMGetParam(function, parameter_index);
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
        for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
             instruction; instruction = LLVMGetNextInstruction(instruction)) {
            if (!LLVMIsAStoreInst(instruction))
                continue;
            std::vector<LLVMValueRef> seen;
            if (pointer_derived_from(LLVMGetOperand(instruction, 1), parameter,
                                     seen))
                return true;
        }
    }
    return false;
}

void collect_boolean_constants(LLVMValueRef value,
                               std::vector<LLVMValueRef> &seen,
                               bool &saw_false, bool &saw_true) {
    if (std::find(seen.begin(), seen.end(), value) != seen.end())
        return;
    seen.push_back(value);
    if (LLVMIsAConstantInt(value)) {
        if (LLVMConstIntGetSExtValue(value) == 0)
            saw_false = true;
        else
            saw_true = true;
        return;
    }
    if (LLVMIsAICmpInst(value)) {
        saw_false = true;
        saw_true = true;
        return;
    }
    if (LLVMIsAPHINode(value)) {
        for (unsigned index = 0; index < LLVMCountIncoming(value); ++index)
            collect_boolean_constants(LLVMGetIncomingValue(value, index), seen,
                                      saw_false, saw_true);
        return;
    }
    if (LLVMIsASelectInst(value))
        for (unsigned index = 1; index < 3; ++index)
            collect_boolean_constants(LLVMGetOperand(value, index), seen,
                                      saw_false, saw_true);
}

bool function_has_boolean_termination(LLVMValueRef function) {
    bool saw_false = false;
    bool saw_true = false;
    std::vector<LLVMValueRef> seen;
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
        LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
        if (!terminator || !LLVMIsAReturnInst(terminator) ||
            LLVMGetNumOperands(terminator) != 1)
            continue;
        collect_boolean_constants(LLVMGetOperand(terminator, 0), seen,
                                  saw_false, saw_true);
    }
    return saw_false && saw_true;
}

void expose_mutable_loop_progress(LLVMContextRef context,
                                  MutableObjectPropagation &propagation) {
    struct Candidate {
        LLVMValueRef function;
        LLVMValueRef call;
    };
    std::vector<Candidate> candidates;
    for (LLVMValueRef consumer : propagation.consumer_values) {
        if (LLVMCountParams(consumer) != 1)
            continue;
        LLVMValueRef object = LLVMGetParam(consumer, 0);
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(consumer); block;
             block = LLVMGetNextBasicBlock(block)) {
            for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
                 call = LLVMGetNextInstruction(call)) {
                if (!LLVMIsACallInst(call) ||
                    !call_controls_conditional_branch(call) ||
                    !call_uses_progress_value(call, object))
                    continue;
                LLVMValueRef function = LLVMGetCalledValue(call);
                if (!function || !LLVMIsAFunction(function) ||
                    !LLVMGetFirstBasicBlock(function) ||
                    LLVMCountParams(function) != 1 ||
                    !function_has_boolean_termination(function))
                    continue;
                LLVMValueRef branch = nullptr;
                for (LLVMUseRef use = LLVMGetFirstUse(call); use;
                     use = LLVMGetNextUse(use)) {
                    LLVMValueRef user = LLVMGetUser(use);
                    if (!LLVMIsABranchInst(user) ||
                        LLVMGetNumOperands(user) != 3 ||
                        LLVMGetOperand(user, 0) != call)
                        continue;
                    if (branch && branch != user)
                        fail("eBPFOS mutable loop progress branch is ambiguous");
                    branch = user;
                }
                if (!branch)
                    continue;
                bool closes_cycle = false;
                for (unsigned index = 0; index < LLVMGetNumSuccessors(branch);
                     ++index)
                    closes_cycle = closes_cycle || block_reaches(
                        LLVMGetSuccessor(branch, index), block);
                if (closes_cycle)
                    candidates.push_back({function, call});
            }
        }
    }
    if (candidates.size() != 1)
        fail("eBPFOS mutable loop progress function must be unique");
    static constexpr char alwaysinline_name[] = "alwaysinline";
    const unsigned alwaysinline_kind = LLVMGetEnumAttributeKindForName(
        alwaysinline_name, sizeof(alwaysinline_name) - 1);
    if (!alwaysinline_kind)
        fail("LLVM alwaysinline attribute is unavailable");
    static constexpr char noinline_name[] = "noinline";
    const unsigned noinline_kind = LLVMGetEnumAttributeKindForName(
        noinline_name, sizeof(noinline_name) - 1);
    Candidate candidate = candidates.front();
    std::vector<Candidate> nested_state_calls;
    LLVMValueRef progress_object = LLVMGetParam(candidate.function, 0);
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(candidate.function);
         block; block = LLVMGetNextBasicBlock(block)) {
        for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
             call = LLVMGetNextInstruction(call)) {
            if (!LLVMIsACallInst(call) ||
                !call_uses_progress_value(call, progress_object))
                continue;
            LLVMValueRef function = LLVMGetCalledValue(call);
            if (!function || !LLVMIsAFunction(function) ||
                !LLVMGetFirstBasicBlock(function) ||
                !function_writes_parameter(function, 0))
                continue;
            nested_state_calls.push_back({function, call});
        }
    }
    if (nested_state_calls.size() > 1 ||
        (!function_writes_parameter(candidate.function, 0) &&
         nested_state_calls.size() != 1))
        fail("eBPFOS mutable loop nested state transition is ambiguous");
    if (noinline_kind)
        LLVMRemoveEnumAttributeAtIndex(candidate.function, ~0U,
                                       noinline_kind);
    LLVMAddAttributeAtIndex(
        candidate.function, ~0U,
        LLVMCreateEnumAttribute(context, alwaysinline_kind, 0));
    LLVMAddCallSiteAttribute(
        candidate.call, ~0U,
        LLVMCreateEnumAttribute(context, alwaysinline_kind, 0));
    propagation.loop_progress_functions = {name(candidate.function)};
    propagation.loop_progress_values = {candidate.function};
    for (const Candidate &nested : nested_state_calls) {
        if (noinline_kind)
            LLVMRemoveEnumAttributeAtIndex(nested.function, ~0U,
                                           noinline_kind);
        LLVMAddCallSiteAttribute(
            nested.call, ~0U,
            LLVMCreateEnumAttribute(context, alwaysinline_kind, 0));
        propagation.loop_progress_functions.push_back(name(nested.function));
        propagation.loop_progress_values.push_back(nested.function);
    }
    std::sort(propagation.loop_progress_functions.begin(),
              propagation.loop_progress_functions.end());
    if (std::adjacent_find(propagation.loop_progress_functions.begin(),
                           propagation.loop_progress_functions.end()) !=
        propagation.loop_progress_functions.end())
        fail("eBPFOS mutable loop progress identity is ambiguous");
    propagation.loop_progress_call_count =
        static_cast<uint32_t>(propagation.loop_progress_functions.size());
    propagation.loop_progress_consumer =
        LLVMGetBasicBlockParent(LLVMGetInstructionParent(candidate.call));
    propagation.loop_progress_call = candidate.call;
    for (LLVMUseRef use = LLVMGetFirstUse(candidate.call); use;
         use = LLVMGetNextUse(use)) {
        LLVMValueRef user = LLVMGetUser(use);
        if (LLVMIsABranchInst(user) && LLVMGetNumOperands(user) == 3 &&
            LLVMGetOperand(user, 0) == candidate.call)
            propagation.loop_progress_branch = user;
    }
    if (!propagation.loop_progress_consumer ||
        !propagation.loop_progress_branch)
        fail("eBPFOS mutable loop progress control is absent");
    std::vector<LLVMValueRef> consumer_inline_calls;
    for (LLVMValueRef call : propagation.consumer_calls)
        if (LLVMGetCalledValue(call) == propagation.loop_progress_consumer)
            consumer_inline_calls.push_back(call);
    if (consumer_inline_calls.size() != 1)
        fail("eBPFOS mutable propagation consumer call must be unique");
    if (noinline_kind)
        LLVMRemoveEnumAttributeAtIndex(propagation.loop_progress_consumer,
                                       ~0U, noinline_kind);
    LLVMAddCallSiteAttribute(
        consumer_inline_calls.front(), ~0U,
        LLVMCreateEnumAttribute(context, alwaysinline_kind, 0));
    propagation.consumer_inline_function =
        name(propagation.loop_progress_consumer);
    propagation.consumer_inline_call_count = 1;
}

bool value_contains_induction(LLVMValueRef value, LLVMValueRef induction,
                              std::vector<LLVMValueRef> &seen) {
    if (value == induction)
        return true;
    if (std::find(seen.begin(), seen.end(), value) != seen.end())
        return false;
    seen.push_back(value);
    if (LLVMIsAPHINode(value)) {
        for (unsigned index = 0; index < LLVMCountIncoming(value); ++index)
            if (value_contains_induction(LLVMGetIncomingValue(value, index),
                                         induction, seen))
                return true;
        return false;
    }
    if (LLVMIsASelectInst(value)) {
        for (unsigned index = 1; index < 3; ++index)
            if (value_contains_induction(LLVMGetOperand(value, index),
                                         induction, seen))
                return true;
    }
    return false;
}

bool reaches_return(LLVMValueRef function, LLVMValueRef induction) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
        LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
        if (!terminator || !LLVMIsAReturnInst(terminator) ||
            LLVMGetNumOperands(terminator) != 1)
            continue;
        std::vector<LLVMValueRef> seen;
        if (value_contains_induction(LLVMGetOperand(terminator, 0), induction,
                                     seen))
            return true;
    }
    return false;
}

ProgressControl discover_progress_control(
    LLVMModuleRef module, const TerminatingConditionCandidate &candidate) {
    ProgressControl result;
    result.function = LLVMGetCalledValue(candidate.progress_call);
    result.caller = candidate.caller;
    result.progress_call = candidate.progress_call;
    result.condition_call = candidate.condition_call;
    result.condition_value = candidate.condition_value;
    if (!result.condition_value)
        fail("eBPFOS terminating condition progress value is absent");
    if (!result.function || LLVMCountParams(result.function) != 1)
        fail("eBPFOS progress induction function must have one pointer input");
    LLVMValueRef parameter = LLVMGetParam(result.function, 0);
    std::vector<ProgressControl> matches;
    const std::regex object_pattern(
        "getelementptr[^\\n]*%(struct\\.[A-Za-z0-9$._-]+)");
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(result.function);
         block; block = LLVMGetNextBasicBlock(block)) {
        for (LLVMValueRef load = LLVMGetFirstInstruction(block); load;
             load = LLVMGetNextInstruction(load)) {
            if (!LLVMIsALoadInst(load) ||
                LLVMTypeOf(load) != LLVMTypeOf(candidate.progress_call) ||
                !reaches_return(result.function, load))
                continue;
            LLVMValueRef address = LLVMGetOperand(load, 0);
            if (!LLVMIsAGetElementPtrInst(address) ||
                LLVMGetOperand(address, 0) != parameter)
                continue;
            LLVMValueRef comparison = nullptr;
            LLVMValueRef branch = nullptr;
            for (LLVMUseRef use = LLVMGetFirstUse(load); use;
                 use = LLVMGetNextUse(use)) {
                LLVMValueRef user = LLVMGetUser(use);
                if (!LLVMIsAICmpInst(user) ||
                    LLVMGetICmpPredicate(user) != 32 ||
                    !((LLVMGetOperand(user, 0) == load &&
                       LLVMGetOperand(user, 1) == parameter) ||
                      (LLVMGetOperand(user, 1) == load &&
                       LLVMGetOperand(user, 0) == parameter)))
                    continue;
                if (comparison)
                    fail("eBPFOS progress root comparison is ambiguous");
                comparison = user;
            }
            if (!comparison)
                continue;
            for (LLVMUseRef use = LLVMGetFirstUse(comparison); use;
                 use = LLVMGetNextUse(use)) {
                LLVMValueRef user = LLVMGetUser(use);
                if (!LLVMIsABranchInst(user) ||
                    LLVMGetNumOperands(user) != 3 ||
                    LLVMGetOperand(user, 0) != comparison)
                    continue;
                if (branch)
                    fail("eBPFOS progress root branch is ambiguous");
                branch = user;
            }
            if (!branch)
                continue;
            LLVMBasicBlockRef root_block = LLVMGetSuccessor(branch, 0);
            LLVMBasicBlockRef nonroot_block = LLVMGetSuccessor(branch, 1);
            unsigned nonroot_uses = 0;
            for (LLVMUseRef use = LLVMGetFirstUse(load); use;
                 use = LLVMGetNextUse(use)) {
                LLVMValueRef user = LLVMGetUser(use);
                const bool dereferences =
                    LLVMIsAGetElementPtrInst(user) ||
                    (LLVMIsALoadInst(user) &&
                     LLVMGetOperand(user, 0) == load) ||
                    (LLVMIsAStoreInst(user) &&
                     LLVMGetOperand(user, 1) == load);
                if (dereferences &&
                    LLVMGetInstructionParent(user) == nonroot_block)
                    ++nonroot_uses;
            }
            if (!nonroot_uses)
                continue;
            std::smatch object_match;
            const std::string address_ir = printed(address);
            if (!std::regex_search(address_ir, object_match, object_pattern))
                continue;
            ProgressControl match = result;
            match.induction_load = load;
            match.root_compare = comparison;
            match.root_branch = branch;
            match.root_block = root_block;
            match.nonroot_block = nonroot_block;
            match.object_type = LLVMGetGEPSourceElementType(address);
            match.object_type_name = object_match[1].str();
            match.object_span = LLVMABISizeOfType(
                LLVMGetModuleDataLayout(module), match.object_type);
            if (match.object_span < 8)
                fail("eBPFOS progress induction object extent is invalid");
            matches.push_back(match);
        }
    }
    if (matches.size() != 1)
        fail("eBPFOS returned progress induction must be unique");
    result = matches.front();
    unsigned condition_branch_uses = 0;
    for (LLVMUseRef use = LLVMGetFirstUse(result.condition_call); use;
         use = LLVMGetNextUse(use)) {
        LLVMValueRef user = LLVMGetUser(use);
        if (LLVMIsABranchInst(user) && LLVMGetNumOperands(user) == 3 &&
            LLVMGetOperand(user, 0) == result.condition_call) {
            result.condition_branch = user;
            ++condition_branch_uses;
        } else {
            fail("eBPFOS terminating condition has a non-control use");
        }
    }
    if (condition_branch_uses != 1)
        fail("eBPFOS terminating condition branch must be unique");
    return result;
}

ProgressControl bind_terminating_condition(LLVMContextRef context,
                                           LLVMModuleRef module,
                                           std::vector<Relation> &relations) {
    if (relations.empty())
        fail("eBPFOS pointer provenance relation is absent");
    LLVMValueRef progress_function = relations.front().function;
    std::vector<TerminatingConditionCandidate> candidates;
    for (LLVMUseRef use = LLVMGetFirstUse(progress_function); use;
         use = LLVMGetNextUse(use)) {
        LLVMValueRef progress_call = LLVMGetUser(use);
        if (!LLVMIsACallInst(progress_call) ||
            LLVMGetCalledValue(progress_call) != progress_function)
            continue;
        LLVMValueRef caller = LLVMGetBasicBlockParent(
            LLVMGetInstructionParent(progress_call));
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
             block = LLVMGetNextBasicBlock(block)) {
            for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
                 instruction; instruction = LLVMGetNextInstruction(instruction)) {
                if (!LLVMIsACallInst(instruction) ||
                    !call_uses_progress_value(instruction, progress_call) ||
                    !call_controls_conditional_branch(instruction))
                    continue;
                LLVMValueRef condition_function =
                    LLVMGetCalledValue(instruction);
                if (!LLVMIsAFunction(condition_function) ||
                    condition_function == progress_function)
                    continue;
                const auto duplicate = std::find_if(
                    candidates.begin(), candidates.end(),
                    [&](const TerminatingConditionCandidate &candidate) {
                        return candidate.caller == caller &&
                               candidate.function == condition_function;
                    });
                if (duplicate == candidates.end())
                    candidates.push_back(
                        {caller, condition_function, progress_call,
                         instruction,
                         call_progress_operand(instruction, progress_call)});
            }
        }
    }
    if (candidates.empty())
        fail("eBPFOS progress-result terminating condition is absent");
    uint32_t progress_function_call_count = 0;
    for (LLVMUseRef use = LLVMGetFirstUse(progress_function); use;
         use = LLVMGetNextUse(use)) {
        LLVMValueRef user = LLVMGetUser(use);
        if (LLVMIsACallInst(user) &&
            LLVMGetCalledValue(user) == progress_function)
            ++progress_function_call_count;
    }
    if (!progress_function_call_count)
        fail("eBPFOS progress function has no direct lowering instance");
    LLVMValueRef condition_function = candidates.front().function;
    uint32_t condition_calls = 0;
    std::vector<std::string> progress_callers;
    for (const TerminatingConditionCandidate &candidate : candidates) {
        if (candidate.function != condition_function)
            fail("eBPFOS progress-result terminating condition is ambiguous");
        uint32_t caller_condition_calls = 0;
        uint32_t progress_result_calls = 0;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(candidate.caller);
             block; block = LLVMGetNextBasicBlock(block)) {
            for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
                 instruction;
                 instruction = LLVMGetNextInstruction(instruction)) {
                if (!LLVMIsACallInst(instruction) ||
                    LLVMGetCalledValue(instruction) != condition_function ||
                    !call_controls_conditional_branch(instruction))
                    continue;
                ++caller_condition_calls;
                if (call_uses_progress_value(instruction,
                                             candidate.progress_call))
                    ++progress_result_calls;
            }
        }
        if (!caller_condition_calls || caller_condition_calls > 2 ||
            progress_result_calls != 1)
            fail("eBPFOS terminating condition does not preserve one progress-result edge");
        condition_calls += caller_condition_calls;
        progress_callers.push_back(name(candidate.caller));
    }
    std::sort(progress_callers.begin(), progress_callers.end());
    if (std::adjacent_find(progress_callers.begin(), progress_callers.end()) !=
        progress_callers.end())
        fail("eBPFOS progress-result caller identity is ambiguous");
    std::vector<TerminatingConditionCandidate> inline_candidates;
    for (const TerminatingConditionCandidate &candidate : candidates) {
        if (LLVMCountParams(candidate.caller) != 1)
            continue;
        LLVMValueRef initial_value = LLVMGetParam(candidate.caller, 0);
        bool starts_from_parameter = false;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(candidate.caller);
             block && !starts_from_parameter;
             block = LLVMGetNextBasicBlock(block)) {
            for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
                 instruction; instruction = LLVMGetNextInstruction(instruction)) {
                if (LLVMIsACallInst(instruction) &&
                    LLVMGetCalledValue(instruction) == condition_function &&
                    call_controls_conditional_branch(instruction) &&
                    call_uses_progress_value(instruction, initial_value)) {
                    starts_from_parameter = true;
                    break;
                }
            }
        }
        if (starts_from_parameter)
            inline_candidates.push_back(candidate);
    }
    if (inline_candidates.size() != 1)
        fail("eBPFOS progress inline caller must be unique");
    const TerminatingConditionCandidate inline_candidate =
        inline_candidates.front();
    ProgressControl progress_control =
        discover_progress_control(module, inline_candidate);
    static constexpr char attribute_name[] = "alwaysinline";
    const unsigned attribute_kind = LLVMGetEnumAttributeKindForName(
        attribute_name, sizeof(attribute_name) - 1);
    if (!attribute_kind)
        fail("LLVM alwaysinline attribute is unavailable");
    static constexpr char noinline_name[] = "noinline";
    const unsigned noinline_kind = LLVMGetEnumAttributeKindForName(
        noinline_name, sizeof(noinline_name) - 1);
    if (noinline_kind)
        LLVMRemoveEnumAttributeAtIndex(condition_function, ~0U,
                                       noinline_kind);
    LLVMAddAttributeAtIndex(
        condition_function, ~0U,
        LLVMCreateEnumAttribute(context, attribute_kind, 0));
    if (noinline_kind)
        LLVMRemoveEnumAttributeAtIndex(progress_function, ~0U, noinline_kind);
    LLVMAddCallSiteAttribute(
        inline_candidate.progress_call, ~0U,
        LLVMCreateEnumAttribute(context, attribute_kind, 0));
    for (Relation &relation : relations) {
        relation.progress_callers = progress_callers;
        relation.terminating_condition_function = condition_function;
        relation.terminating_condition_call_count = condition_calls;
        relation.terminating_condition_progress_edge_count =
            static_cast<uint32_t>(progress_callers.size());
        relation.progress_inline_caller = name(inline_candidate.caller);
        relation.progress_function_call_count = progress_function_call_count;
        relation.lowered_instance_count =
            progress_function_call_count == 1 ? 1 : 2;
    }
    return progress_control;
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

uint32_t resolve_terminal_effect_kfunc_btf_id(
    bool required,
    const std::string &dump) {
  return !required
      ? 0
      : unique_btf_id(
            dump, "FUNC", "bpf_ebpfos_kprog_terminal_effect");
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

void guard_slab_offset(LLVMContextRef context, LLVMBuilderRef builder,
                       LLVMValueRef branch, LLVMValueRef compare,
                       LLVMValueRef offset, uint64_t maximum_offset) {
  LLVMPositionBuilderBefore(builder, branch);
  LLVMValueRef limit = LLVMConstInt(LLVMInt32TypeInContext(context),
                                    maximum_offset, 0);
  LLVMValueRef within = LLVMBuildICmp(builder, 37, offset, limit,
                                      "ebpfos.slab.offset.within");
  LLVMValueRef valid = LLVMBuildAnd(builder, compare, within,
                                    "ebpfos.slab.offset.valid");
  LLVMSetOperand(branch, 0, valid);
}

void redirect_phi_predecessor(LLVMContextRef context, LLVMBasicBlockRef block,
                              LLVMBasicBlockRef old_predecessor,
                              LLVMBasicBlockRef new_predecessor) {
  std::vector<LLVMValueRef> phis;
  for (LLVMValueRef phi = LLVMGetFirstInstruction(block);
       phi && LLVMIsAPHINode(phi); phi = LLVMGetNextInstruction(phi))
    phis.push_back(phi);
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  for (LLVMValueRef phi : phis) {
    std::vector<LLVMValueRef> values;
    std::vector<LLVMBasicBlockRef> blocks;
    unsigned matches = 0;
    for (unsigned index = 0; index < LLVMCountIncoming(phi); ++index) {
      LLVMValueRef value = LLVMGetIncomingValue(phi, index);
      LLVMBasicBlockRef incoming = LLVMGetIncomingBlock(phi, index);
      if (incoming == old_predecessor) {
        incoming = new_predecessor;
        ++matches;
      }
      values.push_back(value);
      blocks.push_back(incoming);
    }
    if (matches > 1)
      fail("eBPFOS progress induction phi predecessor is ambiguous");
    if (!matches)
      continue;
    LLVMPositionBuilderBefore(builder, phi);
    LLVMValueRef replacement = LLVMBuildPhi(
        builder, LLVMTypeOf(phi), "ebpfos.progress.redirected.phi");
    LLVMAddIncoming(replacement, values.data(), blocks.data(),
                    static_cast<unsigned>(values.size()));
    LLVMReplaceAllUsesWith(phi, replacement);
    LLVMInstructionEraseFromParent(phi);
  }
  LLVMDisposeBuilder(builder);
}

void duplicate_phi_predecessor(LLVMContextRef context, LLVMBasicBlockRef block,
                               LLVMBasicBlockRef old_predecessor,
                               LLVMBasicBlockRef new_predecessor) {
  std::vector<LLVMValueRef> phis;
  for (LLVMValueRef phi = LLVMGetFirstInstruction(block);
       phi && LLVMIsAPHINode(phi); phi = LLVMGetNextInstruction(phi))
    phis.push_back(phi);
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  for (LLVMValueRef phi : phis) {
    std::vector<LLVMValueRef> values;
    std::vector<LLVMBasicBlockRef> blocks;
    LLVMValueRef incoming = nullptr;
    unsigned matches = 0;
    for (unsigned index = 0; index < LLVMCountIncoming(phi); ++index) {
      LLVMValueRef value = LLVMGetIncomingValue(phi, index);
      LLVMBasicBlockRef incoming_block = LLVMGetIncomingBlock(phi, index);
      values.push_back(value);
      blocks.push_back(incoming_block);
      if (incoming_block == old_predecessor) {
        incoming = value;
        ++matches;
      }
    }
    if (matches != 1)
      fail("eBPFOS progress induction root phi is ambiguous");
    values.push_back(incoming);
    blocks.push_back(new_predecessor);
    LLVMPositionBuilderBefore(builder, phi);
    LLVMValueRef replacement = LLVMBuildPhi(
        builder, LLVMTypeOf(phi), "ebpfos.progress.expanded.phi");
    LLVMAddIncoming(replacement, values.data(), blocks.data(),
                    static_cast<unsigned>(values.size()));
    LLVMReplaceAllUsesWith(phi, replacement);
    LLVMInstructionEraseFromParent(phi);
  }
  LLVMDisposeBuilder(builder);
}

void materialize_progress_induction(LLVMContextRef context,
                                    LLVMValueRef arena_root,
                                    uint64_t runtime_virtual_base,
                                    uint64_t runtime_bytes,
                                    const ProgressControl &control) {
  if (!control.induction_load || !control.root_compare ||
      !control.root_branch || control.object_span > runtime_bytes)
    fail("eBPFOS progress induction identity is incomplete");
  std::vector<LLVMValueRef> users;
  for (LLVMUseRef use = LLVMGetFirstUse(control.induction_load); use;
       use = LLVMGetNextUse(use))
    users.push_back(LLVMGetUser(use));
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMPositionBuilderBefore(builder, control.root_branch);
  LLVMValueRef offset = build_arena_offset(
      context, builder, control.induction_load, runtime_virtual_base,
      "ebpfos.returned.progress.arena.offset");
  LLVMValueRef limit = LLVMConstInt(
      LLVMInt64TypeInContext(context), runtime_bytes - control.object_span, 0);
  LLVMValueRef outside = LLVMBuildICmp(
      builder, 34, offset, limit, "ebpfos.returned.progress.outside.arena");

  LLVMBasicBlockRef source_block =
      LLVMGetInstructionParent(control.root_branch);
  LLVMBasicBlockRef cast_block = LLVMAppendBasicBlockInContext(
      context, control.function, "ebpfos.returned.progress.cast");
  LLVMSetOperand(control.root_branch, 0, outside);
  LLVMSetSuccessor(control.root_branch, 1, cast_block);

  LLVMPositionBuilderAtEnd(builder, cast_block);
  LLVMValueRef typed = build_mutable_arena_pointer(
      context, builder, arena_root, offset,
      "ebpfos.returned.progress.mutable.object");
  LLVMValueRef parameter = LLVMGetParam(control.function, 0);
  LLVMValueRef is_root = LLVMBuildICmp(
      builder, 32, typed, parameter, "ebpfos.returned.progress.is.root");
  LLVMBuildCondBr(builder, is_root, control.root_block,
                  control.nonroot_block);

  unsigned replacements = 0;
  for (LLVMValueRef user : users) {
    if (user == control.root_compare)
      continue;
    if (LLVMIsACallInst(user) && LLVMGetCalledValue(user) &&
        name(LLVMGetCalledValue(user)).rfind("llvm.dbg.", 0) == 0)
      continue;
    if (LLVMIsAPHINode(user)) {
      for (unsigned index = 0; index < LLVMCountIncoming(user); ++index) {
        if (LLVMGetIncomingValue(user, index) != control.induction_load)
          continue;
        if (LLVMGetIncomingBlock(user, index) != control.nonroot_block)
          fail("eBPFOS returned progress phi edge is not the non-root edge");
        LLVMSetOperand(user, index, typed);
        ++replacements;
      }
      continue;
    }
    if (LLVMGetInstructionParent(user) != control.nonroot_block)
      fail("eBPFOS returned progress use escapes its proven non-root block");
    for (int index = 0; index < LLVMGetNumOperands(user); ++index) {
      if (LLVMGetOperand(user, static_cast<unsigned>(index)) !=
          control.induction_load)
        continue;
      LLVMSetOperand(user, static_cast<unsigned>(index), typed);
      ++replacements;
    }
  }
  redirect_phi_predecessor(context, control.nonroot_block, source_block,
                           cast_block);
  duplicate_phi_predecessor(context, control.root_block, source_block,
                            cast_block);
  if (replacements < 2)
    fail("eBPFOS returned progress induction has no load-bearing uses");
  if (LLVMGetFirstUse(control.root_compare))
    fail("eBPFOS obsolete progress root comparison remains live");
  LLVMInstructionEraseFromParent(control.root_compare);
  LLVMDisposeBuilder(builder);
}

void materialize_mutable_pointer_link(LLVMContextRef context,
                                      LLVMValueRef arena_root,
                                      uint64_t runtime_virtual_base,
                                      uint64_t runtime_bytes,
                                      const MutablePointerLink &link) {
  if (!link.load || !link.object_gep || !link.effect_call ||
      !link.source_block || !link.continuation_block ||
      link.object_span > runtime_bytes || link.moved_instructions.empty())
    fail("eBPFOS mutable pointer-link identity is incomplete");
  for (LLVMValueRef instruction : link.moved_instructions)
    LLVMInstructionRemoveFromParent(instruction);

  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMPositionBuilderAtEnd(builder, link.source_block);
  LLVMValueRef offset = build_arena_offset(
      context, builder, link.load, runtime_virtual_base,
      "ebpfos.linked.object.arena.offset");
  LLVMValueRef limit = LLVMConstInt(
      LLVMInt64TypeInContext(context), runtime_bytes - link.object_span, 0);
  LLVMValueRef outside = LLVMBuildICmp(
      builder, 34, offset, limit, "ebpfos.linked.object.outside.arena");
  LLVMBasicBlockRef valid_block = LLVMAppendBasicBlockInContext(
      context, link.function, "ebpfos.linked.object.valid");
  LLVMBuildCondBr(builder, outside, link.continuation_block, valid_block);
  duplicate_phi_predecessor(context, link.continuation_block,
                            link.source_block, valid_block);

  LLVMPositionBuilderAtEnd(builder, valid_block);
  LLVMValueRef typed = build_mutable_arena_pointer(
      context, builder, arena_root, offset,
      "ebpfos.linked.mutable.object");
  LLVMSetOperand(link.object_gep, 0, typed);
  for (LLVMValueRef instruction : link.moved_instructions)
    LLVMInsertIntoBuilder(builder, instruction);
  LLVMDisposeBuilder(builder);
}

void materialize_mutable_object_propagation(
    LLVMContextRef context, LLVMValueRef arena_root,
    uint64_t runtime_virtual_base, uint64_t runtime_bytes,
    const MutableObjectPropagation &propagation) {
  if (!propagation.function || !propagation.load ||
      !propagation.source_block || propagation.object_span > runtime_bytes ||
      propagation.moved_instructions.empty())
    fail("eBPFOS mutable object propagation identity is incomplete");
  LLVMValueRef terminator = propagation.moved_instructions.back();
  const unsigned successor_count = LLVMGetNumSuccessors(terminator);
  std::vector<LLVMBasicBlockRef> successors;
  for (unsigned index = 0; index < successor_count; ++index)
    successors.push_back(LLVMGetSuccessor(terminator, index));
  for (LLVMValueRef instruction : propagation.moved_instructions)
    LLVMInstructionRemoveFromParent(instruction);

  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMPositionBuilderAtEnd(builder, propagation.source_block);
  LLVMValueRef offset = build_arena_offset(
      context, builder, propagation.load, runtime_virtual_base,
      "ebpfos.propagated.object.arena.offset");
  LLVMValueRef limit = LLVMConstInt(
      LLVMInt64TypeInContext(context),
      runtime_bytes - propagation.object_span, 0);
  LLVMValueRef outside = LLVMBuildICmp(
      builder, 34, offset, limit,
      "ebpfos.propagated.object.outside.arena");
  LLVMBasicBlockRef valid_block = LLVMAppendBasicBlockInContext(
      context, propagation.function, "ebpfos.propagated.object.valid");
  LLVMBasicBlockRef invalid_block = LLVMAppendBasicBlockInContext(
      context, propagation.function, "ebpfos.propagated.object.invalid");
  LLVMBuildCondBr(builder, outside, invalid_block, valid_block);

  LLVMPositionBuilderAtEnd(builder, valid_block);
  LLVMValueRef typed = build_mutable_arena_pointer(
      context, builder, arena_root, offset,
      "ebpfos.propagated.mutable.object");
  for (LLVMValueRef user : propagation.users)
    for (int index = 0; index < LLVMGetNumOperands(user); ++index)
      if (LLVMGetOperand(user, static_cast<unsigned>(index)) ==
          propagation.load)
        LLVMSetOperand(user, static_cast<unsigned>(index), typed);
  for (LLVMValueRef instruction : propagation.moved_instructions)
    LLVMInsertIntoBuilder(builder, instruction);
  for (LLVMBasicBlockRef successor : successors)
    redirect_phi_predecessor(
        context, successor, propagation.source_block, valid_block);

  LLVMPositionBuilderAtEnd(builder, invalid_block);
  LLVMBuildRetVoid(builder);
  LLVMDisposeBuilder(builder);
}

void preserve_mutable_retry_condition(
    LLVMContextRef context, MutableObjectPropagation &propagation,
    uint64_t maximum_retries) {
  if (!propagation.loop_progress_consumer ||
      !propagation.loop_progress_call ||
      !propagation.loop_progress_branch || !maximum_retries ||
      maximum_retries > UINT32_MAX)
    fail("eBPFOS mutable retry bound is invalid");
  LLVMValueRef consumer = propagation.loop_progress_consumer;
  LLVMBasicBlockRef call_block =
      LLVMGetInstructionParent(propagation.loop_progress_call);
  std::vector<LLVMBasicBlockRef> blocks;
  for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(consumer); block;
       block = LLVMGetNextBasicBlock(block))
    blocks.push_back(block);
  struct Backedge {
    LLVMBasicBlockRef latch;
    LLVMBasicBlockRef header;
    uint64_t progress_distance;
  };
  std::vector<Backedge> backedges;
  for (size_t block_index = 0; block_index < blocks.size(); ++block_index) {
    LLVMBasicBlockRef block = blocks[block_index];
    LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
    if (!terminator)
      continue;
    for (unsigned successor_index = 0;
         successor_index < LLVMGetNumSuccessors(terminator);
         ++successor_index) {
      LLVMBasicBlockRef successor =
          LLVMGetSuccessor(terminator, successor_index);
      auto successor_position =
          std::find(blocks.begin(), blocks.end(), successor);
      if (successor_position == blocks.end() ||
          static_cast<size_t>(successor_position - blocks.begin()) >
              block_index ||
          !block_reaches(successor, call_block))
        continue;
      uint64_t progress_distance = UINT64_MAX;
      for (unsigned progress_index = 0;
           progress_index <
               LLVMGetNumSuccessors(propagation.loop_progress_branch);
           ++progress_index)
        progress_distance = std::min(
            progress_distance,
            block_distance(
                LLVMGetSuccessor(propagation.loop_progress_branch,
                                 progress_index),
                block));
      if (progress_distance == UINT64_MAX)
        continue;
      auto existing = std::find_if(
          backedges.begin(), backedges.end(), [&](const Backedge &candidate) {
            return candidate.latch == block &&
                   candidate.header == successor;
          });
      if (existing == backedges.end())
        backedges.push_back({block, successor, progress_distance});
      else
        existing->progress_distance =
            std::min(existing->progress_distance, progress_distance);
    }
  }
  if (!backedges.empty()) {
    const uint64_t shortest = std::min_element(
        backedges.begin(), backedges.end(),
        [](const Backedge &left, const Backedge &right) {
          return left.progress_distance < right.progress_distance;
        })->progress_distance;
    backedges.erase(
        std::remove_if(backedges.begin(), backedges.end(),
                       [&](const Backedge &candidate) {
                         return candidate.progress_distance != shortest;
                       }),
        backedges.end());
  }
  if (backedges.size() != 1)
    fail("eBPFOS mutable retry backedge must be unique");
  LLVMBasicBlockRef latch = backedges.front().latch;
  LLVMBasicBlockRef header = backedges.front().header;
  std::vector<LLVMBasicBlockRef> predecessors;
  for (LLVMBasicBlockRef block : blocks) {
    LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
    if (!terminator)
      continue;
    for (unsigned index = 0; index < LLVMGetNumSuccessors(terminator);
         ++index)
      if (LLVMGetSuccessor(terminator, index) == header &&
          std::find(predecessors.begin(), predecessors.end(), block) ==
              predecessors.end())
        predecessors.push_back(block);
  }
  std::vector<LLVMBasicBlockRef> initial_predecessors;
  for (LLVMBasicBlockRef block : predecessors)
    if (block != latch)
      initial_predecessors.push_back(block);
  if (predecessors.size() != 2 || initial_predecessors.size() != 1)
    fail("eBPFOS mutable retry entry is ambiguous");
  LLVMBasicBlockRef initial = initial_predecessors.front();
  LLVMValueRef latch_terminator = LLVMGetBasicBlockTerminator(latch);
  if (!latch_terminator ||
      (LLVMGetNumSuccessors(latch_terminator) != 1 &&
       LLVMGetNumSuccessors(latch_terminator) != 2))
    fail("eBPFOS mutable retry latch is invalid");

  LLVMTypeRef budget_type = LLVMInt32TypeInContext(context);
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMValueRef first = LLVMGetFirstInstruction(header);
  if (!first)
    fail("eBPFOS mutable retry header is empty");
  LLVMPositionBuilderBefore(builder, first);
  LLVMValueRef budget = LLVMBuildPhi(
      builder, budget_type, "ebpfos.mutable.retry.budget");
  LLVMPositionBuilderBefore(builder, latch_terminator);
  LLVMValueRef available = LLVMBuildICmp(
      builder, 33, budget, LLVMConstInt(budget_type, 0, 0),
      "ebpfos.mutable.retry.available");
  LLVMValueRef decremented = LLVMBuildSub(
      builder, budget, LLVMConstInt(budget_type, 1, 0),
      "ebpfos.mutable.retry.decremented");
  LLVMValueRef next = LLVMBuildSelect(
      builder, available, decremented, LLVMConstInt(budget_type, 0, 0),
      "ebpfos.mutable.retry.next");
  LLVMValueRef incoming_values[] = {
      LLVMConstInt(budget_type, maximum_retries, 0), next};
  LLVMBasicBlockRef incoming_blocks[] = {initial, latch};
  LLVMAddIncoming(budget, incoming_values, incoming_blocks, 2);

  if (LLVMGetNumSuccessors(latch_terminator) == 2) {
    LLVMValueRef source_condition = LLVMGetOperand(latch_terminator, 0);
    LLVMValueRef bounded_condition = nullptr;
    if (LLVMGetSuccessor(latch_terminator, 0) == header) {
      bounded_condition = LLVMBuildAnd(
          builder, source_condition, available,
          "ebpfos.mutable.retry.condition");
    } else if (LLVMGetSuccessor(latch_terminator, 1) == header) {
      LLVMValueRef exhausted = LLVMBuildICmp(
          builder, 32, budget, LLVMConstInt(budget_type, 0, 0),
          "ebpfos.mutable.retry.exhausted");
      bounded_condition = LLVMBuildOr(
          builder, source_condition, exhausted,
          "ebpfos.mutable.retry.condition");
    } else {
      fail("eBPFOS mutable retry conditional edge is absent");
    }
    LLVMSetOperand(latch_terminator, 0, bounded_condition);
  } else {
    std::vector<LLVMBasicBlockRef> return_blocks;
    for (LLVMBasicBlockRef block : blocks) {
      LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
      if (terminator && LLVMIsAReturnInst(terminator) &&
          LLVMGetNumOperands(terminator) == 0)
        return_blocks.push_back(block);
    }
    if (return_blocks.size() != 1 ||
        LLVMIsAPHINode(LLVMGetFirstInstruction(return_blocks.front())))
      fail("eBPFOS mutable retry fail-closed return is ambiguous");
    LLVMInstructionEraseFromParent(latch_terminator);
    LLVMPositionBuilderAtEnd(builder, latch);
    LLVMBuildCondBr(builder, available, header, return_blocks.front());
  }
  propagation.maximum_loop_retries = maximum_retries;
  LLVMDisposeBuilder(builder);
}

void preserve_progress_pointer_condition(LLVMContextRef context,
                                         const ProgressControl &control,
                                         uint64_t maximum_iterations) {
  if (!maximum_iterations || maximum_iterations > UINT32_MAX)
    fail("eBPFOS progress iteration bound is invalid");
  LLVMTypeRef pointer_type = LLVMTypeOf(control.progress_call);
  LLVMTypeRef budget_type = LLVMInt32TypeInContext(context);
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMBasicBlockRef backedge_block = nullptr;
  LLVMBasicBlockRef loop_header = nullptr;
  LLVMBasicBlockRef initial_block = nullptr;
  LLVMValueRef carrier_phi = nullptr;
  for (int operand = 0; operand < LLVMGetNumOperands(control.progress_call);
       ++operand) {
    LLVMValueRef phi = LLVMGetOperand(
        control.progress_call, static_cast<unsigned>(operand));
    if (!LLVMIsAPHINode(phi) || LLVMCountIncoming(phi) != 2)
      continue;
    LLVMBasicBlockRef candidate_backedge = nullptr;
    LLVMBasicBlockRef candidate_initial = nullptr;
    for (unsigned incoming = 0; incoming < LLVMCountIncoming(phi);
         ++incoming) {
      LLVMValueRef incoming_value = LLVMGetIncomingValue(phi, incoming);
      LLVMBasicBlockRef incoming_block = LLVMGetIncomingBlock(phi, incoming);
      if (incoming_value == control.progress_call)
        candidate_backedge = incoming_block;
      else
        candidate_initial = incoming_block;
    }
    if (!candidate_backedge || !candidate_initial)
      continue;
    if (carrier_phi)
      fail("eBPFOS progress budget carrier is ambiguous");
    carrier_phi = phi;
    loop_header = LLVMGetInstructionParent(phi);
    backedge_block = candidate_backedge;
    initial_block = candidate_initial;
  }
  if (!loop_header || !initial_block || !backedge_block || !carrier_phi)
    fail("eBPFOS progress budget carrier is absent");
  LLVMBasicBlockRef entry = LLVMGetFirstBasicBlock(control.caller);
  LLVMValueRef first = entry ? LLVMGetFirstInstruction(entry) : nullptr;
  if (!first)
    fail("eBPFOS progress caller entry is empty");
  LLVMPositionBuilderBefore(builder, first);
  LLVMValueRef slot = LLVMBuildAlloca(
      builder, pointer_type, "ebpfos.progress.termination.slot");
  LLVMPositionBuilderBefore(builder, carrier_phi);
  LLVMValueRef budget = LLVMBuildPhi(
      builder, budget_type, "ebpfos.progress.budget");

  LLVMValueRef backedge_terminator =
      LLVMGetBasicBlockTerminator(backedge_block);
  if (!backedge_terminator)
    fail("eBPFOS progress budget backedge is incomplete");
  LLVMPositionBuilderBefore(builder, backedge_terminator);
  LLVMValueRef next_budget = LLVMBuildSub(
      builder, budget, LLVMConstInt(budget_type, 1, 0),
      "ebpfos.progress.budget.next");
  LLVMValueRef budget_values[] = {
      LLVMConstInt(budget_type, maximum_iterations, 0), next_budget};
  LLVMBasicBlockRef budget_blocks[] = {initial_block, backedge_block};
  LLVMAddIncoming(budget, budget_values, budget_blocks, 2);

  LLVMPositionBuilderBefore(builder, control.condition_branch);
  LLVMValueRef store = LLVMBuildStore(
      builder, control.condition_value, slot);
  LLVMSetVolatile(store, 1);
  LLVMValueRef loaded = LLVMBuildLoad2(
      builder, pointer_type, slot, "ebpfos.progress.termination.loaded");
  LLVMSetVolatile(loaded, 1);
  LLVMValueRef pointer_continues = LLVMBuildICmp(
      builder, 33, loaded, LLVMConstNull(pointer_type),
      "ebpfos.progress.termination.visible");
  LLVMValueRef source_continues = LLVMBuildAnd(
      builder, control.condition_call, pointer_continues,
      "ebpfos.progress.termination.condition");
  LLVMValueRef has_budget = LLVMBuildICmp(
      builder, 33, budget, LLVMConstInt(budget_type, 0, 0),
      "ebpfos.progress.budget.available");
  LLVMValueRef continues = LLVMBuildAnd(
      builder, source_continues, has_budget,
      "ebpfos.progress.termination.bounded");
  LLVMSetOperand(control.condition_branch, 0, continues);
  LLVMDisposeBuilder(builder);
}

void preserve_pointer_chain_condition(LLVMContextRef context,
                                      const Relation &relation,
                                      uint64_t maximum_iterations) {
  if (!maximum_iterations || maximum_iterations > UINT32_MAX ||
      !relation.origin || !relation.backedge ||
      LLVMGetNumSuccessors(relation.backedge) != 2)
    fail("eBPFOS pointer-chain iteration bound is invalid");
  LLVMBasicBlockRef header = LLVMGetInstructionParent(relation.origin);
  if (LLVMGetSuccessor(relation.backedge, 0) == header ||
      LLVMGetSuccessor(relation.backedge, 1) != header)
    fail("eBPFOS pointer-chain nonnull backedge is not canonical");
  LLVMBasicBlockRef initial_block = nullptr;
  LLVMBasicBlockRef progress_block = nullptr;
  for (unsigned index = 0; index < LLVMCountIncoming(relation.origin);
       ++index) {
    LLVMValueRef incoming = LLVMGetIncomingValue(relation.origin, index);
    LLVMBasicBlockRef block = LLVMGetIncomingBlock(relation.origin, index);
    if (incoming == relation.initial_load)
      initial_block = block;
    else if (incoming == relation.progress_load)
      progress_block = block;
  }
  if (!initial_block || !progress_block || initial_block == progress_block)
    fail("eBPFOS pointer-chain budget edges are ambiguous");

  LLVMTypeRef budget_type = LLVMInt32TypeInContext(context);
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  LLVMPositionBuilderBefore(builder, relation.origin);
  LLVMValueRef budget = LLVMBuildPhi(
      builder, budget_type, "ebpfos.pointer.chain.budget");
  LLVMPositionBuilderBefore(builder, relation.backedge);
  LLVMValueRef next_budget = LLVMBuildSub(
      builder, budget, LLVMConstInt(budget_type, 1, 0),
      "ebpfos.pointer.chain.budget.next");
  LLVMValueRef exhausted = LLVMBuildICmp(
      builder, 32, next_budget, LLVMConstInt(budget_type, 0, 0),
      "ebpfos.pointer.chain.exhausted");
  LLVMValueRef stop = LLVMBuildOr(
      builder, LLVMGetOperand(relation.backedge, 0), exhausted,
      "ebpfos.pointer.chain.stop");
  LLVMSetOperand(relation.backedge, 0, stop);
  LLVMValueRef values[] = {
      LLVMConstInt(budget_type, maximum_iterations, 0), next_budget};
  LLVMBasicBlockRef blocks[] = {initial_block, progress_block};
  LLVMAddIncoming(budget, values, blocks, 2);
  LLVMDisposeBuilder(builder);
}

bool exact_pointer_projection(LLVMValueRef value, LLVMValueRef root,
                              unsigned &depth) {
  if (value == root)
    return true;
  if (!LLVMIsAGetElementPtrInst(value))
    return false;
  ++depth;
  return exact_pointer_projection(LLVMGetOperand(value, 0), root, depth);
}

bool exact_arena_member_projection(
    LLVMValueRef address, LLVMValueRef root, LLVMValueRef &parent_load,
    unsigned &member_pointer_depth, unsigned instruction_depth = 0) {
  static constexpr unsigned instruction_budget = 64;
  if (!address || !root || instruction_depth >= instruction_budget)
    return false;
  LLVMValueRef base = address;
  unsigned projection_depth = 0;
  while (LLVMIsAGetElementPtrInst(base)) {
    if (++instruction_depth >= instruction_budget)
      return false;
    ++projection_depth;
    base = LLVMGetOperand(base, 0);
  }
  if (!projection_depth)
    return false;
  if (base == root) {
    parent_load = nullptr;
    member_pointer_depth = 1;
    return true;
  }
  if (!LLVMIsALoadInst(base))
    return false;
  LLVMValueRef ancestor_load = nullptr;
  unsigned ancestor_depth = 0;
  if (!exact_arena_member_projection(
          LLVMGetOperand(base, 0), root, ancestor_load, ancestor_depth,
          instruction_depth + 1))
    return false;
  parent_load = base;
  member_pointer_depth = ancestor_depth + 1;
  return member_pointer_depth <= instruction_budget / 2;
}

bool parameter_has_object_type(LLVMValueRef parameter,
                               const std::string &object_type_name) {
  const std::regex typed_gep(
      "getelementptr(?: inbounds)? %" + object_type_name + "(?:,| )");
  for (LLVMUseRef use = LLVMGetFirstUse(parameter); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (LLVMIsAGetElementPtrInst(user) &&
        std::regex_search(printed(user), typed_gep))
      return true;
  }
  return false;
}

std::string parameter_object_type_name(LLVMValueRef parameter) {
  const std::regex typed_gep(
      "getelementptr(?: inbounds)? %(struct\\.[A-Za-z0-9$._-]+)(?:,| )");
  std::string result;
  for (LLVMUseRef use = LLVMGetFirstUse(parameter); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (!LLVMIsAGetElementPtrInst(user) || LLVMGetOperand(user, 0) != parameter)
      continue;
    std::smatch match;
    const std::string user_ir = printed(user);
    if (!std::regex_search(user_ir, match, typed_gep))
      continue;
    if (!result.empty() && result != match[1].str())
      return {};
    result = match[1].str();
  }
  return result;
}

bool value_depends_on(LLVMValueRef value, LLVMValueRef source,
                      std::vector<LLVMValueRef> &seen) {
  if (value == source)
    return true;
  if (std::find(seen.begin(), seen.end(), value) != seen.end())
    return false;
  seen.push_back(value);
  const int operands = LLVMGetNumOperands(value);
  for (int index = 0; index < operands; ++index)
    if (value_depends_on(
            LLVMGetOperand(value, static_cast<unsigned>(index)), source,
            seen))
      return true;
  return false;
}

bool pure_pointer_identity_consumer(
    LLVMValueRef function, unsigned parameter_index,
    unsigned &source_instruction_count) {
  if (!LLVMGetFirstBasicBlock(function) ||
      LLVMGetNextBasicBlock(LLVMGetFirstBasicBlock(function)) ||
      LLVMCountParams(function) != 1 || parameter_index != 0)
    return false;
  LLVMValueRef parameter = LLVMGetParam(function, parameter_index);
  LLVMValueRef pointer_integer = nullptr;
  LLVMValueRef returned_pointer = nullptr;
  unsigned instructions = 0;
  unsigned parameter_uses = 0;
  unsigned returns = 0;
  for (LLVMUseRef use = LLVMGetFirstUse(parameter); use;
       use = LLVMGetNextUse(use)) {
    LLVMValueRef user = LLVMGetUser(use);
    if (debug_intrinsic_call(user))
      continue;
    ++parameter_uses;
    if (!LLVMIsAPtrToIntInst(user) || pointer_integer)
      return false;
    pointer_integer = user;
  }
  for (LLVMValueRef instruction =
           LLVMGetFirstInstruction(LLVMGetFirstBasicBlock(function));
       instruction; instruction = LLVMGetNextInstruction(instruction)) {
    if (debug_intrinsic_call(instruction))
      continue;
    ++instructions;
    if (instructions > 12)
      return false;
    if (LLVMIsAPtrToIntInst(instruction) ||
        LLVMIsABinaryOperator(instruction) ||
        LLVMIsAGetElementPtrInst(instruction))
      continue;
    if (LLVMIsAReturnInst(instruction)) {
      if (LLVMGetNumOperands(instruction) != 1 || ++returns != 1)
        return false;
      returned_pointer = LLVMGetOperand(instruction, 0);
      continue;
    }
    return false;
  }
  if (parameter_uses != 1 || !pointer_integer || returns != 1 ||
      !LLVMIsAGetElementPtrInst(returned_pointer))
    return false;
  std::vector<LLVMValueRef> seen;
  if (!value_depends_on(returned_pointer, pointer_integer, seen))
    return false;
  source_instruction_count = instructions;
  return true;
}

std::string symbol_fragment(const std::string &value) {
  std::string result = value;
  std::replace_if(result.begin(), result.end(), [](unsigned char character) {
    return !(character == '_' ||
             (character >= 'a' && character <= 'z') ||
             (character >= 'A' && character <= 'Z') ||
             (character >= '0' && character <= '9'));
  }, '_');
  return result;
}

LLVMBasicBlockRef unique_invariant_failure_block(
    LLVMValueRef function, LLVMValueRef &failure_effect) {
  std::vector<std::pair<LLVMBasicBlockRef, LLVMValueRef>> candidates;
  for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
       block = LLVMGetNextBasicBlock(block)) {
    LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
    if (!terminator || !LLVMIsAUnreachableInst(terminator))
      continue;
    LLVMValueRef effect = nullptr;
    bool admissible = true;
    for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
         instruction; instruction = LLVMGetNextInstruction(instruction)) {
      if (instruction == terminator || debug_intrinsic_call(instruction))
        continue;
      if (!LLVMIsACallInst(instruction)) {
        admissible = false;
        break;
      }
      LLVMValueRef callee = LLVMGetCalledValue(instruction);
      if (!callee || !LLVMIsAFunction(callee) || effect ||
          name(callee).rfind("__ebpfos_koperation_", 0) != 0) {
        admissible = false;
        break;
      }
      effect = callee;
    }
    if (admissible && effect)
      candidates.push_back({block, effect});
  }
  if (candidates.empty())
    return nullptr;
  failure_effect = candidates.front().second;
  for (const auto &candidate : candidates)
    if (candidate.second != failure_effect)
      return nullptr;
  for (LLVMValueRef instruction =
           LLVMGetFirstInstruction(candidates.front().first);
       instruction && LLVMIsAPHINode(instruction);
       instruction = LLVMGetNextInstruction(instruction))
    return nullptr;
  return candidates.front().first;
}

int direct_parameter_index(LLVMValueRef function, LLVMValueRef value);

std::vector<ArenaMemberPointer> discover_arena_member_pointers(
    LLVMContextRef context, LLVMModuleRef module,
    const MutableObjectPropagation &propagation) {
  if (!propagation.loop_progress_consumer ||
      LLVMCountParams(propagation.loop_progress_consumer) != 1)
    fail("eBPFOS arena member-pointer root is invalid");
  struct Pending {
    LLVMValueRef function;
    unsigned parameter_index;
    std::string object_type_name;
    std::vector<std::string> source_functions;
  };
  std::vector<Pending> pending{{
      propagation.loop_progress_consumer, 0,
      propagation.object_type_name,
      {name(propagation.loop_progress_consumer)}}};

  std::map<LLVMValueRef, std::set<unsigned>> aggregate_copy_outputs;
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function))
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block))
      for (LLVMValueRef copy = LLVMGetFirstInstruction(block); copy;
           copy = LLVMGetNextInstruction(copy)) {
        if (!LLVMIsACallInst(copy) || LLVMGetNumArgOperands(copy) < 3)
          continue;
        LLVMValueRef intrinsic = LLVMGetCalledValue(copy);
        if (!intrinsic || !LLVMIsAFunction(intrinsic))
          continue;
        const std::string intrinsic_name = name(intrinsic);
        if (intrinsic_name.rfind("llvm.memcpy.", 0) != 0 &&
            intrinsic_name.rfind("llvm.memmove.", 0) != 0 &&
            intrinsic_name.rfind(
                "__ebpfos_component_llvm_memcpy_", 0) != 0 &&
            intrinsic_name.rfind(
                "__ebpfos_component_llvm_memmove_", 0) != 0)
          continue;
        LLVMValueRef extent = LLVMGetArgOperand(copy, 2);
        if (!LLVMIsAConstantInt(extent) ||
            LLVMConstIntGetZExtValue(extent) < 8)
          continue;
        const int parameter = direct_parameter_index(
            function, LLVMGetArgOperand(copy, 0));
        if (parameter >= 0)
          aggregate_copy_outputs[function].insert(
              static_cast<unsigned>(parameter));
      }

  // A stack aggregate populated by a real source memcpy and then passed to a
  // typed callee is another provenance carrier.  This is how out-parameters
  // such as aggregate lookup results preserve their pointer words: seed the
  // callee from the actual copy edge, then let the same member-load analysis
  // and runtime arena bounds checks authenticate each dereferenced word.
  // Merely passing an alloca is insufficient; the preceding exact destination
  // copy is the source effect that makes this a carrier.
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
          continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        if (!callee || !LLVMIsAFunction(callee) ||
            !LLVMGetFirstBasicBlock(callee))
          continue;
        LLVMTypeRef result_type = LLVMGetReturnType(
            LLVMGlobalGetValueType(callee));
        if (LLVMGetTypeKind(result_type) != 8 ||
            LLVMGetIntTypeWidth(result_type) != 32)
          continue;
        for (unsigned parameter_index = 0;
             parameter_index < LLVMCountParams(callee) &&
             parameter_index < LLVMGetNumArgOperands(call);
             ++parameter_index) {
          LLVMValueRef argument = LLVMGetArgOperand(call, parameter_index);
          LLVMValueRef alloca = argument;
          while (alloca && LLVMIsAGetElementPtrInst(alloca))
            alloca = LLVMGetOperand(alloca, 0);
          if (!alloca || !LLVMIsAAllocaInst(alloca))
            continue;
          bool copied_before_call = false;
          for (LLVMUseRef use = LLVMGetFirstUse(alloca); use;
               use = LLVMGetNextUse(use)) {
            LLVMValueRef copy = LLVMGetUser(use);
            if (!LLVMIsACallInst(copy) ||
                instruction_ordinal(caller, copy) >=
                    instruction_ordinal(caller, call))
              continue;
            LLVMValueRef copy_callee = LLVMGetCalledValue(copy);
            if (!copy_callee || !LLVMIsAFunction(copy_callee))
              continue;
            const std::string copy_name = name(copy_callee);
            if (copy_name.rfind("llvm.memcpy.", 0) == 0 &&
                LLVMGetNumArgOperands(copy) >= 3) {
              unsigned destination_depth = 0;
              LLVMValueRef extent = LLVMGetArgOperand(copy, 2);
              if (exact_pointer_projection(
                      LLVMGetArgOperand(copy, 0), alloca,
                      destination_depth) &&
                  LLVMIsAConstantInt(extent) &&
                  LLVMConstIntGetZExtValue(extent) >= 8) {
                copied_before_call = true;
                break;
              }
            }
            const auto outputs = aggregate_copy_outputs.find(copy_callee);
            if (outputs == aggregate_copy_outputs.end())
              continue;
            for (unsigned output_index : outputs->second) {
              if (output_index >= LLVMGetNumArgOperands(copy))
                continue;
              unsigned destination_depth = 0;
              if (exact_pointer_projection(
                      LLVMGetArgOperand(copy, output_index), alloca,
                      destination_depth)) {
                copied_before_call = true;
                break;
              }
            }
            if (copied_before_call)
              break;
          }
          if (!copied_before_call)
            continue;
          LLVMValueRef parameter = LLVMGetParam(callee, parameter_index);
          const std::string object_type_name =
              parameter_object_type_name(parameter);
          if (object_type_name.empty())
            continue;
          pending.push_back({callee, parameter_index, object_type_name,
                             {name(caller), name(callee)}});
        }
      }
    }
  }
  std::vector<std::pair<LLVMValueRef, unsigned>> seen;
  std::vector<ArenaMemberPointer> relations;
  const std::regex object_pattern(
      "getelementptr[^\\n]*%(struct\\.[A-Za-z0-9$._-]+)");
  for (size_t pending_index = 0; pending_index < pending.size();
       ++pending_index) {
    const Pending current = pending[pending_index];
    const std::pair<LLVMValueRef, unsigned> key{
        current.function, current.parameter_index};
    if (std::find(seen.begin(), seen.end(), key) != seen.end())
      continue;
    seen.push_back(key);
    LLVMValueRef parameter =
        LLVMGetParam(current.function, current.parameter_index);
    const bool typed_source = parameter_has_object_type(
        parameter, current.object_type_name);
    LLVMValueRef failure_effect = nullptr;
    LLVMBasicBlockRef failure_block = typed_source
        ? unique_invariant_failure_block(current.function, failure_effect)
        : nullptr;
    if (typed_source) {
      // Return width is not an errno contract.  Reuse only a failure effect
      // already present in the source CFG; synthesizing -EFAULT here would
      // alter valid boolean, count, enum, flags, and object-id functions.
      if (!failure_block || !failure_effect)
        continue;
      for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(current.function);
           block; block = LLVMGetNextBasicBlock(block)) {
        for (LLVMValueRef load = LLVMGetFirstInstruction(block); load;
             load = LLVMGetNextInstruction(load)) {
          if (!LLVMIsALoadInst(load) ||
              LLVMTypeOf(load) != LLVMTypeOf(parameter))
            continue;
          LLVMValueRef address = LLVMGetOperand(load, 0);
          LLVMValueRef parent_load = nullptr;
          unsigned member_pointer_depth = 0;
          if (!exact_arena_member_projection(
                  address, parameter, parent_load,
                  member_pointer_depth))
            continue;
          std::smatch source_match;
          const std::string address_ir = printed(address);
          if (!std::regex_search(address_ir, source_match,
                                 object_pattern))
            continue;
          const std::string source_object_type_name = source_match[1].str();
          if (member_pointer_depth == 1 &&
              source_object_type_name != current.object_type_name)
            continue;
          LLVMTypeRef object_type = nullptr;
          std::string object_type_name;
          std::vector<LLVMValueRef> typed_geps;
          bool admissible = true;
          for (LLVMUseRef use = LLVMGetFirstUse(load); use;
               use = LLVMGetNextUse(use)) {
            LLVMValueRef user = LLVMGetUser(use);
            if (debug_intrinsic_call(user))
              continue;
            // Calls and comparisons may observe the same pointer word, but
            // they do not change the typed object whose GEPs require arena
            // materialization.  The bounds branch is inserted immediately
            // after the load, so these uses remain dominated by validation.
            if (LLVMIsACallInst(user) || LLVMIsAICmpInst(user))
              continue;
            if (!LLVMIsAGetElementPtrInst(user) ||
                LLVMGetOperand(user, 0) != load) {
              admissible = false;
              break;
            }
            std::smatch object_match;
            const std::string user_ir = printed(user);
            if (!std::regex_search(user_ir, object_match,
                                   object_pattern)) {
              admissible = false;
              break;
            }
            LLVMTypeRef candidate_type = LLVMGetGEPSourceElementType(user);
            const std::string candidate_name = object_match[1].str();
            if (candidate_name == source_object_type_name ||
                (object_type && object_type != candidate_type) ||
                (!object_type_name.empty() &&
                 object_type_name != candidate_name)) {
              admissible = false;
              break;
            }
            object_type = candidate_type;
            object_type_name = candidate_name;
            typed_geps.push_back(user);
          }
          if (!admissible || typed_geps.empty() || !object_type)
            continue;
          ArenaMemberPointer relation;
          relation.function = current.function;
          relation.load = load;
          relation.parent_load = parent_load;
          relation.failure_effect = failure_effect;
          relation.failure_block = failure_block;
          relation.object_type = object_type;
          relation.member_pointer_depth = member_pointer_depth;
          relation.source_parameter_index = current.parameter_index;
          relation.load_instruction_ordinal =
              instruction_ordinal(current.function, load);
          relation.source_object_type_name = source_object_type_name;
          relation.object_type_name = object_type_name;
          relation.object_span = LLVMABISizeOfType(
              LLVMGetModuleDataLayout(module), object_type);
          relation.source_functions = current.source_functions;
          relation.typed_geps = std::move(typed_geps);
          if (!relation.load_instruction_ordinal || relation.object_span < 8)
            fail("eBPFOS arena member-pointer extent is invalid");
          relations.push_back(std::move(relation));
        }
      }
    }
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(current.function);
         block; block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
          continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        if (!callee || !LLVMIsAFunction(callee) ||
            !LLVMGetFirstBasicBlock(callee))
          continue;
        for (unsigned callee_parameter = 0;
             callee_parameter < LLVMCountParams(callee) &&
             callee_parameter <
                 static_cast<unsigned>(LLVMGetNumOperands(call));
             ++callee_parameter) {
          unsigned projection_depth = 0;
          if (!exact_pointer_projection(
                  LLVMGetOperand(call, callee_parameter), parameter,
                  projection_depth))
            continue;
          const std::string callee_object_type_name =
              parameter_object_type_name(
                  LLVMGetParam(callee, callee_parameter));
          if (callee_object_type_name.empty())
            continue;
          std::vector<std::string> source_functions =
              current.source_functions;
          source_functions.push_back(name(callee));
          pending.push_back(
              {callee, callee_parameter, callee_object_type_name,
               std::move(source_functions)});
        }
      }
    }
  }
  std::sort(relations.begin(), relations.end(),
            [](const ArenaMemberPointer &left,
               const ArenaMemberPointer &right) {
              if (left.member_pointer_depth != right.member_pointer_depth)
                return left.member_pointer_depth < right.member_pointer_depth;
              if (name(left.function) != name(right.function))
                return name(left.function) < name(right.function);
              if (left.load_instruction_ordinal !=
                  right.load_instruction_ordinal)
                return left.load_instruction_ordinal <
                       right.load_instruction_ordinal;
              return left.object_type_name < right.object_type_name;
            });
  for (size_t index = 1; index < relations.size(); ++index)
    if (relations[index - 1].load == relations[index].load)
      fail("eBPFOS arena member-pointer relation is ambiguous");
  for (const ArenaMemberPointer &relation : relations) {
    if (relation.member_pointer_depth == 1) {
      if (relation.parent_load ||
          relation.source_object_type_name.empty())
        fail("eBPFOS arena member-pointer root lineage is invalid");
      continue;
    }
    std::vector<const ArenaMemberPointer *> parents;
    for (const ArenaMemberPointer &candidate : relations)
      if (candidate.load == relation.parent_load)
        parents.push_back(&candidate);
    if (parents.size() != 1 ||
        parents.front()->function != relation.function ||
        parents.front()->member_pointer_depth + 1 !=
            relation.member_pointer_depth ||
        parents.front()->object_type_name !=
            relation.source_object_type_name ||
        parents.front()->source_parameter_index !=
            relation.source_parameter_index ||
        parents.front()->source_functions != relation.source_functions)
      fail("eBPFOS arena member-pointer parent lineage is invalid");
  }
  return relations;
}

std::string arena_member_pointer_identity(
    const ArenaMemberPointer &relation) {
  return "llvm-source-arena-member-pointer:" + name(relation.function) +
      ":" + std::to_string(relation.load_instruction_ordinal) + ":" +
      relation.object_type_name;
}

void materialize_arena_member_pointers(
    LLVMContextRef context, LLVMModuleRef module,
    uint64_t runtime_virtual_base, uint64_t runtime_bytes,
    std::vector<ArenaMemberPointer> &relations) {
  for (ArenaMemberPointer &relation : relations) {
    if (!relation.function || !relation.load ||
        !relation.failure_block || relation.typed_geps.empty() ||
        !relation.member_pointer_depth ||
        relation.object_span > runtime_bytes)
      fail("eBPFOS arena member-pointer identity is incomplete");
    relation.relocation_symbol =
        "__ebpfos_successor_member_pointer_arena_root_" +
        symbol_fragment(name(relation.function)) + "_" +
        std::to_string(relation.load_instruction_ordinal);
    if (LLVMGetNamedGlobal(module, relation.relocation_symbol.c_str()))
      fail("eBPFOS arena member-pointer root is ambiguous");
    LLVMValueRef arena_root = LLVMAddGlobal(
        module, LLVMInt8TypeInContext(context),
        relation.relocation_symbol.c_str());
    LLVMBasicBlockRef source_block =
        LLVMGetInstructionParent(relation.load);
    if (!source_block || source_block == relation.failure_block)
      fail("eBPFOS arena member-pointer source block is invalid");
    std::vector<LLVMValueRef> moved;
    for (LLVMValueRef instruction = LLVMGetNextInstruction(relation.load);
         instruction; instruction = LLVMGetNextInstruction(instruction))
      moved.push_back(instruction);
    if (moved.empty() ||
        moved.back() != LLVMGetBasicBlockTerminator(source_block))
      fail("eBPFOS arena member-pointer continuation is incomplete");
    LLVMValueRef terminator = moved.back();
    std::vector<LLVMBasicBlockRef> successors;
    for (unsigned index = 0; index < LLVMGetNumSuccessors(terminator);
         ++index)
      successors.push_back(LLVMGetSuccessor(terminator, index));
    for (LLVMValueRef instruction : moved)
      LLVMInstructionRemoveFromParent(instruction);

    LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
    LLVMPositionBuilderAtEnd(builder, source_block);
    LLVMValueRef offset = build_arena_offset(
        context, builder, relation.load, runtime_virtual_base,
        "ebpfos.member.pointer.arena.offset");
    LLVMValueRef limit = LLVMConstInt(
        LLVMInt64TypeInContext(context),
        runtime_bytes - relation.object_span, 0);
    LLVMValueRef outside = LLVMBuildICmp(
        builder, 34, offset, limit,
        "ebpfos.member.pointer.outside.arena");
    LLVMBasicBlockRef valid_block = LLVMAppendBasicBlockInContext(
        context, relation.function, "ebpfos.member.pointer.valid");
    LLVMBuildCondBr(builder, outside, relation.failure_block, valid_block);
    for (LLVMBasicBlockRef successor : successors)
      redirect_phi_predecessor(context, successor, source_block, valid_block);

    LLVMPositionBuilderAtEnd(builder, valid_block);
    LLVMValueRef typed = build_mutable_arena_pointer(
        context, builder, arena_root, offset,
        "ebpfos.member.mutable.object");
    for (LLVMValueRef user : relation.typed_geps) {
      if (LLVMGetOperand(user, 0) != relation.load)
        fail("eBPFOS arena member-pointer typed use changed");
      LLVMSetOperand(user, 0, typed);
    }
    for (LLVMValueRef instruction : moved)
      LLVMInsertIntoBuilder(builder, instruction);
    LLVMDisposeBuilder(builder);
  }
}

std::vector<ArenaPointerIdentity> materialize_arena_pointer_identities(
    LLVMContextRef context, LLVMModuleRef module,
    const MutableObjectPropagation &propagation,
    uint64_t runtime_virtual_base) {
  if (!propagation.loop_progress_consumer ||
      LLVMCountParams(propagation.loop_progress_consumer) != 1)
    fail("eBPFOS mutable pointer-identity root is invalid");
  struct Pending {
    LLVMValueRef function;
    unsigned parameter_index;
    std::vector<std::string> source_functions;
  };
  std::vector<Pending> pending{{
      propagation.loop_progress_consumer, 0,
      {name(propagation.loop_progress_consumer)}}};
  std::vector<std::pair<LLVMValueRef, unsigned>> seen;
  std::vector<ArenaPointerIdentity> relations;
  for (size_t pending_index = 0; pending_index < pending.size();
       ++pending_index) {
    const Pending current = pending[pending_index];
    const std::pair<LLVMValueRef, unsigned> key{
        current.function, current.parameter_index};
    if (std::find(seen.begin(), seen.end(), key) != seen.end())
      continue;
    seen.push_back(key);
    LLVMValueRef parameter =
        LLVMGetParam(current.function, current.parameter_index);
    const bool typed_mutable_object =
        parameter_has_object_type(parameter, propagation.object_type_name);
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(current.function);
         block; block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
          continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        if (!callee || !LLVMIsAFunction(callee) ||
            !LLVMGetFirstBasicBlock(callee))
          continue;
        for (unsigned callee_parameter = 0;
             callee_parameter < LLVMCountParams(callee) &&
             callee_parameter <
                 static_cast<unsigned>(LLVMGetNumOperands(call));
             ++callee_parameter) {
          LLVMValueRef argument = LLVMGetOperand(call, callee_parameter);
          unsigned projection_depth = 0;
          const bool projected = exact_pointer_projection(
              argument, parameter, projection_depth);
          unsigned consumer_instructions = 0;
          if (typed_mutable_object && projected &&
              pure_pointer_identity_consumer(
                  callee, callee_parameter, consumer_instructions)) {
            ArenaPointerIdentity relation;
            relation.caller = current.function;
            relation.callee = callee;
            relation.call = call;
            relation.source_parameter_index = current.parameter_index;
            relation.call_instruction_ordinal =
                instruction_ordinal(current.function, call);
            relation.identity_consumer_instruction_count =
                consumer_instructions;
            relation.object_type_name = propagation.object_type_name;
            relation.source_functions = current.source_functions;
            if (!relation.call_instruction_ordinal)
              fail("eBPFOS arena pointer-identity call is absent");
            relations.push_back(std::move(relation));
          } else if (argument == parameter) {
            std::vector<std::string> source_functions =
                current.source_functions;
            source_functions.push_back(name(callee));
            pending.push_back(
                {callee, callee_parameter, std::move(source_functions)});
          }
        }
      }
    }
  }
  if (relations.empty())
    fail("eBPFOS source-derived arena pointer identity is absent");
  std::sort(relations.begin(), relations.end(),
            [](const ArenaPointerIdentity &left,
               const ArenaPointerIdentity &right) {
              if (name(left.caller) != name(right.caller))
                return name(left.caller) < name(right.caller);
              if (left.call_instruction_ordinal !=
                  right.call_instruction_ordinal)
                return left.call_instruction_ordinal <
                       right.call_instruction_ordinal;
              return name(left.callee) < name(right.callee);
            });
  for (size_t index = 0; index < relations.size(); ++index) {
    ArenaPointerIdentity &relation = relations[index];
    if (index && relations[index - 1].call == relation.call)
      fail("eBPFOS arena pointer-identity relation is ambiguous");
    relation.relocation_symbol =
        "__ebpfos_successor_pointer_identity_arena_root_" +
        symbol_fragment(name(relation.caller)) + "_" +
        std::to_string(relation.call_instruction_ordinal);
    if (LLVMGetNamedGlobal(module, relation.relocation_symbol.c_str()))
      fail("eBPFOS arena pointer-identity root is ambiguous");
    LLVMValueRef arena_root = LLVMAddGlobal(
        module, LLVMInt8TypeInContext(context),
        relation.relocation_symbol.c_str());
    LLVMValueRef argument = LLVMGetOperand(relation.call, 0);
    LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
    LLVMPositionBuilderBefore(builder, relation.call);
    LLVMTypeRef integer_type = LLVMInt64TypeInContext(context);
    LLVMValueRef raw = LLVMBuildPtrToInt(
        builder, argument, integer_type, "ebpfos.identity.raw.pointer");
    LLVMValueRef base = LLVMBuildPtrToInt(
        builder, arena_root, integer_type, "ebpfos.identity.arena.base");
    LLVMValueRef offset = LLVMBuildSub(
        builder, raw, base, "ebpfos.identity.arena.offset");
    LLVMValueRef canonical = LLVMBuildAdd(
        builder, offset,
        LLVMConstInt(integer_type, runtime_virtual_base, 0),
        "ebpfos.identity.canonical.address");
    LLVMValueRef token = LLVMBuildIntToPtr(
        builder, canonical, LLVMTypeOf(argument),
        "ebpfos.identity.pointer.token");
    LLVMSetOperand(relation.call, 0, token);
    LLVMDisposeBuilder(builder);
  }
  return relations;
}

uint64_t branch_instruction_count(LLVMValueRef function) {
  uint64_t count = 0;
  for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
       block = LLVMGetNextBasicBlock(block))
    for (LLVMValueRef instruction = LLVMGetFirstInstruction(block); instruction;
         instruction = LLVMGetNextInstruction(instruction))
      count += LLVMIsABranchInst(instruction) != nullptr;
  return count;
}

// These declarations name stable runtime allocations, not scalar-to-pointer
// conversions. The loader must bind each declaration to one owned segment.
void emit_runtime_object_roots(std::ostream &out, LLVMModuleRef module,
                               uint64_t runtime_base, uint64_t runtime_bytes) {
  const std::string prefix = ".ebpfos.runtime-object.";
  out << "  \"runtime_object_roots\": [";
  bool first = true;
  for (LLVMValueRef global = LLVMGetFirstGlobal(module); global;
       global = LLVMGetNextGlobal(global)) {
    const char *raw = LLVMGetSection(global);
    const std::string section = raw ? raw : "";
    if (section.compare(0, prefix.size(), prefix) != 0)
      continue;
    const std::string segment = section.substr(prefix.size());
    char *type_text = LLVMPrintTypeToString(LLVMGlobalGetValueType(global));
    const std::string type = type_text ? type_text : "";
    LLVMDisposeMessage(type_text);
    if (LLVMGetInitializer(global) || LLVMIsGlobalConstant(global) ||
        !std::regex_match(segment, std::regex("[A-Za-z0-9_.:-]+")) ||
        !std::regex_match(type, std::regex("\\[[0-9]+ x i8\\]")))
      fail("eBPFOS runtime object root must be an external writable byte array");
    const uint64_t minimum = LLVMABISizeOfType(
        LLVMGetModuleDataLayout(module), LLVMGlobalGetValueType(global));
    if (minimum > runtime_bytes)
      fail("eBPFOS runtime object root exceeds its arena");
    if (!first) out << ",";
    first = false;
    out << "\n    {\"identity\":\"llvm-runtime-object-root:" << escape(name(global))
        << "\",\"arena_root_symbol\":\"" << escape(name(global))
        << "\",\"runtime_segment\":\"" << escape(segment)
        << "\",\"minimum_bytes\":" << minimum
        << ",\"runtime_virtual_base\":" << runtime_base
        << ",\"runtime_arena_bytes\":" << runtime_bytes
        << ",\"mutability\":\"successor-owned-writable-arena\""
        << ",\"object_lifetime\":\"runtime-segment\""
        << ",\"lowering_count_policy\":\"canonical-bpf-relocation-closure\"}";
  }
  out << "\n  ],\n";
}

// ---------------------------------------------------------------------------
// Guarded pointer/integer address conversions.
//
// A source function that converts one of its own pointer parameters into an
// integer address compiles to a plain register copy, so the canonical BPF
// operand keeps its pointer type and the upstream verifier refuses the integer
// arithmetic that follows -- even where the callee has already excluded the
// NULL callers itself. This relation authenticates, from the source LLVM
// alone, the two facts such a site needs:
//
//   * every path from the function entry to the conversion crosses an edge on
//     which the converted parameter is proved non-NULL, so the conversion is
//     unreachable whenever a caller passed NULL; and
//   * the integer the conversion produces is consumed only as an integer. It
//     may index a getelementptr, whose result takes the base operand's
//     provenance, but it never becomes a dereferenced pointer of its own, so
//     projecting it to an unknown scalar removes no access check.
//
// It also records what every call site passes in that parameter, so a consumer
// intersects per-call object identities over the call forest it actually
// retains instead of over the whole source module. Nothing here rewrites IR:
// the relation is evidence, and the runtime value of the conversion is
// unchanged.
// ---------------------------------------------------------------------------

// One source function that calls the converting function, with the weakest
// class any of its calls passes in the converted parameter.
struct PointerIntegerCaller {
    std::string function;
    uint64_t call_count = 0;
    std::string argument_class;
    std::string object_identity;
};

struct GuardedPointerIntegerConversion {
    LLVMValueRef function = nullptr;
    std::string function_name;
    unsigned parameter_index = 0;
    unsigned conversion_instruction_ordinal = 0;
    unsigned conversion_bits = 0;
    unsigned guard_compare_instruction_ordinal = 0;
    unsigned guard_branch_instruction_ordinal = 0;
    unsigned guard_predicate = 0;
    uint64_t guard_lower_bound = 0;
    unsigned guard_nonnull_successor_index = 0;
    unsigned integer_use_instruction_count = 0;
    unsigned address_influencing_gep_count = 0;
    std::vector<unsigned> address_influencing_base_address_spaces;
    bool address_taken = false;
    uint64_t call_site_count = 0;
    uint64_t null_constant_call_sites = 0;
    uint64_t object_pointer_call_sites = 0;
    uint64_t integer_derived_call_sites = 0;
    uint64_t unclassified_call_sites = 0;
    bool callers_complete = false;
    std::vector<PointerIntegerCaller> callers;
};

std::string llvm_unsigned_predicate_name(unsigned predicate) {
    switch (predicate) {
    case 32: return "eq";
    case 33: return "ne";
    case 34: return "ugt";
    case 35: return "uge";
    case 36: return "ult";
    case 37: return "ule";
    default: return "";
    }
}

// A pointer-typed constant with a known address value: a null pointer, an
// inttoptr of a constant, or a plain constant integer operand.
bool constant_pointer_address(LLVMValueRef value, uint64_t &address) {
    static constexpr unsigned llvm_inttoptr_opcode = 40;
    if (!value)
        return false;
    if (LLVMIsAConstantInt(value)) {
        address = LLVMConstIntGetZExtValue(value);
        return true;
    }
    if (LLVMIsAConstantExpr(value) &&
        LLVMGetConstOpcode(value) == llvm_inttoptr_opcode &&
        LLVMGetNumOperands(value) == 1 &&
        LLVMIsAConstantInt(LLVMGetOperand(value, 0))) {
        address = LLVMConstIntGetZExtValue(LLVMGetOperand(value, 0));
        return true;
    }
    if (LLVMIsNull(value)) {
        address = 0;
        return true;
    }
    return false;
}

// The integer a ptrtoint produces must stay an integer: it must never
// materialize a pointer of its own. It may still index a getelementptr, and a
// getelementptr index does determine a dereferenced address, so those uses are
// counted and their base address spaces reported rather than waved through.
// Proving such an access safe needs the base's type at the canonical-BPF
// level, which the source cannot see; see the handoff's integration contract.
bool pointer_integer_closure_is_scalar(LLVMValueRef conversion,
                                       unsigned &closure_instructions,
                                       unsigned &address_influencing_geps,
                                       std::vector<unsigned> &base_spaces) {
    static constexpr unsigned maximum_pointer_integer_closure = 512;
    static constexpr unsigned llvm_getelementptr_opcode = 29;
    static constexpr unsigned llvm_icmp_opcode = 42;
    static constexpr unsigned llvm_pointer_type_kind = 12;
    static const std::vector<unsigned> integer_opcodes = {
        8,  /* add */   10, /* sub */   12, /* mul */
        20, /* shl */   21, /* lshr */  22, /* ashr */
        23, /* and */   24, /* or */    25, /* xor */
        30, /* trunc */ 31, /* zext */  32, /* sext */
        44, /* phi */   46, /* select */
    };
    address_influencing_geps = 0;
    base_spaces.clear();
    std::vector<LLVMValueRef> pending{conversion};
    std::vector<LLVMValueRef> seen;
    while (!pending.empty()) {
        LLVMValueRef value = pending.back();
        pending.pop_back();
        if (std::find(seen.begin(), seen.end(), value) != seen.end())
            continue;
        seen.push_back(value);
        if (seen.size() > maximum_pointer_integer_closure)
            return false;
        for (LLVMValueRef user : value_users(value)) {
            const unsigned opcode = LLVMGetInstructionOpcode(user);
            if (opcode == llvm_getelementptr_opcode) {
                LLVMValueRef base = LLVMGetOperand(user, 0);
                if (base == value)
                    return false;
                ++address_influencing_geps;
                LLVMTypeRef type = LLVMTypeOf(base);
                if (LLVMGetTypeKind(type) != llvm_pointer_type_kind)
                    return false;
                base_spaces.push_back(LLVMGetPointerAddressSpace(type));
                continue;
            }
            if (opcode == llvm_icmp_opcode)
                continue;
            if (std::find(integer_opcodes.begin(), integer_opcodes.end(),
                          opcode) == integer_opcodes.end())
                return false;
            pending.push_back(user);
        }
    }
    std::sort(base_spaces.begin(), base_spaces.end());
    base_spaces.erase(std::unique(base_spaces.begin(), base_spaces.end()),
                      base_spaces.end());
    closure_instructions = static_cast<unsigned>(seen.size()) - 1;
    return true;
}

bool block_reaches_without_edge(LLVMValueRef function,
                                LLVMBasicBlockRef target,
                                LLVMValueRef removed_branch,
                                unsigned removed_successor) {
    LLVMBasicBlockRef entry = LLVMGetFirstBasicBlock(function);
    if (!entry)
        return true;
    std::vector<LLVMBasicBlockRef> pending{entry};
    std::vector<LLVMBasicBlockRef> seen;
    while (!pending.empty()) {
        LLVMBasicBlockRef block = pending.back();
        pending.pop_back();
        if (block == target)
            return true;
        if (std::find(seen.begin(), seen.end(), block) != seen.end())
            continue;
        seen.push_back(block);
        LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
        if (!terminator)
            continue;
        for (unsigned index = 0; index < LLVMGetNumSuccessors(terminator);
             ++index) {
            if (terminator == removed_branch && index == removed_successor)
                continue;
            pending.push_back(LLVMGetSuccessor(terminator, index));
        }
    }
    return false;
}

// Find a conditional branch on an unsigned comparison of this parameter whose
// non-NULL edge every entry path to the conversion must cross. Signed
// predicates are refused: a kernel virtual address is negative when read as a
// signed integer, so a signed bound proves nothing about NULL.
bool parameter_nonnull_guard(LLVMValueRef function, LLVMValueRef parameter,
                             LLVMBasicBlockRef target,
                             GuardedPointerIntegerConversion &relation) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
        LLVMValueRef branch = LLVMGetBasicBlockTerminator(block);
        if (!branch || !LLVMIsABranchInst(branch) ||
            LLVMGetNumSuccessors(branch) != 2)
            continue;
        LLVMValueRef compare = LLVMGetOperand(branch, 0);
        if (!compare || !LLVMIsAICmpInst(compare))
            continue;
        LLVMValueRef left = LLVMGetOperand(compare, 0);
        LLVMValueRef right = LLVMGetOperand(compare, 1);
        unsigned predicate = LLVMGetICmpPredicate(compare);
        uint64_t bound = 0;
        if (left == parameter && right != parameter) {
            if (!constant_pointer_address(right, bound))
                continue;
        } else if (right == parameter && left != parameter) {
            if (!constant_pointer_address(left, bound))
                continue;
            switch (predicate) {
            case 34: predicate = 36; break;
            case 35: predicate = 37; break;
            case 36: predicate = 34; break;
            case 37: predicate = 35; break;
            default: break;
            }
        } else {
            continue;
        }
        unsigned nonnull_successor = 0;
        uint64_t lower_bound = 0;
        switch (predicate) {
        case 32: /* parameter == bound */
            if (!bound)
                nonnull_successor = 1, lower_bound = 1;
            else
                nonnull_successor = 0, lower_bound = bound;
            break;
        case 33: /* parameter != bound */
            if (bound)
                continue;
            nonnull_successor = 0;
            lower_bound = 1;
            break;
        case 36: /* parameter <u bound; the false edge proves >=u bound */
            if (!bound)
                continue;
            nonnull_successor = 1;
            lower_bound = bound;
            break;
        case 37: /* parameter <=u bound; the false edge proves >u bound */
            if (bound == UINT64_MAX)
                continue;
            nonnull_successor = 1;
            lower_bound = bound + 1;
            break;
        case 34: /* parameter >u bound */
            if (bound == UINT64_MAX)
                continue;
            nonnull_successor = 0;
            lower_bound = bound + 1;
            break;
        case 35: /* parameter >=u bound */
            if (!bound)
                continue;
            nonnull_successor = 0;
            lower_bound = bound;
            break;
        default:
            continue;
        }
        if (block_reaches_without_edge(function, target, branch,
                                       nonnull_successor))
            continue;
        relation.guard_compare_instruction_ordinal =
            instruction_ordinal(function, compare);
        relation.guard_branch_instruction_ordinal =
            instruction_ordinal(function, branch);
        relation.guard_predicate = LLVMGetICmpPredicate(compare);
        relation.guard_lower_bound = lower_bound;
        relation.guard_nonnull_successor_index = nonnull_successor;
        return true;
    }
    return false;
}

// What a call site hands to the converted parameter. "object-pointer" means
// the value is the address of a source object, however it was obtained;
// "integer-derived-pointer" means an inttoptr made it from a computed integer,
// which is exactly the case a non-NULL bound must not be allowed to license.
std::string call_argument_object_identity(LLVMValueRef caller,
                                          LLVMValueRef argument,
                                          unsigned depth,
                                          std::vector<LLVMValueRef> &seen,
                                          std::string &argument_class) {
    static constexpr unsigned maximum_argument_identity_depth = 4;
    static constexpr unsigned llvm_getelementptr_opcode = 29;
    static constexpr unsigned llvm_inttoptr_opcode = 40;
    static constexpr unsigned llvm_bitcast_opcode = 41;
    static constexpr unsigned llvm_addrspacecast_opcode = 60;
    if (!argument || depth > maximum_argument_identity_depth ||
        std::find(seen.begin(), seen.end(), argument) != seen.end()) {
        argument_class = "unclassified";
        return "unclassified-depth-or-cycle";
    }
    seen.push_back(argument);
    if (LLVMIsNull(argument)) {
        argument_class = "null-constant";
        return "null";
    }
    if (LLVMIsAGlobalVariable(argument)) {
        argument_class = "object-pointer";
        return "global:" + name(argument);
    }
    if (LLVMIsAConstantExpr(argument)) {
        const unsigned opcode = LLVMGetConstOpcode(argument);
        if (opcode == llvm_inttoptr_opcode) {
            argument_class = "integer-derived-pointer";
            return "constant-address";
        }
        if ((opcode == llvm_getelementptr_opcode ||
             opcode == llvm_bitcast_opcode ||
             opcode == llvm_addrspacecast_opcode) &&
            LLVMGetNumOperands(argument) >= 1)
            return call_argument_object_identity(
                caller, LLVMGetOperand(argument, 0), depth + 1, seen,
                argument_class);
        argument_class = "unclassified";
        return "unclassified-constant-opcode:" + std::to_string(opcode);
    }
    for (unsigned index = 0; index < LLVMCountParams(caller); ++index)
        if (LLVMGetParam(caller, index) == argument) {
            argument_class = "object-pointer";
            return "parameter:" + name(caller) + ":" + std::to_string(index);
        }
    if (!LLVMIsAInstruction(argument)) {
        argument_class = "unclassified";
        return "unclassified-non-instruction";
    }
    const unsigned opcode = LLVMGetInstructionOpcode(argument);
    if (opcode == llvm_inttoptr_opcode) {
        argument_class = "integer-derived-pointer";
        return "computed-address:" + name(caller) + ":" +
               std::to_string(instruction_ordinal(caller, argument));
    }
    if (opcode == llvm_getelementptr_opcode ||
        opcode == llvm_bitcast_opcode || opcode == llvm_addrspacecast_opcode)
        return call_argument_object_identity(caller,
                                             LLVMGetOperand(argument, 0),
                                             depth + 1, seen, argument_class);
    if (LLVMIsAAllocaInst(argument)) {
        argument_class = "object-pointer";
        return "stack:" + name(caller) + ":" +
               std::to_string(instruction_ordinal(caller, argument));
    }
    if (LLVMIsALoadInst(argument)) {
        argument_class = "object-pointer";
        return "loaded-pointer";
    }
    if (LLVMIsACallInst(argument)) {
        LLVMValueRef callee = LLVMGetCalledValue(argument);
        argument_class = "object-pointer";
        return "call-result:" +
               (callee && LLVMIsAFunction(callee) ? name(callee)
                                                  : std::string("indirect"));
    }
    if (LLVMIsAPHINode(argument) || LLVMIsASelectInst(argument)) {
        const bool phi = LLVMIsAPHINode(argument) != nullptr;
        const unsigned count =
            phi ? LLVMCountIncoming(argument) : 2U;
        std::vector<std::string> identities;
        bool null_only = true;
        for (unsigned index = 0; index < count; ++index) {
            LLVMValueRef incoming =
                phi ? LLVMGetIncomingValue(argument, index)
                    : LLVMGetOperand(argument, index + 1);
            std::string incoming_class;
            const std::string identity = call_argument_object_identity(
                caller, incoming, depth + 1, seen, incoming_class);
            if (incoming_class == "null-constant")
                continue;
            null_only = false;
            if (incoming_class != "object-pointer") {
                argument_class = incoming_class;
                return identity;
            }
            identities.push_back(identity);
        }
        if (null_only) {
            argument_class = "null-constant";
            return "null";
        }
        std::sort(identities.begin(), identities.end());
        identities.erase(std::unique(identities.begin(), identities.end()),
                         identities.end());
        argument_class = "object-pointer";
        return join_strings(identities, "|");
    }
    argument_class = "unclassified";
    return "unclassified-opcode:" + std::to_string(opcode);
}

// A caller that passes two different classes is reported at its weakest, so a
// consumer never reads a stronger identity than every one of its calls holds.
unsigned pointer_integer_class_rank(const std::string &argument_class) {
    if (argument_class == "null-constant")
        return 0;
    if (argument_class == "object-pointer")
        return 1;
    if (argument_class == "integer-derived-pointer")
        return 2;
    return 3;
}

void classify_pointer_integer_call_sites(
    LLVMValueRef function, unsigned parameter_index,
    GuardedPointerIntegerConversion &relation) {
    static constexpr size_t maximum_reported_callers = 4096;
    std::vector<PointerIntegerCaller> callers;
    for (LLVMValueRef user : value_users(function)) {
        if (!LLVMIsACallInst(user) || LLVMGetCalledValue(user) != function ||
            parameter_index >= LLVMGetNumArgOperands(user)) {
            relation.address_taken = true;
            continue;
        }
        LLVMValueRef caller = LLVMGetBasicBlockParent(
            LLVMGetInstructionParent(user));
        std::vector<LLVMValueRef> seen;
        std::string argument_class = "unclassified";
        const std::string identity = call_argument_object_identity(
            caller, LLVMGetArgOperand(user, parameter_index), 0, seen,
            argument_class);
        ++relation.call_site_count;
        if (argument_class == "null-constant")
            ++relation.null_constant_call_sites;
        else if (argument_class == "object-pointer")
            ++relation.object_pointer_call_sites;
        else if (argument_class == "integer-derived-pointer")
            ++relation.integer_derived_call_sites;
        else
            ++relation.unclassified_call_sites;
        const std::string caller_name = name(caller);
        PointerIntegerCaller *existing = nullptr;
        for (PointerIntegerCaller &candidate : callers)
            if (candidate.function == caller_name)
                existing = &candidate;
        if (!existing) {
            callers.push_back({caller_name, 1, argument_class, identity});
            continue;
        }
        ++existing->call_count;
        if (pointer_integer_class_rank(argument_class) >
            pointer_integer_class_rank(existing->argument_class)) {
            existing->argument_class = argument_class;
            existing->object_identity = identity;
        } else if (argument_class == existing->argument_class &&
                   identity != existing->object_identity) {
            existing->object_identity =
                existing->object_identity < identity
                    ? existing->object_identity + "|" + identity
                    : identity + "|" + existing->object_identity;
        }
    }
    std::sort(callers.begin(), callers.end(),
              [](const PointerIntegerCaller &left,
                 const PointerIntegerCaller &right) {
                  return left.function < right.function;
              });
    relation.callers_complete = callers.size() <= maximum_reported_callers;
    if (relation.callers_complete)
        relation.callers = std::move(callers);
}

// ---------------------------------------------------------------------------
// Arena-owned pointer returns.
//
// The packer models a dropped pointer-returning call with one shared stub. The
// value that stub hands back asserts a representation: the successor stores and
// passes object pointers as arena user addresses, so modelling the return as a
// stored word is right exactly when the callee really does return a
// successor-owned object. This relation decides that from the source, per
// function, instead of assuming it from the `ptr` return type.
//
// A return is arena-owned when every returned value traces to something the
// successor image owns: one of its own globals, an allocation it made, a
// pointer word it stored, or another function with the same property. NULL is
// allowed -- a stored word may be zero. Anything that can name memory the
// successor does not own refuses the function: an inttoptr of a computed
// integer, the result of a function with no body, an inline-asm value, or a
// chain too deep to follow.
// ---------------------------------------------------------------------------

struct KOperationPointerArgument {
    std::string function_name;
    unsigned parameter_index = 0;
    unsigned pointer_use_count = 0;
    std::vector<std::string> descriptor_identities;
};

std::vector<KOperationPointerArgument>
discover_koperation_pointer_arguments(LLVMModuleRef module) {
    static constexpr unsigned llvm_pointer_type_kind = 12;
    std::vector<KOperationPointerArgument> relations;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        if (!LLVMGetFirstBasicBlock(function))
            continue;
        for (unsigned index = 0; index < LLVMCountParams(function); ++index) {
            LLVMValueRef parameter = LLVMGetParam(function, index);
            if (LLVMGetTypeKind(LLVMTypeOf(parameter)) != llvm_pointer_type_kind)
                continue;
            bool safe = true;
            unsigned uses = 0;
            std::vector<std::string> descriptors;
            std::vector<LLVMValueRef> pending = {parameter};
            std::unordered_set<LLVMValueRef> visited;
            while (!pending.empty() && safe) {
                LLVMValueRef value = pending.back();
                pending.pop_back();
                if (!visited.insert(value).second)
                    continue;
                for (LLVMUseRef use = LLVMGetFirstUse(value); use;
                     use = LLVMGetNextUse(use)) {
                    LLVMValueRef user = LLVMGetUser(use);
                    ++uses;
                    const unsigned opcode = LLVMIsAInstruction(user)
                                                ? LLVMGetInstructionOpcode(user)
                                                : 0;
                    if (LLVMIsAGetElementPtrInst(user) || opcode == 41 ||
                        opcode == 60 ||
                        LLVMIsAPHINode(user) || LLVMIsASelectInst(user)) {
                        pending.push_back(user);
                        continue;
                    }
                    if (!LLVMIsACallInst(user)) {
                        safe = false;
                        break;
                    }
                    LLVMValueRef callee = LLVMGetCalledValue(user);
                    const std::string callee_name =
                        callee && LLVMIsAFunction(callee) ? name(callee) : "";
                    const std::string prefix = "__ebpfos_koperation_";
                    if (callee_name.rfind(prefix, 0) != 0 ||
                        callee_name.size() != prefix.size() + 64 ||
                        !std::all_of(callee_name.begin() + prefix.size(),
                                     callee_name.end(), [](unsigned char ch) {
                                         return std::isxdigit(ch) &&
                                                !std::isupper(ch);
                                     })) {
                        safe = false;
                        break;
                    }
                    descriptors.push_back(
                        "sha256:" + callee_name.substr(prefix.size()));
                }
            }
            std::sort(descriptors.begin(), descriptors.end());
            descriptors.erase(std::unique(descriptors.begin(), descriptors.end()),
                              descriptors.end());
            if (!safe || !uses || descriptors.empty())
                continue;
            relations.push_back({name(function), index, uses, descriptors});
        }
    }
    std::sort(relations.begin(), relations.end(),
              [](const KOperationPointerArgument &left,
                 const KOperationPointerArgument &right) {
                  return std::tie(left.function_name, left.parameter_index) <
                         std::tie(right.function_name, right.parameter_index);
              });
    return relations;
}

void emit_koperation_pointer_arguments(
    std::ostream &out,
    const std::vector<KOperationPointerArgument> &relations) {
    out << "  \"koperation_pointer_arguments\": [\n";
    for (size_t index = 0; index < relations.size(); ++index) {
        const KOperationPointerArgument &relation = relations[index];
        out << "    {\n"
            << "      \"descriptor_identities\": "
            << json_string_array(relation.descriptor_identities) << ",\n"
            << "      \"effect_ceiling\": "
               "\"authenticated-koperation-memory-access\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \"" << escape(relation.function_name)
            << "\",\n"
            << "      \"identity\": \"llvm-koperation-pointer-argument:"
            << escape(relation.function_name) << ":"
            << relation.parameter_index << "\",\n"
            << "      \"parameter_index\": " << relation.parameter_index
            << ",\n"
            << "      \"pointer_use_count\": " << relation.pointer_use_count
            << ",\n"
            << "      \"relation_kind\": "
               "\"koperation-confined-pointer-argument\",\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\"\n"
            << "    }" << (index + 1 == relations.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}

struct ArenaPointerArgument {
    LLVMValueRef function = nullptr;
    std::string function_name;
    unsigned parameter_index = 0;
    bool local_safe = true;
    bool proved = false;
    bool writable = false;
    uint64_t verifier_object_span = 0;
    std::string object_type;
    std::vector<std::pair<std::string, unsigned>> dependencies;
};

std::vector<ArenaPointerArgument> discover_arena_pointer_arguments(
    LLVMModuleRef module, uint64_t runtime_virtual_base,
    uint64_t runtime_arena_bytes) {
    static constexpr unsigned llvm_pointer_type_kind = 12;
    LLVMTargetDataRef layout = LLVMGetModuleDataLayout(module);
    std::vector<ArenaPointerArgument> candidates;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        if (!LLVMGetFirstBasicBlock(function))
            continue;
        for (unsigned index = 0; index < LLVMCountParams(function); ++index) {
            LLVMValueRef parameter = LLVMGetParam(function, index);
            if (LLVMGetTypeKind(LLVMTypeOf(parameter)) != llvm_pointer_type_kind)
                continue;
            ArenaPointerArgument relation;
            relation.function = function;
            relation.function_name = name(function);
            relation.parameter_index = index;
            std::vector<LLVMValueRef> pending = {parameter};
            std::unordered_set<LLVMValueRef> visited;
            while (!pending.empty() && relation.local_safe) {
                LLVMValueRef value = pending.back();
                pending.pop_back();
                if (!visited.insert(value).second)
                    continue;
                for (LLVMUseRef use = LLVMGetFirstUse(value); use;
                     use = LLVMGetNextUse(use)) {
                    LLVMValueRef user = LLVMGetUser(use);
                    if (LLVMIsAGetElementPtrInst(user)) {
                        for (unsigned operand = 1;
                             operand < LLVMGetNumOperands(user); ++operand)
                            if (!LLVMIsAConstantInt(
                                    LLVMGetOperand(user, operand)))
                                relation.local_safe = false;
                        if (!relation.local_safe)
                            break;
                        LLVMTypeRef source = LLVMGetGEPSourceElementType(user);
                        const uint64_t span = LLVMABISizeOfType(layout, source);
                        char *printed = LLVMPrintTypeToString(source);
                        const std::string object = printed ? printed : "";
                        if (printed)
                            LLVMDisposeMessage(printed);
                        if (!span ||
                            (!relation.object_type.empty() &&
                             relation.object_type != object &&
                             span > relation.verifier_object_span)) {
                            relation.local_safe = false;
                            break;
                        }
                        if (span >= relation.verifier_object_span) {
                            relation.verifier_object_span = span;
                            relation.object_type = object;
                        }
                        relation.proved = true;
                        pending.push_back(user);
                        continue;
                    }
                    if (LLVMIsALoadInst(user) &&
                        LLVMGetOperand(user, 0) == value) {
                        relation.proved = true;
                        continue;
                    }
                    if (LLVMIsAStoreInst(user)) {
                        if (LLVMGetOperand(user, 1) == value) {
                            relation.proved = true;
                            relation.writable = true;
                            continue;
                        }
                        relation.local_safe = false;
                        break;
                    }
                    if (LLVMIsAICmpInst(user))
                        continue;
                    if (LLVMGetInstructionOpcode(user) == 41 ||
                        LLVMGetInstructionOpcode(user) == 60 ||
                        LLVMIsAPHINode(user) || LLVMIsASelectInst(user)) {
                        pending.push_back(user);
                        continue;
                    }
                    if (LLVMIsACallInst(user)) {
                        LLVMValueRef callee = LLVMGetCalledValue(user);
                        if (!callee || !LLVMIsAFunction(callee) ||
                            !LLVMGetFirstBasicBlock(callee)) {
                            relation.local_safe = false;
                            break;
                        }
                        bool forwarded = false;
                        for (unsigned argument = 0;
                             argument < LLVMGetNumArgOperands(user); ++argument)
                            if (LLVMGetArgOperand(user, argument) == value) {
                                relation.dependencies.emplace_back(
                                    name(callee), argument);
                                forwarded = true;
                            }
                        if (forwarded)
                            continue;
                    }
                    relation.local_safe = false;
                    break;
                }
            }
            std::sort(relation.dependencies.begin(),
                      relation.dependencies.end());
            relation.dependencies.erase(
                std::unique(relation.dependencies.begin(),
                            relation.dependencies.end()),
                relation.dependencies.end());
            candidates.push_back(std::move(relation));
        }
    }
    std::map<std::pair<std::string, unsigned>, size_t> by_key;
    for (size_t index = 0; index < candidates.size(); ++index)
        by_key[{candidates[index].function_name,
                candidates[index].parameter_index}] = index;
    std::vector<bool> admitted(candidates.size(), true);
    for (size_t index = 0; index < candidates.size(); ++index)
        admitted[index] = candidates[index].local_safe;
    for (bool changed = true; changed;) {
        changed = false;
        for (size_t index = 0; index < candidates.size(); ++index) {
            if (!admitted[index])
                continue;
            for (const auto &dependency : candidates[index].dependencies) {
                auto found = by_key.find(dependency);
                if (found == by_key.end() || !admitted[found->second]) {
                    admitted[index] = false;
                    changed = true;
                    break;
                }
            }
        }
    }
    for (bool changed = true; changed;) {
        changed = false;
        for (size_t index = 0; index < candidates.size(); ++index) {
            if (!admitted[index])
                continue;
            for (const auto &dependency : candidates[index].dependencies) {
                ArenaPointerArgument &callee = candidates[by_key[dependency]];
                ArenaPointerArgument &caller = candidates[index];
                const uint64_t span = std::max(caller.verifier_object_span,
                                               callee.verifier_object_span);
                const bool proved = caller.proved || callee.proved;
                const bool writable = caller.writable || callee.writable;
                if (caller.verifier_object_span ==
                        callee.verifier_object_span &&
                    caller.verifier_object_span != 0 &&
                    !caller.object_type.empty() &&
                    !callee.object_type.empty() &&
                    caller.object_type != callee.object_type) {
                    admitted[index] = false;
                    changed = true;
                    break;
                }
                const std::string object_type =
                    callee.verifier_object_span > caller.verifier_object_span ||
                            (caller.object_type.empty() &&
                             callee.verifier_object_span ==
                                 caller.verifier_object_span)
                        ? callee.object_type
                        : caller.object_type;
                if (span != caller.verifier_object_span ||
                    proved != caller.proved || writable != caller.writable ||
                    object_type != caller.object_type) {
                    caller.verifier_object_span = span;
                    caller.proved = proved;
                    caller.writable = writable;
                    caller.object_type = object_type;
                    changed = true;
                }
            }
        }
    }
    std::vector<ArenaPointerArgument> relations;
    for (size_t index = 0; index < candidates.size(); ++index)
        if (admitted[index] && candidates[index].proved &&
            candidates[index].verifier_object_span > 0 &&
            candidates[index].verifier_object_span <= runtime_arena_bytes)
            relations.push_back(std::move(candidates[index]));
    std::sort(relations.begin(), relations.end(),
              [](const ArenaPointerArgument &left,
                 const ArenaPointerArgument &right) {
                  return std::tie(left.function_name, left.parameter_index) <
                         std::tie(right.function_name, right.parameter_index);
              });
    return relations;
}

// ---------------------------------------------------------------------------
// Continuation-boundary authentication.
//
// A loop body that the verifier cannot unroll (its trip count is bounded, but
// the bound exceeds BPF_COMPLEXITY_LIMIT_JMP_SEQ) is not lowered here. What is
// authenticated instead is what a decomposition would have to transport across
// a cut: the live recurrences, the pointer provenance, the resource and mapping
// ownership, the ordered effect set, and every early-exit destination.
//
// The record is deliberately allowed to be incomplete. A live page reference
// or a task-local mapping address has no representation in a caller frame, so
// it is reported unresolved and the boundary is marked not transportable; that
// obligation is the input to the later sealed session/token substrate, not
// something this pass may invent. Nothing here removes a back edge, discharges
// a bounded-loop obligation, or claims an iteration shape.
// ---------------------------------------------------------------------------

// Whether a value's own provenance is pure address computation from a given
// parameter. Only operations that cannot introduce a foreign pointer are
// followed: a getelementptr, a cast, an integer arithmetic combination, a
// select, or a header phi. A load or a call is a provenance *break* -- the
// bytes it returns may hold any pointer at all -- so a value produced by one is
// never reported as arena-relative. That is what keeps a fresh page reference
// from being mistaken for the loop's own arena offset.
bool value_is_address_computation_of(LLVMValueRef value, LLVMValueRef parameter,
                                     std::vector<LLVMValueRef> &seen,
                                     unsigned depth = 0) {
    static constexpr unsigned maximum_provenance_depth = 24;
    if (!value || depth >= maximum_provenance_depth)
        return false;
    if (value == parameter)
        return true;
    if (std::find(seen.begin(), seen.end(), value) != seen.end())
        return false;
    seen.push_back(value);
    if (!LLVMIsABinaryOperator(value) && !LLVMIsAPHINode(value) &&
        !LLVMIsASelectInst(value) && !LLVMIsAGetElementPtrInst(value) &&
        !LLVMIsAZExtInst(value) && !LLVMIsAPtrToIntInst(value) &&
        !LLVMIsAIntToPtrInst(value))
        return false;
    const unsigned operands = LLVMGetNumOperands(value);
    for (unsigned index = 0; index < operands; ++index)
        if (value_is_address_computation_of(LLVMGetOperand(value, index),
                                            parameter, seen, depth + 1))
            return true;
    return false;
}

// Whether a value is *independently* proved to be an address inside one bounded
// successor arena: a chain rooted at a single parameter the arena argument
// analysis admitted, built only from operations that cannot name memory the
// successor does not own.
//
// This is the strict form of the parameter-provenance question, and the
// difference matters. `value_is_address_computation_of` answers "can this
// value be traced back to some parameter", which is true of *every* opaque
// pointer parameter and of an errno sentinel such as `inttoptr(i64 -14)`, a
// `select` between a cursor and such a sentinel, and `str + len` on a user
// string. Reporting any of those as an authenticated arena offset would be a
// fabrication: it would turn an unrelated loop into a `decomposition_candidate`
// whose crossing value the kernel then carries as a scalar cursor.
//
// Two classes are therefore admitted, and nothing else:
//   * an admitted arena parameter itself;
//   * a value derived from it by a pure projection (getelementptr,
//     ptrtoint/inttoptr, bitcast, an address-space cast), a truncating or
//     widening integer conversion, an integer arithmetic combination, a phi
//     whose *every* incoming arm is proved, or a select whose *both* value arms
//     are proved.
// Two sentinel forms are admitted as well, because they are provably
// non-dereferenceable and therefore name no object: the null pointer, and the
// `inttoptr` of a value in the source's own sentinel window (NULL,
// ZERO_SIZE_PTR and the errno encoding). They let a cursor that reselects an
// error value stay proved while carrying no resource.
//
// A load and a call are proof *breaks*: a loaded word may hold any pointer, and
// an unknown callee may return one. An alloca, a global or any other parameter
// is not a successor-arena address and is refused rather than trusted.
namespace {

bool non_dereferenceable_sentinel(LLVMValueRef integer) {
    static constexpr uint64_t zero_or_null_ptr_limit = 0x11;
    static constexpr int64_t maximum_error_pointer = 4095;
    if (!LLVMIsAConstantInt(integer))
        return false;
    const uint64_t raw = LLVMConstIntGetZExtValue(integer);
    const int64_t signed_value = LLVMConstIntGetSExtValue(integer);
    return raw < zero_or_null_ptr_limit ||
           (signed_value < 0 && signed_value >= -maximum_error_pointer);
}

// A constant expression is a pure projection chain, so it is proved exactly
// when the value it projects is proved. Only the opcodes that re-derive an
// address are followed; an arithmetic constant expression is a new address and
// is therefore not a proven offset. The chain is acyclic and shallow, but a cap
// keeps a malformed module from recursing without end.
bool constant_address_is_proved(LLVMValueRef value,
                                const std::unordered_set<LLVMValueRef> &proved,
                                unsigned depth = 0) {
    static constexpr unsigned llvm_getelementptr_opcode = 29;
    static constexpr unsigned llvm_ptrtoint_opcode = 39;
    static constexpr unsigned llvm_inttoptr_opcode = 40;
    static constexpr unsigned llvm_bitcast_opcode = 41;
    static constexpr unsigned llvm_addrspacecast_opcode = 60;
    static constexpr unsigned maximum_constant_depth = 16;
    if (!value || depth >= maximum_constant_depth)
        return false;
    if (proved.count(value))
        return true;
    if (LLVMIsAConstantExpr(value)) {
        const unsigned opcode = LLVMGetConstOpcode(value);
        if (opcode == llvm_getelementptr_opcode ||
            opcode == llvm_ptrtoint_opcode || opcode == llvm_bitcast_opcode ||
            opcode == llvm_addrspacecast_opcode)
            return constant_address_is_proved(LLVMGetOperand(value, 0), proved,
                                              depth + 1);
        if (opcode == llvm_inttoptr_opcode &&
            non_dereferenceable_sentinel(LLVMGetOperand(value, 0)))
            return true;
    }
    return false;
}

// The set of values in `function` that are proved to be bounded successor-arena
// addresses, computed as the least fixpoint of the projection rules from
// `seed` (an admitted arena parameter, a non-dereferenceable sentinel, or the
// induction hypothesis for one recurrence).
//
// A load and a call are proof breaks: a loaded word may hold any pointer and an
// unknown callee may return one. An alloca, a global and any unadmitted
// parameter name memory the successor does not own, so they are never seeds and
// never derived from.
std::unordered_set<LLVMValueRef> proved_arena_addresses(
        LLVMValueRef function, const std::unordered_set<LLVMValueRef> &seed) {
    static constexpr unsigned llvm_getelementptr_opcode = 29;
    static constexpr unsigned llvm_trunc_opcode = 30;
    static constexpr unsigned llvm_zext_opcode = 31;
    static constexpr unsigned llvm_sext_opcode = 32;
    static constexpr unsigned llvm_ptrtoint_opcode = 39;
    static constexpr unsigned llvm_inttoptr_opcode = 40;
    static constexpr unsigned llvm_bitcast_opcode = 41;
    static constexpr unsigned llvm_addrspacecast_opcode = 60;
    std::unordered_set<LLVMValueRef> proved = seed;
    const auto operand_proved = [&](LLVMValueRef operand) {
        return proved.count(operand) ||
               constant_address_is_proved(operand, proved);
    };
    for (bool changed = true; changed;) {
        changed = false;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block)) {
            for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
                 instruction; instruction = LLVMGetNextInstruction(instruction)) {
                if (proved.count(instruction))
                    continue;
                if (LLVMIsALoadInst(instruction) ||
                    LLVMIsAAllocaInst(instruction) ||
                    LLVMIsACallInst(instruction))
                    continue;
                // A null pointer names no object, so a cursor that starts at
                // one still carries no resource.
                if (LLVMIsNull(instruction)) {
                    proved.insert(instruction);
                    changed = true;
                    continue;
                }
                const unsigned opcode = LLVMGetInstructionOpcode(instruction);
                bool admitted = false;
                if (opcode == llvm_getelementptr_opcode ||
                    opcode == llvm_inttoptr_opcode ||
                    opcode == llvm_bitcast_opcode ||
                    opcode == llvm_addrspacecast_opcode ||
                    opcode == llvm_ptrtoint_opcode ||
                    opcode == llvm_trunc_opcode ||
                    opcode == llvm_zext_opcode || opcode == llvm_sext_opcode) {
                    if (opcode == llvm_inttoptr_opcode &&
                        non_dereferenceable_sentinel(
                            LLVMGetOperand(instruction, 0)))
                        admitted = true;
                    else
                        admitted = operand_proved(LLVMGetOperand(instruction, 0));
                } else if (LLVMIsAPHINode(instruction)) {
                    // Every arm must itself be proved. Under the induction
                    // hypothesis the loop's own arm is already in the set, so
                    // this is the step case; the arms outside the loop are
                    // checked against the hypothesis-free set by the caller.
                    const unsigned arms = LLVMCountIncoming(instruction);
                    admitted = arms > 0;
                    for (unsigned incoming = 0; admitted && incoming < arms;
                         ++incoming)
                        admitted = operand_proved(
                            LLVMGetIncomingValue(instruction, incoming));
                } else if (LLVMIsASelectInst(instruction)) {
                    admitted = operand_proved(LLVMGetOperand(instruction, 1)) &&
                               operand_proved(LLVMGetOperand(instruction, 2));
                } else if (LLVMIsABinaryOperator(instruction)) {
                    admitted = operand_proved(LLVMGetOperand(instruction, 0)) ||
                               operand_proved(LLVMGetOperand(instruction, 1));
                }
                if (admitted) {
                    proved.insert(instruction);
                    changed = true;
                }
            }
        }
    }
    return proved;
}

}  // namespace

// Whether one loop-carried pointer recurrence stays inside a bounded successor
// arena.
//
// `induction` is the recurrence carrier (the header phi) and `progress` is the
// value the back edge feeds it.
//
// The proof is per admitted parameter, and it is an induction, because neither
// a plain traceback nor a global fixpoint can answer the question:
//
//   * a traceback to "some parameter" accepts every opaque pointer and every
//     errno sentinel, which is the fabrication this replaces;
//   * a fixpoint over all admitted parameters at once accepts a cursor that
//     can switch between two distinct arena objects, because each arm rescues
//     the other's seed. Such a value is not an offset into any one object, so
//     its `extent` would be a bound the value does not actually respect.
//
// For one parameter the rule is:
//
//   * base case: every entry arm of the phi is a proved address inside that
//     parameter's object without assuming anything about the recurrence;
//   * step case: the back-edge value is proved inside the same object when the
//     phi itself is assumed to be.
//
// A recurrence is an arena offset only when exactly one admitted parameter
// proves it. Zero means live resource state; more than one means the object the
// offset is relative to is ambiguous, which is refused rather than guessed.
bool value_is_arena_offset_recurrence(
        LLVMValueRef induction, LLVMValueRef progress,
        LLVMValueRef function, const std::vector<unsigned> &arena_parameters) {
    if (!induction || !progress || !function || arena_parameters.empty())
        return false;
    unsigned proofs = 0;
    for (unsigned parameter : arena_parameters) {
        if (parameter >= LLVMCountParams(function))
            continue;
        std::unordered_set<LLVMValueRef> roots{
            LLVMGetParam(function, parameter)};
        // The base case: each incoming arm other than the back edge must stand
        // on its own. A phi whose only arm is the back edge is not a
        // recurrence and is refused.
        const std::unordered_set<LLVMValueRef> without =
            proved_arena_addresses(function, roots);
        bool has_entry_arm = false;
        bool base_case = true;
        for (unsigned incoming = 0; incoming < LLVMCountIncoming(induction);
             ++incoming) {
            LLVMValueRef arm = LLVMGetIncomingValue(induction, incoming);
            if (arm == progress)
                continue;
            has_entry_arm = true;
            if (!without.count(arm) &&
                !constant_address_is_proved(arm, without)) {
                base_case = false;
                break;
            }
        }
        if (!has_entry_arm || !base_case)
            continue;
        // The step case, under the induction hypothesis for this parameter
        // only.
        std::unordered_set<LLVMValueRef> hypothesis = roots;
        hypothesis.insert(induction);
        const std::unordered_set<LLVMValueRef> with =
            proved_arena_addresses(function, hypothesis);
        if (with.count(progress) ||
            constant_address_is_proved(progress, with))
            ++proofs;
    }
    return proofs == 1;
}

// Whether an instruction receives a value computed from a recurrence. This is
// the question an ordered effect asks, so it traverses the call's own argument
// list rather than the provenance of its result.
bool call_consumes_value(LLVMValueRef call, LLVMValueRef recurrence) {
    if (!call || !recurrence)
        return false;
    for (unsigned argument = 0; argument < LLVMGetNumArgOperands(call);
         ++argument) {
        std::vector<LLVMValueRef> seen;
        if (value_is_address_computation_of(
                LLVMGetArgOperand(call, argument), recurrence, seen))
            return true;
    }
    return false;
}

// The analysis for one boundary: loop membership, entry and exit edges,
// enclosing cycle, live recurrences, ordered effects, and the derived
// transportability verdict. It lives here rather than in the emitter so the
// discovery result is complete before anything is serialized.
//
// `arena_parameters` maps a function to the parameter indices the arena
// argument analysis admitted for it. A pointer recurrence is only an arena
// offset relative to one of those, so the analysis cannot run before that
// relation exists.
void analyze_continuation_boundary(
    ContinuationBoundary &boundary,
    const std::map<LLVMValueRef, std::vector<unsigned>> &arena_parameters) {
    static constexpr unsigned llvm_integer_type_kind = 8;
    static constexpr unsigned llvm_pointer_type_kind = 12;
    LLVMBasicBlockRef header = boundary.header;
    LLVMBasicBlockRef latch = boundary.latch;
        // Loop membership: the atoms that both reach the header and are reached
        // from it. Fixpoint over successors, no depth limit assumed.
        std::vector<LLVMBasicBlockRef> members;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(boundary.function);
             block; block = LLVMGetNextBasicBlock(block))
            if (block_reaches(block, header) && block_reaches(header, block))
                members.push_back(block);
        boundary.loop_block_count =
            static_cast<unsigned>(members.size());
        auto is_member = [&](LLVMBasicBlockRef block) {
            return std::find(members.begin(), members.end(), block) !=
                   members.end();
        };
        unsigned instruction_count = 0;
        for (LLVMBasicBlockRef block : members)
            instruction_count += block_instruction_count(block);
        boundary.loop_instruction_count = instruction_count;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(boundary.function);
             block; block = LLVMGetNextBasicBlock(block)) {
            LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
            if (!terminator)
                continue;
            for (unsigned successor = 0;
                 successor < LLVMGetNumSuccessors(terminator); ++successor) {
                LLVMBasicBlockRef target = LLVMGetSuccessor(terminator, successor);
                if (!is_member(block) && is_member(target))
                    ++boundary.entry_edge_count;
                if (is_member(block) && !is_member(target)) {
                    ++boundary.early_exit_count;
                    boundary.exiting_terminator_ordinals.push_back(
                        instruction_ordinal(boundary.function, terminator));
                    boundary.exit_target_ordinals.push_back(
                        instruction_ordinal(
                            boundary.function,
                            LLVMGetFirstInstruction(target)));
                }
            }
        }
        // An enclosing cycle exists when the loop can reach a block outside it
        // that branches back into it. A plain entry edge (the loop's own
        // predecessor) is not one: nothing in the loop reaches it. This is the
        // conservative direction -- nesting is reported, never assumed absent.
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(boundary.function);
             block; block = LLVMGetNextBasicBlock(block)) {
            if (is_member(block) || !block_reaches(header, block))
                continue;
            LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
            if (!terminator || !LLVMIsABranchInst(terminator))
                continue;
            for (unsigned successor = 0;
                 successor < LLVMGetNumSuccessors(terminator); ++successor) {
                if (!is_member(LLVMGetSuccessor(terminator, successor)))
                    continue;
                boundary.enclosing_cycle = true;
                boundary.enclosing_backedge_kind =
                    LLVMGetNumSuccessors(terminator) == 1 ? "unconditional"
                                                          : "conditional";
                break;
            }
        }
        // The header incoming that the back edge carries. The induction phi
        // names it; a header whose induction carries no latch edge is not this
        // loop's boundary, so the record is refused rather than guessed.
        unsigned incoming_index = 0;
        bool latch_incoming_found = false;
        for (unsigned incoming = 0; incoming < 2; ++incoming)
            if (LLVMGetIncomingBlock(boundary.induction, incoming) == latch) {
                incoming_index = incoming;
                latch_incoming_found = true;
            }
        if (!latch_incoming_found)
            fail("LLVM continuation boundary lacks its latch incoming edge");
        // Every pointer-typed recurrence this boundary carries, so an ordered
        // effect can be attributed to the state it actually touches rather
        // than to the spelling of its callee.
        std::vector<LLVMValueRef> pointer_recurrences;
        for (LLVMValueRef phi = LLVMGetFirstInstruction(header);
             phi && LLVMIsAPHINode(phi); phi = LLVMGetNextInstruction(phi)) {
            if (LLVMCountIncoming(phi) != 2 ||
                LLVMGetIncomingBlock(phi, incoming_index) != latch)
                continue;
            LLVMValueRef progress = LLVMGetIncomingValue(phi, incoming_index);
            ContinuationCrossingValue value;
            value.incoming_index = incoming_index;
            value.definition_ordinal = value_instruction_ordinal(
                boundary.function, progress);
            const unsigned kind = LLVMGetTypeKind(LLVMTypeOf(phi));
            value.pointer_typed = kind == llvm_pointer_type_kind;
            if (value.pointer_typed)
                pointer_recurrences.push_back(progress);
            if (kind == llvm_integer_type_kind) {
                value.scalar_bits = LLVMGetIntTypeWidth(LLVMTypeOf(phi));
                value.scalar_recurrence = true;
            }
            // A recurrence is scalar only when the carried value is not a
            // pointer. A pointer recurrence is arena-relative only when it is
            // pure address computation from a parameter that the arena
            // argument analysis independently admitted as a bounded successor
            // arena object, AND the computation passes only through operations
            // that cannot invent an address. Reaching a parameter is not
            // itself that proof: every opaque pointer parameter is reachable,
            // and `inttoptr(i64 -14)` is an error sentinel rather than an arena
            // address. Every other pointer recurrence carries live resource
            // state and is reported unresolved.
            auto admitted_parameters = arena_parameters.find(boundary.function);
            const std::vector<unsigned> none;
            const std::vector<unsigned> &parameters =
                admitted_parameters == arena_parameters.end()
                    ? none : admitted_parameters->second;
            const bool parameter_derived = value_is_arena_offset_recurrence(
                phi, progress, boundary.function, parameters);
            value.arena_relative = value.pointer_typed && parameter_derived;
            if (value.arena_relative) {
                value.value_kind = "arena-relative";
                value.provenance = "authenticated-arena-offset-parameter";
                value.role = "cursor";
            } else if (value.pointer_typed) {
                value.unresolved = true;
                value.value_kind = "live-pointer";
                value.provenance = "loop-carried-pointer-state";
                value.role = "resource-or-mapping-ownership";
            } else if (value.scalar_recurrence) {
                value.value_kind = "scalar";
                value.provenance = "loop-carried-scalar-recurrence";
                value.role = "cursor";
            } else {
                value.unresolved = true;
                value.value_kind = "aggregate";
                value.provenance = "loop-carried-aggregate-state";
                value.role = "resource-or-mapping-ownership";
            }
            if (!value.scalar_recurrence && !value.arena_relative)
                boundary.verified_transportable = false;
            boundary.transition_values.push_back(std::move(value));
        }
        // Ordered effects: non-debug calls in the loop body in instruction
        // order, with their distinct source site count. The order and the count
        // are taken from the body, never from a loop bound.
        for (LLVMBasicBlockRef block : members) {
            for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
                 instruction; instruction = LLVMGetNextInstruction(instruction)) {
                // A memory access onto live pointer state is a state transition
                // exactly as a call is: the original loop writes user bytes
                // through its mapped page, and a cut has to preserve that
                // ordered effect and its ownership. Both are recorded from the
                // state the instruction actually touches, never from a name.
                const bool is_call = LLVMIsACallInst(instruction) &&
                                     !debug_intrinsic_call(instruction);
                const bool is_store = LLVMIsAStoreInst(instruction);
                if (!is_call && !is_store)
                    continue;
                LLVMValueRef callee = is_call
                    ? LLVMGetCalledValue(instruction) : nullptr;
                // A direct call's callee is a function value; anything else is
                // an indirect call whose target is only known at run time. The
                // distinction is structural, never a name test, so an unnamed
                // function pointer is still correctly indirect.
                const bool direct_call = callee && LLVMIsAFunction(callee);
                ContinuationOrderedEffect effect;
                effect.callee = direct_call ? name(callee) : "";
                effect.first_instruction_ordinal = instruction_ordinal(
                    boundary.function, instruction);
                effect.site_count = 1;
                effect.effect_kind = is_store
                    ? "memory-store"
                    : (direct_call ? "direct-call" : "indirect-call");
                // Ownership and release are attributed from the state the
                // instruction actually touches, not from its name: an
                // instruction is a state transition exactly when it consumes a
                // pointer recurrence this boundary carries. That keeps the
                // record source-derived and free of a function-name allowlist.
                bool touches_pointer_state = is_call &&
                    [&] {
                        for (LLVMValueRef recurrence : pointer_recurrences)
                            if (call_consumes_value(instruction, recurrence))
                                return true;
                        return false;
                    }();
                if (is_store) {
                    LLVMValueRef address = LLVMGetOperand(instruction, 1);
                    for (LLVMValueRef recurrence : pointer_recurrences) {
                        std::vector<LLVMValueRef> seen;
                        if (value_is_address_computation_of(
                                address, recurrence, seen))
                            touches_pointer_state = true;
                    }
                }
                effect.mapping_ownership = touches_pointer_state;
                effect.resource_release = touches_pointer_state;
                // A transition that touches live pointer state stays unresolved
                // until a sealed token owns that state.
                effect.unresolved = touches_pointer_state;
                boundary.ordered_effects.push_back(std::move(effect));
            }
        }
        // A boundary is a decomposition candidate only when no crossing value
        // and no ordered effect is unresolved.  A live page reference or a
        // task-local mapping address has no representation in a caller frame,
        // so a boundary that carries one reports the live mapping as
        // unresolved instead of assuming it transportable.
        bool any_unresolved = false;
        for (const ContinuationCrossingValue &value : boundary.transition_values)
            any_unresolved |= value.unresolved;
        for (const ContinuationOrderedEffect &effect : boundary.ordered_effects)
            any_unresolved |= effect.unresolved;
        boundary.verified_transportable =
            !boundary.transition_values.empty() && !any_unresolved;
        boundary.resource_ownership = boundary.verified_transportable
            ? "sealed-linear-token" : "unresolved-live-resource";
}

// The parameter indices each function's arena argument analysis admitted, as
// the boundary analysis consumes them: a pointer recurrence is only an arena
// offset relative to an admitted parameter of its own function.
std::map<LLVMValueRef, std::vector<unsigned>> admitted_arena_parameters(
    const std::vector<ArenaPointerArgument> &relations) {
    std::map<LLVMValueRef, std::vector<unsigned>> by_function;
    for (const ArenaPointerArgument &relation : relations)
        by_function[relation.function].push_back(relation.parameter_index);
    for (auto &entry : by_function)
        std::sort(entry.second.begin(), entry.second.end());
    return by_function;
}

std::vector<ContinuationBoundary> discover_continuation_boundaries(
    LLVMModuleRef module,
    const std::map<LLVMValueRef, std::vector<unsigned>> &arena_parameters) {
    static constexpr unsigned llvm_integer_type_kind = 8;
    static constexpr unsigned llvm_pointer_type_kind = 12;
    static constexpr unsigned llvm_add_opcode = 8;
    std::vector<ContinuationBoundary> boundaries;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        if (!LLVMGetFirstBasicBlock(function))
            continue;
        for (LLVMBasicBlockRef header = LLVMGetFirstBasicBlock(function);
             header; header = LLVMGetNextBasicBlock(header)) {
            std::vector<ContinuationBoundary> candidates;
            for (LLVMValueRef induction = LLVMGetFirstInstruction(header);
                 induction; induction = LLVMGetNextInstruction(induction)) {
                if (!LLVMIsAPHINode(induction) ||
                    LLVMCountIncoming(induction) != 2)
                    continue;
                for (unsigned incoming = 0; incoming < 2; ++incoming) {
                    LLVMValueRef progress =
                        LLVMGetIncomingValue(induction, incoming);
                    LLVMBasicBlockRef latch =
                        LLVMGetIncomingBlock(induction, incoming);
                    if (!progress || latch == header)
                        continue;
                    LLVMValueRef backedge =
                        LLVMGetBasicBlockTerminator(latch);
                    if (!backedge || !LLVMIsABranchInst(backedge) ||
                        !has_loop_metadata(module, backedge))
                        continue;
                    unsigned header_edges = 0;
                    unsigned successor_index = 0;
                    for (unsigned successor = 0;
                         successor < LLVMGetNumSuccessors(backedge);
                         ++successor) {
                        if (LLVMGetSuccessor(backedge, successor) != header)
                            continue;
                        successor_index = successor;
                        ++header_edges;
                    }
                    if (header_edges != 1)
                        continue;
                    // A header may carry several phis for one back edge; the
                    // boundary is the edge, not the phi, so identical
                    // (header, latch, back edge) triples collapse to one
                    // candidate. A header reached by two distinct back edges
                    // stays ambiguous and is refused below rather than
                    // guessed between.
                    bool duplicate = false;
                    for (const ContinuationBoundary &existing : candidates)
                        duplicate |= existing.header == header &&
                                     existing.latch == latch &&
                                     existing.backedge == backedge;
                    if (duplicate)
                        continue;
                    ContinuationBoundary candidate;
                    candidate.function = function;
                    candidate.header = header;
                    candidate.induction = induction;
                    candidate.latch = latch;
                    candidate.backedge = backedge;
                    candidate.header_ordinal = instruction_ordinal(
                        function, LLVMGetFirstInstruction(header));
                    candidate.latch_ordinal = instruction_ordinal(
                        function, LLVMGetFirstInstruction(latch));
                    candidate.backedge_ordinal = instruction_ordinal(
                        function, backedge);
                    candidate.backedge_successor_index = successor_index;
                    candidates.push_back(candidate);
                }
            }
            if (candidates.size() == 1)
                boundaries.push_back(candidates.front());
        }
    }
    std::sort(boundaries.begin(), boundaries.end(),
              [](const ContinuationBoundary &left,
                 const ContinuationBoundary &right) {
                  if (name(left.function) != name(right.function))
                      return name(left.function) < name(right.function);
                  // The cut's identity is the whole (header, back edge)
                  // pair: two loops in one function may share a back edge
                  // block, so ordering by the back edge alone would leave the
                  // emitted sequence ambiguous.
                  if (left.header_ordinal != right.header_ordinal)
                      return left.header_ordinal < right.header_ordinal;
                  return left.backedge_ordinal < right.backedge_ordinal;
              });
    // Analyze every admitted cut before anything is serialized, so the
    // discovery result is complete: the emitter only formats it.
    for (ContinuationBoundary &boundary : boundaries)
        analyze_continuation_boundary(boundary, arena_parameters);
    return boundaries;
}

// Replace a source-authenticated monotone countdown back edge with the
// upstream numeric-iterator protocol. The source loop and every effect remain
// in the same function/frame; the iterator contributes verifier convergence
// only. No pointer or resource is placed in the iterator object.
std::vector<NumericIteratorLowering> lower_numeric_iterator_countdowns(
    LLVMContextRef context, LLVMModuleRef module) {
    static constexpr unsigned llvm_add_opcode = 8;
    static constexpr unsigned llvm_sub_opcode = 10;
    static constexpr unsigned llvm_and_opcode = 23;
    static constexpr unsigned llvm_integer_type_kind = 8;
    static constexpr unsigned llvm_pointer_type_kind = 12;
    static constexpr unsigned llvm_int_ne_predicate = 33;
    static constexpr unsigned llvm_int_eq_predicate = 32;
    static constexpr unsigned llvm_int_sgt_predicate = 38;
    std::vector<NumericIteratorLowering> lowered;
    // This lowering consumes only the cut's own edge accounting, so it is
    // given no arena parameters: the arena-relative classification is a
    // property of the emitted record and is computed against the admitted
    // argument set, not here.
    const std::vector<ContinuationBoundary> boundaries =
        discover_continuation_boundaries(module, {});
    LLVMTypeRef i32 = LLVMInt32TypeInContext(context);
    LLVMTypeRef i64 = LLVMInt64TypeInContext(context);
    LLVMTypeRef pointer = LLVMPointerTypeInContext(context, 0);
    LLVMTypeRef new_parameters[] = {pointer, i32, i32};
    LLVMTypeRef one_pointer[] = {pointer};
    LLVMTypeRef new_type = LLVMFunctionType(i32, new_parameters, 3, 0);
    LLVMTypeRef next_type = LLVMFunctionType(pointer, one_pointer, 1, 0);
    LLVMTypeRef destroy_type = LLVMFunctionType(
        LLVMVoidTypeInContext(context), one_pointer, 1, 0);
    LLVMValueRef iterator_new = LLVMGetNamedFunction(
        module, "bpf_iter_num_new");
    LLVMValueRef iterator_next = LLVMGetNamedFunction(
        module, "bpf_iter_num_next");
    LLVMValueRef iterator_destroy = LLVMGetNamedFunction(
        module, "bpf_iter_num_destroy");
    if (!iterator_new)
        iterator_new = LLVMAddFunction(module, "bpf_iter_num_new", new_type);
    if (!iterator_next)
        iterator_next = LLVMAddFunction(module, "bpf_iter_num_next", next_type);
    if (!iterator_destroy)
        iterator_destroy = LLVMAddFunction(
            module, "bpf_iter_num_destroy", destroy_type);

    for (const ContinuationBoundary &boundary : boundaries) {
        auto natural_loop_member = [&](LLVMBasicBlockRef candidate) {
            if (candidate == boundary.header)
                return true;
            LLVMBasicBlockRef entry = LLVMGetFirstBasicBlock(boundary.function);
            const bool dominated = entry == boundary.header ||
                !block_reaches_avoiding(entry, candidate, boundary.header);
            return dominated && block_reaches_avoiding(
                candidate, boundary.latch, boundary.header);
        };
        auto normalized_positive = [&](LLVMValueRef value) {
            if (!LLVMIsASelectInst(value))
                return false;
            LLVMValueRef condition = LLVMGetOperand(value, 0);
            if (!LLVMIsAICmpInst(condition) ||
                LLVMGetICmpPredicate(condition) != llvm_int_eq_predicate)
                return false;
            LLVMValueRef candidate = nullptr;
            if (LLVMIsAConstantInt(LLVMGetOperand(condition, 0)) &&
                LLVMConstIntGetZExtValue(LLVMGetOperand(condition, 0)) == 0)
                candidate = LLVMGetOperand(condition, 1);
            else if (LLVMIsAConstantInt(LLVMGetOperand(condition, 1)) &&
                     LLVMConstIntGetZExtValue(LLVMGetOperand(condition, 1)) == 0)
                candidate = LLVMGetOperand(condition, 0);
            if (!candidate || LLVMGetOperand(value, 2) != candidate ||
                !LLVMIsAConstantInt(LLVMGetOperand(value, 1)) ||
                LLVMConstIntGetZExtValue(LLVMGetOperand(value, 1)) == 0 ||
                !LLVMIsABinaryOperator(candidate) ||
                LLVMGetInstructionOpcode(candidate) != llvm_and_opcode)
                return false;
            LLVMValueRef mask = nullptr;
            for (unsigned operand = 0; operand < 2; ++operand)
                if (LLVMIsAConstantInt(LLVMGetOperand(candidate, operand)))
                    mask = LLVMGetOperand(candidate, operand);
            return mask && LLVMConstIntGetZExtValue(mask) > 0 &&
                   LLVMConstIntGetZExtValue(mask) <= 0x7fffffffULL;
        };
        auto guarded_positive = [&](LLVMValueRef phi,
                                    LLVMBasicBlockRef progress_block) {
            for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(
                     boundary.function); block;
                 block = LLVMGetNextBasicBlock(block)) {
                LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
                if (!terminator || !LLVMIsABranchInst(terminator) ||
                    LLVMGetNumSuccessors(terminator) != 2)
                    continue;
                LLVMValueRef compare = LLVMGetOperand(terminator, 0);
                if (!LLVMIsAICmpInst(compare) ||
                    LLVMGetICmpPredicate(compare) != llvm_int_sgt_predicate ||
                    LLVMGetOperand(compare, 0) != phi ||
                    !LLVMIsAConstantInt(LLVMGetOperand(compare, 1)) ||
                    LLVMConstIntGetZExtValue(LLVMGetOperand(compare, 1)) != 0)
                    continue;
                if (natural_loop_member(LLVMGetSuccessor(terminator, 0)) &&
                    !natural_loop_member(LLVMGetSuccessor(terminator, 1)) &&
                    block_reaches(LLVMGetSuccessor(terminator, 0),
                                  progress_block))
                    return true;
            }
            return false;
        };
        LLVMValueRef chosen_phi = nullptr;
        LLVMValueRef chosen_initial = nullptr;
        unsigned chosen_bits = 0;
        unsigned matches = 0;
        for (LLVMValueRef phi = LLVMGetFirstInstruction(boundary.header);
             phi && LLVMIsAPHINode(phi); phi = LLVMGetNextInstruction(phi)) {
            LLVMTypeRef type = LLVMTypeOf(phi);
            if (LLVMGetTypeKind(type) != llvm_integer_type_kind ||
                LLVMCountIncoming(phi) != 2)
                continue;
            unsigned latch_index = 2;
            for (unsigned index = 0; index < 2; ++index)
                if (LLVMGetIncomingBlock(phi, index) == boundary.latch)
                    latch_index = index;
            if (latch_index == 2)
                continue;
            LLVMValueRef progress = LLVMGetIncomingValue(phi, latch_index);
            LLVMValueRef initial = LLVMGetIncomingValue(phi, 1 - latch_index);
            // LLVM may schedule the next countdown value in the header when
            // it dominates the latch (the value still enters the phi solely
            // from that latch). Requiring textual placement in the latch
            // would reject the same SSA recurrence after harmless scheduling.
            if (!LLVMIsABinaryOperator(progress) ||
                !block_reaches(LLVMGetInstructionParent(progress),
                               boundary.latch) ||
                LLVMGetNumOperands(progress) != 2)
                continue;
            const unsigned opcode = LLVMGetInstructionOpcode(progress);
            bool decrement_one = false;
            if (opcode == llvm_sub_opcode && LLVMGetOperand(progress, 0) == phi &&
                LLVMIsAConstantInt(LLVMGetOperand(progress, 1)) &&
                LLVMConstIntGetZExtValue(LLVMGetOperand(progress, 1)) == 1)
                decrement_one = true;
            if (opcode == llvm_sub_opcode && LLVMGetOperand(progress, 0) == phi &&
                LLVMIsACallInst(LLVMGetOperand(progress, 1))) {
                LLVMValueRef decrement = LLVMGetOperand(progress, 1);
                LLVMValueRef callee = LLVMGetCalledValue(decrement);
                LLVMValueRef other = nullptr;
                if (callee && LLVMIsAFunction(callee) &&
                    name(callee).rfind("llvm.umin.", 0) == 0 &&
                    LLVMGetNumArgOperands(decrement) == 2) {
                    if (LLVMGetArgOperand(decrement, 0) == phi)
                        other = LLVMGetArgOperand(decrement, 1);
                    else if (LLVMGetArgOperand(decrement, 1) == phi)
                        other = LLVMGetArgOperand(decrement, 0);
                }
                decrement_one = other && normalized_positive(other) &&
                    guarded_positive(phi, LLVMGetInstructionParent(progress));
            }
            if (opcode == llvm_add_opcode) {
                LLVMValueRef other = nullptr;
                if (LLVMGetOperand(progress, 0) == phi)
                    other = LLVMGetOperand(progress, 1);
                else if (LLVMGetOperand(progress, 1) == phi)
                    other = LLVMGetOperand(progress, 0);
                decrement_one = other && LLVMIsAConstantInt(other) &&
                    LLVMConstIntGetSExtValue(other) == -1;
            }
            if (!decrement_one)
                continue;
            const unsigned bits = LLVMGetIntTypeWidth(type);
            if (bits == 32) {
                chosen_initial = initial;
            } else if (bits == 64 && LLVMIsAZExtInst(initial) &&
                       LLVMGetTypeKind(LLVMTypeOf(LLVMGetOperand(initial, 0))) ==
                           llvm_integer_type_kind &&
                       LLVMGetIntTypeWidth(LLVMTypeOf(LLVMGetOperand(initial, 0))) ==
                           32) {
                chosen_initial = LLVMGetOperand(initial, 0);
            } else {
                continue;
            }
            chosen_phi = phi;
            chosen_bits = bits;
            ++matches;
        }
        if (matches != 1 || !chosen_phi || !chosen_initial ||
            boundary.entry_edge_count != 1 ||
            !LLVMIsABranchInst(boundary.backedge) ||
            LLVMGetNumSuccessors(boundary.backedge) != 2 ||
            LLVMGetNumOperands(boundary.backedge) < 1)
            continue;

        LLVMBasicBlockRef preheader = nullptr;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(boundary.function);
             block; block = LLVMGetNextBasicBlock(block)) {
            LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
            if (!terminator || block == boundary.latch)
                continue;
            for (unsigned successor = 0;
                 successor < LLVMGetNumSuccessors(terminator); ++successor)
                if (LLVMGetSuccessor(terminator, successor) == boundary.header) {
                    if (preheader && preheader != block)
                        preheader = nullptr;
                    else
                        preheader = block;
                }
        }
        if (!preheader)
            continue;

        LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
        LLVMValueRef entry_first = LLVMGetFirstInstruction(
            LLVMGetFirstBasicBlock(boundary.function));
        LLVMPositionBuilderBefore(builder, entry_first);
        LLVMValueRef iterator = LLVMBuildAlloca(builder, i64,
                                                "ebpfos.numeric.iterator");
        LLVMValueRef preheader_terminator = LLVMGetBasicBlockTerminator(preheader);
        LLVMPositionBuilderBefore(builder, preheader_terminator);
        LLVMValueRef zero = LLVMConstInt(i32, 0, 0);
        LLVMValueRef new_arguments[] = {iterator, zero, chosen_initial};
        LLVMBuildCall2(builder, new_type, iterator_new, new_arguments, 3, "");

        LLVMPositionBuilderBefore(builder, boundary.backedge);
        LLVMValueRef next_arguments[] = {iterator};
        LLVMValueRef next = LLVMBuildCall2(
            builder, next_type, iterator_next, next_arguments, 1,
            "ebpfos.numeric.next");
        LLVMValueRef has_next = LLVMBuildICmp(
            builder, llvm_int_ne_predicate, next, LLVMConstNull(pointer),
            "ebpfos.numeric.has_next");
        LLVMValueRef original_condition = LLVMGetOperand(boundary.backedge, 0);
        LLVMValueRef combined;
        if (boundary.backedge_successor_index == 0) {
            combined = LLVMBuildAnd(
                builder, original_condition, has_next,
                "ebpfos.numeric.source_and_iterator");
        } else {
            LLVMValueRef exhausted = LLVMBuildICmp(
                builder, llvm_int_eq_predicate, next, LLVMConstNull(pointer),
                "ebpfos.numeric.exhausted");
            combined = LLVMBuildOr(
                builder, original_condition, exhausted,
                "ebpfos.numeric.source_or_exhausted");
        }
        LLVMSetOperand(boundary.backedge, 0, combined);

        // Every edge leaving the cycle gets its own destroy block. Updating
        // target phis preserves the source CFG value selection exactly.
        std::vector<LLVMBasicBlockRef> members;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(boundary.function);
             block; block = LLVMGetNextBasicBlock(block))
            if (natural_loop_member(block))
                members.push_back(block);
        auto member = [&](LLVMBasicBlockRef block) {
            return std::find(members.begin(), members.end(), block) !=
                   members.end();
        };
        unsigned exit_edges = 0;
        for (LLVMBasicBlockRef block : members) {
            LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
            const unsigned successors = LLVMGetNumSuccessors(terminator);
            for (unsigned successor = 0; successor < successors; ++successor) {
                LLVMBasicBlockRef target = LLVMGetSuccessor(terminator, successor);
                if (member(target))
                    continue;
                LLVMBasicBlockRef cleanup = LLVMAppendBasicBlockInContext(
                    context, boundary.function, "ebpfos.numeric.destroy");
                LLVMSetSuccessor(terminator, successor, cleanup);
                for (LLVMValueRef phi = LLVMGetFirstInstruction(target);
                     phi && LLVMIsAPHINode(phi);) {
                    LLVMValueRef next_phi = LLVMGetNextInstruction(phi);
                    const unsigned count = LLVMCountIncoming(phi);
                    std::vector<LLVMValueRef> values(count);
                    std::vector<LLVMBasicBlockRef> blocks(count);
                    bool changed = false;
                    for (unsigned incoming = 0; incoming < count; ++incoming) {
                        values[incoming] = LLVMGetIncomingValue(phi, incoming);
                        blocks[incoming] = LLVMGetIncomingBlock(phi, incoming);
                        if (blocks[incoming] == block) {
                            blocks[incoming] = cleanup;
                            changed = true;
                        }
                    }
                    if (changed) {
                        LLVMPositionBuilderBefore(builder, phi);
                        LLVMValueRef replacement = LLVMBuildPhi(
                            builder, LLVMTypeOf(phi), "ebpfos.numeric.exit");
                        LLVMAddIncoming(replacement, values.data(),
                                        blocks.data(), count);
                        LLVMReplaceAllUsesWith(phi, replacement);
                        LLVMInstructionEraseFromParent(phi);
                    }
                    phi = next_phi;
                }
                LLVMPositionBuilderAtEnd(builder, cleanup);
                LLVMBuildCall2(builder, destroy_type, iterator_destroy,
                               next_arguments, 1, "");
                LLVMBuildBr(builder, target);
                ++exit_edges;
            }
        }
        LLVMDisposeBuilder(builder);
        lowered.push_back({boundary.function, boundary.header_ordinal,
                           boundary.backedge_ordinal, chosen_bits, 1,
                           exit_edges});
    }
    return lowered;
}


void emit_continuation_boundaries(
    std::ostream &out, const std::vector<ContinuationBoundary> &boundaries) {
    out << "  \"continuation_boundaries\": [\n";
    for (size_t index = 0; index < boundaries.size(); ++index) {
        const ContinuationBoundary &boundary = boundaries[index];
        const std::string identity =
            "llvm-continuation-boundary:" + name(boundary.function) + ":" +
            std::to_string(boundary.header_ordinal) + ":" +
            std::to_string(boundary.backedge_ordinal);
        out << "    {\n"
            << "      \"backedge_instruction_ordinal\": "
            << boundary.backedge_ordinal << ",\n"
            << "      \"backedge_successor_index\": "
            << boundary.backedge_successor_index << ",\n"
            << "      \"decomposition_candidate\": "
            << (boundary.verified_transportable ? "true" : "false") << ",\n"
            << "      \"early_exit_count\": " << boundary.early_exit_count
            << ",\n"
            << "      \"early_exit_destinations\": "
            << json_uint_array(boundary.exit_target_ordinals) << ",\n"
            << "      \"early_exit_terminators\": "
            << json_uint_array(boundary.exiting_terminator_ordinals) << ",\n"
            << "      \"enclosing_backedge_kind\": \""
            << boundary.enclosing_backedge_kind << "\",\n"
            << "      \"enclosing_cycle\": "
            << (boundary.enclosing_cycle ? "true" : "false") << ",\n"
            << "      \"entry_edge_count\": " << boundary.entry_edge_count
            << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \"" << escape(name(boundary.function))
            << "\",\n"
            << "      \"header_instruction_ordinal\": "
            << boundary.header_ordinal << ",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"latch_instruction_ordinal\": "
            << boundary.latch_ordinal << ",\n"
            << "      \"loop_block_count\": " << boundary.loop_block_count
            << ",\n"
            << "      \"loop_instruction_count\": "
            << boundary.loop_instruction_count << ",\n"
            << "      \"loop_metadata\": \"llvm.loop.mustprogress\",\n"
            << "      \"ordered_effects\": [\n";
        for (size_t effect_index = 0;
             effect_index < boundary.ordered_effects.size(); ++effect_index) {
            const ContinuationOrderedEffect &effect =
                boundary.ordered_effects[effect_index];
            out << "        {\n"
                << "          \"callee\": \"" << escape(effect.callee)
                << "\",\n"
                << "          \"effect_kind\": \"" << effect.effect_kind
                << "\",\n"
                << "          \"first_instruction_ordinal\": "
                << effect.first_instruction_ordinal << ",\n"
                << "          \"mapping_ownership\": "
                << (effect.mapping_ownership ? "true" : "false") << ",\n"
                << "          \"resource_release\": "
                << (effect.resource_release ? "true" : "false") << ",\n"
                << "          \"site_count\": " << effect.site_count << ",\n"
                << "          \"unresolved\": "
                << (effect.unresolved ? "true" : "false") << "\n"
                << "        }"
                << (effect_index + 1 == boundary.ordered_effects.size()
                        ? "\n" : ",\n");
        }
        out << "      ],\n"
            << "      \"relation_kind\": \"continuation-boundary\",\n"
            << "      \"resource_ownership\": \""
            << boundary.resource_ownership << "\",\n"
            << "      \"transform\": \"authentication-only-no-ir-rewrite\",\n"
            << "      \"transition_values\": [\n";
        for (size_t value_index = 0;
             value_index < boundary.transition_values.size(); ++value_index) {
            const ContinuationCrossingValue &value =
                boundary.transition_values[value_index];
            out << "        {\n"
                << "          \"arena_relative\": "
                << (value.arena_relative ? "true" : "false") << ",\n"
                << "          \"definition_instruction_ordinal\": "
                << value.definition_ordinal << ",\n"
                << "          \"incoming_index\": " << value.incoming_index
                << ",\n"
                << "          \"pointer_typed\": "
                << (value.pointer_typed ? "true" : "false") << ",\n"
                << "          \"provenance\": \"" << escape(value.provenance)
                << "\",\n"
                << "          \"relations\": "
                << json_string_array(value.relations) << ",\n"
                << "          \"role\": \"" << escape(value.role) << "\",\n"
                << "          \"scalar_bits\": " << value.scalar_bits << ",\n"
                << "          \"scalar_recurrence\": "
                << (value.scalar_recurrence ? "true" : "false") << ",\n"
                << "          \"sealed_linear_token\": "
                << (value.sealed_linear_token ? "true" : "false") << ",\n"
                << "          \"unresolved\": "
                << (value.unresolved ? "true" : "false") << ",\n"
                << "          \"value_kind\": \"" << escape(value.value_kind)
                << "\"\n"
                << "        }"
                << (value_index + 1 == boundary.transition_values.size()
                        ? "\n" : ",\n");
        }
        out << "      ]\n"
            << "    }"
            << (index + 1 == boundaries.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}


void emit_arena_pointer_arguments(
    std::ostream &out, const std::vector<ArenaPointerArgument> &relations,
    uint64_t runtime_virtual_base, uint64_t runtime_arena_bytes) {
    out << "  \"arena_pointer_arguments\": [\n";
    for (size_t index = 0; index < relations.size(); ++index) {
        const ArenaPointerArgument &relation = relations[index];
        out << "    {\n"
            << "      \"effect_ceiling\": \""
            << (relation.writable ? "bounded-arena-read-write"
                                  : "bounded-arena-read-only") << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \"" << escape(relation.function_name)
            << "\",\n"
            << "      \"identity\": \"llvm-arena-pointer-argument:"
            << escape(relation.function_name) << ":"
            << relation.parameter_index << "\",\n"
            << "      \"mutability\": \""
            << (relation.writable ? "successor-owned-writable-arena"
                                  : "successor-owned-read-only-arena")
            << "\",\n"
            << "      \"object_type\": \"" << escape(relation.object_type)
            << "\",\n"
            << "      \"parameter_index\": " << relation.parameter_index
            << ",\n"
            << "      \"relation_kind\": "
               "\"bounded-arena-pointer-argument\",\n"
            << "      \"runtime_arena_bytes\": " << runtime_arena_bytes
            << ",\n"
            << "      \"runtime_virtual_base\": " << runtime_virtual_base
            << ",\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\",\n"
            << "      \"verifier_object_span\": "
            << relation.verifier_object_span << "\n"
            << "    }" << (index + 1 == relations.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}

struct ArenaOwnedPointerReturn {
    LLVMValueRef function = nullptr;
    std::string function_name;
    unsigned return_count = 0;
    bool arena_owned = false;
    std::vector<std::string> provenance;
    std::vector<std::string> callees;
    // Global-subprogram boundary facts.  A BTF global subprogram cannot
    // return a pointer and is checked by signature, not by body, so a pointer
    // result has to move to a trailing bounded arena out-parameter and every
    // pointer argument has to be an arena object pointer (ARG_TAG_ARENA).
    // Both are proved here from the body; `arena_owned` above keeps its
    // stricter unconditional meaning and is not weakened by them.
    std::vector<unsigned> arena_pointer_arguments;
    std::vector<std::string> argument_provenance;
    // `boundary_result_out_parameter_index` is the trailing slot the result
    // moves to, or -1 when the signature cannot take one.
    // `boundary_arena_owned_result` is true only when the result proved owned
    // and has a slot to move to, which is what a global subprogram needs.
    bool boundary_arena_owned_result = false;
    int boundary_result_out_parameter_index = -1;
};

// Walk the whole value graph rather than a bounded prefix: a depth limit
// refuses deep allocator chains for no reason other than their depth, and a
// revisit is the same value again, so a cycle through a phi contributes
// nothing and terminates. `owned` stays true only if no reached value can
// name memory the successor does not own.
bool arena_return_is_owned(LLVMValueRef function, LLVMValueRef root,
                           std::vector<std::string> &callees,
                           std::vector<std::string> &provenance) {
    static constexpr unsigned llvm_getelementptr_opcode = 29;
    static constexpr unsigned llvm_inttoptr_opcode = 40;
    static constexpr unsigned llvm_bitcast_opcode = 41;
    static constexpr unsigned llvm_addrspacecast_opcode = 60;
    // The source's own non-dereferenceable sentinel window. kmalloc returns
    // ZERO_SIZE_PTR for a zero-size request and every consumer tests it with
    // ZERO_OR_NULL_PTR, the `< 0x11` guard this pass already authenticates as
    // a non-NULL guard. Such a value never reaches a dereference, so it
    // constrains the representation no more than NULL does.
    static constexpr uint64_t zero_or_null_ptr_limit = 0x11;
    static constexpr int64_t maximum_error_pointer = 4095;
    const auto is_nondereferenceable_sentinel = [&](LLVMValueRef integer) {
        if (!LLVMIsAConstantInt(integer))
            return false;
        const uint64_t raw = LLVMConstIntGetZExtValue(integer);
        const int64_t signed_value = LLVMConstIntGetSExtValue(integer);
        return raw < zero_or_null_ptr_limit ||
               (signed_value < 0 && signed_value >= -maximum_error_pointer);
    };
    bool owned = true;
    std::vector<LLVMValueRef> pending{root};
    std::vector<LLVMValueRef> seen;
    auto note = [&provenance](const std::string &text) {
        provenance.push_back(text);
    };
    while (!pending.empty()) {
        LLVMValueRef value = pending.back();
        pending.pop_back();
        if (!value ||
            std::find(seen.begin(), seen.end(), value) != seen.end())
            continue;
        seen.push_back(value);
        if (LLVMIsNull(value)) {
            note("null");
            continue;
        }
        if (LLVMIsAGlobalVariable(value)) {
            note("successor-global:" + name(value));
            continue;
        }
        if (LLVMIsAConstantExpr(value)) {
            const unsigned opcode = LLVMGetConstOpcode(value);
            if (opcode == llvm_getelementptr_opcode ||
                opcode == llvm_bitcast_opcode ||
                opcode == llvm_addrspacecast_opcode) {
                pending.push_back(LLVMGetOperand(value, 0));
                continue;
            }
            if (opcode == llvm_inttoptr_opcode &&
                is_nondereferenceable_sentinel(LLVMGetOperand(value, 0))) {
                note(LLVMConstIntGetSExtValue(LLVMGetOperand(value, 0)) < 0
                         ? "error-pointer-sentinel"
                         : "zero-or-null-sentinel");
                continue;
            }
            owned = false;
            note("unowned-constant-opcode:" + std::to_string(opcode));
            continue;
        }
        if (!LLVMIsAInstruction(value)) {
            owned = false;
            note("unowned-non-instruction");
            continue;
        }
        bool parameter = false;
        for (unsigned index = 0; index < LLVMCountParams(function); ++index)
            if (LLVMGetParam(function, index) == value) {
                owned = false;
                note("unowned-parameter:" + std::to_string(index));
                parameter = true;
                break;
            }
        if (parameter)
            continue;
        const unsigned opcode = LLVMGetInstructionOpcode(value);
        if (opcode == llvm_getelementptr_opcode ||
            opcode == llvm_bitcast_opcode ||
            opcode == llvm_addrspacecast_opcode) {
            pending.push_back(LLVMGetOperand(value, 0));
            continue;
        }
        if (opcode == llvm_inttoptr_opcode) {
            if (is_nondereferenceable_sentinel(LLVMGetOperand(value, 0))) {
                note(LLVMConstIntGetSExtValue(LLVMGetOperand(value, 0)) < 0
                         ? "error-pointer-sentinel"
                         : "zero-or-null-sentinel");
                continue;
            }
            owned = false;
            note("unowned-computed-address");
            continue;
        }
        if (LLVMIsALoadInst(value)) {
            note("stored-pointer-word");
            continue;
        }
        if (LLVMIsAAllocaInst(value)) {
            owned = false;
            note("unowned-stack-slot");
            continue;
        }
        if (LLVMIsACallInst(value)) {
            LLVMValueRef callee = LLVMGetCalledValue(value);
            if (!callee || !LLVMIsAFunction(callee)) {
                owned = false;
                note("unowned-indirect-call");
                continue;
            }
            if (!LLVMGetFirstBasicBlock(callee)) {
                owned = false;
                note("unowned-external:" + name(callee));
                continue;
            }
            // Conditional on the callee; closed by the fixpoint below.
            callees.push_back(name(callee));
            note("call-result:" + name(callee));
            continue;
        }
        if (LLVMIsAPHINode(value)) {
            for (unsigned index = 0; index < LLVMCountIncoming(value); ++index)
                pending.push_back(LLVMGetIncomingValue(value, index));
            continue;
        }
        if (LLVMIsASelectInst(value)) {
            pending.push_back(LLVMGetOperand(value, 1));
            pending.push_back(LLVMGetOperand(value, 2));
            continue;
        }
        owned = false;
        note("unowned-opcode:" + std::to_string(opcode));
    }
    return owned;
}

// ---------------------------------------------------------------------------
// Source-derived call closure.
//
// The packer decides which calls survive by a frame budget over every packed
// component, not by what the workload reaches. This computes the other view:
// starting from a named root, the transitive set of functions the source can
// actually call, and how deep that is. An indirect call contributes every
// address-taken function whose type matches the call's signature -- that is
// what "legitimate indirect target" means here, and it is derived from the
// module, not from an allowlist or a profile.
//
// A function is address-taken when some user of it is not the callee operand
// of a direct call. The closure is therefore an over-approximation of what
// executes, which is the safe direction for deciding what must be preserved.
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// Indirect call target sets.
//
// Matching an indirect call only by signature answers "which functions could
// have this type", which on this module is about 160 per site and decides
// nothing. What the dispatch path needs is which functions actually reach the
// pointer being called. That is a flow question, and the module is whole, so
// it can be answered: resolve the called pointer to a struct field, then
// collect every function stored into that same field anywhere in the module,
// including through global initializers.
//
// Soundness is the constraint, not precision. Two things keep the result an
// over-approximation rather than a guess:
//
//   * a function whose address goes somewhere this analysis cannot attribute
//     to a field -- passed as an argument, stored through an address it
//     cannot name, escaped into an opaque constant -- joins the `escaped` set
//     and is added to every signature-compatible site. It is never dropped.
//   * a call whose pointer cannot be resolved to a field reports
//     `field_resolved` false and falls back to the signature bound.
//
// So a consumer may always use the emitted set; `precise` only says whether
// the set is the field's own targets with nothing escaped mixed in.
// ---------------------------------------------------------------------------

bool function_address_is_taken(LLVMValueRef function);

struct IndirectCallTargets {
    LLVMValueRef call = nullptr;   // not emitted; the rewrite joins on this
    bool devirtualized = false;    // set if this site was later specialized
    bool closed_world_dispatched = false;   // routed through a dispatcher
    std::string caller;
    unsigned call_instruction_ordinal = 0;
    std::string field;
    bool field_resolved = false;
    bool precise = false;
    unsigned signature_upper_bound = 0;
    std::vector<std::string> field_targets;
    std::vector<std::string> escaped_targets;
};

struct FieldKey {
    std::string type;
    uint64_t offset = 0;
    bool operator<(const FieldKey &other) const {
        return type != other.type ? type < other.type : offset < other.offset;
    }
};

// LLVM synthesises `llvm.used` / `llvm.compiler.used` and the kernel's
// __ADDRESSABLE() macro emits into `.discard.addressable`. Both exist only to
// stop the linker dropping a symbol; neither is ever loaded, so a function
// appearing in one is not evidence that anything calls it indirectly.
bool global_is_link_level_only(LLVMValueRef global) {
    const std::string named = name(global);
    if (named == "llvm.used" || named == "llvm.compiler.used")
        return true;
    const char *section = LLVMGetSection(global);
    return section && std::string(section) == ".discard.addressable";
}

std::string struct_type_name(LLVMTypeRef type) {
    static constexpr unsigned llvm_struct_type_kind = 10;
    if (!type || LLVMGetTypeKind(type) != llvm_struct_type_kind)
        return "";
    const char *named = LLVMGetStructName(type);
    return named ? std::string(named) : "";
}

// A pointer names a field when it is a constant-index getelementptr into a
// named struct. Anything else -- a computed index, an unnamed type, a bare
// pointer -- is left unresolved rather than guessed at.
bool resolve_field(LLVMModuleRef module, LLVMValueRef address,
                   FieldKey &key) {
    if (!address || !LLVMIsAGetElementPtrInst(address))
        return false;
    LLVMTypeRef source = LLVMGetGEPSourceElementType(address);
    // A dispatch table is a global array of function pointers indexed at
    // runtime -- sys_call_table is the canonical one. The index is not
    // constant, so there is no single element to name, but the array itself
    // is a coordinate: every function the module places in it, and nothing
    // else, can be reached through it.
    static constexpr unsigned llvm_array_type_kind = 11;
    LLVMValueRef base = LLVMGetOperand(address, 0);
    if (base && LLVMIsAGlobalVariable(base) &&
        LLVMGetTypeKind(source) == llvm_array_type_kind) {
        key.type = "@" + name(base);
        key.offset = 0;
        return true;
    }
    const std::string type = struct_type_name(source);
    if (type.empty())
        return false;
    uint64_t offset = 0;
    if (!constant_gep_byte_offset(module, address, offset))
        return false;
    key.type = type;
    key.offset = offset;
    return true;
}

LLVMValueRef stored_function(LLVMValueRef value) {
    static constexpr unsigned llvm_bitcast_opcode = 41;
    static constexpr unsigned llvm_addrspacecast_opcode = 60;
    for (unsigned depth = 0; depth < 4 && value; ++depth) {
        if (LLVMIsAFunction(value))
            return value;
        if (LLVMIsAConstantExpr(value) &&
            (LLVMGetConstOpcode(value) == llvm_bitcast_opcode ||
             LLVMGetConstOpcode(value) == llvm_addrspacecast_opcode)) {
            value = LLVMGetOperand(value, 0);
            continue;
        }
        break;
    }
    return nullptr;
}

// Walk a global's initializer, recording every function it places and the
// field it places it in. An element whose position cannot be named still
// records the function, as escaped.
// `enclosing` / `base` name the position being filled: the nearest named
// struct containing it and the byte offset within that struct. C anonymous
// unions and inline arrays lower to literal LLVM types with no name of their
// own, but a function placed inside one still lands at a fixed offset of the
// named struct that encloses it -- which is exactly the coordinate a GEP at
// the call site resolves to. Carrying the pair down keeps those positions
// attributable instead of escaping them.
void collect_initializer_functions(
    LLVMTargetDataRef layout, LLVMTypeRef type, LLVMValueRef constant,
    std::map<FieldKey, std::set<std::string>> &fields,
    std::set<std::string> &escaped, unsigned depth,
    const std::string &enclosing, uint64_t base) {
    static constexpr unsigned llvm_struct_type_kind = 10;
    static constexpr unsigned llvm_array_type_kind = 11;
    if (!constant || depth > 8)
        return;
    if (LLVMValueRef function = stored_function(constant)) {
        if (enclosing.empty())
            escaped.insert(name(function));
        else
            fields[{enclosing, base}].insert(name(function));
        return;
    }
    if (!LLVMIsAConstant(constant))
        return;
    const unsigned kind = LLVMGetTypeKind(type);
    const unsigned operands = LLVMGetNumOperands(constant);
    if (kind == llvm_struct_type_kind) {
        // A named struct restarts the coordinate system; a literal one keeps
        // whatever named struct already encloses it.
        const std::string named = struct_type_name(type);
        const std::string inner = named.empty() ? enclosing : named;
        const uint64_t inner_base = named.empty() ? base : 0;
        for (unsigned index = 0;
             index < operands && index < LLVMCountStructElementTypes(type);
             ++index)
            collect_initializer_functions(
                layout, LLVMStructGetTypeAtIndex(type, index),
                LLVMGetOperand(constant, index), fields, escaped, depth + 1,
                inner, inner_base + LLVMOffsetOfElement(layout, type, index));
        return;
    }
    if (kind == llvm_array_type_kind) {
        LLVMTypeRef element_type = LLVMGetElementType(type);
        const bool array_global = !enclosing.empty() && enclosing[0] == '@';
        const uint64_t stride =
            array_global ? 0 : LLVMABISizeOfType(layout, element_type);
        for (unsigned index = 0; index < operands; ++index)
            collect_initializer_functions(
                layout, element_type, LLVMGetOperand(constant, index), fields,
                escaped, depth + 1, enclosing, base + index * stride);
        return;
    }
    for (unsigned index = 0; index < operands; ++index)
        if (LLVMValueRef function = stored_function(
                LLVMGetOperand(constant, index)))
            escaped.insert(name(function));
}

std::vector<IndirectCallTargets>
discover_indirect_call_targets(LLVMModuleRef module) {
    const LLVMTargetDataRef layout = LLVMGetModuleDataLayout(module);
    std::map<FieldKey, std::set<std::string>> fields;
    std::set<std::string> escaped;
    std::map<LLVMTypeRef, std::vector<std::string>> by_signature;

    for (LLVMValueRef global = LLVMGetFirstGlobal(module); global;
         global = LLVMGetNextGlobal(global))
    {
        if (global_is_link_level_only(global))
            continue;
        LLVMTypeRef value_type = LLVMGlobalGetValueType(global);
        static constexpr unsigned llvm_array_type_kind = 11;
        const std::string coordinate =
            LLVMGetTypeKind(value_type) == llvm_array_type_kind
                ? "@" + name(global)
                : struct_type_name(value_type);
        collect_initializer_functions(layout, value_type,
                                      LLVMGetInitializer(global), fields,
                                      escaped, 0, coordinate, 0);
    }

    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        if (LLVMGetFirstBasicBlock(function) &&
            function_address_is_taken(function))
            by_signature[LLVMGlobalGetValueType(function)].push_back(
                name(function));
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block))
            for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
                 instruction;
                 instruction = LLVMGetNextInstruction(instruction)) {
                if (LLVMIsAStoreInst(instruction)) {
                    LLVMValueRef target =
                        stored_function(LLVMGetOperand(instruction, 0));
                    if (!target)
                        continue;
                    FieldKey key;
                    if (resolve_field(module, LLVMGetOperand(instruction, 1),
                                      key))
                        fields[key].insert(name(target));
                    else
                        escaped.insert(name(target));   // unattributable
                    continue;
                }
                if (!LLVMIsACallInst(instruction))
                    continue;
                // A function handed to a call as data escapes; as the callee
                // of a direct call it does not.
                for (unsigned index = 0;
                     index < LLVMGetNumArgOperands(instruction); ++index)
                    if (LLVMValueRef argument = stored_function(
                            LLVMGetArgOperand(instruction, index)))
                        escaped.insert(name(argument));
            }
    }

    // Consumers join on a sorted, duplicate-free set; sorting the candidate
    // lists once keeps every derived list in that shape.
    for (auto &entry : by_signature)
        std::sort(entry.second.begin(), entry.second.end());

    std::vector<IndirectCallTargets> sites;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function))
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block))
            for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
                 call = LLVMGetNextInstruction(call)) {
                if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
                    continue;
                LLVMValueRef callee = LLVMGetCalledValue(call);
                if (callee && LLVMIsAFunction(callee))
                    continue;
                IndirectCallTargets site;
                site.call = call;
                site.caller = name(function);
                site.call_instruction_ordinal =
                    instruction_ordinal(function, call);
                LLVMTypeRef signature = LLVMGetCalledFunctionType(call);
                const std::vector<std::string> &candidates =
                    by_signature[signature];
                site.signature_upper_bound =
                    static_cast<unsigned>(candidates.size());
                FieldKey key;
                if (callee && LLVMIsALoadInst(callee) &&
                    resolve_field(module, LLVMGetOperand(callee, 0), key)) {
                    site.field_resolved = true;
                    site.field = key.type + "+" + std::to_string(key.offset);
                    auto found = fields.find(key);
                    if (found != fields.end())
                        site.field_targets.assign(found->second.begin(),
                                                  found->second.end());
                    for (const std::string &candidate : candidates)
                        if (escaped.count(candidate))
                            site.escaped_targets.push_back(candidate);
                    site.precise = site.escaped_targets.empty();
                }
                sites.push_back(site);
            }
    std::sort(sites.begin(), sites.end(),
              [](const IndirectCallTargets &left,
                 const IndirectCallTargets &right) {
                  if (left.caller != right.caller)
                      return left.caller < right.caller;
                  return left.call_instruction_ordinal <
                         right.call_instruction_ordinal;
              });
    return sites;
}

// ---------------------------------------------------------------------------
// Guarded devirtualization of certified singleton targets.
//
// Where the analysis above proves a site can only reach one function, that
// call is still emitted as a load-and-jump: nothing downstream can see the
// callee, so it cannot be inlined, its frame cannot be counted against the
// call-depth budget, and the verifier has to treat it as opaque.
//
// The rewrite specialises the site without relying on the analysis being
// complete:
//
//     %f = load ptr, ptr %slot
//     %is = icmp eq ptr %f, @target
//     br i1 %is, label %direct, label %indirect
//   direct:                          ; provably the only reachable callee
//     %a = call @target(args...)
//     br label %join
//   indirect:                        ; the original instruction, untouched
//     %b = call %f(args...)
//     br label %join
//   join:
//     %r = phi [ %a, %direct ], [ %b, %indirect ]
//
// The guard is what makes this safe. If the target set were ever wrong -- a
// store this analysis could not attribute, or a coordinate split by LLVM
// renaming a duplicate struct type at link time -- control simply takes the
// indirect edge and the original call runs. So the transform is semantics
// preserving on its own terms, not merely on the strength of the analysis.
//
// The original call instruction is *moved* into the indirect arm rather than
// rebuilt, so its attributes, calling convention and operand bundles survive
// exactly. The new direct call is given the same calling convention and a
// copy of every call-site attribute, and sites that cannot be reproduced
// faithfully (tail calls, mismatched types or conventions, a target with no
// body) are left alone.
// ---------------------------------------------------------------------------

struct GuardedDevirtualization {
    // Held so the transformed-module coordinates can be taken once every
    // rewrite is done, rather than depending on rewrite order. As the
    // transform stands the two are equivalent -- new blocks are appended
    // past the ones an earlier rewrite recorded, so those never move -- but
    // reading the final module is the property actually wanted, and it
    // survives someone later inserting blocks instead of appending them.
    LLVMValueRef guard = nullptr;
    LLVMValueRef direct_call = nullptr;
    LLVMValueRef indirect_call = nullptr;
    LLVMValueRef function = nullptr;

    std::string caller;
    std::string target;
    // Indexes the module as analysed, and joins against every other relation
    // in the sidecar, which is also emitted against that module.
    unsigned source_call_instruction_ordinal = 0;
    // Index the module actually written out, so a consumer can bind to the
    // guard rather than having to re-derive it.
    unsigned transformed_guard_instruction_ordinal = 0;
    unsigned transformed_direct_call_instruction_ordinal = 0;
    unsigned transformed_indirect_call_instruction_ordinal = 0;
};

// `from_index` and `to_index` differ when the argument list shifts, as it
// does for a dispatcher that takes the callee in slot zero. Attribute
// indices are 1-based over parameters, with 0 the return value and ~0 the
// function itself.
void copy_call_site_attributes(LLVMValueRef from, LLVMValueRef to,
                               unsigned from_index, unsigned to_index) {
    const unsigned count = LLVMGetCallSiteAttributeCount(from, from_index);
    if (!count)
        return;
    std::vector<LLVMAttributeRef> attributes(count);
    LLVMGetCallSiteAttributes(from, from_index, attributes.data());
    for (LLVMAttributeRef attribute : attributes)
        LLVMAddCallSiteAttribute(to, to_index, attribute);
}

void copy_call_site_attributes(LLVMValueRef from, LLVMValueRef to,
                               unsigned index) {
    copy_call_site_attributes(from, to, index, index);
}

bool devirtualization_is_faithful(LLVMValueRef call, LLVMValueRef target) {
    if (!target || !LLVMGetFirstBasicBlock(target))
        return false;                       // declaration only: nothing to call
    static constexpr unsigned llvm_tail_call_kind_must_tail = 2;
    if (LLVMIsAInvokeInst(call))
        return false;                       // control flow we are not rebuilding
    // `tail` is a hint about the callee's use of the caller frame and stays
    // true of the same callee reached directly. `musttail` is a placement
    // constraint -- the call must be immediately followed by a return -- and
    // the guard diamond breaks that, so those sites are left alone.
    if (LLVMGetTailCallKind(call) == llvm_tail_call_kind_must_tail)
        return false;
    if (LLVMGetCalledFunctionType(call) != LLVMGlobalGetValueType(target))
        return false;                       // a cast would change the ABI
    if (LLVMGetInstructionCallConv(call) != LLVMGetFunctionCallConv(target))
        return false;
    LLVMBasicBlockRef block = LLVMGetInstructionParent(call);
    return block && LLVMGetBasicBlockTerminator(block) &&
           LLVMGetBasicBlockTerminator(block) != call;
}

// Splitting a block moves its terminator, so every phi in a successor still
// names the original block as the predecessor it no longer is. The C API has
// no way to rewrite an incoming block in place, so the phi is rebuilt with
// the corrected edge and the old one replaced.
void retarget_successor_phis(LLVMBuilderRef builder, LLVMBasicBlockRef from,
                             LLVMBasicBlockRef to) {
    static constexpr unsigned llvm_phi_opcode = 44;
    LLVMValueRef terminator = LLVMGetBasicBlockTerminator(to);
    if (!terminator)
        return;
    for (unsigned index = 0; index < LLVMGetNumSuccessors(terminator);
         ++index) {
        LLVMBasicBlockRef successor = LLVMGetSuccessor(terminator, index);
        std::vector<LLVMValueRef> phis;
        for (LLVMValueRef instruction = LLVMGetFirstInstruction(successor);
             instruction;
             instruction = LLVMGetNextInstruction(instruction)) {
            if (LLVMGetInstructionOpcode(instruction) != llvm_phi_opcode)
                break;
            phis.push_back(instruction);
        }
        for (LLVMValueRef phi : phis) {
            const unsigned count = LLVMCountIncoming(phi);
            bool affected = false;
            for (unsigned edge = 0; edge < count; ++edge)
                affected |= LLVMGetIncomingBlock(phi, edge) == from;
            if (!affected)
                continue;
            std::vector<LLVMValueRef> values;
            std::vector<LLVMBasicBlockRef> blocks;
            for (unsigned edge = 0; edge < count; ++edge) {
                values.push_back(LLVMGetIncomingValue(phi, edge));
                LLVMBasicBlockRef block = LLVMGetIncomingBlock(phi, edge);
                blocks.push_back(block == from ? to : block);
            }
            LLVMPositionBuilderBefore(builder, phi);
            LLVMValueRef rebuilt =
                LLVMBuildPhi(builder, LLVMTypeOf(phi), "");
            LLVMInstructionSetDebugLoc(rebuilt,
                                       LLVMInstructionGetDebugLoc(phi));
            LLVMAddIncoming(rebuilt, values.data(), blocks.data(), count);
            LLVMReplaceAllUsesWith(phi, rebuilt);
            LLVMInstructionEraseFromParent(phi);
        }
    }
}

std::vector<GuardedDevirtualization> devirtualize_precise_indirect_calls(
    LLVMModuleRef module, std::vector<IndirectCallTargets> &sites) {
    static constexpr unsigned llvm_void_type_kind = 0;
    static constexpr unsigned llvm_int_predicate_eq = 32;
    LLVMContextRef context = LLVMGetModuleContext(module);
    std::vector<GuardedDevirtualization> applied;

    for (IndirectCallTargets &site : sites) {
        // Only a site the analysis certified: coordinate resolved, nothing
        // escaped into it, and exactly one function placed there.
        if (!site.precise || site.field_targets.size() != 1 || !site.call)
            continue;
        LLVMValueRef call = site.call;
        LLVMValueRef target =
            LLVMGetNamedFunction(module, site.field_targets.front().c_str());
        if (!devirtualization_is_faithful(call, target))
            continue;

        LLVMValueRef callee = LLVMGetCalledValue(call);
        LLVMTypeRef signature = LLVMGetCalledFunctionType(call);
        LLVMBasicBlockRef entry = LLVMGetInstructionParent(call);
        LLVMValueRef function = LLVMGetBasicBlockParent(entry);

        std::vector<LLVMValueRef> arguments;
        for (unsigned index = 0; index < LLVMGetNumArgOperands(call); ++index)
            arguments.push_back(LLVMGetArgOperand(call, index));

        // Everything after the call becomes the join block, so the call is
        // the last thing left in the original block.
        std::vector<LLVMValueRef> trailing;
        for (LLVMValueRef next = LLVMGetNextInstruction(call); next;
             next = LLVMGetNextInstruction(next))
            trailing.push_back(next);

        LLVMBasicBlockRef direct =
            LLVMAppendBasicBlockInContext(context, function, "ebpfos.direct");
        LLVMBasicBlockRef indirect = LLVMAppendBasicBlockInContext(
            context, function, "ebpfos.indirect");
        LLVMBasicBlockRef join =
            LLVMAppendBasicBlockInContext(context, function, "ebpfos.join");

        LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
        LLVMPositionBuilderAtEnd(builder, join);
        for (LLVMValueRef moved : trailing) {
            LLVMInstructionRemoveFromParent(moved);
            LLVMInsertIntoBuilder(builder, moved);
        }

        // The trailing instructions took the terminator with them, so the
        // successors' phis now point at a block that no longer reaches them.
        retarget_successor_phis(builder, entry, join);

        LLVMInstructionRemoveFromParent(call);
        LLVMPositionBuilderAtEnd(builder, entry);
        LLVMValueRef same = LLVMBuildICmp(builder, llvm_int_predicate_eq,
                                          callee, target, "ebpfos.is.target");
        LLVMBuildCondBr(builder, same, direct, indirect);

        LLVMPositionBuilderAtEnd(builder, direct);
        LLVMValueRef specialized =
            LLVMBuildCall2(builder, signature, target, arguments.data(),
                           static_cast<unsigned>(arguments.size()), "");
        LLVMSetInstructionCallConv(specialized,
                                   LLVMGetInstructionCallConv(call));
        // A call in a function with debug info must carry a location, and the
        // specialized call stands exactly where the original one did.
        LLVMInstructionSetDebugLoc(specialized,
                                   LLVMInstructionGetDebugLoc(call));
        LLVMInstructionSetDebugLoc(same, LLVMInstructionGetDebugLoc(call));
        LLVMSetTailCallKind(specialized, LLVMGetTailCallKind(call));
        copy_call_site_attributes(call, specialized, ~0U);   // function
        copy_call_site_attributes(call, specialized, 0U);    // return
        for (unsigned index = 1; index <= arguments.size(); ++index)
            copy_call_site_attributes(call, specialized, index);
        LLVMBuildBr(builder, join);

        LLVMPositionBuilderAtEnd(builder, indirect);
        LLVMInsertIntoBuilder(builder, call);
        LLVMBuildBr(builder, join);

        if (LLVMGetTypeKind(LLVMGetReturnType(signature)) !=
            llvm_void_type_kind) {
            LLVMPositionBuilderBefore(builder, LLVMGetFirstInstruction(join));
            LLVMValueRef merged = LLVMBuildPhi(
                builder, LLVMGetReturnType(signature), "ebpfos.callee.result");
            LLVMInstructionSetDebugLoc(merged,
                                       LLVMInstructionGetDebugLoc(call));
            // Replace uses before wiring the incoming values, so the phi does
            // not end up as its own operand.
            LLVMReplaceAllUsesWith(call, merged);
            LLVMValueRef incoming[] = {specialized, call};
            LLVMBasicBlockRef blocks[] = {direct, indirect};
            LLVMAddIncoming(merged, incoming, blocks, 2);
        }
        LLVMDisposeBuilder(builder);

        GuardedDevirtualization record;
        record.guard = same;
        record.direct_call = specialized;
        record.indirect_call = call;
        record.function = function;
        record.caller = site.caller;
        record.target = site.field_targets.front();
        record.source_call_instruction_ordinal =
            site.call_instruction_ordinal;
        site.devirtualized = true;
        applied.push_back(record);
    }

    // Read off the finished module, so these name real positions in the
    // IR that is about to be written.
    for (GuardedDevirtualization &record : applied) {
        record.transformed_guard_instruction_ordinal =
            instruction_ordinal(record.function, record.guard);
        record.transformed_direct_call_instruction_ordinal =
            instruction_ordinal(record.function, record.direct_call);
        record.transformed_indirect_call_instruction_ordinal =
            instruction_ordinal(record.function, record.indirect_call);
    }
    return applied;
}

// ---------------------------------------------------------------------------
// Closed-world dispatch for indirect calls.
//
// BPF has no verifiable indirect call: `callx` is BPF_JMP|BPF_CALL|BPF_X, and
// check_insn (verifier.c) rejects any BPF_CALL whose source is not BPF_K with
// "BPF_CALL uses reserved fields". So every indirect call in the image is an
// execution blocker, and guarding one site only adds a verifiable path beside
// the unverifiable one -- it does not remove it.
//
// The way out does not require trusting the target-set analysis at all. A
// value that can legally be called is the address of a function, and a
// function address can only enter the program as a function constant. So for
// a given signature, the set of address-taken functions with that type is an
// exhaustive enumeration of what any call of that type can reach. Comparing
// against each in turn and calling it directly is therefore semantics
// preserving by construction, not by analysis.
//
// That set is shared, so the cost is per signature rather than per site: each
// function has exactly one type, so the arms across all dispatchers sum to
// the number of address-taken functions, not to sites x candidates.
//
//   define i64 @__ebpfos_indirect_dispatch_N(ptr %callee, i64 %a) {
//     %e0 = icmp eq ptr %callee, @f0
//     br i1 %e0, label %call0, label %test1
//   call0: %r0 = call i64 @f0(i64 %a)
//          ret i64 %r0
//   ...
//   exhausted:
//     unreachable        ; only if %callee is not any function of this type,
//   }                    ; which is already undefined behaviour
//
// A signature whose address-taken set contains a declaration is *not*
// enumerable -- there is no body to call directly, so the chain would not be
// exhaustive and the terminator would be a lie. Those signatures are left
// alone and keep their indirect call. The analysis is used only to order the
// arms, never to justify the terminator.
// ---------------------------------------------------------------------------

struct ClosedWorldDispatch {
    std::string dispatcher;
    std::string signature;
    unsigned arms = 0;
    unsigned rewritten_sites = 0;
};

std::string type_text(LLVMTypeRef type) {
    char *printed = LLVMPrintTypeToString(type);
    const std::string text = printed ? printed : "";
    if (printed)
        LLVMDisposeMessage(printed);
    return text;
}

// Enumerating a signature is only exhaustive if the callee cannot have come
// from outside this module. That does not hold in general: `run` below is
// public, so another link unit may hand it a table holding a function whose
// constant never appears here, and calling it is perfectly well defined.
//
//   define i64 @run(ptr %o, i64 %v) {          ; caller supplies %o
//     %f = load ptr, ptr %o
//     %r = call i64 %f(i64 %v)
//
// A dispatcher built from this module's functions would miss that callee and
// fall into `unreachable`. So the enumeration needs a *site* proof that the
// pointer came from storage this module fully controls.
//
// Storage qualifies when it is a global with internal or private linkage --
// no other link unit can name it -- and its contents cannot change from the
// initializer. That holds two ways:
//
//   * the global is constant, so nothing may write it at all; or
//   * nothing in this module writes it and its address never escapes, so
//     nothing outside can obtain a pointer to write through either.
//
// Anything else keeps its indirect call. An unproved site is left exactly as
// it was rather than aborted.
bool global_is_sealed_function_storage(LLVMValueRef global) {
    const unsigned linkage = LLVMGetLinkage(global);
    if (linkage != 8 && linkage != 9)   // internal, private
        return false;
    if (!LLVMGetInitializer(global))
        return false;
    if (LLVMIsGlobalConstant(global))
        return true;

    // Mutable, so it is sealed only if this module never writes it and never
    // lets its address reach anything that could.
    std::vector<LLVMValueRef> pending(1, global);
    std::vector<LLVMValueRef> seen;
    while (!pending.empty()) {
        LLVMValueRef value = pending.back();
        pending.pop_back();
        if (std::find(seen.begin(), seen.end(), value) != seen.end())
            continue;
        seen.push_back(value);
        for (LLVMUseRef use = LLVMGetFirstUse(value); use;
             use = LLVMGetNextUse(use)) {
            LLVMValueRef user = LLVMGetUser(use);
            if (!user)
                return false;
            if (LLVMIsALoadInst(user))
                continue;
            if (LLVMIsAGetElementPtrInst(user) ||
                (LLVMIsAConstantExpr(user) &&
                 LLVMGetConstOpcode(user) == 29)) {   // getelementptr
                pending.push_back(user);
                continue;
            }
            return false;   // a store, a call argument, or something unknown
        }
    }
    return true;
}

bool sealed_function_storage(LLVMValueRef address,
                             const std::set<LLVMValueRef> &sealed,
                             std::vector<LLVMValueRef> &seen) {
    if (!address ||
        std::find(seen.begin(), seen.end(), address) != seen.end())
        return false;
    seen.push_back(address);
    if (LLVMIsAGlobalVariable(address))
        return sealed.count(address) != 0;
    if (LLVMIsAGetElementPtrInst(address) ||
        (LLVMIsAConstantExpr(address) && LLVMGetConstOpcode(address) == 29))
        return sealed_function_storage(LLVMGetOperand(address, 0), sealed,
                                       seen);
    if (LLVMIsASelectInst(address))
        return sealed_function_storage(LLVMGetOperand(address, 1), sealed,
                                       seen) &&
               sealed_function_storage(LLVMGetOperand(address, 2), sealed,
                                       seen);
    if (LLVMIsAPHINode(address)) {
        if (!LLVMCountIncoming(address))
            return false;
        for (unsigned index = 0; index < LLVMCountIncoming(address); ++index)
            if (!sealed_function_storage(LLVMGetIncomingValue(address, index),
                                         sealed, seen))
                return false;
        return true;
    }
    return false;
}

bool call_uses_sealed_function_storage(LLVMValueRef call,
                                       const std::set<LLVMValueRef> &sealed) {
    LLVMValueRef callee = LLVMGetCalledValue(call);
    if (!callee || !LLVMIsALoadInst(callee))
        return false;
    std::vector<LLVMValueRef> seen;
    return sealed_function_storage(LLVMGetOperand(callee, 0), sealed, seen);
}

std::vector<ClosedWorldDispatch> lower_indirect_calls_to_closed_dispatch(
    LLVMModuleRef module, std::vector<IndirectCallTargets> &sites) {
    static constexpr unsigned llvm_int_predicate_eq = 32;
    static constexpr unsigned llvm_void_type_kind = 0;
    LLVMContextRef context = LLVMGetModuleContext(module);

    // A declaration can still be an arm. The arm is a direct call, BPF_K
    // like any other, and if the module already calls that symbol directly
    // somewhere then naming it here adds no link obligation that did not
    // already exist. That matters because the blockers on this image are
    // Linux static-call trampolines (__SCT__*) and x86 assembly entry
    // points, and 46 of the 86 are already called directly.
    //
    // A declaration that is not already direct-called is different: an arm
    // for it would introduce a fresh undefined symbol the image would have
    // to resolve, which is worse than leaving the site alone. Those
    // signatures stay non-enumerable.
    std::set<std::string> directly_called;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function))
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block))
            for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
                 instruction;
                 instruction = LLVMGetNextInstruction(instruction)) {
                if (!LLVMIsACallInst(instruction))
                    continue;
                LLVMValueRef callee = LLVMGetCalledValue(instruction);
                if (callee && LLVMIsAFunction(callee))
                    directly_called.insert(name(callee));
            }

    std::map<LLVMTypeRef, std::vector<LLVMValueRef>> defined;
    std::set<LLVMTypeRef> has_declaration;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        if (!function_address_is_taken(function))
            continue;
        LLVMTypeRef type = LLVMGlobalGetValueType(function);
        if (LLVMGetFirstBasicBlock(function) ||
            directly_called.count(name(function)))
            defined[type].push_back(function);
        else
            has_declaration.insert(type);
    }
    for (auto &entry : defined)
        std::sort(entry.second.begin(), entry.second.end(),
                  [](LLVMValueRef left, LLVMValueRef right) {
                      return name(left) < name(right);
                  });

    // Which signatures are worth a dispatcher, and which calls to rewrite.
    // Runs before the guard specialization, because an exhaustive dispatch
    // removes the indirect call outright where a guard would only add a fast
    // path beside one. A site handled here has its call erased, so it is
    // cleared and the later pass skips it.
    std::set<LLVMValueRef> sealed;
    for (LLVMValueRef global = LLVMGetFirstGlobal(module); global;
         global = LLVMGetNextGlobal(global))
        if (global_is_sealed_function_storage(global))
            sealed.insert(global);

    std::map<LLVMTypeRef, std::vector<IndirectCallTargets *>> calls;
    for (IndirectCallTargets &site : sites) {
        if (!site.call)
            continue;
        // Without this the enumeration is not exhaustive: the callee could
        // have been supplied by another link unit.
        if (!call_uses_sealed_function_storage(site.call, sealed))
            continue;
        LLVMTypeRef type = LLVMGetCalledFunctionType(site.call);
        if (has_declaration.count(type) || !defined.count(type))
            continue;   // not enumerable, so not closed
        // `tail` only promises the callee does not touch the caller's
        // frame; routing through a dispatcher adds a frame but the marker is
        // a hint, so it is dropped rather than the site skipped. `musttail`
        // demands the call be immediately followed by a return, which a
        // dispatcher call cannot honour.
        static constexpr unsigned llvm_tail_call_kind_must_tail = 2;
        if (LLVMIsAInvokeInst(site.call) ||
            LLVMGetTailCallKind(site.call) == llvm_tail_call_kind_must_tail)
            continue;
        calls[type].push_back(&site);
    }

    std::vector<ClosedWorldDispatch> emitted;
    unsigned serial = 0;
    for (auto &entry : calls) {
        LLVMTypeRef signature = entry.first;
        const std::vector<LLVMValueRef> &targets = defined[signature];
        if (targets.empty())
            continue;

        LLVMTypeRef result = LLVMGetReturnType(signature);
        std::vector<LLVMTypeRef> parameters(1, LLVMPointerTypeInContext(context, 0));
        const unsigned count = LLVMCountParamTypes(signature);
        std::vector<LLVMTypeRef> original(count);
        if (count)
            LLVMGetParamTypes(signature, original.data());
        for (LLVMTypeRef parameter : original)
            parameters.push_back(parameter);
        LLVMTypeRef dispatch_type = LLVMFunctionType(
            result, parameters.data(),
            static_cast<unsigned>(parameters.size()), 0);

        const std::string dispatcher =
            "__ebpfos_indirect_dispatch_" + std::to_string(serial++);
        LLVMValueRef function =
            LLVMAddFunction(module, dispatcher.c_str(), dispatch_type);
        LLVMSetLinkage(function, 8);   // internal

        LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
        LLVMValueRef callee = LLVMGetParam(function, 0);
        std::vector<LLVMValueRef> arguments;
        for (unsigned index = 0; index < count; ++index)
            arguments.push_back(LLVMGetParam(function, index + 1));

        LLVMBasicBlockRef test =
            LLVMAppendBasicBlockInContext(context, function, "entry");
        for (LLVMValueRef target : targets) {
            LLVMBasicBlockRef arm = LLVMAppendBasicBlockInContext(
                context, function, "ebpfos.arm");
            LLVMBasicBlockRef next = LLVMAppendBasicBlockInContext(
                context, function, "ebpfos.test");
            LLVMPositionBuilderAtEnd(builder, test);
            LLVMValueRef same = LLVMBuildICmp(builder, llvm_int_predicate_eq,
                                              callee, target, "");
            LLVMBuildCondBr(builder, same, arm, next);
            LLVMPositionBuilderAtEnd(builder, arm);
            LLVMValueRef direct = LLVMBuildCall2(
                builder, signature, target, arguments.data(), count, "");
            LLVMSetInstructionCallConv(direct, LLVMGetFunctionCallConv(target));
            if (LLVMGetTypeKind(result) == llvm_void_type_kind)
                LLVMBuildRetVoid(builder);
            else
                LLVMBuildRet(builder, direct);
            test = next;
        }
        // Reached only when sealed storage contains no function of this type,
        // which the original call was already not allowed to do.  Give the
        // BPF backend a concrete terminal instruction: LLVM `unreachable` at
        // the end of a section otherwise lowers to a conditional jump one
        // instruction past the program, which the upstream verifier rejects.
        LLVMPositionBuilderAtEnd(builder, test);
        if (LLVMGetTypeKind(result) == llvm_void_type_kind)
            LLVMBuildRetVoid(builder);
        else
            LLVMBuildRet(builder, LLVMConstNull(result));

        // Route every call of this signature through the dispatcher.
        unsigned rewritten = 0;
        for (IndirectCallTargets *site : entry.second) {
            LLVMValueRef call = site->call;
            std::vector<LLVMValueRef> forwarded(1, LLVMGetCalledValue(call));
            for (unsigned index = 0; index < LLVMGetNumArgOperands(call);
                 ++index)
                forwarded.push_back(LLVMGetArgOperand(call, index));
            LLVMPositionBuilderBefore(builder, call);
            LLVMValueRef replacement = LLVMBuildCall2(
                builder, dispatch_type, function, forwarded.data(),
                static_cast<unsigned>(forwarded.size()), "");
            LLVMInstructionSetDebugLoc(replacement,
                                       LLVMInstructionGetDebugLoc(call));
            // Parameter attributes shift by one: the callee took slot zero.
            copy_call_site_attributes(call, replacement, ~0U);
            copy_call_site_attributes(call, replacement, 0U);
            for (unsigned index = 1;
                 index <= LLVMGetNumArgOperands(call); ++index)
                copy_call_site_attributes(call, replacement, index, index + 1);
            LLVMReplaceAllUsesWith(call, replacement);
            LLVMInstructionEraseFromParent(call);
            site->call = nullptr;
            site->closed_world_dispatched = true;
            ++rewritten;
        }
        LLVMDisposeBuilder(builder);

        emitted.push_back({dispatcher, type_text(signature),
                           static_cast<unsigned>(targets.size()), rewritten});
    }
    return emitted;
}

// ---------------------------------------------------------------------------
// Typed indirect portals.
//
// Enumeration only removes an indirect call where the callee provably came
// from storage this module controls, which on this image is almost nowhere:
// of the 323 indirect calls reachable from the busybox syscall roots, none
// load a callee out of sealed storage and 211 load it out of a heap object
// (obj->ops->fn()). Those calls are staying indirect, and pretending
// otherwise is how an earlier version of this miscompiled.
//
// What can still be done is stop the unverifiable construct from being
// smeared across the whole program. Every site of a given signature is
// routed through one portal holding the single remaining indirect call:
//
//   define internal i64 @__ebpfos_indirect_portal_N(ptr %callee, i64 %a) {
//     %r = call i64 %callee(i64 %a)
//     ret i64 %r
//   }
//
// The site becomes a direct call, which is BPF_K. The program still holds
// one `callx` per signature instead of one per call site, so the surface
// the verifier rejects collapses from thousands of scattered instructions
// to a handful of named, typed functions -- the seam the verifier and
// packer lanes can work against.
//
// This is not a claim that the program verifies. It is the same calls to
// the same callees; nothing is dropped, substituted or special-cased. It
// costs one stack frame per indirect call, which counts against the BPF
// frame budget and is reported so it can be weighed.
// ---------------------------------------------------------------------------

// BPF has five argument registers, r1 through r5, and no stack argument
// area. An argument occupies one register per eight bytes, so an aggregate
// passed by value can take several.
static constexpr unsigned bpf_argument_registers = 5;

unsigned call_argument_registers(LLVMModuleRef module, LLVMTypeRef signature) {
    const LLVMTargetDataRef layout = LLVMGetModuleDataLayout(module);
    const unsigned count = LLVMCountParamTypes(signature);
    std::vector<LLVMTypeRef> parameters(count);
    if (count)
        LLVMGetParamTypes(signature, parameters.data());
    unsigned registers = 0;
    for (LLVMTypeRef parameter : parameters) {
        const unsigned long long bytes = LLVMABISizeOfType(layout, parameter);
        registers += static_cast<unsigned>((bytes + 7) / 8);
    }
    return registers;
}

struct TypedIndirectPortal {
    std::string portal;
    std::string signature;
    unsigned rewritten_sites = 0;
};

std::vector<TypedIndirectPortal> route_indirect_calls_through_typed_portals(
    LLVMModuleRef module, std::vector<IndirectCallTargets> &sites) {
    static constexpr unsigned llvm_void_type_kind = 0;
    static constexpr unsigned llvm_tail_call_kind_must_tail = 2;
    LLVMContextRef context = LLVMGetModuleContext(module);

    std::map<LLVMTypeRef, std::vector<IndirectCallTargets *>> calls;
    for (IndirectCallTargets &site : sites) {
        if (!site.call)
            continue;   // already removed by the enumerated dispatch
        LLVMTypeRef signature = LLVMGetCalledFunctionType(site.call);
        if (!signature || LLVMIsFunctionVarArg(signature))
            continue;   // a portal cannot forward a variadic argument list
        // BPF passes arguments in r1-r5 and has no stack argument area, so a
        // call needs at most five registers. The portal spends one of them on
        // the callee, leaving four for the original arguments. A signature
        // that already fills five cannot be routed -- the backend rejects the
        // six-argument call outright with "stack arguments are not supported"
        // -- so it keeps its indirect call unchanged. Counted in registers
        // rather than parameters, because an aggregate passed by value can
        // occupy more than one.
        if (call_argument_registers(module, signature) + 1 >
            bpf_argument_registers)
            continue;
        if (LLVMIsAInvokeInst(site.call) ||
            LLVMGetTailCallKind(site.call) == llvm_tail_call_kind_must_tail)
            continue;
        calls[signature].push_back(&site);
    }

    std::vector<TypedIndirectPortal> emitted;
    unsigned serial = 0;
    for (auto &entry : calls) {
        LLVMTypeRef signature = entry.first;
        LLVMTypeRef result = LLVMGetReturnType(signature);
        const unsigned count = LLVMCountParamTypes(signature);
        std::vector<LLVMTypeRef> original(count);
        if (count)
            LLVMGetParamTypes(signature, original.data());
        std::vector<LLVMTypeRef> parameters(
            1, LLVMPointerTypeInContext(context, 0));
        for (LLVMTypeRef parameter : original)
            parameters.push_back(parameter);
        LLVMTypeRef portal_type = LLVMFunctionType(
            result, parameters.data(),
            static_cast<unsigned>(parameters.size()), 0);

        const std::string portal =
            "__ebpfos_indirect_portal_" + std::to_string(serial++);
        LLVMValueRef function =
            LLVMAddFunction(module, portal.c_str(), portal_type);
        LLVMSetLinkage(function, 8);   // internal
        // Without this the BPF backend folds the portal straight back into
        // every site at -O2 and the indirect call is scattered again. That
        // is measured on emitted objects, not assumed.
        {
            const unsigned noinline =
                LLVMGetEnumAttributeKindForName("noinline", 8);
            if (noinline)
                LLVMAddAttributeAtIndex(
                    function, ~0U,
                    LLVMCreateEnumAttribute(context, noinline, 0));
        }

        LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
        LLVMBasicBlockRef body =
            LLVMAppendBasicBlockInContext(context, function, "entry");
        LLVMPositionBuilderAtEnd(builder, body);
        std::vector<LLVMValueRef> forwarded;
        for (unsigned index = 0; index < count; ++index)
            forwarded.push_back(LLVMGetParam(function, index + 1));
        LLVMValueRef inner =
            LLVMBuildCall2(builder, signature, LLVMGetParam(function, 0),
                           forwarded.data(), count, "");
        if (LLVMGetTypeKind(result) == llvm_void_type_kind)
            LLVMBuildRetVoid(builder);
        else
            LLVMBuildRet(builder, inner);

        unsigned rewritten = 0;
        for (IndirectCallTargets *site : entry.second) {
            LLVMValueRef call = site->call;
            std::vector<LLVMValueRef> arguments(1, LLVMGetCalledValue(call));
            for (unsigned index = 0; index < LLVMGetNumArgOperands(call);
                 ++index)
                arguments.push_back(LLVMGetArgOperand(call, index));
            LLVMPositionBuilderBefore(builder, call);
            LLVMValueRef replacement = LLVMBuildCall2(
                builder, portal_type, function, arguments.data(),
                static_cast<unsigned>(arguments.size()), "");
            LLVMInstructionSetDebugLoc(replacement,
                                       LLVMInstructionGetDebugLoc(call));
            copy_call_site_attributes(call, replacement, ~0U);
            copy_call_site_attributes(call, replacement, 0U);
            for (unsigned index = 1;
                 index <= LLVMGetNumArgOperands(call); ++index)
                copy_call_site_attributes(call, replacement, index,
                                          index + 1);
            LLVMReplaceAllUsesWith(call, replacement);
            LLVMInstructionEraseFromParent(call);
            site->call = nullptr;
            ++rewritten;
        }
        LLVMDisposeBuilder(builder);
        emitted.push_back({portal, type_text(signature), rewritten});
    }
    return emitted;
}

// ---------------------------------------------------------------------------
// Deep-call boundary plan.
//
// BPF allows eight nested BPF-to-BPF frames. Measured on the canonical
// source image, the longest chain from the syscall entries the declared
// busybox workloads need is 105 frames -- and it stays 105 even when every
// one of the 942 bpf-to-native portal targets is treated as a boundary,
// because the deep chain does not pass through any of them.
//
// Nothing inside this pass can close that. Inlining is the only frame-removing
// transform available here and it tops out: on that chain only 32 of the 105
// callees have a single caller, so even inlining every one of them leaves 73.
// The remaining frames need a real boundary, which is the portal substrate's
// job, not this pass's.
//
// What this pass can do is say exactly where the boundaries have to go. A
// callee promoted to a portal target no longer nests a frame, so the chain
// splits there. The cut set below is computed, never named: repeatedly take
// the deepest remaining chain and cut it one budget-length below its root,
// until nothing exceeds the budget. It is a plan, not a transform -- placing
// these is the substrate's step, and this pass deliberately does not drop or
// rewrite any call to fake the depth down.
// ---------------------------------------------------------------------------

struct DeepCallCutPoint {
    std::string function;
};

unsigned longest_bpf_frame_chain(
    LLVMValueRef root, const std::set<LLVMValueRef> &boundary,
    std::map<LLVMValueRef, unsigned> &memo,
    std::set<LLVMValueRef> &on_stack,
    std::map<LLVMValueRef, LLVMValueRef> &deepest_callee) {
    auto found = memo.find(root);
    if (found != memo.end())
        return found->second;
    if (!on_stack.insert(root).second)
        return 0;            // recursion: counted once, not unbounded
    unsigned deepest = 0;
    LLVMValueRef pick = nullptr;
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(root); block;
         block = LLVMGetNextBasicBlock(block))
        for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
             instruction;
             instruction = LLVMGetNextInstruction(instruction)) {
            if (!LLVMIsACallInst(instruction) ||
                debug_intrinsic_call(instruction))
                continue;
            LLVMValueRef callee = LLVMGetCalledValue(instruction);
            if (!callee || !LLVMIsAFunction(callee) ||
                !LLVMGetFirstBasicBlock(callee) || boundary.count(callee))
                continue;    // external, or already a boundary: no BPF frame
            const unsigned child = longest_bpf_frame_chain(
                callee, boundary, memo, on_stack, deepest_callee);
            if (child > deepest) {
                deepest = child;
                pick = callee;
            }
        }
    on_stack.erase(root);
    memo[root] = deepest + 1;
    deepest_callee[root] = pick;
    return deepest + 1;
}

std::vector<DeepCallCutPoint> plan_deep_call_boundaries(
    LLVMModuleRef module, const std::vector<std::string> &roots,
    unsigned budget, unsigned &depth_before, unsigned &depth_after) {
    std::set<LLVMValueRef> boundary;
    std::vector<DeepCallCutPoint> plan;

    auto worst_chain = [&](std::vector<LLVMValueRef> *chain) -> unsigned {
        std::map<LLVMValueRef, unsigned> memo;
        std::set<LLVMValueRef> on_stack;
        std::map<LLVMValueRef, LLVMValueRef> deepest_callee;
        unsigned worst = 0;
        LLVMValueRef start = nullptr;
        for (const std::string &root : roots) {
            LLVMValueRef function =
                LLVMGetNamedFunction(module, root.c_str());
            if (!function || !LLVMGetFirstBasicBlock(function))
                continue;
            const unsigned depth = longest_bpf_frame_chain(
                function, boundary, memo, on_stack, deepest_callee);
            if (depth > worst) {
                worst = depth;
                start = function;
            }
        }
        if (chain && start)
            for (LLVMValueRef step = start; step;
                 step = deepest_callee.count(step) ? deepest_callee[step]
                                                   : nullptr) {
                chain->push_back(step);
                if (!deepest_callee.count(step) || !deepest_callee[step])
                    break;
            }
        return worst;
    };

    depth_before = worst_chain(nullptr);
    unsigned depth = depth_before;
    while (depth > budget && budget) {
        std::vector<LLVMValueRef> chain;
        worst_chain(&chain);
        if (chain.size() <= budget)
            break;
        LLVMValueRef cut = chain[budget - 1];
        if (!boundary.insert(cut).second)
            break;           // no progress: stop rather than spin
        plan.push_back({name(cut)});
        depth = worst_chain(nullptr);
    }
    depth_after = depth;
    std::sort(plan.begin(), plan.end(),
              [](const DeepCallCutPoint &left, const DeepCallCutPoint &right) {
                  return left.function < right.function;
              });
    return plan;
}

void emit_deep_call_boundary_plan(
    std::ostream &out, const std::vector<DeepCallCutPoint> &plan,
    unsigned budget, unsigned depth_before, unsigned depth_after) {
    out << "  \"deep_call_boundary_plan\": [\n";
    for (size_t index = 0; index < plan.size(); ++index) {
        const DeepCallCutPoint &record = plan[index];
        out << "    {\n"
            << "      \"boundary_function\": \"" << escape(record.function)
            << "\",\n"
            << "      \"depth_after\": " << depth_after << ",\n"
            << "      \"depth_before\": " << depth_before << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"frame_budget\": " << budget << ",\n"
            << "      \"identity\": \"llvm-deep-call-boundary:"
            << escape(record.function) << "\",\n"
            << "      \"relation_kind\": \"deep-call-boundary-plan\",\n"
            << "      \"selection\": \"computed-deepest-chain-cut\",\n"
            << "      \"transform\": \"authentication-only-no-ir-rewrite\"\n"
            << "    }" << (index + 1 == plan.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}

void emit_typed_indirect_portals(
    std::ostream &out, const std::vector<TypedIndirectPortal> &emitted) {
    out << "  \"typed_indirect_portals\": [\n";
    for (size_t index = 0; index < emitted.size(); ++index) {
        const TypedIndirectPortal &record = emitted[index];
        out << "    {\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"llvm-typed-indirect-portal:"
            << escape(record.portal) << "\",\n"
            << "      \"indirect_call_preserved\": true,\n"
            << "      \"portal\": \"" << escape(record.portal) << "\",\n"
            << "      \"relation_kind\": \"typed-indirect-portal\",\n"
            << "      \"rewritten_sites\": " << record.rewritten_sites << ",\n"
            << "      \"signature\": \"" << escape(record.signature) << "\",\n"
            << "      \"transform\": \"indirect-call-routed-through-portal\"\n"
            << "    }" << (index + 1 == emitted.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}

void emit_closed_world_dispatch(
    std::ostream &out, const std::vector<ClosedWorldDispatch> &emitted) {
    out << "  \"closed_world_dispatch\": [\n";
    for (size_t index = 0; index < emitted.size(); ++index) {
        const ClosedWorldDispatch &record = emitted[index];
        out << "    {\n"
            << "      \"arms\": " << record.arms << ",\n"
            << "      \"dispatcher\": \"" << escape(record.dispatcher)
            << "\",\n"
            << "      \"enumeration\": \"address-taken-functions-of-signature\",\n"
            << "      \"exhaustive\": true,\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"llvm-closed-world-dispatch:"
            << escape(record.dispatcher) << "\",\n"
            << "      \"relation_kind\": \"closed-world-dispatch\",\n"
            << "      \"rewritten_sites\": " << record.rewritten_sites << ",\n"
            << "      \"signature\": \"" << escape(record.signature) << "\",\n"
            << "      \"transform\": \"indirect-call-to-enumerated-direct-calls\"\n"
            << "    }" << (index + 1 == emitted.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}

void emit_guarded_devirtualizations(
    std::ostream &out, const std::vector<GuardedDevirtualization> &applied) {
    out << "  \"guarded_devirtualizations\": [\n";
    for (size_t index = 0; index < applied.size(); ++index) {
        const GuardedDevirtualization &record = applied[index];
        const std::string identity =
            "llvm-guarded-devirtualization:" + record.caller + ":" +
            std::to_string(record.source_call_instruction_ordinal);
        out << "    {\n"
            << "      \"caller\": \"" << escape(record.caller) << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"guard\": \"callee-equals-target\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"indirect_edge_preserved\": true,\n"
            << "      \"relation_kind\": \"guarded-devirtualization\",\n"
            << "      \"source_call_instruction_ordinal\": "
            << record.source_call_instruction_ordinal << ",\n"
            << "      \"target\": \"" << escape(record.target) << "\",\n"
            << "      \"transform\": \"guarded-direct-call-specialization\",\n"
            << "      \"transformed_direct_call_instruction_ordinal\": "
            << record.transformed_direct_call_instruction_ordinal << ",\n"
            << "      \"transformed_guard_instruction_ordinal\": "
            << record.transformed_guard_instruction_ordinal << ",\n"
            << "      \"transformed_indirect_call_instruction_ordinal\": "
            << record.transformed_indirect_call_instruction_ordinal << "\n"
            << "    }" << (index + 1 == applied.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}

void emit_indirect_call_targets(
    std::ostream &out, const std::vector<IndirectCallTargets> &sites) {
    out << "  \"indirect_call_targets\": [\n";
    for (size_t index = 0; index < sites.size(); ++index) {
        const IndirectCallTargets &site = sites[index];
        const std::string identity =
            "llvm-indirect-call-targets:" + site.caller + ":" +
            std::to_string(site.call_instruction_ordinal);
        out << "    {\n"
            << "      \"call_instruction_ordinal\": "
            << site.call_instruction_ordinal << ",\n"
            << "      \"caller\": \"" << escape(site.caller) << "\",\n"
            << "      \"closed_world_dispatched\": "
            << (site.closed_world_dispatched ? "true" : "false") << ",\n"
            << "      \"devirtualized\": "
            << (site.devirtualized ? "true" : "false") << ",\n"
            << "      \"escaped_targets\": "
            << json_string_array(site.escaped_targets) << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"field\": \"" << escape(site.field) << "\",\n"
            << "      \"field_resolved\": "
            << (site.field_resolved ? "true" : "false") << ",\n"
            << "      \"field_targets\": "
            << json_string_array(site.field_targets) << ",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"ordinal_module\": \"as-analysed\",\n"
            << "      \"precise\": " << (site.precise ? "true" : "false")
            << ",\n"
            << "      \"relation_kind\": \"indirect-call-targets\",\n"
            << "      \"signature_upper_bound\": "
            << site.signature_upper_bound << ",\n"
            << "      \"target_rule\": "
               "\"field-stores-and-initializers-plus-escaped\",\n"
            << "      \"transform\": \"authentication-only-no-ir-rewrite\"\n"
            << "    }" << (index + 1 == sites.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}

struct CallClosure {
    std::string root;
    bool root_found = false;
    std::vector<std::string> functions;
    unsigned direct_edges = 0;
    unsigned indirect_sites = 0;
    unsigned indirect_edges = 0;
    unsigned address_taken_candidates = 0;
    unsigned maximum_depth = 0;
};

bool function_address_is_taken(LLVMValueRef function) {
    for (LLVMValueRef user : value_users(function)) {
        if (LLVMIsACallInst(user) &&
            LLVMGetCalledValue(user) == function) {
            bool only_callee = true;
            for (unsigned index = 0;
                 index < LLVMGetNumArgOperands(user); ++index)
                if (LLVMGetArgOperand(user, index) == function)
                    only_callee = false;
            if (only_callee)
                continue;
        }
        return true;
    }
    return false;
}

CallClosure discover_call_closure(LLVMModuleRef module,
                                  const std::string &root_name) {
    CallClosure closure;
    closure.root = root_name;
    std::vector<LLVMValueRef> taken;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function))
        if (LLVMGetFirstBasicBlock(function) &&
            function_address_is_taken(function))
            taken.push_back(function);
    closure.address_taken_candidates = static_cast<unsigned>(taken.size());

    LLVMValueRef root = LLVMGetNamedFunction(module, root_name.c_str());
    if (!root || !LLVMGetFirstBasicBlock(root))
        return closure;
    closure.root_found = true;

    std::map<LLVMValueRef, std::vector<LLVMValueRef>> edges;
    std::set<LLVMValueRef> reached{root};
    std::vector<LLVMValueRef> pending{root};
    while (!pending.empty()) {
        LLVMValueRef function = pending.back();
        pending.pop_back();
        std::vector<LLVMValueRef> &callees = edges[function];
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function);
             block; block = LLVMGetNextBasicBlock(block))
            for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
                 call = LLVMGetNextInstruction(call)) {
                if (!LLVMIsACallInst(call) || debug_intrinsic_call(call))
                    continue;
                LLVMValueRef callee = LLVMGetCalledValue(call);
                if (callee && LLVMIsAFunction(callee)) {
                    if (!LLVMGetFirstBasicBlock(callee))
                        continue;           // declaration: nothing to enter
                    ++closure.direct_edges;
                    callees.push_back(callee);
                    if (reached.insert(callee).second)
                        pending.push_back(callee);
                    continue;
                }
                // Indirect: every address-taken function of the call's type.
                ++closure.indirect_sites;
                LLVMTypeRef signature = LLVMGetCalledFunctionType(call);
                for (LLVMValueRef candidate : taken) {
                    if (LLVMGlobalGetValueType(candidate) != signature)
                        continue;
                    ++closure.indirect_edges;
                    callees.push_back(candidate);
                    if (reached.insert(candidate).second)
                        pending.push_back(candidate);
                }
            }
    }
    for (LLVMValueRef function : reached)
        closure.functions.push_back(name(function));
    std::sort(closure.functions.begin(), closure.functions.end());

    // Longest call chain, treating a cycle as contributing no further depth:
    // recursion is a separate obligation from the frame budget this measures.
    std::map<LLVMValueRef, unsigned> depth;
    std::set<LLVMValueRef> active;
    std::function<unsigned(LLVMValueRef)> below = [&](LLVMValueRef function) {
        if (active.count(function))
            return 0u;
        auto cached = depth.find(function);
        if (cached != depth.end())
            return cached->second;
        active.insert(function);
        unsigned best = 0;
        for (LLVMValueRef callee : edges[function])
            best = std::max(best, 1 + below(callee));
        active.erase(function);
        depth[function] = best;
        return best;
    };
    closure.maximum_depth = below(root);
    return closure;
}

void emit_call_closure(std::ostream &out, const CallClosure &closure) {
    out << "  \"source_call_closure\": {\n"
        << "    \"address_taken_candidates\": "
        << closure.address_taken_candidates << ",\n"
        << "    \"direct_edges\": " << closure.direct_edges << ",\n"
        << "    \"fail_closed_on_ambiguity\": true,\n"
        << "    \"function_count\": " << closure.functions.size() << ",\n"
        << "    \"indirect_edges\": " << closure.indirect_edges << ",\n"
        << "    \"indirect_sites\": " << closure.indirect_sites << ",\n"
        << "    \"indirect_target_rule\": "
           "\"address-taken-with-matching-signature\",\n"
        << "    \"maximum_call_depth\": " << closure.maximum_depth << ",\n"
        << "    \"relation_kind\": \"source-call-closure\",\n"
        << "    \"root\": \"" << escape(closure.root) << "\",\n"
        << "    \"root_found\": " << (closure.root_found ? "true" : "false")
        << ",\n"
        << "    \"transform\": \"authentication-only-no-ir-rewrite\"\n"
        << "  },\n";
}

// ---------------------------------------------------------------------------
// Global-subprogram boundary facts.
//
// A BTF global subprogram's return type must be void, int or enum, so a
// pointer result has to leave through a trailing bounded arena out-parameter,
// and every pointer argument must itself be an arena object pointer
// (ARG_TAG_ARENA) for the callers to be checked by prototype.  Both facts are
// decided here from the body alone, and neither weakens `arena_owned`: a
// caller that would have been refused for forwarding an undescribed value
// still is.
// ---------------------------------------------------------------------------

static constexpr unsigned llvm_pointer_kind = 12;

// A pointer-returning function can cross a global-subprogram boundary only by
// taking a trailing bounded arena out-parameter instead of returning the
// pointer.  The conversion is expressible when the signature has a free
// trailing slot (not vararg) and every return hands back exactly one pointer
// operand, so each `ret ptr %v` becomes `store ptr %v, ptr %out; ret void` and
// every call site passes a bounded arena slot for it.  Whether that operand is
// an object the successor owns is the separate `arena_owned` proof.
bool boundary_result_is_convertible(
    LLVMValueRef function, unsigned &out_parameter_index) {
    static constexpr unsigned llvm_ret_opcode = 1;
    if (LLVMCountParams(function) >= 5)
        return false;  // MAX_BPF_FUNC_REG_ARGS leaves no room for the slot
    if (LLVMIsFunctionVarArg(LLVMGlobalGetValueType(function)))
        return false;
    bool saw_return = false;
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
        LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
        if (!terminator || LLVMGetInstructionOpcode(terminator) !=
                               llvm_ret_opcode)
            continue;
        if (LLVMGetNumOperands(terminator) != 1 ||
            LLVMGetTypeKind(LLVMTypeOf(LLVMGetOperand(terminator, 0))) !=
                llvm_pointer_kind)
            return false;
        saw_return = true;
    }
    if (!saw_return)
        return false;
    out_parameter_index = LLVMCountParams(function);
    return true;
}


// Is this pointer parameter an arena object pointer: one the body proves
// points at successor-owned memory it may dereference?  The proof is
// load-reachability: from the parameter, following only GEPs whose base is the
// value reached (never a value the parameter is merely stored into, and never
// a pointer/integer conversion), some reachable address is loaded through.
// That is exactly the evidence ARG_TAG_ARENA needs and nothing weaker: a
// write-only parameter (a plain out-parameter slot) shows no owned object, and
// a pointer whose word escapes or scalarizes is not proved by this body.
bool parameter_is_arena_object_pointer(
    LLVMValueRef function, unsigned parameter_index,
    std::vector<std::string> &provenance) {
    if (LLVMCountParams(function) <= parameter_index)
        return false;
    LLVMValueRef parameter = LLVMGetParam(function, parameter_index);
    if (LLVMGetTypeKind(LLVMTypeOf(parameter)) != llvm_pointer_kind)
        return false;
    bool proved = false;
    bool escaped = false;
    bool scalarized = false;
    std::vector<LLVMValueRef> pending{parameter};
    std::vector<LLVMValueRef> seen;
    while (!pending.empty()) {
        LLVMValueRef value = pending.back();
        pending.pop_back();
        if (std::find(seen.begin(), seen.end(), value) != seen.end())
            continue;
        seen.push_back(value);
        for (LLVMUseRef use = LLVMGetFirstUse(value); use;
             use = LLVMGetNextUse(use)) {
            LLVMValueRef user = LLVMGetUser(use);
            if (debug_intrinsic_call(user))
                continue;
            if (LLVMIsALoadInst(user) && LLVMGetOperand(user, 0) == value) {
                proved = true;
                continue;
            }
            // A store *through* the pointer writes memory at it, which is the
            // bounded out-parameter slot itself; a store of the pointer *as a
            // value* hands the address elsewhere and is an escape.  A store's
            // operand 0 is the stored value and operand 1 is the address.
            if (LLVMIsAStoreInst(user)) {
                if (LLVMGetOperand(user, 1) == value) {
                    proved = true;
                    continue;
                }
                if (LLVMGetOperand(user, 0) == value) {
                    escaped = true;
                    continue;
                }
            }
            if (LLVMIsAGetElementPtrInst(user) &&
                LLVMGetOperand(user, 0) == value) {
                pending.push_back(user);
                continue;
            }
            // Any other use is not a dereference this body can vouch for: the
            // pointer is scalarized, escapes, or leaves as a value.  The three
            // are kept apart because they refuse for different reasons.
            if (LLVMIsAPtrToIntInst(user) || LLVMIsAIntToPtrInst(user)) {
                scalarized = true;
                continue;
            }
            escaped = true;
        }
    }
    if (scalarized) {
        provenance.push_back("argument-scalarized:" +
                             std::to_string(parameter_index));
        return false;
    }
    if (escaped) {
        provenance.push_back("argument-escapes:" +
                             std::to_string(parameter_index));
        return false;
    }
    if (!proved) {
        provenance.push_back("argument-unproved:" +
                             std::to_string(parameter_index));
        return false;
    }
    provenance.push_back("arena-object-argument:" +
                         std::to_string(parameter_index));
    return true;
}

std::vector<ArenaOwnedPointerReturn>
discover_arena_owned_pointer_returns(LLVMModuleRef module) {
    static constexpr unsigned llvm_pointer_type_kind = 12;
    static constexpr unsigned llvm_ret_opcode = 1;
    std::vector<ArenaOwnedPointerReturn> relations;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        if (!LLVMGetFirstBasicBlock(function))
            continue;
        LLVMTypeRef returned =
            LLVMGetReturnType(LLVMGlobalGetValueType(function));
        if (LLVMGetTypeKind(returned) != llvm_pointer_type_kind)
            continue;
        ArenaOwnedPointerReturn relation;
        relation.function = function;
        relation.function_name = name(function);
        relation.arena_owned = true;
        for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
             block = LLVMGetNextBasicBlock(block)) {
            LLVMValueRef terminator = LLVMGetBasicBlockTerminator(block);
            if (!terminator ||
                LLVMGetInstructionOpcode(terminator) != llvm_ret_opcode ||
                !LLVMGetNumOperands(terminator))
                continue;
            ++relation.return_count;
            const bool owned = arena_return_is_owned(
                function, LLVMGetOperand(terminator, 0), relation.callees,
                relation.provenance);
            relation.arena_owned = relation.arena_owned && owned;
        }
        if (!relation.return_count)
            continue;
        std::sort(relation.provenance.begin(), relation.provenance.end());
        relation.provenance.erase(
            std::unique(relation.provenance.begin(),
                        relation.provenance.end()),
            relation.provenance.end());
        std::sort(relation.callees.begin(), relation.callees.end());
        relation.callees.erase(
            std::unique(relation.callees.begin(), relation.callees.end()),
            relation.callees.end());
        // Boundary facts are computed per function, independent of whether
        // the returned object proved owned.  A pointer argument that is an
        // arena object pointer, and a result that can move to a trailing
        // bounded out-parameter, are what a BTF global subprogram requires;
        // `arena_owned` above is not relaxed by either.
        for (unsigned index = 0; index < LLVMCountParams(function); ++index)
            if (parameter_is_arena_object_pointer(
                    function, index, relation.argument_provenance))
                relation.arena_pointer_arguments.push_back(index);
        unsigned out_parameter_index = 0;
        relation.boundary_arena_owned_result =
            relation.arena_owned &&
            boundary_result_is_convertible(function, out_parameter_index);
        if (relation.boundary_arena_owned_result)
            relation.boundary_result_out_parameter_index =
                static_cast<int>(out_parameter_index);
        relations.push_back(relation);
    }
    // A return that forwards another function's result is arena-owned only if
    // that function is. Demote to a fixpoint: start from the locally proved
    // set and drop anyone depending on a function outside it. A callee with
    // no pointer-returning record of its own is never in the set, so an
    // unanalysed forward refuses rather than certifies.
    std::vector<std::string> certified;
    for (const ArenaOwnedPointerReturn &relation : relations)
        if (relation.arena_owned)
            certified.push_back(relation.function_name);
    std::sort(certified.begin(), certified.end());
    for (bool changed = true; changed;) {
        changed = false;
        for (ArenaOwnedPointerReturn &relation : relations) {
            if (!relation.arena_owned)
                continue;
            for (const std::string &callee : relation.callees) {
                if (std::binary_search(certified.begin(), certified.end(),
                                       callee))
                    continue;
                relation.arena_owned = false;
                // The boundary fact is conditional on ownership: a demoted
                // return has no certified object to place in the slot, so the
                // flag and its slot must fall with it.
                relation.boundary_arena_owned_result = false;
                relation.boundary_result_out_parameter_index = -1;
                certified.erase(std::remove(certified.begin(),
                                            certified.end(),
                                            relation.function_name),
                                certified.end());
                changed = true;
                break;
            }
        }
    }
    std::sort(relations.begin(), relations.end(),
              [](const ArenaOwnedPointerReturn &left,
                 const ArenaOwnedPointerReturn &right) {
                  return left.function_name < right.function_name;
              });
    return relations;
}

void emit_arena_owned_pointer_returns(
    std::ostream &out,
    const std::vector<ArenaOwnedPointerReturn> &relations) {
    out << "  \"arena_owned_pointer_returns\": [\n";
    for (size_t index = 0; index < relations.size(); ++index) {
        const ArenaOwnedPointerReturn &relation = relations[index];
        out << "    {\n"
            << "      \"arena_owned\": "
            << (relation.arena_owned ? "true" : "false") << ",\n"
            << "      \"arena_pointer_arguments\": [";
        for (size_t argument = 0;
             argument < relation.arena_pointer_arguments.size(); ++argument)
            out << (argument ? "," : "")
                << relation.arena_pointer_arguments[argument];
        out << "],\n"
            << "      \"argument_provenance\": "
            << json_string_array(relation.argument_provenance) << ",\n"
            << "      \"boundary_arena_owned_result\": "
            << (relation.boundary_arena_owned_result ? "true" : "false")
            << ",\n"
            << "      \"boundary_result_out_parameter_index\": "
            << relation.boundary_result_out_parameter_index << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \"" << escape(relation.function_name)
            << "\",\n"
            << "      \"identity\": \"llvm-arena-owned-pointer-return:"
            << escape(relation.function_name) << "\",\n"
            << "      \"relation_kind\": \"arena-owned-pointer-return\",\n"
            << "      \"return_count\": " << relation.return_count << ",\n"
            << "      \"return_callees\": "
            << json_string_array(relation.callees) << ",\n"
            << "      \"return_provenance\": "
            << json_string_array(relation.provenance) << ",\n"
            << "      \"transform\": \"authentication-only-no-ir-rewrite\"\n"
            << "    }" << (index + 1 == relations.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}

std::vector<GuardedPointerIntegerConversion>
discover_guarded_pointer_integer_conversions(LLVMModuleRef module) {
    static constexpr unsigned llvm_pointer_type_kind = 12;
    static constexpr unsigned llvm_integer_type_kind = 8;
    std::vector<GuardedPointerIntegerConversion> relations;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
        if (!LLVMGetFirstBasicBlock(function))
            continue;
        for (unsigned index = 0; index < LLVMCountParams(function); ++index) {
            LLVMValueRef parameter = LLVMGetParam(function, index);
            if (LLVMGetTypeKind(LLVMTypeOf(parameter)) !=
                llvm_pointer_type_kind)
                continue;
            for (LLVMValueRef user : value_users(parameter)) {
                if (!LLVMIsAPtrToIntInst(user) ||
                    LLVMGetOperand(user, 0) != parameter ||
                    LLVMGetTypeKind(LLVMTypeOf(user)) !=
                        llvm_integer_type_kind)
                    continue;
                GuardedPointerIntegerConversion relation;
                relation.function = function;
                relation.function_name = name(function);
                relation.parameter_index = index;
                relation.conversion_instruction_ordinal =
                    instruction_ordinal(function, user);
                relation.conversion_bits =
                    LLVMGetIntTypeWidth(LLVMTypeOf(user));
                if (!pointer_integer_closure_is_scalar(
                        user, relation.integer_use_instruction_count,
                        relation.address_influencing_gep_count,
                        relation.address_influencing_base_address_spaces))
                    continue;
                if (!parameter_nonnull_guard(
                        function, parameter,
                        LLVMGetInstructionParent(user), relation))
                    continue;
                classify_pointer_integer_call_sites(function, index, relation);
                relations.push_back(relation);
            }
        }
    }
    std::sort(relations.begin(), relations.end(),
              [](const GuardedPointerIntegerConversion &left,
                 const GuardedPointerIntegerConversion &right) {
                  if (left.function_name != right.function_name)
                      return left.function_name < right.function_name;
                  if (left.parameter_index != right.parameter_index)
                      return left.parameter_index < right.parameter_index;
                  return left.conversion_instruction_ordinal <
                         right.conversion_instruction_ordinal;
              });
    return relations;
}

void emit_guarded_pointer_integer_conversions(
    std::ostream &out,
    const std::vector<GuardedPointerIntegerConversion> &relations) {
    out << "  \"guarded_pointer_integer_conversions\": [\n";
    for (size_t index = 0; index < relations.size(); ++index) {
        const GuardedPointerIntegerConversion &relation = relations[index];
        const std::string identity =
            "llvm-guarded-pointer-integer-conversion:" +
            relation.function_name + ":" +
            std::to_string(relation.parameter_index) + ":" +
            std::to_string(relation.conversion_instruction_ordinal);
        std::ostringstream address_spaces;
        address_spaces << "[";
        for (size_t space = 0;
             space < relation.address_influencing_base_address_spaces.size();
             ++space)
            address_spaces
                << (space ? "," : "")
                << relation.address_influencing_base_address_spaces[space];
        address_spaces << "]";
        std::ostringstream callers;
        callers << "[";
        for (size_t caller = 0; caller < relation.callers.size(); ++caller) {
            const PointerIntegerCaller &record = relation.callers[caller];
            callers << (caller ? "," : "") << "{\"function\":\""
                    << escape(record.function) << "\",\"call_count\":"
                    << record.call_count << ",\"argument_class\":\""
                    << escape(record.argument_class)
                    << "\",\"object_identity\":\""
                    << escape(record.object_identity) << "\"}";
        }
        callers << "]";
        const bool every_caller_classified =
            !relation.address_taken && !relation.integer_derived_call_sites &&
            !relation.unclassified_call_sites &&
            relation.callers_complete;
        out << "    {\n"
            << "      \"address_taken\": "
            << (relation.address_taken ? "true" : "false") << ",\n"
            << "      \"call_site_count\": " << relation.call_site_count
            << ",\n"
            << "      \"callers\": " << callers.str() << ",\n"
            << "      \"callers_complete\": "
            << (relation.callers_complete ? "true" : "false") << ",\n"
            << "      \"conversion_bits\": " << relation.conversion_bits
            << ",\n"
            << "      \"conversion_instruction_ordinal\": "
            << relation.conversion_instruction_ordinal << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \"" << escape(relation.function_name)
            << "\",\n"
            << "      \"guard_branch_instruction_ordinal\": "
            << relation.guard_branch_instruction_ordinal << ",\n"
            << "      \"guard_compare_instruction_ordinal\": "
            << relation.guard_compare_instruction_ordinal << ",\n"
            << "      \"guard_lower_bound\": " << relation.guard_lower_bound
            << ",\n"
            << "      \"guard_nonnull_successor_index\": "
            << relation.guard_nonnull_successor_index << ",\n"
            << "      \"guard_predicate\": \""
            << llvm_unsigned_predicate_name(relation.guard_predicate)
            << "\",\n"
            << "      \"guard_relation\": "
               "\"every-entry-path-to-conversion-crosses-nonnull-edge\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"integer_derived_call_site_count\": "
            << relation.integer_derived_call_sites << ",\n"
            << "      \"address_influencing_base_address_spaces\": "
            << address_spaces.str() << ",\n"
            << "      \"address_influencing_gep_count\": "
            << relation.address_influencing_gep_count << ",\n"
            << "      \"integer_use_closure\": \""
            << (relation.address_influencing_gep_count
                    ? "scalar-only-getelementptr-index"
                    : "scalar-only-no-address-influence")
            << "\",\n"
            << "      \"integer_use_instruction_count\": "
            << relation.integer_use_instruction_count << ",\n"
            << "      \"null_constant_call_site_count\": "
            << relation.null_constant_call_sites << ",\n"
            << "      \"object_pointer_call_site_count\": "
            << relation.object_pointer_call_sites << ",\n"
            << "      \"parameter_index\": " << relation.parameter_index
            << ",\n"
            << "      \"relation_kind\": "
               "\"guarded-pointer-integer-conversion\",\n"
            << "      \"transform\": \"authentication-only-no-ir-rewrite\",\n"
            << "      \"unclassified_call_site_count\": "
            << relation.unclassified_call_sites << ",\n"
            << "      \"nonnull_callers_pass_object_pointers\": "
            << (every_caller_classified ? "true" : "false") << "\n"
            << "    }" << (index + 1 == relations.size() ? "\n" : ",\n");
    }
    out << "  ],\n";
}

void inline_mixed_pointer_context_wrappers(LLVMContextRef context,
                                           LLVMModuleRef module) {
  struct Contexts { bool stack = false; bool nonstack = false; };
  std::map<std::pair<LLVMValueRef, unsigned>, Contexts> contexts;
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call))
          continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        if (!callee || !LLVMIsAFunction(callee) ||
            !LLVMGetFirstBasicBlock(callee) ||
            LLVMGetNextBasicBlock(LLVMGetFirstBasicBlock(callee)))
          continue;
        const unsigned count = std::min(LLVMGetNumArgOperands(call),
                                        LLVMCountParams(callee));
        for (unsigned index = 0; index < count; ++index) {
          if (LLVMGetTypeKind(LLVMTypeOf(LLVMGetParam(callee, index))) != 12)
            continue;
          std::vector<LLVMValueRef> seen;
          std::string argument_class;
          const std::string identity = call_argument_object_identity(
              caller, LLVMGetArgOperand(call, index), 0, seen,
              argument_class);
          Contexts &value = contexts[{callee, index}];
          if (identity.rfind("stack:", 0) == 0)
            value.stack = true;
          else if (argument_class != "null-constant")
            value.nonstack = true;
        }
      }
    }
  }
  static constexpr char alwaysinline_name[] = "alwaysinline";
  const unsigned alwaysinline_kind = LLVMGetEnumAttributeKindForName(
      alwaysinline_name, sizeof(alwaysinline_name) - 1);
  static constexpr char noinline_name[] = "noinline";
  const unsigned noinline_kind = LLVMGetEnumAttributeKindForName(
      noinline_name, sizeof(noinline_name) - 1);
  if (!alwaysinline_kind)
    fail("LLVM alwaysinline attribute is unavailable");
  std::set<LLVMValueRef> marked;
  for (const auto &entry : contexts) {
    if (!entry.second.stack || !entry.second.nonstack ||
        !marked.insert(entry.first.first).second)
      continue;
    if (noinline_kind)
      LLVMRemoveEnumAttributeAtIndex(entry.first.first, ~0U, noinline_kind);
    LLVMAddAttributeAtIndex(
        entry.first.first, ~0U,
        LLVMCreateEnumAttribute(context, alwaysinline_kind, 0));
  }
}

int direct_parameter_index(LLVMValueRef function, LLVMValueRef value) {
  static constexpr unsigned llvm_getelementptr_opcode = 29;
  static constexpr unsigned llvm_bitcast_opcode = 41;
  static constexpr unsigned llvm_addrspacecast_opcode = 60;
  std::set<LLVMValueRef> seen;
  while (value && seen.insert(value).second) {
    for (unsigned index = 0; index < LLVMCountParams(function); ++index)
      if (LLVMGetParam(function, index) == value)
        return static_cast<int>(index);
    if (!LLVMIsAInstruction(value))
      return -1;
    const unsigned opcode = LLVMGetInstructionOpcode(value);
    if (opcode != llvm_getelementptr_opcode && opcode != llvm_bitcast_opcode &&
        opcode != llvm_addrspacecast_opcode)
      return -1;
    value = LLVMGetOperand(value, 0);
  }
  return -1;
}

void inline_stack_output_calls(LLVMContextRef context, LLVMModuleRef module) {
  std::map<LLVMValueRef, std::set<unsigned>> output_parameters;
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call) || !LLVMGetNumArgOperands(call))
          continue;
        LLVMValueRef intrinsic = LLVMGetCalledValue(call);
        if (!intrinsic || !LLVMIsAFunction(intrinsic))
          continue;
        const std::string intrinsic_name = name(intrinsic);
        if (intrinsic_name.rfind("llvm.memcpy.", 0) != 0 &&
            intrinsic_name.rfind("llvm.memmove.", 0) != 0 &&
            intrinsic_name.rfind("llvm.memset.", 0) != 0)
          continue;
        const int parameter = direct_parameter_index(
            function, LLVMGetArgOperand(call, 0));
        if (parameter >= 0)
          output_parameters[function].insert(
              static_cast<unsigned>(parameter));
      }
    }
  }
  static constexpr char alwaysinline_name[] = "alwaysinline";
  const unsigned alwaysinline_kind = LLVMGetEnumAttributeKindForName(
      alwaysinline_name, sizeof(alwaysinline_name) - 1);
  if (!alwaysinline_kind)
    fail("LLVM alwaysinline attribute is unavailable");
  for (LLVMValueRef caller = LLVMGetFirstFunction(module); caller;
       caller = LLVMGetNextFunction(caller)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(caller); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
           call = LLVMGetNextInstruction(call)) {
        if (!LLVMIsACallInst(call))
          continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        const auto outputs = output_parameters.find(callee);
        if (outputs == output_parameters.end())
          continue;
        bool stack_output = false;
        for (unsigned index : outputs->second) {
          if (index >= LLVMGetNumArgOperands(call))
            continue;
          std::vector<LLVMValueRef> seen;
          std::string argument_class;
          const std::string identity = call_argument_object_identity(
              caller, LLVMGetArgOperand(call, index), 0, seen,
              argument_class);
          stack_output |= identity.rfind("stack:", 0) == 0;
        }
        if (stack_output)
          LLVMAddCallSiteAttribute(
              call, ~0U,
              LLVMCreateEnumAttribute(context, alwaysinline_kind, 0));
      }
    }
  }
}

#include "percpu_pointer_lowering.inc"
#include "atomic_pointer_lowering.inc"
#include "allocator_forwarding.inc"
#include "source_pointer_storage.inc"

} // namespace

int main(int argc, char **argv) {
  // The call closure is rooted at one workload entry, which the pass is not
  // otherwise told. Naming it is optional: without it the relation is simply
  // absent, so every existing invocation is unchanged.
  std::string call_closure_root;
  if (argc == 9) {
    const std::string option(argv[8]);
    const std::string prefix = "--call-closure-root=";
    if (option.rfind(prefix, 0) == 0)
      call_closure_root = option.substr(prefix.size());
  }
  if (argc != 8 &&
      !(argc == 9 && (std::string(argv[8]) == "--slab-discover-only" ||
                      !call_closure_root.empty())))
    fail("usage: provenance-pass INPUT VMLINUX BPFTOOL RUNTIME_BASE RUNTIME_BYTES TRANSFORMED_IR SIDECAR [--slab-discover-only|--call-closure-root=SYMBOL]");
  const std::string input = argv[1];
  const std::string vmlinux = argv[2];
  const std::string bpftool = argv[3];
  const uint64_t runtime_virtual_base = std::stoull(argv[4], nullptr, 0);
  const uint64_t runtime_bytes = std::stoull(argv[5], nullptr, 0);
  const std::string transformed_output = argv[6];
  const std::string sidecar_output = argv[7];
  if (runtime_bytes < 8 || runtime_bytes > INT32_MAX)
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

  if (argc == 9 && std::string(argv[8]) == "--slab-discover-only") {
    const std::vector<SlabOffsetGuard> slab_guards =
        discover_slab_offset_guards(module);
    for (const SlabOffsetGuard &guard : slab_guards)
      std::cerr << "SLAB_GUARD function=" << name(guard.function)
                << " off=" << guard.offset_field
                << " bound=" << guard.bound_field
                << " ord=" << guard.branch_ordinal << " max=8192\n";
    std::cerr << "SLAB_DISCOVER_DONE count=" << slab_guards.size() << "\n";
    std::exit(0);
  }

  const auto percpu_pointer_roots = lower_percpu_pointer_accesses(context, module);
  lower_source_atomics(context, module);
  lower_source_pointer_storage(context, module);

  const std::vector<TerminalEffectCall> terminal_effect_calls =
      discover_terminal_effect_calls(module);
  const std::vector<TerminalSinkLoop> terminal_sink_loops =
      discover_terminal_sink_loops(module);
  const std::vector<ReadConsistencyRetryLoop>
      read_consistency_retry_loops =
          discover_read_consistency_retry_loops(module);
  const std::vector<QuiescentRetryChunk> quiescent_retry_chunks =
      discover_quiescent_retry_chunks(module);
  materialize_quiescent_retry_chunks(context, quiescent_retry_chunks);
  std::vector<Relation> relations = discover_relations(module);
  LLVMTypeRef pointer_type = LLVMTypeOf(relations.front().initial_load);
  const std::string arena_root_symbol =
      "__ebpfos_successor_mutable_arena_root";
  const std::string progress_arena_root_symbol =
      "__ebpfos_successor_mutable_progress_arena_root";
  const std::string link_arena_root_symbol =
      "__ebpfos_successor_mutable_link_arena_root";
  const std::string propagation_arena_root_symbol =
      "__ebpfos_successor_mutable_propagation_arena_root";
  if (LLVMGetNamedGlobal(module, arena_root_symbol.c_str()) ||
      LLVMGetNamedGlobal(module, progress_arena_root_symbol.c_str()) ||
      LLVMGetNamedGlobal(module, link_arena_root_symbol.c_str()) ||
      LLVMGetNamedGlobal(module, propagation_arena_root_symbol.c_str()))
    fail("successor mutable arena root identity is ambiguous");
  LLVMValueRef arena_root = LLVMAddGlobal(
      module, LLVMInt8TypeInContext(context), arena_root_symbol.c_str());
  LLVMValueRef progress_arena_root = LLVMAddGlobal(
      module, LLVMInt8TypeInContext(context),
      progress_arena_root_symbol.c_str());
  LLVMValueRef link_arena_root = LLVMAddGlobal(
      module, LLVMInt8TypeInContext(context), link_arena_root_symbol.c_str());
  LLVMValueRef propagation_arena_root = LLVMAddGlobal(
      module, LLVMInt8TypeInContext(context),
      propagation_arena_root_symbol.c_str());
  ProgressControl progress_control =
      bind_terminating_condition(context, module, relations);
  MutablePointerLink pointer_link = discover_mutable_pointer_link(
      module, progress_control, relations.front().lowered_instance_count);
  MutableObjectPropagation object_propagation =
      discover_mutable_object_propagation(module, progress_control);
  const std::vector<ExactAlignedCopy> typed_aggregate_copies =
      discover_typed_aggregate_copies(module);
  const std::vector<TypedAggregateCallOutput> typed_aggregate_call_outputs =
      discover_typed_aggregate_call_outputs(module);
  expose_mutable_loop_progress(context, object_propagation);
  const std::vector<CallDepthReduction> call_depth_reductions =
      inline_identity_bound_pointer_projections(context, object_propagation);
  std::vector<ArenaMemberPointer> arena_member_pointers =
      discover_arena_member_pointers(context, module, object_propagation);
  const std::vector<ArenaPointerIdentity> arena_pointer_identities =
      materialize_arena_pointer_identities(
          context, module, object_propagation, runtime_virtual_base);
  object_propagation.loop_control_flow_branches =
      branch_instruction_count(object_propagation.loop_progress_consumer);
  for (LLVMValueRef function : object_propagation.loop_progress_values)
    object_propagation.loop_control_flow_branches +=
        branch_instruction_count(function);
  static constexpr uint64_t mutable_retry_jump_sequence_budget = 4096;
  if (!object_propagation.loop_control_flow_branches ||
      object_propagation.loop_control_flow_branches >
          mutable_retry_jump_sequence_budget)
    fail("eBPFOS mutable retry control-flow budget is invalid");
  const uint64_t maximum_mutable_retries = std::max<uint64_t>(
      1, std::min<uint64_t>(
             256, mutable_retry_jump_sequence_budget /
                      object_propagation.loop_control_flow_branches));
  preserve_mutable_retry_condition(
      context, object_propagation, maximum_mutable_retries);
  materialize_arena_member_pointers(
      context, module, runtime_virtual_base, runtime_bytes,
      arena_member_pointers);
  pointer_link.relocation_symbol = link_arena_root_symbol;
  object_propagation.relocation_symbol = propagation_arena_root_symbol;
  materialize_progress_induction(
      context, progress_arena_root, runtime_virtual_base, runtime_bytes,
      progress_control);
  materialize_mutable_pointer_link(
      context, link_arena_root, runtime_virtual_base, runtime_bytes,
      pointer_link);
  materialize_mutable_object_propagation(
      context, propagation_arena_root, runtime_virtual_base, runtime_bytes,
      object_propagation);
  std::vector<ReadOnlyPointerReturn> read_only_pointer_returns =
      discover_read_only_pointer_returns(module, call_depth_reductions);
  const std::vector<StackLocalInitializer> stack_local_initializers =
      inline_stack_local_initializers(context, module);
  const std::vector<StackLocalFill> stack_local_fills =
      lower_exact_stack_local_fills(context, module);
  const std::vector<StackLocalCopy> stack_local_copies =
      lower_exact_stack_local_copies(context, module);
  const std::vector<ExactAlignedCopy> exact_aligned_copies =
      lower_exact_aligned_copies(context, module);
  // The count is deliberately not published in the sidecar: its schema is a
  // contract with the request generator, and the transform needs no consumer
  // there -- the bound it restores is carried by the emitted instruction.
  (void)bound_fixed_extent_array_indexes(context, module);
  const std::vector<BoundedScalarAddressOffset>
      bounded_scalar_address_offsets =
          discover_bounded_scalar_address_offsets(module, runtime_bytes);
  const Relation *progress_cache_relation = nullptr;
  for (const Relation &relation : relations) {
    if (relation.mutable_arena || relation.allocator_cache_global.empty() ||
        relation.object_type != progress_control.object_type_name)
      continue;
    if (progress_cache_relation)
      fail("eBPFOS progress allocator cache identity is ambiguous");
    progress_cache_relation = &relation;
  }
  if (!progress_cache_relation)
    fail("eBPFOS progress allocator cache identity is absent");
  static constexpr uint64_t maximum_successor_cache_objects = 256;
  static constexpr uint64_t progress_jump_sequence_budget = 4096;
  LLVMValueRef condition_function =
      LLVMGetCalledValue(progress_control.condition_call);
  if (!condition_function || !LLVMIsAFunction(condition_function))
    fail("eBPFOS progress condition function identity is absent");
  const uint64_t progress_control_flow_branches =
      branch_instruction_count(progress_control.function) +
      branch_instruction_count(progress_control.caller) +
      (condition_function == progress_control.function ||
               condition_function == progress_control.caller
           ? 0
           : branch_instruction_count(condition_function));
  if (!progress_control_flow_branches ||
      progress_control_flow_branches > progress_jump_sequence_budget)
    fail("eBPFOS progress control-flow budget is invalid");
  const uint64_t maximum_progress_iterations = std::min(
      maximum_successor_cache_objects,
      progress_jump_sequence_budget / progress_control_flow_branches);
  const uint64_t maximum_chain_iterations = std::max<uint64_t>(
      1, progress_jump_sequence_budget /
             (progress_control_flow_branches * maximum_progress_iterations));
  preserve_progress_pointer_condition(
      context, progress_control, maximum_progress_iterations);

  const std::string dump = btf_dump(bpftool, vmlinux);
  const uint32_t kfunc_btf_id = unique_btf_id(
      dump, "FUNC", "bpf_rdonly_cast");
  const uint32_t terminal_effect_kfunc_btf_id =
      resolve_terminal_effect_kfunc_btf_id(
          !terminal_effect_calls.empty() || !terminal_sink_loops.empty() ||
              !read_consistency_retry_loops.empty(),
          dump);
  materialize_read_only_pointer_returns(
      context, module, pointer_type, kfunc_btf_id, dump,
      read_only_pointer_returns);
  for (Relation &relation : relations)
    relation.object_btf_id = unique_btf_id(
        dump, "STRUCT", relation.object_name);

  LLVMTypeRef parameters[] = {pointer_type, LLVMInt32TypeInContext(context)};
  LLVMTypeRef cast_type = LLVMFunctionType(pointer_type, parameters, 2, 0);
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
    preserve_pointer_chain_condition(
        context, relation, maximum_chain_iterations);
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

  const std::vector<KOperationInductionLoop> koperation_induction_loops =
      discover_koperation_induction_loops(module);
  std::vector<ConstantCountdownLoop> constant_countdown_loops =
      discover_constant_countdown_loops(module);
  const std::vector<BoundedByteScanLoop> bounded_byte_scan_loops =
      discover_bounded_byte_scan_loops(module);
  const std::vector<BoundedKOperationWordScanLoop>
      bounded_koperation_word_scan_loops =
          discover_bounded_koperation_word_scan_loops(module);
  inline_nested_constant_countdown_body_calls(
      context, constant_countdown_loops);
  const std::vector<MaskedPointerIndex> masked_pointer_indices =
      discover_masked_pointer_indices(module);
   const std::vector<ScalarPointerOffset> scalar_pointer_offsets =
       discover_scalar_pointer_offsets(module);

  const std::vector<SlabOffsetGuard> slab_offset_guards =
      discover_slab_offset_guards(module);
  {
    static constexpr uint64_t kMaxSlubObjectBytes = 8192;
    LLVMBuilderRef slab_builder = LLVMCreateBuilderInContext(context);
    for (const SlabOffsetGuard &slab_guard : slab_offset_guards)
      guard_slab_offset(context, slab_builder, slab_guard.branch,
                        slab_guard.compare, slab_guard.offset,
                        kMaxSlubObjectBytes);
    LLVMDisposeBuilder(slab_builder);
  }

  inline_source_allocator_forwarders(context, module);
  inline_stack_output_calls(context, module);
  inline_mixed_pointer_context_wrappers(context, module);

  // Resolve indirect calls before the module is written, so the transformed
  // IR the rest of the pipeline consumes actually carries the specialized
  // direct calls rather than a sidecar note about them. The target sets are
  // computed against the module as analysed and describe that module; the
  // rewrite only adds the guarded arm, so every site keeps its identity.
  std::vector<IndirectCallTargets> indirect_call_targets =
      discover_indirect_call_targets(module);
  // Exhaustive dispatch first: where the signature's address-taken set is
  // enumerable it removes the indirect call outright, which a guard cannot.
  const std::vector<ClosedWorldDispatch> closed_world_dispatch =
      lower_indirect_calls_to_closed_dispatch(module, indirect_call_targets);
  // Anything the enumeration could not prove keeps its indirect call, but
  // routed through one typed portal per signature rather than left scattered
  // across every site.
  const std::vector<TypedIndirectPortal> typed_indirect_portals =
      route_indirect_calls_through_typed_portals(module,
                                                 indirect_call_targets);
  const std::vector<GuardedDevirtualization> guarded_devirtualizations =
      devirtualize_precise_indirect_calls(module, indirect_call_targets);

  // Numeric iterators are an upstream verifier convergence mechanism, not a
  // semantic projection: source effects and loop-carried pointer ownership
  // stay in this function, while the authenticated scalar countdown limits
  // the recognized back edge.
  const std::vector<NumericIteratorLowering> numeric_iterator_lowerings =
      lower_numeric_iterator_countdowns(context, module);

  if (LLVMPrintModuleToFile(module, transformed_output.c_str(), &message)) {
    const std::string detail =
        message ? message : "cannot write transformed LLVM IR";
    if (message)
      LLVMDisposeMessage(message);
    fail(detail);
  }

  const std::vector<GuardedPointerIntegerConversion>
      guarded_pointer_integer_conversions =
          discover_guarded_pointer_integer_conversions(module);
  const std::vector<ArenaOwnedPointerReturn> arena_owned_pointer_returns =
      discover_arena_owned_pointer_returns(module);
  const std::vector<KOperationPointerArgument> koperation_pointer_arguments =
      discover_koperation_pointer_arguments(module);
  const std::vector<ArenaPointerArgument> arena_pointer_arguments =
      discover_arena_pointer_arguments(module, runtime_virtual_base,
                                       runtime_bytes);
  std::vector<std::string> certified_arena_pointer_returns;
  for (const ArenaOwnedPointerReturn &relation : arena_owned_pointer_returns)
    if (relation.arena_owned)
      certified_arena_pointer_returns.push_back(relation.function_name);
  std::sort(certified_arena_pointer_returns.begin(),
            certified_arena_pointer_returns.end());
  const std::vector<PointerTraversalLoop> pointer_traversal_loops =
      discover_pointer_traversal_loops(
          module, certified_arena_pointer_returns);
  // Continuation-boundary authentication is emitted after every rewriting
  // transform above, so the ordinals it reports describe the module the
  // pipeline actually consumes and the loop it names is the loop the packer
  // will carry. It is computed against the same admitted arena arguments the
  // entrypoint contract is derived from, so a cut's arena-relative verdict and
  // the argument contract cannot disagree.
  std::vector<ContinuationBoundary> continuation_boundaries =
      discover_continuation_boundaries(
          module, admitted_arena_parameters(arena_pointer_arguments));

  size_t module_size = 0;
  const char *module_data = LLVMGetModuleIdentifier(module, &module_size);
  const std::string module_name(module_data ? module_data : "", module_size);
  std::ofstream sidecar(sidecar_output, std::ios::binary | std::ios::trunc);
  if (!sidecar)
    fail("cannot write provenance sidecar");
  const Relation &control_relation = relations.front();
  const unsigned progress_induction_ordinal = instruction_ordinal(
      progress_control.function, progress_control.induction_load);
  const std::string progress_induction_identity =
      "llvm-returned-pointer-induction:" + name(progress_control.function) +
      ":" + std::to_string(progress_induction_ordinal);
  const unsigned pointer_link_ordinal = instruction_ordinal(
      pointer_link.function, pointer_link.load);
  const unsigned pointer_link_call_ordinal = instruction_ordinal(
      pointer_link.function, pointer_link.effect_call);
  const std::string pointer_link_identity =
      "llvm-source-mutable-pointer-link:" + name(pointer_link.function) +
      ":" + std::to_string(pointer_link_ordinal);
  const unsigned object_propagation_ordinal = instruction_ordinal(
      object_propagation.function, object_propagation.load);
  const std::string object_propagation_identity =
      "llvm-source-mutable-object-propagation:" +
      name(object_propagation.function) + ":" +
      std::to_string(object_propagation_ordinal);
  const std::string control_flow_identity =
      control_relation.function_name + "->[" +
      join_strings(control_relation.progress_callers, ",") + "]->" +
      name(control_relation.terminating_condition_function) + "=>inline[" +
      control_relation.progress_inline_caller + "]";
  sidecar << "{\n"
          << "  \"artifact_kind\": \"ebpfos-llvm-pointer-provenance-v42\",\n"
          ;
  emit_runtime_object_roots(sidecar, module, runtime_virtual_base, runtime_bytes);
  emit_percpu_pointer_roots(sidecar, percpu_pointer_roots, runtime_virtual_base, runtime_bytes);
  sidecar << "  \"slab_offset_guards\": [\n";
  for (size_t index = 0; index < slab_offset_guards.size(); ++index) {
    const SlabOffsetGuard &relation = slab_offset_guards[index];
    const std::string identity =
        "llvm-slab-freepointer-offset-bound:" + name(relation.function) + ":" +
        std::to_string(relation.branch_ordinal);
    sidecar << "    {\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"branch_instruction_ordinal\": "
            << relation.branch_ordinal << ",\n"
            << "      \"offset_field\": " << relation.offset_field << ",\n"
            << "      \"bound_field\": " << relation.bound_field << ",\n"
            << "      \"maximum_offset\": 8192,\n"
            << "      \"relation_kind\": \"slub-freepointer-offset-bound\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true\n"
            << "    }"
            << (index + 1 == slab_offset_guards.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n";
  sidecar << "  \"bounded_scalar_address_offsets\": [\n";
  for (size_t index = 0; index < bounded_scalar_address_offsets.size();
       ++index) {
    const BoundedScalarAddressOffset &relation =
        bounded_scalar_address_offsets[index];
    const std::string identity =
        "llvm-bounded-scalar-address-offset:" + name(relation.caller) + ":" +
        std::to_string(relation.length_call_instruction_ordinal) + "->" +
        name(relation.length_callee) + ":" +
        std::to_string(relation.length_increment_instruction_ordinal) + ":" +
        std::to_string(relation.allocation_call_instruction_ordinal) + "->" +
        name(relation.allocation_callee) + "[" +
        std::to_string(relation.allocation_size_argument_index) + "]:" +
        std::to_string(
            relation.allocation_null_compare_instruction_ordinal) + ":" +
        std::to_string(
            relation.allocation_null_branch_instruction_ordinal) + ":" +
        std::to_string(relation.copy_call_instruction_ordinal) + "->" +
        name(relation.copy_callee) + ":" +
        std::to_string(relation.terminator_gep_instruction_ordinal) + ":" +
        std::to_string(relation.terminator_store_instruction_ordinal) + ":" +
        std::to_string(
            relation.allocation_success_phi_instruction_ordinal) + ":" +
        std::to_string(
            relation.allocation_success_return_instruction_ordinal) + ":" +
        std::to_string(relation.runtime_arena_bytes);
    sidecar << "    {\n"
            << "      \"allocation_call_instruction_ordinal\": "
            << relation.allocation_call_instruction_ordinal << ",\n"
            << "      \"allocation_contract\": \""
            << escape(relation.allocation_contract) << "\",\n"
            << "      \"allocation_function\": \""
            << escape(name(relation.allocation_callee)) << "\",\n"
            << "      \"allocation_null_branch_instruction_ordinal\": "
            << relation.allocation_null_branch_instruction_ordinal << ",\n"
            << "      \"allocation_null_compare_instruction_ordinal\": "
            << relation.allocation_null_compare_instruction_ordinal << ",\n"
            << "      \"allocation_result_noalias\": true,\n"
            << "      \"allocation_result_use_closure\": "
               "\"null-check-copy-gep-success-phi-return\",\n"
            << "      \"allocation_result_use_count\": 4,\n"
            << "      \"allocation_size_argument_index\": "
            << relation.allocation_size_argument_index << ",\n"
            << "      \"allocation_size_relation\": "
               "\"exact-length-plus-one\",\n"
            << "      \"allocation_success_phi_instruction_ordinal\": "
            << relation.allocation_success_phi_instruction_ordinal << ",\n"
            << "      \"allocation_success_return_instruction_ordinal\": "
            << relation.allocation_success_return_instruction_ordinal
            << ",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.caller)) << "\",\n"
            << "      \"copy_call_instruction_ordinal\": "
            << relation.copy_call_instruction_ordinal << ",\n"
            << "      \"copy_function\": \""
            << escape(name(relation.copy_callee)) << "\",\n"
            << "      \"copy_input_is_volatile\": false,\n"
            << "      \"copy_length_relation\": "
               "\"exact-length-result\",\n"
            << "      \"copy_source_relation\": "
               "\"same-ssa-source-as-length\",\n"
            << "      \"destination_relation\": "
               "\"same-noalias-allocation-result\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"length_call_instruction_ordinal\": "
            << relation.length_call_instruction_ordinal << ",\n"
            << "      \"length_contract\": \""
            << escape(relation.length_contract) << "\",\n"
            << "      \"length_function\": \""
            << escape(name(relation.length_callee)) << "\",\n"
            << "      \"length_increment\": 1,\n"
            << "      \"length_increment_instruction_ordinal\": "
            << relation.length_increment_instruction_ordinal << ",\n"
            << "      \"length_result_bits\": 64,\n"
            << "      \"length_result_use_count\": 3,\n"
            << "      \"nonnull_allocation_span\": "
               "\"length-plus-one-within-successor-runtime-arena\",\n"
            << "      \"nonnull_successor_relation\": "
               "\"direct-false-edge-unique-predecessor\",\n"
            << "      \"nonwrapping_premise\": "
               "\"valid-nul-terminated-object-plus-successful-successor-sized-allocation\",\n"
            << "      \"relation_kind\": "
               "\"bounded-scalar-address-offset\",\n"
            << "      \"runtime_arena_bytes\": "
            << relation.runtime_arena_bytes << ",\n"
            << "      \"successful_path_length_upper_bound\": "
            << relation.runtime_arena_bytes - 1 << ",\n"
            << "      \"terminator_gep_instruction_ordinal\": "
            << relation.terminator_gep_instruction_ordinal << ",\n"
            << "      \"terminator_store_instruction_ordinal\": "
            << relation.terminator_store_instruction_ordinal << ",\n"
            << "      \"terminator_store_volatile\": false,\n"
            << "      \"terminator_value\": 0,\n"
            << "      \"terminator_width_bytes\": 1,\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\"\n"
            << "    }"
            << (index + 1 == bounded_scalar_address_offsets.size() ? "\n"
                                                                    : ",\n");
  }
  sidecar << "  ],\n";
  if (!call_closure_root.empty())
    emit_call_closure(sidecar,
                      discover_call_closure(module, call_closure_root));
  emit_closed_world_dispatch(sidecar, closed_world_dispatch);
  emit_typed_indirect_portals(sidecar, typed_indirect_portals);
  emit_guarded_devirtualizations(sidecar, guarded_devirtualizations);
  emit_indirect_call_targets(sidecar, indirect_call_targets);
  emit_koperation_pointer_arguments(sidecar, koperation_pointer_arguments);
  emit_arena_pointer_arguments(sidecar, arena_pointer_arguments,
                               runtime_virtual_base, runtime_bytes);
  emit_continuation_boundaries(sidecar, continuation_boundaries);
  sidecar << "  \"numeric_iterator_lowerings\": [\n";
  for (size_t index = 0; index < numeric_iterator_lowerings.size(); ++index) {
    const NumericIteratorLowering &relation = numeric_iterator_lowerings[index];
    sidecar << "    {\n"
            << "      \"backedge_instruction_ordinal\": "
            << relation.backedge_ordinal << ",\n"
            << "      \"effect_order\": \"source-cfg-preserved\",\n"
            << "      \"exit_edge_count\": " << relation.exit_edge_count
            << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \"" << escape(name(relation.function))
            << "\",\n"
            << "      \"header_instruction_ordinal\": "
            << relation.header_ordinal << ",\n"
            << "      \"minimum_progress\": "
            << relation.minimum_progress << ",\n"
            << "      \"pointer_transport\": \"none-same-frame\",\n"
            << "      \"relation_kind\": "
               "\"upstream-numeric-iterator-countdown\",\n"
            << "      \"scalar_bits\": " << relation.scalar_bits << ",\n"
            << "      \"transform\": \"llvm-upstream-numeric-iterator\"\n"
            << "    }"
            << (index + 1 == numeric_iterator_lowerings.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n";
  sidecar << "  \"numeric_iterator_kfuncs\": [\n";
  if (!numeric_iterator_lowerings.empty()) {
    const char *symbols[] = {"bpf_iter_num_new", "bpf_iter_num_next",
                             "bpf_iter_num_destroy"};
    for (unsigned symbol_index = 0; symbol_index < 3; ++symbol_index) {
      LLVMValueRef function = LLVMGetNamedFunction(module,
                                                    symbols[symbol_index]);
      unsigned calls = 0;
      for (LLVMUseRef use = function ? LLVMGetFirstUse(function) : nullptr;
           use; use = LLVMGetNextUse(use)) {
        LLVMValueRef user = LLVMGetUser(use);
        if (LLVMIsACallInst(user) && LLVMGetCalledValue(user) == function)
          ++calls;
      }
      if (!calls)
        fail("numeric iterator lowering lost a required kfunc call");
      const uint32_t id = unique_btf_id(dump, "FUNC", symbols[symbol_index]);
      sidecar << "    {\n"
              << "      \"fail_closed_on_ambiguity\": true,\n"
              << "      \"identity\": \"llvm-upstream-numeric-iterator-kfunc:"
              << symbols[symbol_index] << ":" << id << "\",\n"
              << "      \"kfunc_btf_id\": " << id << ",\n"
              << "      \"kfunc_call_count\": " << calls << ",\n"
              << "      \"kfunc_symbol\": \"" << symbols[symbol_index]
              << "\",\n"
              << "      \"relation_kind\": "
                 "\"upstream-numeric-iterator-kfunc\",\n"
              << "      \"relocation_symbol\": \""
              << symbols[symbol_index] << "\"\n"
              << "    }" << (symbol_index == 2 ? "\n" : ",\n");
    }
  }
  sidecar << "  ],\n";
  emit_arena_owned_pointer_returns(sidecar, arena_owned_pointer_returns);
  emit_guarded_pointer_integer_conversions(
      sidecar, guarded_pointer_integer_conversions);
  sidecar << "  \"call_depth_reductions\": [\n";
  for (size_t index = 0; index < call_depth_reductions.size(); ++index) {
    const CallDepthReduction &reduction = call_depth_reductions[index];
    const std::string identity =
        "llvm-identity-bound-pointer-projection:" + name(reduction.caller) +
        ":" + std::to_string(reduction.call_instruction_ordinal) + "->" +
        name(reduction.callee);
    sidecar << "    {\n"
            << "      \"call_depth_effect\": "
               "\"remove-one-source-call-frame\",\n"
            << "      \"call_instruction_ordinal\": "
            << reduction.call_instruction_ordinal << ",\n"
            << "      \"callee_function\": \""
            << escape(name(reduction.callee)) << "\",\n"
            << "      \"caller_function\": \""
            << escape(name(reduction.caller)) << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"inline_instruction_budget\": "
            << identity_bound_pointer_projection_instruction_budget << ",\n"
            << "      \"relation_kind\": "
               "\"identity-bound-read-only-pointer-projection\",\n"
            << "      \"side_effect\": \"read-only\",\n"
            << "      \"source_instruction_count\": "
            << reduction.source_instruction_count << ",\n"
            << "      \"tracked_parameter_index\": "
            << reduction.tracked_parameter_index << ",\n"
            << "      \"transform\": \"llvm-callsite-always-inline\"\n"
            << "    }"
            << (index + 1 == call_depth_reductions.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"arena_pointer_identities\": [\n";
  for (size_t index = 0; index < arena_pointer_identities.size(); ++index) {
    const ArenaPointerIdentity &relation = arena_pointer_identities[index];
    const std::string identity =
        "llvm-source-arena-pointer-identity:" + name(relation.caller) +
        ":" + std::to_string(relation.call_instruction_ordinal) + "->" +
        name(relation.callee);
    sidecar << "    {\n"
            << "      \"arena_root_symbol\": \""
            << escape(relation.relocation_symbol) << "\",\n"
            << "      \"call_instruction_ordinal\": "
            << relation.call_instruction_ordinal << ",\n"
            << "      \"callee_function\": \""
            << escape(name(relation.callee)) << "\",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.caller)) << "\",\n"
            << "      \"canonical_address\": "
               "\"runtime-base-plus-map-value-offset\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"identity_consumer_instruction_count\": "
            << relation.identity_consumer_instruction_count << ",\n"
            << "      \"lowering_count_policy\": "
               "\"canonical-bpf-relocation-closure\",\n"
            << "      \"mutability\": "
               "\"successor-owned-writable-arena\",\n"
            << "      \"object_type\": \""
            << escape(relation.object_type_name) << "\",\n"
            << "      \"ownership_proof\": "
               "\"source-mutable-object-propagation-call-chain\",\n"
            << "      \"pointer_integer_use\": "
               "\"pure-returned-global-bucket-index\",\n"
            << "      \"relation_kind\": "
               "\"source-arena-pointer-identity\",\n"
            << "      \"relocation_symbol\": \""
            << escape(relation.relocation_symbol) << "\",\n"
            << "      \"representation\": "
               "\"canonical-successor-virtual-address\",\n"
            << "      \"runtime_arena_bytes\": " << runtime_bytes << ",\n"
            << "      \"runtime_virtual_base\": "
            << runtime_virtual_base << ",\n"
            << "      \"source_functions\": "
            << json_string_array(relation.source_functions) << ",\n"
            << "      \"source_parameter_index\": "
            << relation.source_parameter_index << ",\n"
            << "      \"transform\": "
               "\"llvm-canonical-arena-address-token\"\n"
            << "    }"
            << (index + 1 == arena_pointer_identities.size() ? "\n"
                                                              : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"arena_member_pointers\": [\n";
  for (size_t index = 0; index < arena_member_pointers.size(); ++index) {
    const ArenaMemberPointer &relation = arena_member_pointers[index];
    const std::string identity = arena_member_pointer_identity(relation);
    std::string source_relation_identity = object_propagation_identity;
    if (relation.parent_load) {
      std::vector<const ArenaMemberPointer *> parents;
      for (const ArenaMemberPointer &candidate : arena_member_pointers)
        if (candidate.load == relation.parent_load)
          parents.push_back(&candidate);
      if (parents.size() != 1)
        fail("eBPFOS arena member-pointer sidecar parent is ambiguous");
      source_relation_identity =
          arena_member_pointer_identity(*parents.front());
    }
    sidecar << "    {\n"
            << "      \"arena_root_symbol\": \""
            << escape(relation.relocation_symbol) << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"failure_effect\": \""
            << escape(name(relation.failure_effect)) << "\",\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"invalid_pointer_effect\": \""
            << "source-invariant-failure-effect\",\n"
            << "      \"load_instruction_ordinal\": "
            << relation.load_instruction_ordinal << ",\n"
            << "      \"member_pointer_depth\": "
            << relation.member_pointer_depth << ",\n"
            << "      \"lowering_count_policy\": "
               "\"canonical-bpf-relocation-closure\",\n"
            << "      \"mutability\": "
               "\"successor-owned-writable-arena\",\n"
            << "      \"object_type\": \""
            << escape(relation.object_type_name) << "\",\n"
            << "      \"ownership_proof\": \""
            << "source-mutable-object-call-chain-and-runtime-arena-bound"
            << "\",\n"
            << "      \"relation_kind\": "
               "\"source-arena-member-pointer\",\n"
            << "      \"relocation_symbol\": \""
            << escape(relation.relocation_symbol) << "\",\n"
            << "      \"representation\": "
               "\"source-loaded-mutable-object\",\n"
            << "      \"runtime_arena_bytes\": " << runtime_bytes << ",\n"
            << "      \"runtime_virtual_base\": "
            << runtime_virtual_base << ",\n"
            << "      \"source_functions\": "
            << json_string_array(relation.source_functions) << ",\n"
            << "      \"source_object_type\": \""
            << escape(relation.source_object_type_name) << "\",\n"
            << "      \"source_parameter_index\": "
            << relation.source_parameter_index << ",\n"
            << "      \"source_relation_identity\": \""
            << escape(source_relation_identity) << "\",\n"
            << "      \"transform\": "
               "\"llvm-arena-member-pointer\",\n"
            << "      \"typed_gep_use_count\": "
            << relation.typed_geps.size() << ",\n"
            << "      \"use_effect\": \"typed-gep-only\",\n"
            << "      \"verifier_object_span\": "
            << relation.object_span << "\n"
            << "    }"
            << (index + 1 == arena_member_pointers.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"read_only_pointer_returns\": [\n";
  for (size_t index = 0; index < read_only_pointer_returns.size(); ++index) {
    const ReadOnlyPointerReturn &relation = read_only_pointer_returns[index];
    const std::string identity =
        "llvm-identity-bound-read-only-pointer-return:" +
        name(relation.caller) + ":" +
        std::to_string(relation.call_instruction_ordinal) + "->" +
        name(relation.callee) + ":" + relation.object_type_name;
    sidecar << "    {\n"
            << "      \"call_instruction_ordinal\": "
            << relation.call_instruction_ordinal << ",\n"
            << "      \"callee_function\": \""
            << escape(name(relation.callee)) << "\",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.caller)) << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"kfunc_btf_id\": " << kfunc_btf_id << ",\n"
            << "      \"kfunc_symbol\": \"bpf_rdonly_cast\",\n"
            << "      \"load_use_count\": " << relation.load_use_count
            << ",\n"
            << "      \"lowering_count_policy\": "
               "\"canonical-bpf-relocation-closure\",\n"
            << "      \"mutability\": \"read-only-kernel-btf\",\n"
            << "      \"null_comparison_count\": "
            << relation.null_comparison_count << ",\n"
            << "      \"object_btf_id\": " << relation.object_btf_id
            << ",\n"
            << "      \"object_type\": \""
            << escape(relation.object_type_name) << "\",\n"
            << "      \"ownership_proof\": "
               "\"direct-call-return-with-unique-typed-load-use\",\n"
            << "      \"relation_kind\": "
               "\"identity-bound-read-only-pointer-return\",\n"
            << "      \"relocation_symbol\": \""
            << escape(relation.relocation_symbol) << "\",\n"
            << "      \"representation\": "
               "\"btf-typed-read-only-return\",\n"
            << "      \"source_call_count\": 1,\n"
            << "      \"transform\": \"llvm-btf-readonly-cast\",\n"
            << "      \"use_effect\": \"load-only\",\n"
            << "      \"verifier_object_span\": "
            << relation.object_span << "\n"
            << "    }"
            << (index + 1 == read_only_pointer_returns.size() ? "\n"
                                                               : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"stack_local_initializers\": [\n";
  for (size_t index = 0; index < stack_local_initializers.size(); ++index) {
    const StackLocalInitializer &relation = stack_local_initializers[index];
    const std::string identity =
        "llvm-stack-local-self-reference-initializer:" +
        name(relation.caller) + ":" +
        std::to_string(relation.call_instruction_ordinal) + "->" +
        name(relation.callee);
    sidecar << "    {\n"
            << "      \"alloca_object_span\": "
            << relation.alloca_object_span << ",\n"
            << "      \"call_instruction_ordinal\": "
            << relation.call_instruction_ordinal << ",\n"
            << "      \"callee_function\": \""
            << escape(name(relation.callee)) << "\",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.caller)) << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"inline_instruction_budget\": "
            << stack_local_initializer_instruction_budget << ",\n"
            << "      \"koperation_call_count\": "
            << relation.koperation_call_count << ",\n"
            << "      \"relation_kind\": "
               "\"stack-local-self-reference-initializer\",\n"
            << "      \"self_reference_store_count\": "
            << relation.self_reference_store_count << ",\n"
            << "      \"source_instruction_count\": "
            << relation.source_instruction_count << ",\n"
            << "      \"tracked_parameter_index\": 0,\n"
            << "      \"transform\": \"llvm-callsite-always-inline\",\n"
            << "      \"write_effect\": "
               "\"caller-stack-local-initialization\"\n"
            << "    }"
            << (index + 1 == stack_local_initializers.size() ? "\n"
                                                              : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"stack_local_fills\": [\n";
  for (size_t index = 0; index < stack_local_fills.size(); ++index) {
    const StackLocalFill &relation = stack_local_fills[index];
    const std::string identity =
        "llvm-exact-stack-local-fill:" + name(relation.caller) + ":" +
        std::to_string(relation.call_instruction_ordinal) + "->" +
        name(relation.callee) + ":" +
        std::to_string(relation.slice_offset) + ":" +
        std::to_string(relation.slice_length) + ":" +
        std::to_string(relation.fill_value);
    sidecar << "    {\n"
            << "      \"alloca_object_span\": "
            << relation.alloca_object_span << ",\n"
            << "      \"call_instruction_ordinal\": "
            << relation.call_instruction_ordinal << ",\n"
            << "      \"callee_function\": \""
            << escape(name(relation.callee)) << "\",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.caller)) << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"fill_value\": " << relation.fill_value << ",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"emitted_stores_volatile\": true,\n"
            << "      \"input_is_volatile\": false,\n"
            << "      \"relation_kind\": "
               "\"bounded-stack-local-subobject-fill\",\n"
            << "      \"slice_alignment\": "
            << relation.slice_alignment << ",\n"
            << "      \"slice_length\": "
            << relation.slice_length << ",\n"
            << "      \"slice_offset\": "
            << relation.slice_offset << ",\n"
            << "      \"store_count\": " << relation.store_count << ",\n"
            << "      \"store_width_bytes\": "
            << stack_local_fill_store_width << ",\n"
            << "      \"transform\": \"llvm-exact-stack-fill-stores\",\n"
            << "      \"write_effect\": "
               "\"caller-stack-local-subobject-fill\"\n"
            << "    }"
            << (index + 1 == stack_local_fills.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"stack_local_copies\": [\n";
  for (size_t index = 0; index < stack_local_copies.size(); ++index) {
    const StackLocalCopy &relation = stack_local_copies[index];
    const std::string identity =
        "llvm-exact-aligned-stack-local-copy:" + name(relation.caller) + ":" +
        std::to_string(relation.call_instruction_ordinal) + "->" +
        name(relation.callee) + ":" +
        std::to_string(relation.alloca_object_span) + ":" +
        std::to_string(relation.slice_offset) + ":" +
        std::to_string(relation.slice_length) + ":" +
        std::to_string(relation.destination_alignment) + ":" +
        std::to_string(relation.source_alignment) + ":" +
        std::to_string(0) + ":" +
        std::to_string(relation.load_count) + ":" +
        std::to_string(relation.store_count);
    sidecar << "    {\n"
            << "      \"alloca_object_span\": "
            << relation.alloca_object_span << ",\n"
            << "      \"call_instruction_ordinal\": "
            << relation.call_instruction_ordinal << ",\n"
            << "      \"callee_function\": \""
            << escape(name(relation.callee)) << "\",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.caller)) << "\",\n"
            << "      \"destination_alignment\": "
            << relation.destination_alignment << ",\n"
            << "      \"emitted_load_alignment\": "
            << 0 << ",\n"
            << "      \"emitted_loads_volatile\": false,\n"
            << "      \"emitted_store_alignment\": "
            << 0 << ",\n"
            << "      \"emitted_stores_volatile\": false,\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"input_is_volatile\": false,\n"
            << "      \"load_count\": " << relation.load_count << ",\n"
            << "      \"load_width_bytes\": "
            << 0 << ",\n"
            << "      \"relation_kind\": "
               "\"bounded-stack-local-subobject-copy\",\n"
            << "      \"slice_length\": "
            << relation.slice_length << ",\n"
            << "      \"slice_offset\": "
            << relation.slice_offset << ",\n"
            << "      \"source_alignment\": "
            << relation.source_alignment << ",\n"
            << "      \"store_count\": " << relation.store_count << ",\n"
            << "      \"store_width_bytes\": "
            << 0 << ",\n"
            << "      \"transform\": "
               "\"llvm-stack-local-copy-intrinsic\",\n"
            << "      \"write_effect\": "
               "\"caller-stack-local-subobject-copy\"\n"
            << "    }"
            << (index + 1 == stack_local_copies.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"exact_aligned_copies\": [\n";
  for (size_t index = 0; index < exact_aligned_copies.size(); ++index) {
    const ExactAlignedCopy &relation = exact_aligned_copies[index];
    const std::string identity =
        "llvm-exact-aligned-copy:" + name(relation.caller) + ":" +
        std::to_string(relation.call_instruction_ordinal) + "->" +
        name(relation.callee) + ":" +
        std::to_string(relation.copy_length) + ":" +
        std::to_string(relation.destination_alignment) + ":" +
        std::to_string(relation.destination_dereferenceable_bytes) + ":" +
        std::to_string(relation.source_alignment) + ":" +
        std::to_string(relation.source_dereferenceable_bytes) + ":" +
        std::to_string(0) + ":" +
        std::to_string(relation.load_count) + ":" +
        std::to_string(relation.store_count);
    sidecar << "    {\n"
            << "      \"call_instruction_ordinal\": "
            << relation.call_instruction_ordinal << ",\n"
            << "      \"callee_function\": \""
            << escape(name(relation.callee)) << "\",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.caller)) << "\",\n"
            << "      \"copy_length\": " << relation.copy_length << ",\n"
            << "      \"destination_alignment\": "
            << relation.destination_alignment << ",\n"
            << "      \"destination_dereferenceable_bytes\": "
            << relation.destination_dereferenceable_bytes << ",\n"
            << "      \"emitted_load_alignment\": "
            << 0 << ",\n"
            << "      \"emitted_loads_volatile\": false,\n"
            << "      \"emitted_store_alignment\": "
            << 0 << ",\n"
            << "      \"emitted_stores_volatile\": false,\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"input_is_volatile\": false,\n"
            << "      \"load_count\": " << relation.load_count << ",\n"
            << "      \"load_width_bytes\": "
            << 0 << ",\n"
            << "      \"relation_kind\": "
               "\"bounded-exact-aligned-copy\",\n"
            << "      \"source_alignment\": "
            << relation.source_alignment << ",\n"
            << "      \"source_dereferenceable_bytes\": "
            << relation.source_dereferenceable_bytes << ",\n"
            << "      \"store_count\": " << relation.store_count << ",\n"
            << "      \"store_width_bytes\": "
            << 0 << ",\n"
            << "      \"transform\": "
               "\"llvm-exact-aligned-copy-intrinsic\",\n"
            << "      \"write_effect\": "
               "\"exact-aligned-object-copy\"\n"
            << "    }"
            << (index + 1 == exact_aligned_copies.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"typed_aggregate_copies\": [\n";
  for (size_t index = 0; index < typed_aggregate_copies.size(); ++index) {
    const ExactAlignedCopy &relation = typed_aggregate_copies[index];
    const std::string identity =
        "llvm-typed-aggregate-copy:" + name(relation.caller) + ":" +
        std::to_string(relation.call_instruction_ordinal) + "->" +
        name(relation.callee) + ":" +
        std::to_string(relation.copy_length);
    sidecar << "    {\n"
            << "      \"aggregate_type\": \""
            << escape(relation.aggregate_type_name) << "\",\n"
            << "      \"call_instruction_ordinal\": "
            << relation.call_instruction_ordinal << ",\n"
            << "      \"callee_function\": \""
            << escape(name(relation.callee)) << "\",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.caller)) << "\",\n"
            << "      \"copy_length\": " << relation.copy_length << ",\n"
            << "      \"destination_alignment\": "
            << relation.destination_alignment << ",\n"
            << "      \"destination_dereferenceable_bytes\": "
            << relation.destination_dereferenceable_bytes << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"output_parameter_index\": "
            << relation.output_parameter_index << ",\n"
            << "      \"pointer_fields\": [";
    for (size_t field_index = 0;
         field_index < relation.pointer_fields.size(); ++field_index) {
      const ExactAlignedCopy::PointerField &field =
          relation.pointer_fields[field_index];
      sidecar << (field_index ? ", " : "")
              << "{\"address_space\":" << field.address_space
              << ",\"offset\":" << field.offset
              << ",\"width\":" << field.width << "}";
    }
    sidecar << "],\n"
            << "      \"relation_kind\": "
               "\"typed-aggregate-pointer-copy\",\n"
            << "      \"source_alignment\": "
            << relation.source_alignment << ",\n"
            << "      \"source_dereferenceable_bytes\": "
            << relation.source_dereferenceable_bytes << ",\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\",\n"
            << "      \"write_effect\": "
               "\"exact-source-pointer-field-copy\"\n"
            << "    }"
            << (index + 1 == typed_aggregate_copies.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"typed_aggregate_call_outputs\": [\n";
  for (size_t index = 0; index < typed_aggregate_call_outputs.size(); ++index) {
    const TypedAggregateCallOutput &relation =
        typed_aggregate_call_outputs[index];
    const std::string identity =
        "llvm-typed-aggregate-call-output:" + name(relation.caller) + ":" +
        std::to_string(relation.call_instruction_ordinal) + "->" +
        name(relation.callee) + ":" +
        std::to_string(relation.output_parameter_index) + ":" +
        std::to_string(relation.source_copy_instruction_ordinal);
    sidecar << "    {\n"
            << "      \"aggregate_type\": \""
            << escape(relation.aggregate_type_name) << "\",\n"
            << "      \"call_instruction_ordinal\": "
            << relation.call_instruction_ordinal << ",\n"
            << "      \"callee_function\": \""
            << escape(name(relation.callee)) << "\",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.caller)) << "\",\n"
            << "      \"copy_length\": " << relation.copy_length << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"output_parameter_index\": "
            << relation.output_parameter_index << ",\n"
            << "      \"pointer_fields\": [";
    for (size_t field_index = 0;
         field_index < relation.pointer_fields.size(); ++field_index) {
      const ExactAlignedCopy::PointerField &field =
          relation.pointer_fields[field_index];
      sidecar << (field_index ? ", " : "")
              << "{\"address_space\":" << field.address_space
              << ",\"offset\":" << field.offset
              << ",\"width\":" << field.width << "}";
    }
    sidecar << "],\n"
            << "      \"relation_kind\": "
               "\"typed-aggregate-call-output\",\n"
            << "      \"source_copy_instruction_ordinal\": "
            << relation.source_copy_instruction_ordinal << ",\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\",\n"
            << "      \"write_effect\": "
               "\"callee-source-exact-pointer-field-copy\"\n"
            << "    }"
            << (index + 1 == typed_aggregate_call_outputs.size()
                    ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"terminal_effect_calls\": [\n";
  for (size_t index = 0; index < terminal_effect_calls.size(); ++index) {
    const TerminalEffectCall &relation = terminal_effect_calls[index];
    const unsigned entry_branch_ordinal = instruction_ordinal(
        relation.function, relation.entry_branch);
    const unsigned call_ordinal = instruction_ordinal(
        relation.function, relation.call);
    const unsigned backedge_ordinal = instruction_ordinal(
        relation.function, relation.backedge);
    const std::string identity =
        "llvm-terminal-effect-call:" + name(relation.function) + ":" +
        std::to_string(entry_branch_ordinal) + ":" +
        std::to_string(call_ordinal) + "->" + name(relation.callee) + ":" +
        std::to_string(backedge_ordinal) + ":" +
        relation.descriptor_identity;
    sidecar << "    {\n"
            << "      \"backedge_instruction_ordinal\": "
            << backedge_ordinal << ",\n"
            << "      \"backedge_relation\": "
               "\"unconditional-self-loop-to-call-block\",\n"
            << "      \"call_instruction_ordinal\": " << call_ordinal
            << ",\n"
            << "      \"callee_function\": \""
            << escape(name(relation.callee)) << "\",\n"
            << "      \"callee_signature\": \"void()\",\n"
            << "      \"caller_function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"caller_noreturn\": true,\n"
            << "      \"caller_parameter_count\": "
            << relation.caller_parameter_count << ",\n"
            << "      \"caller_return_type\": \"void\",\n"
            << "      \"canonical_pair_instruction_count\": 2,\n"
            << "      \"descriptor_identity\": \""
            << relation.descriptor_identity << "\",\n"
            << "      \"direct_call\": true,\n"
            << "      \"entry_block_instruction_count\": 1,\n"
            << "      \"entry_branch_instruction_ordinal\": "
            << entry_branch_ordinal << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"kfunc_btf_id\": "
            << terminal_effect_kfunc_btf_id << ",\n"
            << "      \"kfunc_symbol\": "
               "\"bpf_ebpfos_kprog_terminal_effect\",\n"
            << "      \"loop_block_instruction_count\": 2,\n"
            << "      \"payload\": " << terminal_effect_kfunc_btf_id
            << ",\n"
            << "      \"payload_encoding\": \"terminal-kop-btf-id-v1\",\n"
            << "      \"relation_kind\": "
               "\"noreturn-void-direct-koperation-self-loop\",\n"
            << "      \"source_call_count\": 1,\n"
            << "      \"source_pair\": "
               "\"direct-koperation-call-plus-unconditional-self-loop\",\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\"\n"
            << "    }"
            << (index + 1 == terminal_effect_calls.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"terminal_sink_loops\": [\n";
  for (size_t index = 0; index < terminal_sink_loops.size(); ++index) {
    const TerminalSinkLoop &relation = terminal_sink_loops[index];
    const unsigned header_ordinal = instruction_ordinal(
        relation.function, relation.header_instruction);
    const unsigned backedge_ordinal = instruction_ordinal(
        relation.function, relation.backedge);
    const std::string identity =
        "llvm-terminal-sink-loop:" + name(relation.function) + ":" +
        std::to_string(header_ordinal) + "<-" +
        std::to_string(backedge_ordinal) + ":" +
        std::to_string(relation.loop_block_count) + ":" +
        std::to_string(relation.loop_instruction_count);
    sidecar << "    {\n"
            << "      \"backedge_instruction_ordinal\": "
            << backedge_ordinal << ",\n"
            << "      \"backedge_relation\": "
               "\"unconditional-to-terminal-sink-header\",\n"
            << "      \"backedge_successor_index\": 0,\n"
            << "      \"entry_edge_count\": "
            << relation.entry_edge_count << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"function_noreturn\": true,\n"
            << "      \"function_return_type\": \"void\",\n"
            << "      \"header_instruction_ordinal\": "
            << header_ordinal << ",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"kfunc_btf_id\": "
            << terminal_effect_kfunc_btf_id << ",\n"
            << "      \"kfunc_symbol\": "
               "\"bpf_ebpfos_kprog_terminal_effect\",\n"
            << "      \"loop_block_count\": "
            << relation.loop_block_count << ",\n"
            << "      \"loop_instruction_count\": "
            << relation.loop_instruction_count << ",\n"
            << "      \"loop_metadata\": \"llvm.loop\",\n"
            << "      \"loop_mustprogress\": false,\n"
            << "      \"native_continuation\": "
               "\"exact-unconditional-backedge\",\n"
            << "      \"nested_mustprogress_backedge_count\": "
            << relation.nested_mustprogress_backedge_count << ",\n"
            << "      \"payload\": "
            << terminal_effect_kfunc_btf_id << ",\n"
            << "      \"payload_encoding\": \"terminal-kop-btf-id-v1\",\n"
            << "      \"relation_kind\": "
               "\"noreturn-void-terminal-sink-backedge\",\n"
            << "      \"sink_exit_edge_count\": 0,\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\"\n"
            << "    }"
            << (index + 1 == terminal_sink_loops.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"read_consistency_retry_loops\": [\n";
  for (size_t index = 0; index < read_consistency_retry_loops.size();
       ++index) {
    const ReadConsistencyRetryLoop &relation =
        read_consistency_retry_loops[index];
    const unsigned header_ordinal = instruction_ordinal(
        relation.function, relation.header_instruction);
    const unsigned guard_load_ordinal = instruction_ordinal(
        relation.function, relation.guard_load);
    const unsigned guard_compare_ordinal = instruction_ordinal(
        relation.function, relation.guard_compare);
    const unsigned backedge_ordinal = instruction_ordinal(
        relation.function, relation.backedge);
    const std::string identity =
        "llvm-read-consistency-retry-loop:" + name(relation.function) +
        ":" + std::to_string(header_ordinal) + ":" +
        std::to_string(guard_load_ordinal) + ":" +
        std::to_string(guard_compare_ordinal) + ":" +
        std::to_string(backedge_ordinal) + ":" +
        std::to_string(relation.loop_block_count) + ":" +
        std::to_string(relation.loop_instruction_count);
    sidecar << "    {\n"
            << "      \"backedge_instruction_ordinal\": "
            << backedge_ordinal << ",\n"
            << "      \"backedge_relation\": "
               "\"volatile-nonzero-guard-to-loop-header\",\n"
            << "      \"backedge_successor_index\": "
            << relation.retry_successor_index << ",\n"
            << "      \"entry_edge_count\": "
            << relation.entry_edge_count << ",\n"
            << "      \"exit_edge_count\": "
            << relation.exit_edge_count << ",\n"
            << "      \"exit_successor_index\": "
            << relation.exit_successor_index << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"function_return_bits\": "
            << relation.function_return_bits << ",\n"
            << "      \"guard_compare_instruction_ordinal\": "
            << guard_compare_ordinal << ",\n"
            << "      \"guard_compare_predicate\": \""
            << (relation.retry_successor_index == 1 ? "eq-zero" : "ne-zero")
            << "\",\n"
            << "      \"guard_load_bits\": "
            << relation.guard_load_bits << ",\n"
            << "      \"guard_load_instruction_ordinal\": "
            << guard_load_ordinal << ",\n"
            << "      \"guard_load_ordering\": \"not-atomic\",\n"
            << "      \"guard_load_volatile\": true,\n"
            << "      \"header_instruction_ordinal\": "
            << header_ordinal << ",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"kfunc_btf_id\": "
            << terminal_effect_kfunc_btf_id << ",\n"
            << "      \"kfunc_symbol\": "
               "\"bpf_ebpfos_kprog_terminal_effect\",\n"
            << "      \"koperation_call_count\": "
            << relation.koperation_call_count << ",\n"
            << "      \"loop_block_count\": "
            << relation.loop_block_count << ",\n"
            << "      \"loop_instruction_count\": "
            << relation.loop_instruction_count << ",\n"
            << "      \"loop_metadata\": \""
            << (relation.loop_metadata_present ? "llvm.loop" : "absent")
            << "\",\n"
            << "      \"loop_mustprogress\": false,\n"
            << "      \"native_continuation\": "
               "\"conditional-retry-plus-exact-native-backedge\",\n"
            << "      \"non_koperation_call_count\": 0,\n"
            << "      \"non_stack_store_count\": 0,\n"
            << "      \"payload\": "
            << terminal_effect_kfunc_btf_id << ",\n"
            << "      \"payload_encoding\": \"terminal-kop-btf-id-v1\",\n"
            << "      \"relation_kind\": "
               "\"volatile-read-consistency-conditional-retry\",\n"
            << "      \"retry_effect\": "
               "\"pause-then-repeat-complete-snapshot\",\n"
            << "      \"stack_store_count\": "
            << relation.stack_store_count << ",\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\",\n"
            << "      \"volatile_load_count\": "
            << relation.volatile_load_count << "\n"
            << "    }"
            << (index + 1 == read_consistency_retry_loops.size()
                    ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"quiescent_retry_chunks\": [\n";
  for (size_t index = 0; index < quiescent_retry_chunks.size(); ++index) {
    const QuiescentRetryChunk &relation = quiescent_retry_chunks[index];
    const unsigned header_ordinal = instruction_ordinal(
        relation.function, relation.header_instruction);
    const unsigned source_condition_call_ordinal = instruction_ordinal(
        relation.function, relation.source_condition_call);
    const unsigned gate_ordinal = instruction_ordinal(
        relation.function, relation.retry_gate);
    const unsigned retry_acquire_call_ordinal = instruction_ordinal(
        relation.function, relation.retry_acquire_call);
    const unsigned retry_acquire_branch_ordinal = instruction_ordinal(
        relation.function, relation.retry_acquire_branch);
    const unsigned backedge_ordinal = instruction_ordinal(
        relation.function, relation.backedge);
    const std::string identity =
        "llvm-quiescent-retry-chunk:" + name(relation.function) + ":" +
        std::to_string(header_ordinal) + ":" +
        std::to_string(source_condition_call_ordinal) + ":" +
        std::to_string(gate_ordinal) + ":" +
        std::to_string(retry_acquire_call_ordinal) + ":" +
        std::to_string(retry_acquire_branch_ordinal) + ":" +
        std::to_string(backedge_ordinal) + ":" +
        std::to_string(relation.maximum_loop_retries);
    sidecar << "    {\n"
            << "      \"backedge_instruction_ordinal\": "
            << backedge_ordinal << ",\n"
            << "      \"exhaustion_effect\": "
               "\"existing-source-exit-before-retry-effects\",\n"
            << "      \"exit_successor_index\": "
            << relation.exit_successor_index << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"header_instruction_ordinal\": "
            << header_ordinal << ",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"latch_state_store_count\": "
            << relation.latch_state_store_count << ",\n"
            << "      \"loop_control_flow_branches\": "
            << relation.loop_control_flow_branches << ",\n"
            << "      \"loop_metadata\": \"llvm.loop.mustprogress\",\n"
            << "      \"maximum_loop_retries\": "
            << relation.maximum_loop_retries << ",\n"
            << "      \"relation_kind\": "
               "\"quiescent-source-retry-loop\",\n"
            << "      \"quiescent_exit_proof\": "
               "\"source-edge-avoids-retry-effect-region\",\n"
            << "      \"retry_acquire_branch_instruction_ordinal\": "
            << retry_acquire_branch_ordinal << ",\n"
            << "      \"retry_acquire_call_instruction_ordinal\": "
            << retry_acquire_call_ordinal << ",\n"
            << "      \"retry_acquire_failure_effect\": "
               "\"same-existing-source-exit\",\n"
            << "      \"retry_acquire_failure_successor_index\": "
            << relation.retry_acquire_failure_successor_index << ",\n"
            << "      \"retry_acquire_result_contract\": "
               "\"direct-integer-call-zero-success\",\n"
            << "      \"retry_acquire_success_effect\": "
               "\"state-stores-and-backedge-only\",\n"
            << "      \"retry_acquire_successor_index\": "
            << relation.retry_acquire_successor_index << ",\n"
            << "      \"retry_condition\": "
               "\"source-condition-and-remaining-budget\",\n"
            << "      \"retry_effect_block_count\": "
            << relation.retry_effect_block_count << ",\n"
            << "      \"retry_effect_call_count\": "
            << relation.retry_acquire_call_count << ",\n"
            << "      \"retry_effect_instruction_count\": "
            << relation.retry_effect_instruction_count << ",\n"
            << "      \"retry_effect_region\": "
               "\"retry-successor-to-latch-call-store-closure\",\n"
            << "      \"retry_gate_instruction_ordinal\": "
            << gate_ordinal << ",\n"
            << "      \"retry_jump_sequence_budget\": 4096,\n"
            << "      \"retry_successor_index\": "
            << relation.retry_successor_index << ",\n"
            << "      \"retry_state_store_count\": "
            << relation.retry_state_store_count << ",\n"
            << "      \"source_condition_call_instruction_ordinal\": "
            << source_condition_call_ordinal << ",\n"
            << "      \"source_condition_contract\": "
               "\"direct-i1-call-single-branch-use\",\n"
            << "      \"source_state_effect\": "
               "\"retained-for-later-retry\",\n"
            << "      \"transform\": "
               "\"llvm-loop-carried-ssa-quiescent-exit\"\n"
            << "    }"
            << (index + 1 == quiescent_retry_chunks.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"bounded_koperation_word_scan_loops\": [\n";
  for (size_t index = 0; index < bounded_koperation_word_scan_loops.size();
       ++index) {
    const BoundedKOperationWordScanLoop &relation =
        bounded_koperation_word_scan_loops[index];
    const unsigned word = instruction_ordinal(
        relation.function, relation.word_induction);
    const unsigned remaining = instruction_ordinal(
        relation.function, relation.remaining_induction);
    const unsigned offset = instruction_ordinal(
        relation.function, relation.offset_induction);
    const unsigned sentinel = instruction_ordinal(
        relation.function, relation.sentinel_compare);
    const unsigned decrement = instruction_ordinal(
        relation.function, relation.remaining_decrement);
    const unsigned increment = instruction_ordinal(
        relation.function, relation.offset_increment);
    const unsigned bound = instruction_ordinal(
        relation.function, relation.bound_compare);
    const unsigned call = instruction_ordinal(
        relation.function, relation.progress_call);
    const unsigned load = instruction_ordinal(
        relation.function, relation.progress_load);
    const unsigned backedge = instruction_ordinal(
        relation.function, relation.backedge);
    const std::string descriptor = generated_koperation_descriptor_identity(
        LLVMGetCalledValue(relation.progress_call));
    const std::string identity =
        "llvm-bounded-koperation-word-scan:" + name(relation.function) +
        ":boundarg=" + std::to_string(relation.bound_parameter_index) +
        ":descriptor=" + descriptor + ":" + std::to_string(word) + ":" +
        std::to_string(remaining) + ":" + std::to_string(offset) + ":" +
        std::to_string(sentinel) + ":" + std::to_string(decrement) + ":" +
        std::to_string(increment) + ":" + std::to_string(bound) + ":" +
        std::to_string(call) + ":" + std::to_string(load) + ":" +
        std::to_string(backedge);
    sidecar << "    {\n"
            << "      \"access_bytes\": 8,\n"
            << "      \"backedge_instruction_ordinal\": " << backedge
            << ",\n"
            << "      \"backedge_successor_index\": "
            << relation.backedge_successor_index << ",\n"
            << "      \"bound_compare_instruction_ordinal\": " << bound
            << ",\n"
            << "      \"bound_parameter_index\": "
            << relation.bound_parameter_index << ",\n"
            << "      \"countdown_decrement\": 8,\n"
            << "      \"countdown_decrement_instruction_ordinal\": "
            << decrement << ",\n"
            << "      \"countdown_phi_instruction_ordinal\": "
            << remaining << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \"" << escape(name(relation.function))
            << "\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"koperation_descriptor_identity\": \""
            << escape(descriptor) << "\",\n"
            << "      \"koperation_call_instruction_ordinal\": " << call
            << ",\n"
            << "      \"offset_increment\": 8,\n"
            << "      \"offset_increment_instruction_ordinal\": "
            << increment << ",\n"
            << "      \"offset_phi_instruction_ordinal\": " << offset
            << ",\n"
            << "      \"progress_load_instruction_ordinal\": " << load
            << ",\n"
            << "      \"relation_kind\": "
               "\"bounded-koperation-word-sentinel-scan\",\n"
            << "      \"sentinel_compare_instruction_ordinal\": "
            << sentinel << ",\n"
            << "      \"sentinel_value\": 0,\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\",\n"
            << "      \"word_phi_instruction_ordinal\": " << word << "\n"
            << "    }"
            << (index + 1 == bounded_koperation_word_scan_loops.size()
                    ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"bounded_byte_scan_loops\": [\n";
  for (size_t index = 0; index < bounded_byte_scan_loops.size(); ++index) {
    const BoundedByteScanLoop &relation = bounded_byte_scan_loops[index];
    const unsigned pointer_phi = instruction_ordinal(
        relation.function, relation.pointer_induction);
    const unsigned countdown_phi = instruction_ordinal(
        relation.function, relation.countdown_induction);
    const unsigned byte_load = instruction_ordinal(
        relation.function, relation.byte_load);
    const unsigned sentinel_compare = instruction_ordinal(
        relation.function, relation.sentinel_compare);
    const unsigned pointer_increment = instruction_ordinal(
        relation.function, relation.pointer_increment);
    const unsigned countdown_decrement = instruction_ordinal(
        relation.function, relation.countdown_decrement);
    const unsigned bound_compare = instruction_ordinal(
        relation.function, relation.bound_compare);
    const unsigned backedge = instruction_ordinal(
        relation.function, relation.backedge);
    const std::string identity =
        "llvm-bounded-byte-sentinel-scan:" + name(relation.function) +
        ":ptrarg=" + std::to_string(relation.pointer_parameter_index) +
        ":boundarg=" + std::to_string(relation.bound_parameter_index) +
        ":" + std::to_string(pointer_phi) + ":" +
        std::to_string(countdown_phi) + ":" + std::to_string(byte_load) +
        ":" + std::to_string(sentinel_compare) + ":" +
        std::to_string(pointer_increment) + ":" +
        std::to_string(countdown_decrement) + ":" +
        std::to_string(bound_compare) + ":" + std::to_string(backedge);
    sidecar << "    {\n"
            << "      \"access_bytes\": 1,\n"
            << "      \"backedge_instruction_ordinal\": " << backedge
            << ",\n"
            << "      \"backedge_successor_index\": "
            << relation.backedge_successor_index << ",\n"
            << "      \"bound_compare_instruction_ordinal\": "
            << bound_compare << ",\n"
            << "      \"bound_parameter_index\": "
            << relation.bound_parameter_index << ",\n"
            << "      \"byte_load_instruction_ordinal\": " << byte_load
            << ",\n"
            << "      \"countdown_decrement\": 1,\n"
            << "      \"countdown_decrement_instruction_ordinal\": "
            << countdown_decrement << ",\n"
            << "      \"countdown_phi_instruction_ordinal\": "
            << countdown_phi << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \"" << escape(name(relation.function))
            << "\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"loop_metadata\": \"llvm.loop.mustprogress\",\n"
            << "      \"pointer_increment\": 1,\n"
            << "      \"pointer_increment_instruction_ordinal\": "
            << pointer_increment << ",\n"
            << "      \"pointer_parameter_index\": "
            << relation.pointer_parameter_index << ",\n"
            << "      \"pointer_phi_instruction_ordinal\": " << pointer_phi
            << ",\n"
            << "      \"relation_kind\": "
               "\"bounded-byte-sentinel-countdown-loop\",\n"
            << "      \"return_semantics\": "
               "\"pointer-distance-from-entry\",\n"
            << "      \"sentinel_compare_instruction_ordinal\": "
            << sentinel_compare << ",\n"
            << "      \"sentinel_value\": 0,\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\"\n"
            << "    }"
            << (index + 1 == bounded_byte_scan_loops.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"constant_countdown_loops\": [\n";
  for (size_t index = 0; index < constant_countdown_loops.size(); ++index) {
    const ConstantCountdownLoop &relation = constant_countdown_loops[index];
    const unsigned induction_ordinal = instruction_ordinal(
        relation.function, relation.induction);
    const unsigned decrement_ordinal = instruction_ordinal(
        relation.function, relation.decrement);
    const unsigned call_ordinal = instruction_ordinal(
        relation.function, relation.body_call);
    const unsigned compare_ordinal = instruction_ordinal(
        relation.function, relation.exit_compare);
    const unsigned backedge_ordinal = instruction_ordinal(
        relation.function, relation.backedge);
    const std::string callee = name(LLVMGetCalledValue(relation.body_call));
    const std::string identity =
        "llvm-constant-countdown-call-loop:" + name(relation.function) +
        ":" + std::to_string(induction_ordinal) + ":" +
        std::to_string(relation.initial_value) + "-" +
        std::to_string(relation.decrement_value) + ":" +
        std::to_string(decrement_ordinal) + ":" +
        std::to_string(call_ordinal) + "->" + callee + "(" +
        std::to_string(relation.body_call_argument) + "):" +
        std::to_string(compare_ordinal) + ":" +
        std::to_string(backedge_ordinal);
    const unsigned enclosing_header_ordinal = relation.enclosing_header
        ? instruction_ordinal(
              relation.function,
              LLVMGetFirstInstruction(relation.enclosing_header))
        : 0;
    const unsigned enclosing_backedge_ordinal = relation.enclosing_backedge
        ? instruction_ordinal(relation.function,
                              relation.enclosing_backedge)
        : 0;
    const std::string enclosing_identity = relation.enclosing_cycle
        ? "llvm-enclosing-cycle:" + name(relation.function) + ":" +
              std::to_string(enclosing_header_ordinal) + ":" +
              std::to_string(enclosing_backedge_ordinal) + ":" +
              std::to_string(relation.enclosing_backedge_successor_index) +
              ":" + relation.enclosing_backedge_kind + ":blocks=" +
              std::to_string(relation.enclosing_loop_block_count) +
              ":entries=" +
              std::to_string(relation.enclosing_loop_entry_edge_count) +
              ":exits=" +
              std::to_string(relation.enclosing_loop_exit_edge_count)
        : "none";
    sidecar << "    {\n"
            << "      \"backedge_instruction_ordinal\": "
            << backedge_ordinal << ",\n"
            << "      \"backedge_predicate\": "
               "\"decrement-equals-zero-exits\",\n"
            << "      \"backedge_successor_index\": "
            << relation.backedge_successor_index << ",\n"
            << "      \"body_call_argument\": "
            << relation.body_call_argument << ",\n"
            << "      \"body_call_argument_bits\": 64,\n"
            << "      \"body_call_function\": \"" << escape(callee)
            << "\",\n"
            << "      \"body_call_inline_instruction_budget\": 32,\n"
            << "      \"body_call_inlined\": "
            << (relation.body_call_inlined ? "true" : "false") << ",\n"
            << "      \"body_call_instruction_ordinal\": "
            << call_ordinal << ",\n"
            << "      \"body_call_signature\": \"void(i64)\",\n"
            << "      \"body_call_source_instruction_count\": "
            << relation.body_call_source_instruction_count << ",\n"
            << "      \"caller_callee_call_count\": "
            << relation.caller_callee_call_count << ",\n"
            << "      \"countdown_decrement\": "
            << relation.decrement_value << ",\n"
            << "      \"countdown_decrement_instruction_ordinal\": "
            << decrement_ordinal << ",\n"
            << "      \"countdown_incoming_count\": 2,\n"
            << "      \"countdown_phi_instruction_ordinal\": "
            << induction_ordinal << ",\n"
            << "      \"exit_compare_instruction_ordinal\": "
            << compare_ordinal << ",\n"
            << "      \"enclosing_backedge_instruction_ordinal\": "
            << enclosing_backedge_ordinal << ",\n"
            << "      \"enclosing_backedge_kind\": \""
            << relation.enclosing_backedge_kind << "\",\n"
            << "      \"enclosing_backedge_successor_index\": "
            << relation.enclosing_backedge_successor_index << ",\n"
            << "      \"enclosing_cycle\": "
            << (relation.enclosing_cycle ? "true" : "false") << ",\n"
            << "      \"enclosing_header_instruction_ordinal\": "
            << enclosing_header_ordinal << ",\n"
            << "      \"enclosing_loop_block_count\": "
            << relation.enclosing_loop_block_count << ",\n"
            << "      \"enclosing_loop_entry_edge_count\": "
            << relation.enclosing_loop_entry_edge_count << ",\n"
            << "      \"enclosing_loop_exit_edge_count\": "
            << relation.enclosing_loop_exit_edge_count << ",\n"
            << "      \"enclosing_loop_metadata\": \""
            << (relation.enclosing_cycle ? "llvm.loop" : "none")
            << "\",\n"
            << "      \"enclosing_relation_identity\": \""
            << escape(enclosing_identity) << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"initial_value\": " << relation.initial_value
            << ",\n"
            << "      \"loop_instruction_count\": 5,\n"
            << "      \"loop_metadata\": \"llvm.loop.mustprogress\",\n"
            << "      \"relation_kind\": "
               "\"finite-constant-countdown-call-loop\",\n"
            << "      \"transform\": \""
            << (relation.body_call_inlined
                    ? "llvm-callsite-always-inline"
                    : "authentication-only-no-ir-rewrite")
            << "\"\n"
            << "    }"
            << (index + 1 == constant_countdown_loops.size() ? "\n"
                                                              : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"koperation_induction_loops\": [\n";
  for (size_t index = 0; index < koperation_induction_loops.size(); ++index) {
    const KOperationInductionLoop &relation =
        koperation_induction_loops[index];
    const unsigned induction_ordinal = instruction_ordinal(
        relation.function, relation.induction);
    const unsigned call_ordinal = instruction_ordinal(
        relation.function, relation.progress_call);
    const unsigned increment_ordinal = instruction_ordinal(
        relation.function, relation.progress_increment);
    const unsigned normalization_ordinal = instruction_ordinal(
        relation.function, relation.progress_normalization);
    const unsigned compare_ordinal = instruction_ordinal(
        relation.function, relation.bound_compare);
    const unsigned backedge_ordinal = instruction_ordinal(
        relation.function, relation.backedge);
    const std::string callee = name(LLVMGetCalledValue(
        relation.progress_call));
    const std::string identity =
        "llvm-bounded-koperation-induction-loop:" +
        name(relation.function) + ":" + std::to_string(induction_ordinal) +
        ":" + std::to_string(call_ordinal) + "->" + callee + ":" +
        std::to_string(increment_ordinal) + ":" +
        std::to_string(normalization_ordinal) + ":" +
        std::to_string(compare_ordinal) + ":" +
        std::to_string(backedge_ordinal) + ":" +
        relation.descriptor_identity + ":" +
        std::to_string(relation.initial_value) + "+" +
        std::to_string(relation.progress_increment_value) + "&" +
        std::to_string(relation.progress_normalization_mask) + "<=" +
        std::to_string(relation.inclusive_upper_bound);
    sidecar << "    {\n"
            << "      \"backedge_instruction_ordinal\": "
            << backedge_ordinal << ",\n"
            << "      \"backedge_predicate\": "
               "\"unsigned-greater-than-bound-exits\",\n"
            << "      \"backedge_successor_index\": "
            << relation.backedge_successor_index << ",\n"
            << "      \"bound_compare_instruction_ordinal\": "
            << compare_ordinal << ",\n"
            << "      \"callee_function\": \"" << escape(callee)
            << "\",\n"
            << "      \"callee_signature\": \"i64(i64)\",\n"
            << "      \"descriptor_identity\": \""
            << escape(relation.descriptor_identity) << "\",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"inclusive_upper_bound\": "
            << relation.inclusive_upper_bound << ",\n"
            << "      \"induction_incoming_count\": 2,\n"
            << "      \"induction_phi_instruction_ordinal\": "
            << induction_ordinal << ",\n"
            << "      \"initial_value\": " << relation.initial_value
            << ",\n"
            << "      \"loop_metadata\": \"llvm.loop.mustprogress\",\n"
            << "      \"progress_call_argument_relation\": "
               "\"ssa-depends-on-loop-induction\",\n"
            << "      \"progress_call_instruction_ordinal\": "
            << call_ordinal << ",\n"
            << "      \"progress_increment\": "
            << relation.progress_increment_value << ",\n"
            << "      \"progress_increment_instruction_ordinal\": "
            << increment_ordinal << ",\n"
            << "      \"progress_normalization_instruction_ordinal\": "
            << normalization_ordinal << ",\n"
            << "      \"progress_normalization_mask\": "
            << relation.progress_normalization_mask << ",\n"
            << "      \"relation_kind\": "
               "\"bounded-u32-koperation-induction-loop\",\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\"\n"
            << "    }"
            << (index + 1 == koperation_induction_loops.size() ? "\n"
                                                               : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"masked_pointer_indices\": [\n";
  for (size_t index = 0; index < masked_pointer_indices.size(); ++index) {
    const MaskedPointerIndex &relation = masked_pointer_indices[index];
    const unsigned count_ordinal = instruction_ordinal(
        relation.function, relation.count_load);
    const unsigned shift_ordinal = instruction_ordinal(
        relation.function, relation.mask_shift);
    const unsigned invert_ordinal = instruction_ordinal(
        relation.function, relation.mask_invert);
    const unsigned masked_ordinal = instruction_ordinal(
        relation.function, relation.masked_index);
    const unsigned base_ordinal = instruction_ordinal(
        relation.function, relation.base_load);
    const unsigned gep_ordinal = instruction_ordinal(
        relation.function, relation.indexed_pointer);
    const std::string identity =
        "llvm-masked-pointer-index:" + name(relation.function) + ":arg" +
        std::to_string(relation.root_parameter_index) + ":" +
        std::to_string(count_ordinal) + "@" +
        std::to_string(relation.count_field_offset_bytes) + ":" +
        std::to_string(base_ordinal) + "@" +
        std::to_string(relation.base_pointer_field_offset_bytes) + ":" +
        std::to_string(shift_ordinal) + ":" +
        std::to_string(invert_ordinal) + ":" +
        std::to_string(masked_ordinal) + ":" +
        std::to_string(gep_ordinal) + ":" +
        std::to_string(relation.element_bytes);
    sidecar << "    {\n"
            << "      \"base_pointer_field_offset_bytes\": "
            << relation.base_pointer_field_offset_bytes << ",\n"
            << "      \"base_pointer_load_instruction_ordinal\": "
            << base_ordinal << ",\n"
            << "      \"count_bits\": 32,\n"
            << "      \"count_field_offset_bytes\": "
            << relation.count_field_offset_bytes << ",\n"
            << "      \"count_load_instruction_ordinal\": "
            << count_ordinal << ",\n"
            << "      \"element_bytes\": " << relation.element_bytes
            << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"gep_instruction_ordinal\": " << gep_ordinal
            << ",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"mask_expression\": "
               "\"dynamic-index-and-not-all-ones-shift-count\",\n"
            << "      \"mask_invert_instruction_ordinal\": "
            << invert_ordinal << ",\n"
            << "      \"mask_shift_instruction_ordinal\": "
            << shift_ordinal << ",\n"
            << "      \"masked_index_instruction_ordinal\": "
            << masked_ordinal << ",\n"
            << "      \"relation_kind\": "
               "\"same-object-power-of-two-masked-pointer-index\",\n"
            << "      \"root_parameter_index\": "
            << relation.root_parameter_index << ",\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\"\n"
            << "    }"
            << (index + 1 == masked_pointer_indices.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"pointer_traversal_loops\": [\n";
  for (size_t index = 0; index < pointer_traversal_loops.size(); ++index) {
    const PointerTraversalLoop &relation = pointer_traversal_loops[index];
    const unsigned induction_ordinal = instruction_ordinal(
        relation.function, relation.induction);
    const bool call_progress = relation.progress_call != nullptr;
    const unsigned progress_address_ordinal = call_progress ? 0 :
        instruction_ordinal(relation.function, relation.progress_address);
    const unsigned progress_ordinal = instruction_ordinal(
        relation.function, call_progress ? relation.progress_call :
                                           relation.progress_load);
    const unsigned backedge_ordinal = instruction_ordinal(
        relation.function, relation.backedge);
    const std::string identity = call_progress
        ? "llvm-pointer-traversal-loop:" + name(relation.function) + ":" +
              std::to_string(induction_ordinal) + ":call:" +
              std::to_string(progress_ordinal) + "->" +
              name(relation.progress_callee) + ":arg" +
              std::to_string(relation.progress_state_argument_index) +
              "=caller-arg" +
              std::to_string(relation.caller_state_parameter_index) + ":" +
              std::to_string(backedge_ordinal)
        : "llvm-pointer-traversal-loop:" + name(relation.function) + ":" +
              std::to_string(induction_ordinal) + ":" +
              std::to_string(progress_address_ordinal) + ":" +
              std::to_string(progress_ordinal) + ":" +
              std::to_string(backedge_ordinal) + ":" +
              std::to_string(relation.progress_load_offset_bytes) + "+" +
              std::to_string(relation.progress_access_bytes) + "/" +
              std::to_string(relation.progress_object_span_bytes);
    const bool direct_progress_address =
        relation.progress_address == relation.induction;
    sidecar << "    {\n"
            << "      \"backedge_instruction_ordinal\": "
            << backedge_ordinal << ",\n"
            << "      \"backedge_successor_index\": "
            << relation.backedge_successor_index << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"induction_incoming_count\": 2,\n"
            << "      \"induction_phi_instruction_ordinal\": "
            << induction_ordinal << ",\n"
            << "      \"loop_metadata\": \"llvm.loop.mustprogress\",\n"
            << "      \"progress_kind\": "
            << (call_progress ? "\"state-mutating-arena-pointer-call\",\n"
                              : "\"pointer-load\",\n");
    if (call_progress) {
      sidecar << "      \"caller_state_parameter_index\": "
              << relation.caller_state_parameter_index << ",\n"
              << "      \"progress_call_instruction_ordinal\": "
              << progress_ordinal << ",\n"
              << "      \"progress_callee_arena_owned_return\": true,\n"
              << "      \"progress_callee_function\": \""
              << escape(name(relation.progress_callee)) << "\",\n"
              << "      \"progress_callee_writes_state_argument\": true,\n"
              << "      \"progress_state_argument_index\": "
              << relation.progress_state_argument_index << ",\n"
              << "      \"relation_kind\": "
                 "\"state-mutating-call-result-pointer-induction-loop\",\n";
    } else {
      sidecar
            << "      \"progress_access_bytes\": "
            << relation.progress_access_bytes << ",\n"
            << "      \"progress_address_instruction_ordinal\": "
            << progress_address_ordinal << ",\n"
            << "      \"progress_load_instruction_ordinal\": "
            << progress_ordinal << ",\n"
            << "      \"progress_load_offset_bytes\": "
            << relation.progress_load_offset_bytes << ",\n"
            << "      \"progress_load_source\": "
            << (direct_progress_address
                    ? "\"loop-carried-pointer-phi\",\n"
                    : "\"loop-carried-pointer-constant-gep\",\n")
            << "      \"progress_load_volatile\": "
            << (LLVMGetVolatile(relation.progress_load) ? "true" : "false")
            << ",\n"
            << "      \"progress_object_span_bytes\": "
            << relation.progress_object_span_bytes << ",\n"
            << "      \"relation_kind\": "
            << (direct_progress_address
                    ? "\"volatile-pointer-induction-loop\",\n"
                    : "\"bounded-field-pointer-induction-loop\",\n");
    }
    sidecar << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\"\n"
            << "    }"
            << (index + 1 == pointer_traversal_loops.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"scalar_pointer_offsets\": [\n";
  for (size_t index = 0; index < scalar_pointer_offsets.size(); ++index) {
    const ScalarPointerOffset &relation = scalar_pointer_offsets[index];
    const unsigned load_ordinal = instruction_ordinal(
        relation.function, relation.load);
    const unsigned add_ordinal = instruction_ordinal(
        relation.function, relation.address_add);
    const unsigned cast_ordinal = instruction_ordinal(
        relation.function, relation.pointer_cast);
    const std::string identity =
        "llvm-loaded-scalar-pointer-offset:" + name(relation.function) +
        ":" + std::to_string(load_ordinal) + ":" +
        std::to_string(add_ordinal) + ":" +
        std::to_string(cast_ordinal) + ":" +
        name(relation.scalar_source_global) + "->" +
        name(relation.pointer_base_global);
    sidecar << "    {\n"
            << "      \"address_add_instruction_ordinal\": "
            << add_ordinal << ",\n"
            << "      \"fail_closed_on_ambiguity\": true,\n"
            << "      \"function\": \""
            << escape(name(relation.function)) << "\",\n"
            << "      \"identity\": \"" << escape(identity) << "\",\n"
            << "      \"load_instruction_ordinal\": "
            << load_ordinal << ",\n"
            << "      \"load_ordering\": \"not-atomic\",\n"
            << "      \"load_use_count\": 1,\n"
            << "      \"load_volatile\": false,\n"
            << "      \"pointer_base_global\": \""
            << escape(name(relation.pointer_base_global)) << "\",\n"
            << "      \"pointer_cast_instruction_ordinal\": "
            << cast_ordinal << ",\n"
            << "      \"pointer_operand_index\": "
            << relation.pointer_operand_index << ",\n"
            << "      \"projection_value\": 0,\n"
            << "      \"relation_kind\": "
               "\"loaded-scalar-pointer-offset\",\n"
            << "      \"scalar_bits\": 64,\n"
            << "      \"scalar_source_global\": \""
            << escape(name(relation.scalar_source_global)) << "\",\n"
            << "      \"transform\": "
               "\"authentication-only-no-ir-rewrite\"\n"
            << "    }"
            << (index + 1 == scalar_pointer_offsets.size() ? "\n" : ",\n");
  }
  sidecar << "  ],\n"
          << "  \"module\": \"" << escape(module_name) << "\",\n"
          << "  \"mutable_propagations\": [\n"
          << "    {\n"
          << "      \"arena_root_binding_count\": 1,\n"
          << "      \"arena_root_symbol\": \""
          << escape(object_propagation.relocation_symbol) << "\",\n"
          << "      \"consumer_functions\": "
          << json_string_array(object_propagation.consumer_functions)
          << ",\n"
          << "      \"consumer_inline_call_count\": "
          << object_propagation.consumer_inline_call_count << ",\n"
          << "      \"consumer_inline_function\": \""
          << escape(object_propagation.consumer_inline_function) << "\",\n"
          << "      \"consumer_inline_transform\": "
             "\"llvm-callsite-always-inline\",\n"
          << "      \"call_depth_effect\": "
             "\"remove-one-propagation-consumer-frame\",\n"
          << "      \"fail_closed_on_ambiguity\": true,\n"
          << "      \"function\": \""
          << escape(name(object_propagation.function)) << "\",\n"
          << "      \"identity\": \""
          << escape(object_propagation_identity) << "\",\n"
          << "      \"invalid_pointer_effect\": "
             "\"skip-source-function\",\n"
          << "      \"load_instruction_ordinal\": "
          << object_propagation_ordinal << ",\n"
          << "      \"loop_progress_call_count\": "
          << object_propagation.loop_progress_call_count << ",\n"
          << "      \"loop_progress_functions\": "
          << json_string_array(object_propagation.loop_progress_functions)
          << ",\n"
          << "      \"loop_progress_transform\": "
             "\"llvm-always-inline-state-transition\",\n"
          << "      \"loop_control_flow_branches\": "
          << object_propagation.loop_control_flow_branches << ",\n"
          << "      \"loop_retry_bound\": "
             "\"source-state-transition-and-upstream-jump-sequence-budget\",\n"
          << "      \"loop_retry_bound_transform\": "
             "\"llvm-loop-carried-ssa\",\n"
          << "      \"loop_retry_exhaustion\": "
             "\"return-with-successor-owned-object-retained\",\n"
          << "      \"maximum_loop_retries\": "
          << object_propagation.maximum_loop_retries << ",\n"
          << "      \"mutability\": \"successor-owned-writable-arena\",\n"
          << "      \"object_type\": \""
          << escape(object_propagation.object_type_name) << "\",\n"
          << "      \"ownership_proof\": "
             "\"source-member-load-with-successor-arena-bound\",\n"
          << "      \"relation_kind\": "
             "\"source-mutable-object-propagation\",\n"
          << "      \"relocation_symbol\": \""
          << escape(object_propagation.relocation_symbol) << "\",\n"
          << "      \"representation\": "
             "\"source-loaded-mutable-object\",\n"
          << "      \"runtime_arena_bytes\": " << runtime_bytes << ",\n"
          << "      \"runtime_virtual_base\": " << runtime_virtual_base
          << ",\n"
          << "      \"retry_jump_sequence_budget\": "
          << mutable_retry_jump_sequence_budget << ",\n"
          << "      \"source_object_type\": \""
          << escape(object_propagation.source_object_type_name) << "\",\n"
          << "      \"verifier_object_span\": "
          << object_propagation.object_span << ",\n"
          << "      \"write_effect\": "
             "\"source-function-preserved-on-valid-object\"\n"
          << "    }\n"
          << "  ],\n"
          << "  \"progress_induction\": {\n"
          << "    \"arena_root_binding_count\": "
          << control_relation.lowered_instance_count << ",\n"
          << "    \"arena_root_symbol\": \""
          << progress_arena_root_symbol << "\",\n"
          << "    \"allocator_cache_global\": \""
          << escape(progress_cache_relation->allocator_cache_global)
          << "\",\n"
          << "    \"control_flow_identity\": \""
          << escape(control_flow_identity) << "\",\n"
          << "    \"fail_closed_on_ambiguity\": true,\n"
          << "    \"function\": \""
          << escape(name(progress_control.function)) << "\",\n"
          << "    \"identity\": \""
          << escape(progress_induction_identity) << "\",\n"
          << "    \"load_instruction_ordinal\": "
          << progress_induction_ordinal << ",\n"
          << "    \"maximum_progress_iterations\": "
          << maximum_progress_iterations << ",\n"
          << "    \"lowered_instance_count\": "
          << control_relation.lowered_instance_count << ",\n"
          << "    \"mutability\": \"successor-owned-writable-arena\",\n"
          << "    \"object_type\": \""
          << escape(progress_control.object_type_name) << "\",\n"
          << "    \"ownership_proof\": "
             "\"source-member-load-with-successor-arena-bound\",\n"
          << "    \"pointer_control\": "
             "\"progress-pointer-source-condition-and-arena-bound\",\n"
          << "    \"progress_control_flow_branches\": "
          << progress_control_flow_branches << ",\n"
          << "    \"progress_bound\": "
             "\"successor-cache-and-upstream-jump-sequence-budget\",\n"
          << "    \"progress_bound_transform\": "
             "\"llvm-loop-carried-ssa\",\n"
          << "    \"progress_jump_sequence_budget\": "
          << progress_jump_sequence_budget << ",\n"
          << "    \"relation_kind\": \"returned-progress-induction\",\n"
          << "    \"relocation_symbol\": \""
          << progress_arena_root_symbol << "\",\n"
          << "    \"representation\": \"source-loaded-mutable-object\",\n"
          << "    \"root_comparison\": \"eq-current-object\",\n"
          << "    \"runtime_arena_bytes\": " << runtime_bytes << ",\n"
          << "    \"runtime_virtual_base\": " << runtime_virtual_base
          << ",\n"
          << "    \"termination_transform\": "
             "\"llvm-visible-source-condition-pointer-and-ssa-arena-bound\",\n"
          << "    \"verifier_object_span\": "
          << progress_control.object_span << "\n"
          << "  },\n"
          << "  \"pointer_links\": [\n"
          << "    {\n"
          << "      \"arena_root_binding_count\": "
          << pointer_link.lowered_instance_count << ",\n"
          << "      \"arena_root_symbol\": \""
          << escape(pointer_link.relocation_symbol) << "\",\n"
          << "      \"call_instruction_ordinal\": "
          << pointer_link_call_ordinal << ",\n"
          << "      \"control_flow_identity\": \""
          << escape(control_flow_identity) << "\",\n"
          << "      \"fail_closed_on_ambiguity\": true,\n"
          << "      \"function\": \""
          << escape(name(pointer_link.function)) << "\",\n"
          << "      \"identity\": \""
          << escape(pointer_link_identity) << "\",\n"
          << "      \"invalid_pointer_effect\": \"skip-source-effect\",\n"
          << "      \"load_instruction_ordinal\": "
          << pointer_link_ordinal << ",\n"
          << "      \"lowered_instance_count\": "
          << pointer_link.lowered_instance_count << ",\n"
          << "      \"mutability\": \"successor-owned-writable-arena\",\n"
          << "      \"object_type\": \""
          << escape(pointer_link.object_type_name) << "\",\n"
          << "      \"ownership_proof\": "
             "\"source-member-load-with-successor-arena-bound\",\n"
          << "      \"relation_kind\": \"source-mutable-object-link\",\n"
          << "      \"relocation_symbol\": \""
          << escape(pointer_link.relocation_symbol) << "\",\n"
          << "      \"representation\": \"source-loaded-mutable-object\",\n"
          << "      \"runtime_arena_bytes\": " << runtime_bytes << ",\n"
          << "      \"runtime_virtual_base\": " << runtime_virtual_base
          << ",\n"
          << "      \"source_object_type\": \""
          << escape(pointer_link.source_object_type_name) << "\",\n"
          << "      \"verifier_object_span\": "
          << pointer_link.object_span << ",\n"
          << "      \"write_effect\": "
             "\"source-call-preserved-on-valid-object\"\n"
          << "    }\n"
          << "  ],\n"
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
            << "      \"chain_bound\": "
               "\"successor-cache-and-upstream-jump-sequence-budget\",\n"
            << "      \"chain_bound_transform\": "
               "\"llvm-loop-carried-ssa\",\n"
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
            << (relation.mutable_arena ? 0 : 2 * relation.lowered_instance_count) << ",\n"
            << "      \"kfunc_symbol\": ";
    if (relation.mutable_arena)
      sidecar << "null,\n";
    else
      sidecar << "\"bpf_rdonly_cast\",\n";
    sidecar
            << "      \"maximum_chain_iterations\": "
            << maximum_chain_iterations << ",\n"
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
            << "      \"progress_callers\": "
            << json_string_array(relation.progress_callers) << ",\n"
            << "      \"terminating_condition_function\": \""
            << escape(name(relation.terminating_condition_function))
            << "\",\n"
            << "      \"terminating_condition_call_count\": "
            << relation.terminating_condition_call_count << ",\n"
            << "      \"terminating_condition_progress_edge_count\": "
            << relation.terminating_condition_progress_edge_count << ",\n"
            << "      \"terminating_condition_argument\": "
               "\"progress-result\",\n"
            << "      \"terminating_condition_transform\": "
               "\"llvm-always-inline\",\n"
            << "      \"progress_inline_caller\": \""
            << escape(relation.progress_inline_caller) << "\",\n"
            << "      \"progress_function_call_count\": "
            << relation.progress_function_call_count << ",\n"
            << "      \"progress_function_transform\": "
               "\"llvm-callsite-always-inline\",\n"
            << "      \"lowered_instance_count\": "
            << relation.lowered_instance_count << ",\n"
            << "      \"arena_root_binding_count\": "
            << (relation.mutable_arena ? 2 * relation.lowered_instance_count
                                       : 0)
            << ",\n"
            << "      \"control_flow_identity\": \""
            << escape(control_flow_identity)
            << "\",\n"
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
