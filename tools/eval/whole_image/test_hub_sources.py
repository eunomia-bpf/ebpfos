"""Committed source capture and real offline cache recipe reuse (host controls)."""
import gzip
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest

import pytest
from unittest.mock import patch

from cache import Cache
from hub_sources import assembly_passes, Snapshot, build_all, build_sources, normalized_build_recipe, snapshot, compiler_inputs
import run


class AssemblyRecipes(unittest.TestCase):
    def recipe(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'run.py'
            path.write_text(text)
            return assembly_passes(SimpleNamespace(__file__=str(path)))

    def test_old_literal_keeps_the_old_plugin_recipe(self):
        old = 'ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify'
        self.assertEqual(self.recipe("argv=['-passes="+old+"']\n"), old)

    def test_transitional_literal_retains_the_new_pass(self):
        new = 'ebpfos-image-nonnull-source,ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify'
        self.assertEqual(self.recipe("argv=['-passes="+new+"']\n"), new)

    def test_frozen_hook_supplies_its_current_recipe(self):
        self.assertEqual(assembly_passes(SimpleNamespace(assembly_passes=lambda:'revision recipe')),
                         'revision recipe')

    def test_ambiguous_or_absent_historical_recipe_refuses(self):
        for text in ['argv=[]\n', "argv=['-passes=ebpfos-asm-file-batch,verify', '-passes=other,ebpfos-asm-file-batch,verify']\n"]:
            with self.subTest(text=text), self.assertRaisesRegex(ValueError,'unique assembly pass'):
                self.recipe(text)


def prepare_host_enum_reader(work):
    from tests.toolchain import libbpf
    root = Path(run.__file__).resolve().parents[3]
    source, obj = work/'enum.c', work/'enum.o'
    source.write_text('enum mode { FIRST = 7 }; enum mode value = FIRST;\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-c',
                    source, '-o', obj], check=True)
    check, binary = work/'check.cpp', work/'check'
    check.write_text('''#include "btf_model.h"
#include <stdexcept>
int main(int argc, char **argv) {
 if (argc != 2) return 1;
 e2::BtfModel model(argv[1]);
 for (unsigned id = 1; id < model.typeCount(); ++id) {
  if (!btf_is_enum(model.type(id))) continue;
  if (model.enumeratorName(id, 0) != "FIRST") return 2;
  try { model.enumeratorName(id, 1); }
  catch (const std::runtime_error &) { return 0; }
  return 3;
 }
 return 4;
}
''')
    subprocess.run(['clang++-18', *run.flags('core support'), '-std=c++17',
                    '-I'+str(root/'tools/componentizer/btf'),
                    '-I'+str(root/'kernel/tools/lib'), check,
                    root/'tools/componentizer/btf/btf_model.cpp', libbpf(),
                    '-lelf', '-lz', '-lzstd', '-o', binary], check=True)
    return binary, obj


class HostCompilerRecipes(unittest.TestCase):
    def test_btf_enum_reader_keeps_its_exception_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            binary, obj = prepare_host_enum_reader(Path(directory))
            subprocess.run([binary, obj], check=True)


@pytest.mark.guest
def test_host_btf_enum_diagnostic_kvm(request, tmp_path):
    from tools.componentizer.effects.image import libraries
    from tools.kvm_guest import guest
    binary, obj = prepare_host_enum_reader(tmp_path)
    files = {'check': binary, 'enum.o': obj}
    files.update({name.lstrip('/'): Path(name) for name in libraries([binary])})
    output = request.config.getoption('--guest-results')/'host-btf-enum-diagnostic'
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image'), files,
          '/check /enum.o > /output/check.stdout 2> /output/check.stderr\necho $? > /output/check.rc\n',
          'run', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    assert gzip.decompress((output/'run/check.rc.gz').read_bytes()).strip() == b'0'


