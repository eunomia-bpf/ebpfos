"""A bounded array load or store must not rewrite unrelated GEP semantics."""

from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / "tools/component-gen/ebpfos_pointer_provenance_pass.cpp"

IR = """%struct.batch = type { i32, [8 x ptr] }
%struct.notail = type { [8 x ptr], i32 }

@actions = internal constant [8 x ptr] zeroinitializer
@short = internal constant [3 x i64] zeroinitializer

define ptr @direct_global_load(i32 %state) {
entry:
  %index = zext i32 %state to i64
  %slot = getelementptr [8 x ptr], ptr @actions, i64 0, i64 %index
  %value = load ptr, ptr %slot
  ret ptr %value
}

define ptr @one_past_pointer(i64 %index) {
entry:
  %slot = getelementptr inbounds [8 x ptr], ptr @actions, i64 0, i64 %index
  ret ptr %slot
}

define i64 @other_allocation(ptr %base, i64 %index) {
entry:
  %slot = getelementptr inbounds [8 x i64], ptr %base, i64 0, i64 %index
  %value = load i64, ptr %slot
  ret i64 %value
}

define i64 @non_power_of_two(i64 %index) {
entry:
  %slot = getelementptr [3 x i64], ptr @short, i64 0, i64 %index
  %value = load i64, ptr %slot
  ret i64 %value
}

define ptr @tail_field_load(ptr %base, i64 %index) {
entry:
  %slot = getelementptr %struct.batch, ptr %base, i64 0, i32 1, i64 %index
  %value = load ptr, ptr %slot
  ret ptr %value
}

define void @tail_field_store(ptr %base, i64 %index, ptr %value) {
entry:
  %slot = getelementptr %struct.batch, ptr %base, i64 0, i32 1, i64 %index
  store ptr %value, ptr %slot
  ret void
}

define void @non_tail_field_store(ptr %base, i64 %index, ptr %value) {
entry:
  %slot = getelementptr %struct.notail, ptr %base, i64 0, i32 0, i64 %index
  store ptr %value, ptr %slot
  ret void
}

define ptr @constant_index(ptr %base) {
entry:
  %slot = getelementptr [8 x ptr], ptr %base, i64 0, i64 3
  %value = load ptr, ptr %slot
  ret ptr %value
}
"""


class FixedGlobalArrayBounds(unittest.TestCase):
    def test_direct_access_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            driver = path / "driver.cpp"
            source = path / "input.ll"
            output = path / "output.ll"
            binary = path / "driver"
            driver.write_text("""
#define main existing_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
int main(int argc, char **argv) {
  LLVMContextRef context = LLVMContextCreate();
  LLVMMemoryBufferRef buffer = nullptr;
  LLVMModuleRef module = nullptr;
  char *error = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &buffer, &error))
    return 2;
  if (LLVMParseIRInContext(context, buffer, &module, &error)) {
    std::cerr << (error ? error : "parse failed") << "\\n";
    return 3;
  }
  std::cout << bound_fixed_extent_array_indexes(context, module) << "\\n";
  return LLVMPrintModuleToFile(module, argv[2], &error);
}
""")
            source.write_text(IR)
            flags = subprocess.check_output(
                ["llvm-config", "--cxxflags", "--ldflags"], text=True).split()
            subprocess.run(
                ["clang++-18", "-std=c++17", "-I", str(PASS.parent),
                 str(driver), *flags, "-l:libLLVM.so.18.1", "-O1",
                 "-o", str(binary)],
                check=True,
            )
            run = subprocess.run(
                [str(binary), str(source), str(output)],
                capture_output=True, text=True,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(run.stdout.strip(), "4")
            transformed = output.read_text()
            # The mask is arithmetic on the index, never on the pointer.
            self.assertIn("%ebpfos.extent.index = and i64 %index, 7", transformed)
            self.assertIn("ptr @actions, i64 0, i64 %ebpfos.extent.index",
                          transformed)
            self.assertIn("ptr %base, i64 0, i64 %ebpfos.extent.index",
                          transformed)
            # A pointer used for anything but a direct load or store keeps its
            # original, unchecked index.
            self.assertIn("ptr @actions, i64 0, i64 %index", transformed)
            # A non-power-of-two extent, a constant index, and a non-tail
            # struct field all carry their own bound.
            self.assertIn("ptr @short, i64 0, i64 %index", transformed)
            self.assertIn("ptr %base, i64 0, i64 3", transformed)
            self.assertIn("%struct.notail, ptr %base, i64 0, i32 0, i64 %index",
                          transformed)


if __name__ == "__main__":
    unittest.main()
