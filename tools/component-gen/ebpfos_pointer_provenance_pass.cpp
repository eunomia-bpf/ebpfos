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
using LLVMContextRef = LLVMOpaqueContext *;
using LLVMMemoryBufferRef = LLVMOpaqueMemoryBuffer *;
using LLVMModuleRef = LLVMOpaqueModule *;
using LLVMValueRef = LLVMOpaqueValue *;
using LLVMBasicBlockRef = LLVMOpaqueBasicBlock *;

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
LLVMValueRef LLVMGetFirstParam(LLVMValueRef);
LLVMValueRef LLVMGetNextParam(LLVMValueRef);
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

} // namespace

int main(int argc, char **argv) {
  if (argc != 5)
    fail("usage: provenance-pass INPUT FUNCTION DISPLACEMENT OUTPUT");
  const std::string input = argv[1];
  const std::string function_name = argv[2];
  const int64_t displacement = parse_displacement(argv[3]);
  const std::string output = argv[4];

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
  std::string origin_kind = "instruction";
  int64_t argument_index = -1;
  if (LLVMIsAArgument(origin)) {
    origin_kind = "argument";
    int64_t index = 0;
    for (LLVMValueRef parameter = LLVMGetFirstParam(selected_function);
         parameter; parameter = LLVMGetNextParam(parameter), ++index) {
      if (parameter == origin) {
        argument_index = index;
        break;
      }
    }
  } else if (LLVMIsAGlobalValue(origin)) {
    origin_kind = "global";
  } else if (LLVMIsALoadInst(origin)) {
    origin_kind = "load";
  }

  size_t module_size = 0;
  const char *module_data = LLVMGetModuleIdentifier(module, &module_size);
  const std::string module_name(module_data ? module_data : "", module_size);
  const unsigned line = LLVMGetDebugLocLine(selected);
  const unsigned column = LLVMGetDebugLocColumn(selected);
  const std::string identity = "llvm-gep:" + function_name + ":" +
                               std::to_string(selected_ordinal) + ":" +
                               std::to_string(displacement);

  std::ofstream sidecar(output, std::ios::binary | std::ios::trunc);
  if (!sidecar)
    fail("cannot write provenance sidecar");
  sidecar << "{\n"
          << "  \"artifact_kind\": \"ebpfos-llvm-pointer-provenance-v1\",\n"
          << "  \"module\": \"" << escape(module_name) << "\",\n"
          << "  \"records\": [\n"
          << "    {\n"
          << "      \"canonical_access_offset\": " << displacement << ",\n"
          << "      \"debug_column\": " << column << ",\n"
          << "      \"debug_line\": " << line << ",\n"
          << "      \"function\": \"" << escape(function_name) << "\",\n"
          << "      \"identity\": \"" << escape(identity) << "\",\n"
          << "      \"instruction_ordinal\": " << selected_ordinal << ",\n"
          << "      \"origin_argument\": " << argument_index << ",\n"
          << "      \"origin_kind\": \"" << origin_kind << "\",\n"
          << "      \"projection_offset\": " << -displacement << "\n"
          << "    }\n"
          << "  ]\n"
          << "}\n";
  sidecar.close();

  LLVMDisposeModule(module);
  LLVMContextDispose(context);
  return 0;
}