class CommittedSources(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repository = self.root / 'repository'
        self.repository.mkdir()
        self.git('init', '-q', '-b', 'main')
        self.write('tools/componentizer/plan/pass.cpp', '#include "../idioms/rule.h"\n')
        self.write('tools/componentizer/idioms/rule.h', 'committed header\n')
        self.write('tools/componentizer/btf/btf_model.cpp', 'committed implementation\n')
        self.write('tools/eval/whole_image/run.py', 'committed runner\n')
        self.write('tools/kvm_guest/__init__.py', 'committed guest lifecycle\n')
        self.write('tools/eval/whole_image/cache.py', 'committed cache\n')
        self.write('experiments/p-asm-files/prepare-batch.py', 'committed preparation\n')
        self.write('tools/componentizer/data.csv', 'committed compiler data\n')
        for suffix in ('lds', 'S', 'tsv'):
            self.write('tools/componentizer/target.'+suffix, 'committed '+suffix+'\n')
        self.write('canonical/linked-ir.bc', 'canonical must stay in place\n')
        self.git('add', '--', 'tools', 'experiments', 'canonical')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-qm', 'fixture')
        self.first = self.git('rev-parse', 'HEAD').strip()

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repository), *args], text=True)

    def write(self, name, contents):
        path = self.repository / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)
        return path

    def capture(self, revision='HEAD'):
        return snapshot(self.repository, revision, self.root / 'snapshots')

    def test_ignores_foreign_dirt_and_preserves_committed_relative_includes(self):
        self.write('tools/componentizer/idioms/rule.h', 'foreign unfinished rule\n')
        self.write('tools/kvm_guest/__init__.py', 'foreign unfinished guest lifecycle\n')
        self.write('tools/componentizer/plan/untracked.h', 'foreign untracked rule\n')
        captured = self.capture()
        self.assertEqual(captured.revision, self.first)
        self.assertEqual((captured.root / 'tools/componentizer/plan/../idioms/rule.h').read_text(),
                         'committed header\n')
        self.assertEqual(captured.runner.read_text(), 'committed runner\n')
        self.assertEqual((captured.root / 'tools/kvm_guest/__init__.py').read_text(),
                         'committed guest lifecycle\n')
        self.assertFalse((captured.root / 'tools/componentizer/plan/untracked.h').exists())
        self.assertEqual((captured.root / 'tools/componentizer/data.csv').read_text(),
                         'committed compiler data\n')
        for name, _, _ in compiler_inputs(self.repository, self.first):
            self.assertEqual((captured.root/name).read_bytes(),
                             self.git('show', self.first+':'+name).encode())
        for suffix in ('lds', 'S', 'tsv'):
            self.assertEqual((captured.root/('tools/componentizer/target.'+suffix)).read_text(),
                             'committed '+suffix+'\n')
        self.assertFalse((captured.root / 'canonical').exists())
        self.assertEqual((captured.root / 'kernel').readlink(), self.repository / 'kernel')
        self.assertEqual(self.capture(), captured)

    def test_shared_pipeline_imports_the_captured_frame_reader(self):
        import sys
        self.write('runtime/link/pipeline.py',
                   'from tools.aot.frames import VALUE\n')
        self.write('tools/aot/frames.py', 'VALUE = "captured frames"\n')
        self.git('add', '--', 'runtime/link/pipeline.py', 'tools/aot/frames.py')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-qm', 'shared pipeline fixture')
        captured = self.capture()
        self.write('tools/aot/frames.py', 'VALUE = "live unfinished frames"\n')
        result = subprocess.check_output([sys.executable, '-c',
            'import sys; sys.path.insert(0, sys.argv[1]); '
            'from runtime.link.pipeline import VALUE; print(VALUE)', str(captured.root)],
            cwd=self.repository, text=True)
        self.assertEqual(result.strip(), 'captured frames')

    def test_expanded_package_leaves_an_earlier_capture_in_use(self):
        old = self.root/'snapshots'/self.first
        old.mkdir(parents=True)
        (old/'running-input').write_text('still in use\n')
        captured = self.capture()
        self.assertNotEqual(captured.root, old)
        self.assertEqual((old/'running-input').read_text(), 'still in use\n')
        self.assertTrue((captured.root/'tools/componentizer/idioms/rule.h').is_file())

    def test_committed_source_alias_keeps_its_owner_and_relative_layout(self):
        owner = self.write('tools/componentizer/fields/owner.cpp', 'committed owner\n')
        alias = self.repository/'tools/componentizer/idioms/alias.cpp'
        alias.symlink_to('../fields/owner.cpp')
        self.git('add', '--', 'tools')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-qm', 'compiler source alias')
        captured = self.capture()
        owner.write_text('unfinished live owner\n')
        frozen = captured.root/'tools/componentizer/idioms/alias.cpp'
        self.assertTrue(frozen.is_symlink())
        self.assertEqual(frozen.readlink(), Path('../fields/owner.cpp'))
        self.assertEqual(frozen.read_text(), 'committed owner\n')
        self.assertEqual(self.capture(), captured)

    def test_native_backend_build_keeps_committed_driver_recipes_and_patch_inputs(self):
        import sys
        project = Path(__file__).resolve().parents[3]
        for name in ('tools/compiler.py', 'tools/componentizer/driver.py'):
            self.write(name, (project/name).read_text())
        area = 'tools/componentizer/whole_kernel/'
        self.write(area+'commands.json', json.dumps({'build-native-backend':
            {'kind': 'shell', 'shell': 'sh', 'source': 'build-native-backend.sh'}}))
        self.write(area+'build-native-backend.sh', '''compiler_command() {
cmake -S "$(dirname "$0")/llvm_bpf" -B "$1"
cmake --build "$1"
}
''')
        self.write(area+'llvm_bpf/CMakeLists.txt', '''cmake_minimum_required(VERSION 3.20)
project(FrozenBackend NONE)
file(STRINGS "${CMAKE_CURRENT_SOURCE_DIR}/upstream-files.txt" sources)
foreach(source IN LISTS sources)
 add_custom_target(compiler ALL COMMAND "${CMAKE_COMMAND}" -E copy
  "${CMAKE_CURRENT_SOURCE_DIR}/${source}" "${CMAKE_BINARY_DIR}/compiler-output")
endforeach()
''')
        self.write(area+'llvm_bpf/upstream-files.txt', 'native-sequences.patch\n')
        self.write(area+'llvm_bpf/native-sequences.patch', 'committed backend rule\n')
        self.git('add', '--', 'tools')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-qm', 'native backend recipe')
        captured = self.capture()
        self.write(area+'llvm_bpf/native-sequences.patch', 'unfinished live backend rule\n')
        output = self.root/'native-backend'
        subprocess.run([sys.executable, captured.root/'tools/compiler.py',
                        'whole-kernel', 'build-native-backend', output], check=True)
        self.assertEqual((output/'compiler-output').read_text(), 'committed backend rule\n')

    def test_two_revisions_keep_their_sources_and_do_not_overwrite_mutated_private_input(self):
        old = self.capture()
        self.write('tools/componentizer/idioms/rule.h', 'new committed rule\n')
        self.git('add', '--', 'tools/componentizer/idioms/rule.h')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-qm', 'new rule')
        new = self.capture()
        self.assertNotEqual(old.root, new.root)
        self.assertEqual((old.root / 'tools/componentizer/idioms/rule.h').read_text(), 'committed header\n')
        changed = old.root / 'tools/componentizer/idioms/rule.h'
        changed.write_text('another controller modified this source\n')
        with self.assertRaisesRegex(ValueError, 'snapshot differs'):
            self.capture(self.first)
        self.assertEqual(changed.read_text(), 'another controller modified this source\n')


    def test_git_export_attributes_cannot_rewrite_or_omit_sources(self):
        self.write('.gitattributes', '*.h export-ignore\n*.cpp export-subst\n')
        self.write('tools/componentizer/plan/pass.cpp', '$Format:%H$\n')
        self.git('add', '--', '.gitattributes', 'tools/componentizer/plan/pass.cpp')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-qm', 'archive attributes')
        captured = self.capture()
        self.assertEqual((captured.root / 'tools/componentizer/plan/pass.cpp').read_text(), '$Format:%H$\n')
        self.assertEqual((captured.root / 'tools/componentizer/idioms/rule.h').read_text(), 'committed header\n')


