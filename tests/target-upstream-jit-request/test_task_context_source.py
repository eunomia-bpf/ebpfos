import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import target_successor_image as image


class TaskContextSourceTest(unittest.TestCase):
    def test_compiler_uses_header_layout_for_both_destinations(self):
        for padding in (4, 20):
            with self.subTest(padding=padding), tempfile.TemporaryDirectory() as tmp:
                stage = Path(tmp)
                (stage / "linux/sched").mkdir(parents=True)
                (stage / "linux/sched.h").write_text(
                    "struct task_struct { char padding[%d]; unsigned int flags; };"
                    " extern int __preempt_count;\n" % padding)
                (stage / "linux/sched/task.h").write_text(
                    "extern struct task_struct init_task;\n")
                with patch.object(image.source_component, "parse_saved_command",
                                  return_value=([f"-I{stage}"], {})):
                    llvm = image.compile_task_context(
                        ROOT / "tools/component-gen/target-successor-linux-task-context.c",
                        stage, stage, Path("/usr/bin/clang"))
                obj = stage / "context.o"
                subprocess.run(["/usr/bin/clang", "-target", "bpf", "-O2", "-c",
                                str(llvm), "-o", str(obj)], check=True,
                               capture_output=True)
                parsed = image.elf_audit.parse_elf(obj)
                relocations = [r for r in parsed["relocations"] if r["target"] == ".text"]
                self.assertEqual({r["symbol"] for r in relocations},
                                 {"init_task", "__preempt_count"})
                for relocation in relocations:
                    section = parsed["sections"][relocation["target_index"]]
                    # The real BPF store follows the two-instruction root LDDW.
                    place = section["offset"] + relocation["offset"] + 16
                    opcode, _, offset, _ = struct.unpack_from("<BBhi", parsed["data"], place)
                    self.assertEqual(opcode, 0x63)
                    self.assertEqual(offset, padding if relocation["symbol"] == "init_task" else 0)
