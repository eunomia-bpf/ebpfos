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
                    ROOT/'tools/ownership/btf_model.cpp', '-I'+str(ROOT/'kernel/tools/lib'),
                    *flags, '-std=c++17', '-l:libbpf.so.1', '-lelf', '-lz', '-o', binary], check=True)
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


def test_external_calls_and_table_methods_remain_imports(reader, tmp_path):
    source = tmp_path/'imports.c'
    source.write_text('''
struct dependency_ops { int (*run)(unsigned); int (*other)(unsigned); };
extern int outside(unsigned);
extern int external_method(unsigned);
extern int unused(unsigned);
__attribute__((noinline)) static int helper(unsigned n) { return outside(n); }
int method(unsigned n) { return helper(n) + __builtin_popcount(n); }
const struct dependency_ops table = {method, external_method};
long sys_one(void) { return outside(1); }
long (*const sys_call_table[])(void) = {sys_one};
''')
    ir = tmp_path/'imports.bc'
    subprocess.run(['clang-18', '-g', '-O1', '-emit-llvm', '-c', source, '-o', ir], check=True)
    catalog = Components(json.loads(subprocess.check_output([reader, ir, '--source-root', tmp_path])))
    component = catalog.get('operations:table')
    assert component['members'] == ['helper', 'method']
    assert component['entry_points'] == ['method']
    assert component['imports'] == component['declaration_imports'] == ['external_method', 'outside']
    assert not next(b for b in component['bindings'] if b['function'] == 'external_method')['defined']
    assert catalog.get('syscalls:imports.c')['declaration_imports'] == ['outside']
    assert catalog.catalog['call_sites']['external_direct'] == 2
    assert catalog.catalog['call_sites']['defined_direct'] == 1
    assert catalog.catalog['call_sites']['intrinsic'] > 0
    assert all(not f['function'].startswith('llvm.') for f in catalog.catalog['functions'])
    assert all('unused' not in c['imports'] for c in catalog.list())
    assert not component['replaceable'] and not component['owned_types_complete']
    catalog.report(tmp_path/'out')
    result = subprocess.check_output([
        'python3', ROOT/'tools/rt.py', 'components', 'list',
        '--catalog', tmp_path/'out/catalog.json.gz', '--name', 'operations:table'])
    assert json.loads(result)['declaration_imports'] == ['external_method', 'outside']


def test_configured_make_expansion_and_compiled_inline_units(reader, tmp_path):
    tree = tmp_path/'source'
    directory = tree/'fs/demo'
    directory.mkdir(parents=True)
    (directory/'nested').mkdir()
    (tree/'scripts').mkdir()
    (tree/'scripts/Kbuild.include').write_text('')
    (directory/'Makefile').write_text('''
prefix := fir
include $(src)/flags.mk
obj-$(CONFIG_DRIVER) += driver.o nested/
driver-y := $(prefix)st.o
second-y := ignored.o
second-$(CONFIG_EXTRA) := second.o
driver-$(CONFIG_EXTRA) += second.o
ifeq ($(CONFIG_DISABLED),y)
obj-$(CONFIG_DISABLED) += forbidden.o
endif
''')
    (directory/'flags.mk').write_text('flags-$(CONFIG_EXTRA) += -DOPTIONAL_COMPILER_FLAG\n')
    (directory/'nested/Makefile').write_text('obj-y += leaf.o\n')
    config = tmp_path/'kernel.config'
    config.write_text('CONFIG_DRIVER=y\nCONFIG_EXTRA=y\n# CONFIG_DISABLED is not set\n')
    (tree/'common.h').write_text('''
__attribute__((always_inline)) static inline int inline_value(int n) {
    return n * 7 + 1;
}
''')
    sources = {
        'first.c': '#include "../../common.h"\nextern int external(int);\nint first(int n) { return external(inline_value(n)); }\n',
        'second.c': '#include "../../common.h"\nint second(int n) { return inline_value(n) - 1; }\n',
        'forbidden.c': 'int forbidden(void) { return 0; }\n',
        'nested/leaf.c': 'int leaf(void) { return 1; }\n',
    }
    objects = []
    for name, content in sources.items():
        source = directory/name
        source.write_text(content)
        output = tmp_path/(source.stem+'.bc')
        subprocess.run(['clang-18', '-g', '-O1', '-emit-llvm', '-c', source, '-o', output], check=True)
        objects.append(output)
    ir = tmp_path/'image.bc'
    subprocess.run(['llvm-link-18', *objects, '-o', ir], check=True)
    raw = subprocess.check_output([reader, ir, '--source-root', tree,
                                   '--kbuild-source', tree, '--kbuild-config', config,
                                   '--kbuild-work', tmp_path/'make'])
    catalog = Components(json.loads(raw))
    driver = catalog.get('kconfig:CONFIG_DRIVER')
    assert {'first', 'second', 'leaf'} <= set(driver['members'])
    assert 'forbidden' not in driver['members']
    assert driver['build_objects'] == ['fs/demo/first.o', 'fs/demo/nested/leaf.o', 'fs/demo/second.o']
    assert driver['declaration_imports'] == ['external']
    assert catalog.get('kconfig:CONFIG_EXTRA')['build_objects'] == ['fs/demo/second.o']
    assert not any(c['id'] == 'kconfig:CONFIG_DISABLED' for c in catalog.list())
    assert catalog.catalog['kconfig_features_complete']
    assert all(row['status'] == 0 for row in catalog.catalog['kbuild_evaluations'])
    inline = next(f for f in catalog.catalog['functions'] if f['function'].endswith(':inline_value'))
    assert inline['units'] == ['fs/demo/first.c', 'fs/demo/second.c']
    assert all(c['id'] != 'object:common.h' for c in catalog.list())
    assert inline['function'] in catalog.get('object:fs/demo/first.c')['members']
    assert inline['function'] in catalog.get('object:fs/demo/second.c')['members']


