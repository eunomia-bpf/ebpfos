"""Routing controls; actual C++ and whole-image outcomes remain separate."""
import json
from pathlib import Path
import tempfile
import unittest
from tools.componentizer.scope.argument_preparation import prepare_arguments


class ArgumentPreparation(unittest.TestCase):
    def test_rule_receives_full_source_and_cannot_reuse_old_output(self):
        for option in ('A', 'B'):
            with self.subTest(option=option), tempfile.TemporaryDirectory(dir='/var/tmp') as directory:
                folder = Path(directory)
                (folder/(option+'-source.bc')).write_bytes(b'stale')
                def command(label, argv):
                    self.assertEqual(argv[1:5], ['--image', 'image.btf', 'prepared.bc', option])
                    self.assertFalse(Path(argv[5]).exists())
                    Path(argv[5]).write_bytes(b'actual output')
                    return json.dumps(dict(function='one', changed_arguments=2))+'\n'
                result = prepare_arguments(option, 'prepared.bc', 'image.btf', 'scope-arguments',
                                           folder, command)
                self.assertEqual(result['source'].read_bytes(), b'actual output')
                self.assertEqual(result['changed_functions'], 1)
                self.assertEqual(result['changed_arguments'], 2)

    def test_failed_rule_does_not_expose_a_previous_source(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory:
            target = Path(directory)/'A-source.bc'
            target.write_bytes(b'stale')
            def command(label, argv):
                raise RuntimeError('actual compiler failure')
            with self.assertRaisesRegex(RuntimeError, 'actual compiler failure'):
                prepare_arguments('A', 'source', 'btf', 'tool', directory, command)
            self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
