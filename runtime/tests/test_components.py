"""Compiler component boundaries, including sharing and real inline copies."""
import json
import shlex
import subprocess
from pathlib import Path

import pytest

from runtime.link.components import Components

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def reader(tmp_path_factory):
    work = tmp_path_factory.mktemp('component-reader')
    flags = shlex.split(subprocess.check_output([
        'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
        '--libs', 'core', 'irreader', 'support'], text=True))
    binary = work/'reader'
    subprocess.run(['clang++-18', '-O1', ROOT/'tools/componentizer/discovery/image.cpp',
                    *flags, '-std=c++17', '-o', binary], check=True)
    return binary


def test_real_declarations_and_inline_holders(reader, tmp_path):
    source = tmp_path/'example.c'
    source.write_text('''
struct example_ops { int (*read)(int); };
__attribute__((noinline)) static int private_helper(int x) { return x + 1; }
__attribute__((noinline)) static int common_helper(int x) { return x * 3; }
__attribute__((always_inline)) static inline int method(int x) {
    return private_helper(x) + common_helper(x);
}
__attribute__((noinline)) static int other_method(int x) { return common_helper(x) - 2; }
const struct example_ops first = {method}, second = {other_method};
int outside(int x) { return method(x); }
long sys_one(void) { return 1; }
long (*const sys_call_table[])(void) = {sys_one};
''')
    ir = tmp_path/'example.bc'
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', ir], check=True)
    raw = subprocess.check_output([reader, ir, '--source-root', tmp_path])
    catalog = Components(json.loads(raw))
    first = catalog.get('operations:first')
    second = catalog.get('operations:second')
    assert set(first['members']) == {'method', 'private_helper'}
    assert set(second['members']) == {'other_method'}
    assert first['imports'] == second['imports'] == ['common_helper']
    assert first['entry_points'] == ['method', 'outside']
    assert first['inline_callers'] == ['outside']
    assert catalog.get('syscalls:example.c')['members'] == ['sys_one']
    obj = catalog.get('object:example.c')
    assert 'private_helper' in obj['members'] and 'private_helper' not in obj['entry_points']
    assert len(first['bindings']) == 1
    assert not any(row['replaceable_components'] for row in catalog.coverage())
    catalog.report(tmp_path/'out')
    reopened = Components.open(tmp_path/'out/catalog.json.gz')
    assert reopened.catalog == catalog.catalog
    result = subprocess.check_output([
        'python3', ROOT/'tools/rt.py', 'components', 'list',
        '--catalog', tmp_path/'out/catalog.json.gz', '--name', 'operations:first'])
    assert json.loads(result) == first


def test_dominance_against_explicit_paths(tmp_path):
    # Independent oracle: walk every (node, most recent seed) state. This
    # exercises cycles, overlapping seeds, outside paths and shared helpers.
    source = tmp_path/'graph.cpp'
    source.write_text(r'''
#include "component_graph.h"
#include <cassert>
#include <random>
#include <utility>
using namespace ebpfos::components;
int main() {
  std::mt19937 random(20261027);
  for (unsigned trial = 0;trial < 2000;++trial) {
    unsigned size = 1 + random() % 40;
    std::vector<std::set<unsigned>> edges(size);
    std::vector<std::set<int>> seeds(size), seen(size);
    std::set<unsigned> roots;
    for (unsigned id = 0;id < size;++id) {
      for (unsigned i = 0;i < 4;++i) if (random() % 2) edges[id].insert(random() % size);
      for (int c = 0;c < 4;++c) if (random() % 13 == 0) seeds[id].insert(c);
      if (random() % 5 == 0) roots.insert(id);
    }
    std::deque<std::pair<unsigned,int>> pending;
    auto visit = [&](unsigned id,int owner) {
      if (seen[id].insert(owner).second) pending.emplace_back(id,owner);
    };
    for (unsigned id = 0;id < size;++id) {
      if (!seeds[id].empty()) for (int c : seeds[id]) visit(id,c);
      else if (roots.count(id)) visit(id,-1);
    }
    while (!pending.empty()) {
      auto [id,owner] = pending.front();pending.pop_front();
      for (auto target : edges[id])
        if (seeds[target].empty()) visit(target,owner);
        else for (int c : seeds[target]) visit(target,c);
    }
    auto actual = partition(edges,seeds,roots);
    for (unsigned id = 0;id < size;++id) {
      int expected = seen[id].empty() ? -2 : seen[id].size() == 1 ? *seen[id].begin() : -1;
      assert(actual[id] == expected);
    }
  }
}
''')
    binary = tmp_path/'graph'
    subprocess.run(['clang++-18', '-O2', '-std=c++17',
                    '-I'+str(ROOT/'tools/componentizer/discovery'), source, '-o', binary], check=True)
    subprocess.run([binary], check=True)
