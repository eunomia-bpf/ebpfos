"""F7: derive stores from real IR/BTF and check peer admission before effects."""
import json
import ctypes
import re
import subprocess
from pathlib import Path

from tests.toolchain import libbpf
from verifier.runtime.link.state_contract import admit
import pytest

ROOT = Path(__file__).resolve().parents[3]


def run(argv, **kwargs):
    result = subprocess.run(list(map(str, argv)), capture_output=True, text=True, **kwargs)
    assert result.returncode == 0, (argv, result.stdout, result.stderr)
    return result


def test_derived_state_admission(tmp_path):
    run(['make', '-C', ROOT / 'verifier', 'state-reader',
         'LIBBPF_A=' + str(libbpf())])
    reader = ROOT / '.build/verifier/state-contract'
    base = '''struct state { unsigned value, other; };
void change(struct state *p, unsigned v) { p->value = v & MASK; }
'''
    spec = dict(symbol='original', object='shared-object', record='state',
                protocol='owner lock held; original reference retained',
                functions=['change'], fields=[dict(name='value', meaning='priority class',
                                                   minimum='0', maximum='7')])
    for name, mask in [('original', 7), ('compatible', 3), ('incompatible', 15)]:
        source = tmp_path / (name + '.c')
        code = base.replace('MASK', str(mask))
        if name == 'original':
            code = 'static const unsigned next[8]={1,2,3,4,5,6,7,0};\n' + code.replace('v & 7', 'next[p->value]')
        source.write_text(code)
        run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', source.with_suffix('.bc')])
        run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', source, '-o', source.with_suffix('.o')])
        declaration = dict(spec, symbol=name,
                           fields=[dict(spec['fields'][0], maximum='7' if name == 'original' else '15')])
        path = tmp_path / (name + '.json')
        path.write_text(json.dumps(declaration))
        run([reader, '--input', source.with_suffix('.bc'), '--btf', source.with_suffix('.o'),
             '--spec', path, '--output', tmp_path / (name + '.h')])
        run([reader, '--input', source.with_suffix('.bc'), '--btf', source.with_suffix('.o'),
             '--spec', path, '--json-output', '--output', tmp_path / (name + '.summary.json')])
    # The old method uses an eight-entry successor table. Merely declaring
    # that it accepts sixteen input states cannot make its read safe.
    unsafe_spec = dict(spec, fields=[dict(spec['fields'][0], maximum='15')])
    unsafe_path = tmp_path / 'unsafe-index.json'
    unsafe_path.write_text(json.dumps(unsafe_spec))
    unsafe = subprocess.run([str(reader), '--input', str(tmp_path / 'original.bc'),
                             '--btf', str(tmp_path / 'original.o'), '--spec', str(unsafe_path),
                             '--output', str(tmp_path / 'unsafe-index.h')], capture_output=True)
    assert unsafe.returncode and b'input invariant' in unsafe.stderr
    # The checker must retain an input range already used by the original
    # compiler; a wider side declaration cannot erase it before comparison.
    ir = run(['llvm-dis-18', tmp_path / 'original.bc', '-o', '-']).stdout
    metadata_id = max(map(int, re.findall(r'^!(\d+) =', ir, re.M))) + 1
    line = re.search(r'^\s*%[^\n]* = load i32, ptr [^\n]+', ir, re.M).group()
    constrained = re.sub(r', !range !\d+', '', line) + f', !range !{metadata_id}'
    assumed = tmp_path / 'assumed-input.ll'
    assumed.write_text(ir.replace(line, constrained, 1) + f'\n!{metadata_id} = !{{i32 0, i32 4}}\n')
    run(['llvm-as-18', assumed, '-o', assumed.with_suffix('.bc')])
    mismatch = subprocess.run([str(reader), '--input', str(assumed.with_suffix('.bc')),
                              '--btf', str(tmp_path / 'original.o'), '--spec', str(tmp_path / 'original.json'),
                              '--output', str(tmp_path / 'assumed-input.h')], capture_output=True)
    assert mismatch.returncode and b'source range assumption' in mismatch.stderr
    # Byte aliasing can store non-boolean representations. A declaration may
    # not broaden a BTF boolean's valid representation to hide that write.
    boolean = tmp_path / 'boolean.c'
    boolean.write_text('struct state { _Bool value; };\nvoid change(struct state *p, unsigned v)'
                       ' { *(unsigned char *)&p->value = v & 7; }\n')
    run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', boolean, '-o', boolean.with_suffix('.bc')])
    run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', boolean, '-o', boolean.with_suffix('.o')])
    bool_bad = subprocess.run([str(reader), '--input', str(boolean.with_suffix('.bc')),
                               '--btf', str(boolean.with_suffix('.o')), '--spec', str(tmp_path / 'original.json'),
                               '--output', str(tmp_path / 'boolean.h')], capture_output=True)
    assert bool_bad.returncode and b'BTF boolean representation' in bool_bad.stderr
    # A store omitted from the declared shared field set must be found in IR.
    extra = tmp_path / 'extra.c'
    extra.write_text(base.replace('MASK', '7').replace('p->value =', 'p->other ='))
    run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', extra, '-o', extra.with_suffix('.bc')])
    bad = subprocess.run([str(reader), '--input', str(extra.with_suffix('.bc')),
                          '--btf', str(tmp_path / 'original.o'), '--spec', str(tmp_path / 'original.json'),
                          '--output', str(tmp_path / 'extra.h')], capture_output=True)
    assert bad.returncode and b'undeclared field access' in bad.stderr
    # Equal allocation sizes cannot hide a source/BTF field offset mismatch.
    swapped = tmp_path / 'swapped.c'
    swapped.write_text(base.replace('MASK', '7').replace('value, other', 'other, value'))
    run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', swapped, '-o', swapped.with_suffix('.bc')])
    mismatch = subprocess.run([str(reader), '--input', str(swapped.with_suffix('.bc')),
                              '--btf', str(tmp_path / 'original.o'), '--spec', str(tmp_path / 'original.json'),
                              '--output', str(tmp_path / 'swapped.h')], capture_output=True)
    assert mismatch.returncode
    control = tmp_path / 'check.c'
    control.write_text('''#include "state_admission.h"
#include "original.h"
#include "compatible.h"
#include "incompatible.h"
#include <assert.h>
#include <errno.h>
#include <string.h>
static int calls;
int rt_kernel_rule_link(int p, const struct bpf_kernel_rule_version *v, uint32_t n, int cgroup)
{ (void)cgroup;calls++;return 42; }
int main(void) {
 const struct rt_state_contract *good[] = {&original, &compatible};
 const struct rt_state_contract *bad[] = {&original, &compatible, &incompatible};
 struct rt_state_family family = {good, 2};
 struct rt_state_error error;
 assert(rt_kernel_rule_link_state(1, 0, 1, &family, 1, &error) == 42);
 assert(calls == 1);
 assert(rt_state_compatible(&incompatible, &incompatible, &error) == 0);
 family.versions = bad;family.count = 3;
 assert(rt_kernel_rule_link_state(1, 0, 1, &family, 1, &error) == -1);
 assert(errno == EPROTO && calls == 1);
 assert(!strcmp(error.reason, "writer leaves peer invariant"));
 /* Independent component families can name the same live object. Splitting
  * the incompatible writer into its own family must not publish it. */
 const struct rt_state_contract *alone[] = {&incompatible};
 struct rt_state_family split[] = {{good, 2}, {alone, 1}};
 assert(rt_kernel_rule_link_state(1, 0, 1, split, 2, &error) == -1);
 assert(errno == EPROTO && calls == 1);
 assert(!strcmp(error.reason, "writer leaves peer invariant"));
 const struct rt_state_contract *peer[] = {&compatible};
 split[1].versions = peer;
 assert(rt_kernel_rule_link_state(1, 0, 1, split, 2, &error) == 42);
 assert(calls == 2);
 /* An independent object may use a wider state range. Domain grouping must
  * cross interleaved fragments without conflating different allocations. */
 struct rt_state_contract other = incompatible;other.object = "other-object";
 const struct rt_state_contract *independent[] = {&other};
 struct rt_state_family interleaved[] = {{good, 2}, {independent, 1}, {peer, 1}};
 assert(rt_kernel_rule_link_state(1, 0, 1, interleaved, 3, &error) == 42);
 assert(calls == 3);
 interleaved[2].versions = alone;
 assert(rt_kernel_rule_link_state(1, 0, 1, interleaved, 3, &error) == -1);
 assert(errno == EPROTO && calls == 3);
 /* Post-state compatibility alone is insufficient for current data. A
  * read-only original can retain 4..7 even if future writes stay in 0..3. */
 struct rt_state_field readonly = original.fields[0], narrow = compatible.fields[0];
 readonly.writes = 0;narrow.accept_max = 3;
 struct rt_state_contract reader = original, entrant = compatible;
 reader.fields = &readonly;entrant.fields = &narrow;
 assert(rt_state_compatible(&reader, &entrant, &error) == 0);
 assert(rt_state_admit_peer(&reader, &entrant, &error) == -1);
 assert(!strcmp(error.reason, "original invariant does not establish peer entry"));
 struct rt_state_contract changed = compatible;
 changed.protocol = "different lock";
 assert(rt_state_compatible(&original, &changed, &error) == -1);
 changed = compatible;changed.layout = "different offset";
 assert(rt_state_compatible(&original, &changed, &error) == -1);
 struct rt_state_field field = compatible.fields[0];
 field.meaning = "unrelated units";changed = compatible;changed.fields = &field;
 assert(rt_state_compatible(&original, &changed, &error) == -1);
 field = compatible.fields[0];field.accept_max = 3;
 assert(rt_state_compatible(&original, &changed, &error) == -1);
 return 0;
}
''')
    run(['clang-18', '-D__EXPORTED_HEADERS__', '-Wall', '-Wextra', '-Wno-unused-parameter', '-Werror',
         '-I', ROOT / 'verifier/runtime/link', '-I', ROOT / 'runtime/link', '-I', ROOT / 'kernel/include/uapi',
         control, ROOT / 'verifier/runtime/link/state_contract.c', ROOT / 'verifier/runtime/link/state_admission.c',
         '-o', tmp_path / 'check'])
    run([tmp_path / 'check'])
    run(['clang-18', '-shared', '-fPIC', ROOT / 'verifier/runtime/link/state_contract.c',
         '-o', tmp_path / 'state.so'])
    library = ctypes.CDLL(str(tmp_path / 'state.so'), use_errno=True)
    summaries = {name: json.loads((tmp_path / (name + '.summary.json')).read_text())
                 for name in ('original', 'compatible', 'incompatible')}
    admit(library, [[summaries['original'], summaries['compatible']]])
    # Reversing the baseline would assume a wider current-state set than the
    # old reader accepts, despite safe writes in either direction.
    with pytest.raises(OSError, match='does not establish peer entry'):
        admit(library, [[summaries['compatible'], summaries['original']]])
    with pytest.raises(OSError, match='writer leaves peer invariant'):
        admit(library, [[summaries['original'], summaries['compatible'], summaries['incompatible']]])
    admit(library, [[summaries['original']], [summaries['compatible']]])
    with pytest.raises(OSError, match='writer leaves peer invariant'):
        admit(library, [[summaries['original']], [summaries['incompatible']]])
    independent = dict(summaries['incompatible'], object='other-object')
    admit(library, [[summaries['original']], [independent], [summaries['compatible']]])
    with pytest.raises(OSError, match='writer leaves peer invariant'):
        admit(library, [[summaries['original']], [independent], [summaries['incompatible']]])
    with pytest.raises(OSError, match='does not establish peer entry'):
        admit(library, [[summaries['compatible']], [summaries['original']]])