def test_generated_sources_require_selected_object_declarations(reader, tmp_path):
    tree = tmp_path/'source'
    directory = tree/'driver'
    directory.mkdir(parents=True)
    (tree/'scripts').mkdir()
    (tree/'scripts/Kbuild.include').write_text('')
    (directory/'Makefile').write_text('obj-$(CONFIG_FEATURE) += generated.o\n')
    config = tmp_path/'kernel.config'
    config.write_text('CONFIG_FEATURE=y\n')
    objects = []
    for name in ['generated', 'undeclared']:
        source = directory/(name+'.c')
        source.write_text('int '+name+'(int n) { return n + 1; }\n')
        output = tmp_path/(name+'.bc')
        subprocess.run(['clang-18', '-g', '-O1', '-emit-llvm', '-c', source, '-o', output], check=True)
        source.unlink()
        objects.append(output)
    ir = tmp_path/'image.bc'
    subprocess.run(['llvm-link-18', *objects, '-o', ir], check=True)
    result = json.loads(subprocess.check_output([
        reader, ir, '--source-root', tree, '--kbuild-source', tree,
        '--kbuild-config', config, '--kbuild-work', tmp_path/'make']))
    catalog = Components(result)
    assert catalog.get('kconfig:CONFIG_FEATURE')['members'] == ['generated']
    assert result['kbuild_generated_units'] == ['driver/generated.c']
    assert result['kbuild_unmapped_units'] == ['driver/undeclared.c']
    assert not result['kconfig_features_complete']


def test_failed_build_directory_preserves_other_feature_groups(reader, tmp_path):
    tree = tmp_path/'source'
    (tree/'scripts').mkdir(parents=True)
    (tree/'scripts/Kbuild.include').write_text('')
    config = tmp_path/'kernel.config'
    config.write_text('CONFIG_GOOD=y\nCONFIG_BROKEN=y\n')
    objects = []
    for name in ['good', 'broken']:
        directory = tree/name
        directory.mkdir()
        (directory/'Makefile').write_text(
            ('include missing-build-input.mk\n' if name == 'broken' else '') +
            'obj-$(CONFIG_'+name.upper()+') += member.o\n')
        source = directory/'member.c'
        source.write_text('int '+name+'(int n) { return n + 1; }\n')
        output = tmp_path/(name+'.bc')
        subprocess.run(['clang-18', '-g', '-O1', '-emit-llvm', '-c', source, '-o', output], check=True)
        objects.append(output)
    ir = tmp_path/'image.bc'
    subprocess.run(['llvm-link-18', *objects, '-o', ir], check=True)
    result = json.loads(subprocess.check_output([
        reader, ir, '--source-root', tree, '--kbuild-source', tree,
        '--kbuild-config', config, '--kbuild-work', tmp_path/'make']))
    assert Components(result).get('kconfig:CONFIG_GOOD')['members'] == ['good']
    assert any(e['status'] for e in result['kbuild_evaluations'])
    assert not result['kconfig_features_complete']

    # An included conditional part of an actual composite object must stay
    # explicit when its Kconfig attribution has not been instrumented.
    (tree/'broken/Makefile').write_text('obj-y := part.o\ninclude $(src)/parts.mk\n')
    (tree/'broken/parts.mk').write_text('part-$(CONFIG_BROKEN) += member.o\n')
    result = json.loads(subprocess.check_output([
        reader, ir, '--source-root', tree, '--kbuild-source', tree,
        '--kbuild-config', config, '--kbuild-work', tmp_path/'make-included']))
    assert Components(result).get('kconfig:CONFIG_GOOD')['members'] == ['good']
    assert any(e['reason'] == 'config_object_assignment_in_included_makefile'
               for e in result['kbuild_unresolved'])
    assert not result['kconfig_features_complete']


