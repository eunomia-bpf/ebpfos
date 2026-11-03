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
