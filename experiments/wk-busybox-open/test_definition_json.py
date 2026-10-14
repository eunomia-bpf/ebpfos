"""The compiler declaration format retains quoted symbols and contracts."""
import json
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


class DefinitionJSON(unittest.TestCase):
    def test_quoted_alias_and_argument_contract_are_metadata_only(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            definition = directory/'native.def'
            definition.write_text('''NATIVE_FUNCTION("source.17", target, KF_SLEEPABLE | KF_DESTRUCTIVE)
NATIVE_ALIAS("alias.21", target)
NATIVE_PROTOTYPE(assembly_entry)
NATIVE_ARG(target, 2, "arg:sz:3")
NATIVE_ENUM_MAX(target, 1, choices, CHOICE_MAX)
NATIVE_POINTEE_TAG(target, 2, "user")
''')
            flags = shlex.split(subprocess.check_output(
                ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'support'], text=True))
            executable = directory/'definition'
            subprocess.run(['clang++-18', str(Path(__file__).with_name('definition_json.cpp')),
                '-DNATIVE_DEFINITION='+json.dumps(str(definition)), '-o', str(executable),
                *flags, '-std=c++17', '-O2'], check=True, capture_output=True)
            result = json.loads(subprocess.check_output([executable]))
            self.assertEqual(result['entries'], [dict(macro='NATIVE_FUNCTION',
                arguments=['source.17', 'target', 'KF_SLEEPABLE | KF_DESTRUCTIVE'])])
            # Aliases come from the .def; the parser must not invent another
            # target->target alias, which duplicated 42 prior mappings.
            self.assertEqual(result['sources'], [dict(source='source.17', native='target'),
                                                dict(source='alias.21', native='target')])
            self.assertEqual(result['contracts'], [
                dict(macro='NATIVE_ARG', arguments=['target', '2', 'arg:sz:3']),
                dict(macro='NATIVE_ENUM_MAX', arguments=['target', '1', 'choices', 'CHOICE_MAX']),
                dict(macro='NATIVE_POINTEE_TAG', arguments=['target', '2', 'user'])])


if __name__ == '__main__':
    unittest.main()