class PrivateBuildRecipes(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repository = self.root / 'repository'
        self.private = self.root / 'private-sources'
        for root in (self.repository, self.private):
            (root / 'tools/componentizer/idioms').mkdir(parents=True)
            (root / 'kernel/tools/lib').mkdir(parents=True)
            (root / 'tools/componentizer/idioms/pass.cpp').write_bytes(b'committed pass')
            (root / 'tools/componentizer/idioms/rule.h').write_bytes(b'committed dependency')
        self.cache = Cache(self.root / 'cache', self.root / 'scope')
        self.addCleanup(self.cache.close)
        self.cache.context = {'llvm': 'fixed', 'image': 'fixed', 'libbpf': 'fixed'}
        self.compiler = self.root / 'fake-clang'
        self.compiler.write_bytes(b'host test tool identity')
        self.calls = []

    def invoke(self, argv, log, env=None, timeout=180, input_bytes=None):
        self.calls.append(list(map(str, argv)))
        Path(argv[-1]).write_bytes(b'fixture compiler output')
        run.packed(log, json.dumps({'argv': list(map(str, argv)), 'rc': 0}).encode() + b'\nfixture only')
        return 0, 'fixture only'

    def command(self, source_root, output):
        source = source_root / 'tools/componentizer/idioms/pass.cpp'
        header = source_root / 'tools/componentizer/idioms/rule.h'
        return run.cached_command('build/pass.so',
            [self.compiler, '-I', source_root / 'kernel/tools/lib', source, '-o', output],
            self.root / 'build.log.gz', {str(source): source, str(header): header}, {'binary': output})

    def test_private_paths_hit_existing_recipe_but_changed_actual_header_misses(self):
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'invoke', self.invoke):
            self.command(self.repository, self.root / 'first.so')
            original = gzip.decompress((self.root / 'build.log.gz').read_bytes())
            with build_sources(run, Snapshot('fixture', self.private), self.repository):
                self.command(self.private, self.root / 'second.so')
                self.assertEqual(len(self.calls), 1)
                self.assertEqual(gzip.decompress((self.root / 'build.log.gz').read_bytes()), original)
                (self.private / 'tools/componentizer/idioms/rule.h').write_bytes(b'changed reached header')
                self.command(self.private, self.root / 'third.so')
                self.assertEqual(len(self.calls), 2)
                # Only recipe labels changed: invocation still consumes private bytes.
                self.assertIn(str(self.private / 'tools/componentizer/idioms/pass.cpp'), self.calls[-1])
                self.assertNotIn(str(self.repository / 'tools/componentizer/idioms/pass.cpp'), self.calls[-1])
        self.assertNotIn('command', self.cache.__dict__)

    def test_validation_still_checks_private_dependency_after_label_normalization(self):
        def changes_header(*args, **kwargs):
            result = self.invoke(*args, **kwargs)
            (self.private / 'tools/componentizer/idioms/rule.h').write_bytes(b'changed during compiler invocation')
            return result
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'invoke', changes_header):
            with build_sources(run, Snapshot('fixture', self.private), self.repository):
                self.command(self.private, self.root / 'first.so')
            self.assertEqual(len(list((self.cache.root / 'records').rglob('*.zip'))), 0)

    def test_host_build_reuses_changed_guest_context_but_consumed_inputs_miss(self):
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'invoke', self.invoke):
            with build_sources(run, Snapshot('fixture', self.private), self.repository):
                self.command(self.private, self.root/'first.so')
                self.cache.context.update(image='new image', btf='new descriptors',
                    ir='new canonical IR', source_btf='new source BTF', source_table='new source table',
                    features='new features', native_set='new native bindings',
                    preparation_native_set='new preparation bindings', **{'native-inline.bc':'new runtime bodies'})
                self.command(self.private, self.root/'second.so')
                self.assertEqual(len(self.calls), 1)
                self.assertEqual((self.root/'first.so').read_bytes(), (self.root/'second.so').read_bytes())
                for context in ('llvm', 'libbpf', 'future_unknown_input'):
                    self.cache.context[context] = 'changed '+context
                    self.command(self.private, self.root/(context+'.so'))
                self.assertEqual(len(self.calls), 4)
                self.compiler.write_bytes(b'changed actual host compiler')
                self.command(self.private, self.root/'compiler.so')
                (self.private/'tools/componentizer/idioms/rule.h').write_bytes(b'changed actual header')
                self.command(self.private, self.root/'header.so')
                self.assertEqual(len(self.calls), 6)

    def test_legacy_build_alias_survives_later_image_change(self):
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'invoke', self.invoke):
            self.command(self.repository, self.root/'old.so')
            original = (self.root/'build.log.gz').read_bytes()
            with build_sources(run, Snapshot('fixture', self.private), self.repository):
                self.command(self.private, self.root/'migrated.so')
                self.cache.context['image'] = 'next image'
                self.command(self.private, self.root/'warm.so')
            self.assertEqual(len(self.calls), 1)
            self.assertEqual((self.root/'old.so').read_bytes(), (self.root/'warm.so').read_bytes())
            self.assertEqual((self.root/'build.log.gz').read_bytes(), original)

    def test_nonbuild_context_in_private_wrapper_is_not_relaxed(self):
        source = self.private/'tools/componentizer/idioms/pass.cpp'
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'invoke', self.invoke):
            with build_sources(run, Snapshot('fixture', self.private), self.repository):
                for image in ('first', 'second'):
                    self.cache.context['image'] = image
                    output = self.root/(image+'.bc')
                    run.cached_command('image/preparation', [self.compiler, source, output],
                        self.root/'prepare.log.gz', {'unit':source}, {'unit':output})
            self.assertEqual(len(self.calls), 2)

    def test_path_boundaries_nonbuild_receipts_and_context_hashes_are_not_normalized(self):
        p = str(self.private)
        recipe = {'kind': 'build/pass', 'argv': [p + '/source', '$INPUT:' + p + '/rule', p + '-other/file'],
                  'inputs': {p + '/rule': 'actual bytes hash'}, 'context': {'opaque': p},
                  'binaries': [('clang', 'actual compiler hash')], 'stdin': 'actual stdin hash'}
        result = normalized_build_recipe(recipe, self.private, self.repository)
        self.assertEqual(result['argv'][:2], [str(self.repository) + '/source', '$INPUT:' + str(self.repository) + '/rule'])
        self.assertEqual(result['argv'][2], p + '-other/file')
        self.assertEqual(result['inputs'], {str(self.repository) + '/rule': 'actual bytes hash'})
        self.assertEqual(result['context'], recipe['context'])
        self.assertEqual(result['binaries'], recipe['binaries'])
        self.assertEqual(recipe['argv'][0], p + '/source')
        other = dict(recipe, kind='lower/types')
        self.assertIs(normalized_build_recipe(other, self.private, self.repository), other)

    def test_delegation_restores_globals_and_preexisting_cache_wrapper_on_failure(self):
        original_command = self.cache.command
        self.cache.command = lambda *args, **kwargs: original_command(*args, **kwargs)
        wrapper = self.cache.command
        runner = SimpleNamespace(ROOT=self.repository, TOOLS=self.repository / 'tools/componentizer',
                                 HERE=self.repository / 'experiments/wk-whole-kernel', CACHE=self.cache)
        before = vars(runner).copy()
        def existing_builder(build, raw, jobs):
            self.assertEqual(runner.ROOT, self.private)
            self.assertEqual(runner.TOOLS, self.private / 'tools/componentizer')
            self.assertEqual(runner.HERE, self.private / 'experiments/wk-whole-kernel')
            self.assertEqual((build, raw, jobs), ('build', 'raw', 2))
            raise RuntimeError('existing build failed')
        runner.build_all = existing_builder
        with self.assertRaisesRegex(RuntimeError, 'existing build failed'):
            build_all(runner, Snapshot('fixture', self.private), self.repository, 'build', 'raw', 2)
        for name, value in before.items():
            self.assertIs(getattr(runner, name), value)
        self.assertIs(self.cache.command, wrapper)
