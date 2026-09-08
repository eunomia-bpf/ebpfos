#define main original_pass_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
int main(int argc, char **argv) {
  if (argc != 3) return 1;
  LLVMContextRef context = LLVMContextCreate();
  LLVMMemoryBufferRef buffer = nullptr; LLVMModuleRef module = nullptr; char *error = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &buffer, &error) ||
      LLVMParseIRInContext(context, buffer, &module, &error)) return 2;
  unsigned count = inline_source_allocator_forwarders(context, module);
  if (LLVMPrintModuleToFile(module, argv[2], &error)) return 3;
  std::cout << count << '\n';
}
