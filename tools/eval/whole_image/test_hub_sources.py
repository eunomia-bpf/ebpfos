"""Committed source capture and real offline cache recipe reuse (host controls)."""
import gzip
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest

from unittest.mock import patch

from cache import Cache
from hub_sources import assembly_passes, Snapshot, build_all, build_sources, normalized_build_recipe, snapshot, compiler_inputs
import run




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


class JobSourceSnapshot(unittest.TestCase):
    def test_commit_patches_pins_outputs_and_reentry(self):
        from tools.eval.whole_image.rebuild_snapshot import snapshot as job_snapshot
        with tempfile.TemporaryDirectory(prefix='ebpfos-snapshot-test-') as temporary:
            base = Path(temporary)
            root = base/'repository'
            root.mkdir()
            def git(repository, *args, data=None):
                return subprocess.check_output(['git', '-C', str(repository),
                    '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid',
                    *args], input=data)
            for repository in (root, root/'kernel'):
                repository.mkdir(exist_ok=True)
                subprocess.check_output(['git', '-C', str(repository), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('init', '-q', '-b', 'main')], input=None)
                (repository/'source.c').write_text('committed\n')
                subprocess.check_output(['git', '-C', str(repository), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('add', 'source.c')], input=None)
                subprocess.check_output(['git', '-C', str(repository), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('commit', '-qm', 'source')], input=None)
            pinned = subprocess.check_output(['git', '-C', str(root / 'kernel'), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('rev-parse', 'HEAD')], input=None).decode().strip()
            subprocess.check_output(['git', '-C', str(root), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('update-index', '--add', '--cacheinfo', '160000,' + pinned + ',kernel')], input=None)
            (root/'results').mkdir()
            (root/'results/input.txt').write_text('retained\n')
            subprocess.check_output(['git', '-C', str(root), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('add', 'results')], input=None)
            subprocess.check_output(['git', '-C', str(root), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('commit', '-qm', 'pin')], input=None)
            revision = subprocess.check_output(['git', '-C', str(root), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('rev-parse', 'HEAD')], input=None).decode().strip()
            patches = []
            for repository, label in ((root, 'parent'), (root/'kernel', 'kernel')):
                (repository/'source.c').write_text('patched '+label+'\n')
                patchfile = base/(label+'.patch')
                patchfile.write_bytes(subprocess.check_output(['git', '-C', str(repository), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('diff', '--binary', 'HEAD', '--', 'source.c')], input=None))
                patches.append(patchfile)
                (repository/'source.c').write_text('unrelated later edit\n')
            # A later submodule HEAD and dirty bytes must not replace the pin.
            subprocess.check_output(['git', '-C', str(root / 'kernel'), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('add', 'source.c')], input=None)
            subprocess.check_output(['git', '-C', str(root / 'kernel'), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('commit', '-qm', 'later')], input=None)
            payloads = [path.read_bytes() for path in patches]
            for path in patches:
                path.write_text('changed after submission\n')
            destination = base/'job'
            leftover = base/'.job.snapshot-interrupted'
            leftover.mkdir()
            (leftover/'partial').write_text('unpublished')
            source, state = job_snapshot(root, revision, destination,
                                         payloads[:1], payloads[1:])
            self.assertFalse(leftover.exists())
            self.assertEqual((source/'source.c').read_text(), 'patched parent\n')
            self.assertEqual((source/'kernel/source.c').read_text(), 'patched kernel\n')
            self.assertEqual(state['kernel']['commit'], pinned)
            self.assertFalse((source/'.git').exists())
            self.assertEqual((source/'source.c').stat().st_mode & 0o222, 0)
            self.assertEqual(source.stat().st_mode & 0o222, 0)
            self.assertEqual((source/'results/input.txt').read_text(), 'retained\n')
            (source/'.build/tool').write_text('generated')
            (source/'results/output').write_text('receipt')
            self.assertEqual(job_snapshot(root, revision, destination,
                                          payloads[:1], payloads[1:]), (source, state))
            with self.assertRaises(ValueError):
                job_snapshot(root, revision, destination)
            self.assertEqual((source/'.build/tool').read_text(), 'generated')
            # A failed patch publishes no source directory and a later retry works.
            bad = base/'bad.patch'
            bad.write_text('not a patch\n')
            with self.assertRaises(subprocess.CalledProcessError):
                job_snapshot(root, revision, base/'failed', [bad])
            self.assertFalse((base/'failed').exists())
            # The production source is read-only; restore fixture permissions only
            # so TemporaryDirectory can delete its own ended test outputs.
            for directory, dirs, files in __import__('os').walk(source):
                Path(directory).chmod(0o700)