def test_observed_type_users_are_joined_without_granting_ownership(tmp_path):
    source = tmp_path/'types.c'
    source.write_text('''
struct private_state { int pad, value; };
struct shared_state { long pad; int value; };
struct read_state { long pad[2]; int value; };
struct first_ops { int (*run)(struct private_state *, struct shared_state *, struct read_state *); };
struct second_ops { void (*run)(struct shared_state *); };
__attribute__((noinline)) static void clear(struct private_state *p) {
    if (p->value) __builtin_memset(p, 0, sizeof(*p));
}
int first(struct private_state *p, struct shared_state *s, struct read_state *r) {
    clear(p); p->value = 1; s->value = 2; return r->value;
}
void second(struct shared_state *s) { s->value = 3; }
int outside_reader(struct private_state *p) { return p->value; }
void outside_writer(struct read_state *r) { r->value = 4; }
const struct first_ops first_table = {first};
const struct second_ops second_table = {second};
''')
    ir, btf = tmp_path/'types.bc', tmp_path/'types.o'
    subprocess.run(['clang-18', '-g', '-O0', '-Xclang', '-disable-O0-optnone',
                    '-emit-llvm', '-c', source, '-o', ir], check=True)
    subprocess.run(['opt-18', '-passes=mem2reg', ir, '-o', ir], check=True)
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O0', '-c', source, '-o', btf], check=True)
    # Exercise the complete automatic library path, including the existing
    # E2 pass and libbpf BTF reader, rather than supplying invented facts.
    catalog = Components.discover(ir, work=tmp_path/'work', source_root=tmp_path, btf=btf, elf=btf)
    first = catalog.get('operations:first_table')
    assert set(first['members']) == {'first', 'clear'}
    assert first['observed_writer_candidates'] == ['private_state']
    assert first['shared_or_unresolved_write_types'] == ['shared_state']
    assert set(first['read_type_versions']) == {'private_state', 'read_state'}
    assert set(first['write_type_versions']) == {'private_state', 'shared_state'}
    assert all(first['write_type_versions'].values())
    assert catalog.get('operations:second_table')['observed_writer_candidates'] == []
    assert catalog.get('object:types.c')['observed_writer_candidates'] == ['private_state', 'read_state', 'shared_state']
    facts = catalog.catalog['type_accesses']
    private = next(t for t in facts['types'] if t['type'] == 'private_state')
    assert private['writers'] == ['clear', 'first']
    assert private['readers'] == ['clear', 'outside_reader']
    assert facts['bulk_access_records'] >= 2
    assert not facts['complete'] and not facts['allocation_ownership_complete']
    assert all(not c['owned_types'] and not c['owned_types_complete'] and not c['replaceable'] for c in catalog.list())
    catalog.report(tmp_path/'out')
    assert (tmp_path/'out/component-types.csv').is_file()
    listed = json.loads(subprocess.check_output([
        'python3', ROOT/'tools/rt.py', 'components', 'list', '--catalog', tmp_path/'out/catalog.json.gz',
        '--name', 'operations:first_table']))
    assert listed == first
    facts_directory = next((tmp_path/'work').glob('type-facts-*'))
    # The existing folded-source-type trap must suppress even a single
    # observed writer candidate. Exercise the structured E2 ambiguity record.
    with next(facts_directory.glob('*.tsv')).open('a') as stream:
        stream.write('E2IR\tidentity_ambiguous\tfixture\tfirst\tprivate_state\tvalue\n')
    command = [tmp_path/'work/component-discovery', ir, '--source-root', tmp_path,
               '--type-facts', facts_directory, '--btf', btf, '--elf', btf]
    ambiguous = Components(json.loads(subprocess.check_output(command)))
    assert not ambiguous.get('operations:first_table')['observed_writer_candidates']
    assert 'private_state' in ambiguous.get('operations:first_table')['shared_or_unresolved_write_types']
    # Reusing a work directory through the command must not merge old facts
    # (including the ambiguity above) into a fresh analysis of this image.
    subprocess.run(['python3', ROOT/'tools/rt.py', 'components', 'discover', '--ir', ir,
                    '--btf', btf, '--elf', btf, '--source-root', tmp_path,
                    '--work', tmp_path/'work', '--out', tmp_path/'command-out'], check=True)
    fresh = Components.open(tmp_path/'command-out/catalog.json.gz')
    assert fresh.catalog == catalog.catalog
    # Missing layouts remain visible as null versions, with no candidates.
    other = tmp_path/'unrelated.c'
    other.write_text('struct unrelated { long value; }; long other(struct unrelated *p) { return p->value; }\n')
    other_btf = tmp_path/'unrelated.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O0', '-c', other, '-o', other_btf], check=True)
    missing = Components(json.loads(subprocess.check_output([
        *command[:-4], '--btf', other_btf, '--elf', other_btf])))
    assert set(missing.get('operations:first_table')['write_type_versions'].values()) == {None}
    assert all(not c['observed_writer_candidates'] for c in missing.list())
