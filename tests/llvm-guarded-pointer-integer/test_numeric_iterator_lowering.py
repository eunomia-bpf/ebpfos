"""Authenticated countdown loops use upstream iterators without moving state."""
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / "tools/component-gen/ebpfos_pointer_provenance_pass.cpp"


class NumericIteratorLoweringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        driver = cls.root / "driver.cpp"
        driver.write_text(r'''
#define main existing_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
int main(int argc, char **argv) {
  LLVMContextRef context = LLVMContextCreate();
  LLVMMemoryBufferRef buffer = nullptr;
  LLVMModuleRef module = nullptr;
  char *error = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &buffer, &error) ||
      LLVMParseIRInContext(context, buffer, &module, &error)) return 2;
  auto records = lower_numeric_iterator_countdowns(context, module);
  if (LLVMVerifyModule(module, 2, &error)) {
    std::cerr << (error ? error : "verify") << "\n";
    return 3;
  }
  if (LLVMPrintModuleToFile(module, argv[2], &error)) return 4;
  std::cout << records.size() << "\n";
  return 0;
}
''')
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags"], text=True).split()
        cls.driver = cls.root / "driver"
        subprocess.run([
            "clang++-18", "-std=c++17", "-I", str(PASS.parent),
            str(driver), *flags, "-l:libLLVM.so.18.1", "-O1", "-o",
            str(cls.driver),
        ], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def lower(self, body):
        source = self.root / "source.ll"
        output = self.root / "output.ll"
        source.write_text(body)
        done = subprocess.run([str(self.driver), str(source), str(output)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return int(done.stdout), output.read_text()

    def test_countdown_keeps_effects_and_uses_iterator_protocol(self):
        count, output = self.lower(r'''
define i32 @work(i32 %count, ptr %object) {
entry:
  %positive = icmp sgt i32 %count, 0
  br i1 %positive, label %preheader, label %exit
preheader:
  %wide = zext i32 %count to i64
  br label %header
header:
  %remaining = phi i64 [ %wide, %preheader ], [ %next, %latch ]
  %next = add i64 %remaining, -1
  store volatile i32 7, ptr %object
  br label %latch
latch:
  %more = icmp sgt i64 %remaining, 1
  br i1 %more, label %header, label %exit, !llvm.loop !0
exit:
  ret i32 0
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
''')
        self.assertEqual(count, 1)
        self.assertIn("call i32 @bpf_iter_num_new", output)
        self.assertIn("call ptr @bpf_iter_num_next", output)
        self.assertIn("call void @bpf_iter_num_destroy", output)
        self.assertIn("store volatile i32 7, ptr %object", output)
        self.assertIn("ebpfos.numeric.source_and_iterator", output)

    def test_false_successor_backedge_stops_when_iterator_exhausts(self):
        count, output = self.lower(r'''
define i32 @work(i32 %count, ptr %object) {
entry:
  %positive = icmp sgt i32 %count, 0
  br i1 %positive, label %preheader, label %exit
preheader:
  %wide = zext i32 %count to i64
  br label %header
header:
  %remaining = phi i64 [ %wide, %preheader ], [ %next, %latch ]
  %next = add i64 %remaining, -1
  store volatile i32 7, ptr %object
  br label %latch
latch:
  %done = icmp eq i64 %remaining, 1
  br i1 %done, label %exit, label %header, !llvm.loop !0
exit:
  ret i32 0
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
''')
        self.assertEqual(count, 1)
        self.assertIn("ebpfos.numeric.exhausted", output)
        self.assertIn("ebpfos.numeric.source_or_exhausted", output)
        self.assertIn("br i1 %ebpfos.numeric.source_or_exhausted", output)
        self.assertNotIn("ebpfos.numeric.source_and_iterator", output)

    def test_nonunit_progress_is_not_lowered(self):
        count, output = self.lower(r'''
define i32 @work(i32 %count) {
entry:
  br label %header
header:
  %remaining = phi i32 [ %count, %entry ], [ %next, %latch ]
  br label %latch
latch:
  %next = sub i32 %remaining, 2
  %more = icmp sgt i32 %remaining, 2
  br i1 %more, label %header, label %exit, !llvm.loop !0
exit:
  ret i32 0
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
''')
        self.assertEqual(count, 0)
        self.assertNotIn("call i32 @bpf_iter_num_new", output)

    def test_guarded_nonzero_chunk_progress_is_lowered(self):
        count, output = self.lower(r'''
declare i32 @llvm.umin.i32(i32, i32)
define i32 @work(i32 %count, i32 %alignment) {
entry:
  %positive = icmp sgt i32 %count, 0
  br i1 %positive, label %header, label %exit
header:
  %remaining = phi i32 [ %count, %entry ], [ %next, %latch ]
  %more = icmp sgt i32 %remaining, 0
  br i1 %more, label %body, label %exit
body:
  %masked = and i32 %alignment, 4095
  %zero = icmp eq i32 %masked, 0
  %normalized = select i1 %zero, i32 4096, i32 %masked
  %chunk = call i32 @llvm.umin.i32(i32 %normalized, i32 %remaining)
  %next = sub i32 %remaining, %chunk
  br label %latch
latch:
  %ok = icmp sge i32 %next, 0
  br i1 %ok, label %header, label %exit, !llvm.loop !0
exit:
  ret i32 0
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
''')
        self.assertEqual(count, 1)
        self.assertIn("call ptr @bpf_iter_num_next", output)

    def test_zero_capable_chunk_is_not_lowered(self):
        count, _ = self.lower(r'''
declare i32 @llvm.umin.i32(i32, i32)
define i32 @work(i32 %count, i32 %chunk) {
entry:
  br label %header
header:
  %remaining = phi i32 [ %count, %entry ], [ %next, %latch ]
  %next = sub i32 %remaining, %chunk
  br label %latch
latch:
  %more = icmp sgt i32 %remaining, 0
  br i1 %more, label %header, label %exit, !llvm.loop !0
exit:
  ret i32 0
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
''')
        self.assertEqual(count, 0)

    def test_ambiguous_scalar_recurrences_are_not_lowered(self):
        count, _ = self.lower(r'''
define i32 @work(i32 %count) {
entry:
  br label %header
header:
  %a = phi i32 [ %count, %entry ], [ %an, %latch ]
  %b = phi i32 [ %count, %entry ], [ %bn, %latch ]
  br label %latch
latch:
  %an = sub i32 %a, 1
  %bn = sub i32 %b, 1
  %more = icmp sgt i32 %a, 1
  br i1 %more, label %header, label %exit, !llvm.loop !0
exit:
  ret i32 0
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
''')
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
