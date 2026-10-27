"""Retain keyboard readiness across serial fragments and large export batches."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from runtime.measure.native_keyboard import KeyboardInput


class NativeKeyboard(unittest.TestCase):
    def observer(self, directory):
        return KeyboardInput(Path(directory)/'keyboard.sock', Path(directory)/'events.json')

    def test_fragmented_markers_with_bios_prefix_and_crlf(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory, \
                patch('runtime.measure.native_keyboard.QMP') as qmp:
            qmp.return_value.command.return_value = {}
            with self.observer(directory) as observer:
                observer.serial(None, b'\x1bc\x1b[2Jnative-key')
                qmp.assert_not_called()
                observer.serial(None, b'board-ready,0\r\nnative-keyboard-ready,')
                self.assertEqual([r['mode'] for r in observer.records], [0])
                observer.serial(None, b'1\n')
                self.assertEqual([r['mode'] for r in observer.records], [0, 1])
                self.assertEqual(json.loads(observer.receipt.read_text()), observer.records)
                self.assertEqual([len(r['events']) for r in observer.records], [8, 8])
                self.assertEqual(observer.records[0]['events'][0]['data']['key']['data'], 'a')
                self.assertEqual(observer.records[1]['events'][0]['data']['key']['data'], 'shift')
            qmp.return_value.close.assert_called_once()

    def test_large_export_batch_keeps_markers_and_partial_tail(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory, \
                patch('runtime.measure.native_keyboard.QMP') as qmp:
            qmp.return_value.command.return_value = {}
            with self.observer(directory) as observer:
                observer.serial(None, b'A'*76+b'\n'+b'B'*76+b'\n')
                qmp.assert_not_called()
                observer.serial(None, (b'A'*76+b'\n')*32768+
                                b'native-keyboard-ready,0\n'+
                                (b'B'*76+b'\n')*32768+b'native-keyboard-ready,')
                self.assertEqual([r['mode'] for r in observer.records], [0])
                observer.serial(None, b'1\nignored\n')
                self.assertEqual([r['mode'] for r in observer.records], [0, 1])
                self.assertEqual(observer.pending, b'')
                self.assertEqual(qmp.return_value.command.call_count, 2)

    def test_unknown_mode_refuses_only_when_the_line_completes(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory, \
                patch('runtime.measure.native_keyboard.QMP') as qmp:
            with self.observer(directory) as observer:
                observer.serial(None, b'native-keyboard-ready,2')
                with self.assertRaisesRegex(ValueError, 'unknown guest keyboard mode'):
                    observer.serial(None, b'\n')
            qmp.assert_not_called()


if __name__ == '__main__':
    unittest.main()
