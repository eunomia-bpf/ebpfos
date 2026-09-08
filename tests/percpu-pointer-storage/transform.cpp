#define main original_pass_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
int main(int argc, char **argv) {
  LLVMContextRef c = LLVMContextCreate();
  LLVMMemoryBufferRef b = nullptr; LLVMModuleRef m = nullptr; char *error = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &b, &error) ||
      LLVMParseIRInContext(c, b, &m, &error)) return 2;
  auto roots = lower_percpu_pointer_accesses(c, m);
  if (argc == 4) {
    if (std::string(argv[3]) == "stack-copy") lower_exact_stack_local_copies(c, m);
    else lower_exact_aligned_copies(c, m);
  }
  if (LLVMPrintModuleToFile(m, argv[2], &error)) return 3;
  std::cout << "{";
  emit_percpu_pointer_roots(std::cout, roots, 0x100000, 65536);
  std::cout << "\"test\":true}";
}
