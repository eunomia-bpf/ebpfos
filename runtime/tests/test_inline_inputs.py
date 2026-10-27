"""Keep every plausible compiler input when copied records lose filenames."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
import shlex

from runtime.link.inline_inputs import record_inputs


class InlineInputs(unittest.TestCase):
    def test_successful_verbose_saved_clang_backend_uses_its_real_ir_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            record = root/'output.yaml'; record.write_text('retained native inlining\n')
            module = root/'source.bc'; module.write_bytes(b'actual saved compiler input')
            copied = root/'retained.yaml'; copied.write_bytes(record.read_bytes())
            frontend = ['clang', '-cc1', '-emit-llvm-bc', '-x', 'cpp-output',
                        '-opt-record-file', str(record), str(root/'source.i')]
            backend = ['clang', '-cc1', '-S', '-x', 'ir',
                       '-opt-record-file', str(record), str(module)]
            logs = []
            for number, extra, result in [(0, [], 0), (1, ['-###'], 0), (2, [], 1)]:
                command = ['clang-18', '-v', '-save-temps=obj', *extra, 'source.c']
                log = root/f'{number}.log.gz'
                log.write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=result)).encode()+
                    b'\n'+(shlex.join(frontend)+'\n'+shlex.join(backend)+'\n').encode()))
                logs.append(log)
            expected = [dict(record=str(copied), input=str(module))]
            self.assertEqual(record_inputs([copied], logs, [record]), expected)
            self.assertEqual(record_inputs([copied], logs[1:], [record]), [])
            module.unlink()
            self.assertEqual(record_inputs([copied], logs, [record]), [])

    def test_copies_keep_both_inputs_and_unselected_or_failed_commands_do_not_bind(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            selected, logs = [], []
            for number in range(4):
                record = root/f'{number}.yaml'; record.write_text('same complete optimizer output\n')
                module = root/f'{number}.bc'; module.write_bytes(b'compiler input')
                log = root/f'{number}.log.gz'
                command = ['opt-18', '-passes=default<O2>', str(module), '-o', str(root/f'{number}.o'),
                           '-pass-remarks-output='+str(record)]
                log.write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=1 if number==2 else 0)).encode()+b'\n'))
                logs.append(log)
                if number != 3:
                    selected.append(record)
            copied = root/'retained.yaml'; copied.write_bytes(selected[0].read_bytes())
            rows = record_inputs([copied], logs, selected)
            self.assertEqual(rows, [dict(record=str(copied), input=str(root/f'{number}.bc'))
                                    for number in [0, 1]])
            (root/'1.bc').unlink()
            self.assertEqual(record_inputs([copied], logs, selected), rows[:1])


if __name__ == '__main__':
    unittest.main()
