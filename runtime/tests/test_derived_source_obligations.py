"""Configured source facts are image inputs, never pre-compiler refusal gates."""
import json
import os
import subprocess
from pathlib import Path

import pytest
from tests.toolchain import build, libbpf

ROOT = Path(__file__).resolve().parents[2]


def derive_fixture(arguments, **kwargs):
    """Exercise conditional metadata under explicit fixture context assumptions.

    Binding candidates come from the shared LLVM/table reader. These labels
    describe the test environment; they do not prove kernel dispatch contexts.
    Production without a complete domain fact retains every execution kind.
    """
    paths = set()
    for index, arg in enumerate(arguments[:-1]):
        if arg == '--source-facts':
            paths.add(Path(arguments[index + 1]).resolve())
        elif arg == '--source-facts-root':
            paths.update(p.resolve() for p in Path(arguments[index + 1]).rglob('*.source-facts.json'))
    nodes = []
    reader = build('binding_domains.cpp')
    # Explicit assumptions for the controlled interrupt/boot fixtures only.
    fixture_kinds = dict(soft='softirq', hard='hardirq', nmi='nmi', late_boot='boot',
        field_irq='hardirq', union_irq='hardirq', bound_irq='hardirq', excluded_irq='hardirq',
        opaque_irq='hardirq', external_irq='hardirq', local_irq='hardirq', incomplete_irq='hardirq',
        slot_irq='hardirq', flag_handler='hardirq', handler='hardirq')
    for path in sorted(paths):
        facts = json.loads(path.read_text())
        if not facts:
            continue
        source = Path(facts[0]['translation_unit'])
        ir = path.with_name(path.name + '.fixture-contexts.bc')
        subprocess.run(['clang-18', '-O0', '-g', '-emit-llvm', '-c',
                        '-I' + str(ROOT / 'kernel/include/linux'), source, '-o', ir], check=True)
        graph = json.loads(subprocess.check_output([reader, ir]))
        candidates = {node['function'] for node in graph['nodes'] if node['address_taken']}
        for row in facts:
            name = row['function']
            kinds = [fixture_kinds.get(name, 'task')] if name in candidates else []
            nodes.append(dict(unit=str(path), function=name, context_complete=True,
                              entry_contexts=[dict(kind=kind, sleepable=(kind == 'task')) for kind in kinds]))
    model = Path(arguments[arguments.index('--output') + 1]).with_suffix('.fixture-contexts.json')
    model.write_text(json.dumps(dict(nodes=nodes, scope='explicit fixture assumptions; not physical discovery')))
    return subprocess.run([*arguments, '--binding-domains', model], **kwargs)

SOURCE = r'''
struct state { unsigned value; unsigned references; };
struct file_operations { long (*unlocked_ioctl)(struct state *); };
enum hrtimer_mode { HRTIMER_MODE_SOFT = 4, HRTIMER_MODE_HARD = 8 };
extern void timer_init_key(void *, void (*)(void *), unsigned);
extern void hrtimer_setup(void *, void (*)(void *), int, enum hrtimer_mode);
extern void request_nmi(int, void (*)(void *), int, const char *, void *);
extern void spin_lock(void *);
extern void spin_unlock(void *);
extern long second_unit(struct state *);
static long task(struct state *s) { spin_lock(s); s->value=3; spin_unlock(s); return second_unit(s); }
static const struct file_operations table = { .unlocked_ioctl=task };
static unsigned guard;
static void soft(void *s) { spin_lock(s); guard++; spin_unlock(s); }
static void hard(void *s) { soft(s); }
static void nmi(void *s) { soft(s); }
static void late_boot(void *s) { soft(s); }
static void (*init)(void *) __attribute__((section(".initcall6.init"),used))=late_boot;
void registrations(void *p) {
 timer_init_key(p,soft,0);
 hrtimer_setup(p,hard,0,HRTIMER_MODE_HARD);
 request_nmi(0,nmi,0,"test",p);
}
const struct file_operations *expose(void) { return &table; }
'''


@pytest.fixture(scope='module')
def artifacts(tmp_path_factory):
    work = tmp_path_factory.mktemp('derived-obligations')
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    paths = []
    for name, source in [('first', SOURCE), ('second', 'struct state { unsigned value; unsigned references; }; long second_unit(struct state *s) { if (s->value) return second_unit(s); return s->value; }')]:
        src = work / (name + '.c')
        src.write_text(source)
        facts = work / (name + '.json')
        subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                        '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                        '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts,
                        src], check=True)
        paths.append(facts)
    obj = work / 'types.o'
    subprocess.run(['clang-18', '-O1', '-g', '-c', work/'first.c', '-o', obj], check=True)
    subprocess.run(['pahole', '-J', obj], check=True)
    out, header = work/'derived.json', work/'entries.h'
    derive_fixture([tool, '--btf', obj, '--output', out, '--entry-header', header,
                    *[arg for path in paths for arg in ['--source-facts', path]]], check=True)
    for name, extra in [('plain', []), ('observed', ['-Xclang', '-load', '-Xclang', plugin,
            '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects'])]:
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', work/'first.c',
                        *extra, '-o', work/(name+'.bc')], check=True)
    subprocess.run(['llvm-diff-18', work/'plain.bc', work/'observed.bc'], check=True)
    assert (work/'observed.bc.source-facts.json.types.json').exists()
    return work, json.loads(out.read_text())


def test_recorded_fixture_contexts_use_shared_cross_unit_closure(artifacts):
    _, result = artifacts
    functions = {row['name']: row for row in result['functions']}
    assert functions['task']['contexts'] == ['task']
    assert functions['second_unit']['contexts'] == ['task']
    assert functions['second_unit']['id'] in functions['second_unit']['callees']
    assert functions['hard']['contexts'] == ['hardirq']
    assert functions['nmi']['contexts'] == ['nmi']
    assert functions['late_boot']['contexts'] == ['boot']
    assert set(functions['soft']['contexts']) == {'softirq', 'hardirq', 'nmi', 'boot'}
    assert any(row['reason'] == 'source body unavailable' and row['callee'] == 'spin_lock'
               for row in result['unresolved'])


def test_ordered_cfg_and_type_users_are_retained(artifacts):
    _, result = artifacts
    task = next(row for row in result['functions'] if row['name'] == 'task')
    cfg = task['source']['derived_cfg']
    assert cfg['complete']
    events = [event for block in cfg['blocks'] for event in block['events']]
    operations = [event['operation'] for event in events]
    assert 'store' in operations
    assert [event['callee'] for event in events if event['operation'] == 'call'] == [
        'spin_lock', 'spin_unlock', 'second_unit']
    record = next(row for row in result['types'] if row['name'] == 'state' and 'fields' in row)
    assert record['shape_btf_ids']
    field = next(row for row in record['fields'] if row['name'] == 'value')
    assert any(user['operation'] == 'store' and user['function'] == task['id'] for user in field['source_users'])
    assert any(row['name'] == 'guard' and row['zero_initialized'] for row in result['globals'])


def test_build_directory_intake_covers_all_units_once(artifacts):
    work, _ = artifacts
    # Reuse real Clang facts in a nested configured build, including an
    # overlapping root and explicit input. Companion files are not units.
    root = work/'configured-build'
    for name in ['first', 'second']:
        target = root/name/'unit.o.source-facts.json'
        target.parent.mkdir(parents=True)
        target.write_bytes((work/(name+'.json')).read_bytes())
        Path(str(target)+'.types.json').write_bytes((work/(name+'.json.types.json')).read_bytes())
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    out = work/'directory-derived.json'
    derive_fixture([tool, '--btf', work/'types.o', '--output', out,
                    '--source-facts-root', root, '--source-facts-root', root/'first',
                    '--source-facts', root/'first/unit.o.source-facts.json'], check=True)
    result = json.loads(out.read_text())
    functions = result['functions']
    assert len({row['id'] for row in functions}) == len(functions)
    assert sorted(row['name'] for row in functions) == sorted(row['name'] for row in artifacts[1]['functions'])
    second = next(row for row in functions if row['name'] == 'second_unit')
    assert second['contexts'] == ['task']


def test_resource_solver_covers_loops_joins_and_lifetime_loss(tmp_path):
    binary = tmp_path/'resource-flow'
    subprocess.run(['clang++-18', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                    ROOT/'tools/componentizer/effects/test_derived_resource_flow.cpp',
                    '-o', binary], check=True)
    subprocess.run([binary], check=True)


def test_resource_summaries_bind_source_arguments_across_units(artifacts):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    declarations = '''
struct raw_spinlock { int state; };
struct object { struct raw_spinlock guard; unsigned value; };
extern void acquire(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void release(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_release:p")));
extern void hold(struct raw_spinlock *p);
extern void unhold(struct raw_spinlock *p);
'''
    sources = [declarations+'''
void hold(struct raw_spinlock *p) { acquire(p); }
void unhold(struct raw_spinlock *p) { release(p); }
void recreate(struct raw_spinlock *p) { release(p); acquire(p); }
''', declarations+'''
extern void recreate(struct raw_spinlock *p);
void balanced(struct object *p) { hold(&p->guard); p->value=1; unhold(&p->guard); }
void loop(struct object *p, int n) { while(n--) { hold(&p->guard); p->value=1; unhold(&p->guard); } }
void conditional(struct object *p, int n) { if(n) hold(&p->guard); p->value=1; unhold(&p->guard); }
void caller_recreate(struct raw_spinlock *p) { recreate(p); }
void rebind(struct raw_spinlock *p, struct raw_spinlock *q) { acquire(p); p=q; release(p); }
void two_roots(struct raw_spinlock *p, struct raw_spinlock *q) { acquire(p); acquire(q); release(q); release(p); }
void aliases(struct object *p) { struct raw_spinlock *q=&p->guard; hold(q); unhold(q); }
struct file_operations { void (*run)(struct object *); };
const struct file_operations resource_operations = { .run = balanced };
''']
    paths = []
    for i, source in enumerate(sources):
        src, facts = work/f'resources-{i}.c', work/f'resources-{i}.json'
        src.write_text(source)
        subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                        '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                        '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts,
                        src], check=True)
        paths.append(facts)
    out = work/'resource-derived.json'
    derive_fixture([tool, '--btf', work/'types.o', '--output', out,
                    *[arg for path in paths for arg in ['--source-facts', path]]], check=True)
    result = json.loads(out.read_text())
    rows = {r['name']: r['resources'] for r in result['functions']}
    for name in ['balanced', 'loop']:
        assert rows[name]['complete'], rows[name]
        assert not rows[name]['required'] and not rows[name]['acquired']
        assert rows[name]['excluded'] == ['arg:0->guard']
    assert rows['hold']['acquired'] == ['arg:0']
    assert rows['unhold']['required'] == rows['unhold']['released'] == ['arg:0']
    assert rows['caller_recreate']['required'] == rows['caller_recreate']['invalidated'] == ['arg:0']
    assert not rows['conditional']['complete']
    # A proven read-only local alias binds the same source object. Mutated
    # parameters and potentially aliasing roots retain their obligations.
    assert rows['aliases']['complete']
    assert rows['aliases']['excluded'] == ['arg:0->guard']
    assert not rows['rebind']['complete']
    assert not rows['two_roots']['complete']
    site = next(r for r in rows['balanced']['accesses'] if r['event']['operation'] == 'store')
    block = next(b for b in rows['balanced']['blocks'] if b['id'] == site['block'])
    assert site['held'] == ['arg:0->guard']
    assert rows['balanced']['kinds'] == {'arg:0->guard': 'spin'}
    assert rows['balanced']['certificates']
    import ctypes
    from runtime.link.context_contract import admit
    library = work/'source-context-check.so'
    subprocess.run(['clang-18', '-std=gnu11', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    # Admission starts at automatically discovered bindings and checks their
    # complete source closure. Unreached diagnostics do not gate this link.
    admit(library, result)
    import copy
    invalid = copy.deepcopy(result)
    row = next(r for r in invalid['functions'] if r['name'] == 'hold')
    row['resources']['complete'] = False
    with pytest.raises(OSError, match='unresolved source context obligations'):
        admit(library, invalid)
    unsafe = copy.deepcopy(result)
    row = next(r for r in unsafe['functions'] if r['name'] == 'balanced')
    for variant in row['resources']['certificates']:
        variant['functions'][0]['blocks'][0]['steps'].append({'operation': 'sleep'})
    with pytest.raises(OSError, match='atomic context'):
        admit(library, unsafe)


def test_f7_takes_all_scalar_source_users_and_derives_its_protocol(artifacts):
    import ctypes
    from runtime.link.state_contract import admit as admit_state
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    state_tool = build('effects/state_contract.cpp')
    summaries = []
    for label, mask in [('original', 7), ('peer', 3)]:
        source, facts = work/(label+'-state.c'), work/(label+'-state.source-facts.json')
        source.write_text('struct shared { unsigned value, other; };\n'
                          'void first(struct shared *p, unsigned v) { p->value = v & '+str(mask)+'; }\n'
                          'void second(struct shared *p) { p->other = 3; }\n')
        obj, ir = source.with_suffix('.o'), source.with_suffix('.bc')
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', ir,
                        '-Xclang', '-load', '-Xclang', plugin,
                        '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                        '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts], check=True)
        subprocess.run(['clang-18', '-O1', '-g', '-c', source, '-o', obj], check=True)
        subprocess.run(['pahole', '-J', obj], check=True)
        derived = work/(label+'-state.derived.json')
        derive_fixture([tool, '--btf', obj, '--source-facts', facts, '--output', derived], check=True)
        document = json.loads(derived.read_text())
        record = next(r for r in document['types'] if r['name'] == 'shared')
        assert record['derived_protocol']['memory_users_complete']
        assert record['derived_protocol']['functions'] == ['first', 'second']
        # No per-type function list or owner-provided protocol is supplied.
        spec = dict(symbol=label, object='shared-state', record='shared', fields=[
            dict(name=name, meaning=name, minimum='0', maximum='7') for name in ['value', 'other']])
        declaration, out = work/(label+'-state.spec.json'), work/(label+'-state.contract.json')
        declaration.write_text(json.dumps(spec))
        command = [state_tool, '--input', ir, '--btf', obj, '--spec', declaration,
                   '--source-obligations', derived, '--json-output', '--output', out]
        subprocess.run(command, check=True)
        summaries.append(json.loads(out.read_text()))
        # A writer cannot be hidden by omitting its field or selecting only
        # another source function. The source join supplies both users.
        spec['functions'] = ['first']
        spec['fields'] = spec['fields'][:1]
        declaration.write_text(json.dumps(spec))
        refused = subprocess.run(command, capture_output=True)
        assert refused.returncode and b'undeclared field access' in refused.stderr
        # Raw pointer aliases are beyond this direct scalar-user proof.
        # Preserve the missing fact rather than trusting the producer label.
        record['derived_protocol']['memory_users_complete'] = False
        derived.write_text(json.dumps(document))
        refused = subprocess.run(command, capture_output=True)
        assert refused.returncode and b'unresolved source resource or lifetime protocol' in refused.stderr
    assert summaries[0]['protocol'] == summaries[1]['protocol']
    library = work/'derived-state-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/state_contract.c', '-o', library], check=True)
    admit_state(ctypes.CDLL(str(library), use_errno=True), [summaries])


@pytest.fixture(scope="module")
def private_writer_contract(artifacts):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    state_tool = build('effects/state_contract.cpp')
    facts, modules = [], []
    for label, mask in [('low', 7), ('high', 255)]:
        source = work/(label+'-private.c')
        source.write_text('struct shared { unsigned value; };\n'
                          '__attribute__((used,noinline)) static void writer(struct shared *p, unsigned v)'
                          ' { p->value = v & '+str(mask)+'; }\n')
        sidecar, ir = source.with_suffix('.json'), source.with_suffix('.bc')
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', ir,
                        '-Xclang', '-load', '-Xclang', plugin,
                        '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                        '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', sidecar], check=True)
        facts.append(sidecar)
        modules.append(ir)
    linked = work/'private-writers.bc'
    subprocess.run(['llvm-link-18', *modules, '-o', linked], check=True)
    obj = work/'private-writers.o'
    subprocess.run(['clang-18', '-O1', '-g', '-c', work/'low-private.c', '-o', obj], check=True)
    subprocess.run(['pahole', '-J', obj], check=True)
    derived = work/'private-writers.derived.json'
    derive_fixture([tool, '--btf', obj, '--output', derived,
                    *[arg for path in facts for arg in ['--source-facts', path]]], check=True)
    spec, out = work/'private-writers.spec.json', work/'private-writers.contract.json'
    spec.write_text(json.dumps(dict(symbol='copies', object='shared-state', record='shared', fields=[
        dict(name='value', meaning='value', minimum='0', maximum='7')])))
    subprocess.run([state_tool, '--input', linked, '--btf', obj, '--spec', spec,
                    '--source-obligations', derived, '--json-output', '--output', out], check=True)
    summary = json.loads(out.read_text())
    return work, summary


def test_f7_checks_every_linked_copy_of_a_private_source_writer(private_writer_contract):
    work, summary = private_writer_contract
    # LLVM keeps the source name in debug information while renaming the
    # second internal body. Every emitted copy must contribute its writes.
    assert summary['fields'][0]['write_max'] == '255', summary
    import ctypes
    from runtime.link.state_contract import admit as admit_state
    library = work/'private-state-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/state_contract.c', '-o', library], check=True)
    with pytest.raises(OSError):
        admit_state(ctypes.CDLL(str(library), use_errno=True), [[summary, summary]])


@pytest.fixture(scope='module')
def source_sleep_contracts(artifacts):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source, facts = work/'sleep.c', work/'sleep.source-facts.json'
    source.write_text(r'''
#define might_sleep() do {} while (0)
#define might_sleep_if(x) do { if (x) {} } while (0)
#define lockdep_assert_irqs_disabled() do {} while (0)
#define lockdep_assert_irqs_enabled() do {} while (0)
void might_fault(void) {}
extern int condition;
struct raw_spinlock { int held; };
extern void acquire(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void release(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_release:p")));
void before_lock(struct raw_spinlock *p) { might_sleep(); acquire(p); release(p); }
void under_lock(struct raw_spinlock *p) { acquire(p); might_sleep(); release(p); }
void after_lock(struct raw_spinlock *p) { acquire(p); release(p); might_sleep(); }
void fault_under_lock(struct raw_spinlock *p) { acquire(p); might_fault(); release(p); }
#define locked_fault(p) do { acquire(p); might_fault(); release(p); } while (0)
void nested_fault_under_lock(struct raw_spinlock *p) { locked_fault(p); }
void conditional(struct raw_spinlock *p) { acquire(p); might_sleep_if(condition); release(p); }
#define barrier() __asm__ __volatile__("" ::: "memory")
void barrier_balanced(struct raw_spinlock *p) { acquire(p); barrier(); release(p); }
void barrier_leaf(void) { barrier(); }
void barrier_call(struct raw_spinlock *p) { acquire(p); barrier_leaf(); release(p); }
void barrier_under_lock(struct raw_spinlock *p) { acquire(p); barrier(); might_sleep(); release(p); }
void operand_barrier(struct raw_spinlock *p) { __asm__ __volatile__("" : "+m" (*p)); }
void input_barrier(struct raw_spinlock *p) { __asm__ __volatile__("" : : "r" (p) : "memory"); }
void instruction_barrier(struct raw_spinlock *p) { __asm__ __volatile__("nop" ::: "memory"); }
void branch_barrier(struct raw_spinlock *p) { __asm__ goto("cli; jmp %l0" : : : "memory" : out); out:; }
void flags_barrier(struct raw_spinlock *p) { __asm__ __volatile__(" \n\t" ::: "cc"); }
void irq_off(void) { lockdep_assert_irqs_disabled(); }
void irq_on(void) { lockdep_assert_irqs_enabled(); }
void irq_off_forward(void) { irq_off(); }
void irq_on_forward(void) { irq_on(); }
void irq_off_branch(void) { if (condition) irq_off(); }
void irq_off_loop(void) { while (condition) irq_off(); }
void irq_conflict(void) { lockdep_assert_irqs_enabled(); irq_off(); }
#define irq_nested() do { lockdep_assert_irqs_disabled(); } while (0)
void irq_off_nested(void) { irq_nested(); }
#define irq_nested_on() do { lockdep_assert_irqs_enabled(); } while (0)
void irq_on_nested(void) { irq_nested_on(); }
void irq_opaque(void) { __asm__ __volatile__("cli; sti" ::: "memory"); irq_off(); }
struct file_operations { void (*irq_a)(void); void (*irq_b)(void); void (*irq_c)(void); void (*irq_d)(void); void (*irq_e)(void); void (*irq_f)(void); void (*irq_g)(void); void (*irq_h)(void); void (*irq_i)(void); void (*before)(struct raw_spinlock *); void (*under)(struct raw_spinlock *); void (*after)(struct raw_spinlock *); void (*fault)(struct raw_spinlock *); void (*nested)(struct raw_spinlock *); void (*barrier)(struct raw_spinlock *); void (*sleep_barrier)(struct raw_spinlock *); void (*flags)(struct raw_spinlock *); void (*barrier_call)(struct raw_spinlock *); };
const struct file_operations operations = { irq_off, irq_on, irq_off_forward, irq_on_forward, irq_off_branch, irq_off_loop, irq_conflict, irq_off_nested, irq_on_nested, before_lock, under_lock, after_lock, fault_under_lock, nested_fault_under_lock, barrier_balanced, barrier_under_lock, flags_barrier, barrier_call };
''')
    subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                    '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                    '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts,
                    source], check=True)
    out = work/'sleep.derived.json'
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', out], check=True)
    rows = json.loads(out.read_text())['functions']
    variants = {row['name']: next(c for c in row['resources']['certificates']
                                  if not c['functions'][0]['before']['irq_disabled'])
                for row in rows if row['name'] in ('before_lock', 'under_lock', 'after_lock', 'fault_under_lock', 'nested_fault_under_lock', 'barrier_balanced', 'barrier_under_lock', 'flags_barrier', 'barrier_call') and row['resources']['certificates']}
    # Legacy facts have only a function-level marker. They cannot establish
    # the resource state at that source operation.
    legacy = json.loads(facts.read_text())
    for row in legacy:
        row['derived_cfg'].pop('context_markers_complete', None)
        for block in row['derived_cfg']['blocks']:
            block['events'] = [event for event in block['events'] if event['operation'] != 'context']
    old_facts = work/'sleep-legacy.json'
    old_facts.write_text(json.dumps(legacy))
    Path(str(old_facts)+'.types.json').write_bytes(Path(str(facts)+'.types.json').read_bytes())
    old_result = work/'sleep-legacy.derived.json'
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', old_facts, '--output', old_result], check=True)
    for name, extra in [('plain', []), ('observed', ['-Xclang', '-load', '-Xclang', plugin,
            '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects'])]:
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                        *extra, '-o', work/(name+'-sleep.bc')], check=True)
    subprocess.run(['llvm-diff-18', work/'plain-sleep.bc', work/'observed-sleep.bc'], check=True)
    return work, variants, rows, json.loads(old_result.read_text())['functions']


def test_sleep_markers_use_the_resource_state_at_the_source_point(source_sleep_contracts, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    library = tmp_path/'sleep-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    _, variants, rows, legacy = source_sleep_contracts
    admit(library, variants['before_lock'])
    admit(library, variants['after_lock'])
    for name in ['under_lock', 'fault_under_lock', 'nested_fault_under_lock']:
        with pytest.raises(OSError, match='sleep in atomic context'):
            admit(library, variants[name])
    assert not next(row for row in rows if row['name'] == 'conditional')['resources']['complete']
    for name in ['before_lock', 'under_lock', 'after_lock', 'fault_under_lock', 'nested_fault_under_lock', 'barrier_under_lock']:
        row = next(row for row in legacy if row['name'] == name)
        assert not row['resources']['complete'] and not row['resources']['certificates']


def test_empty_operand_free_assembly_preserves_resource_state(source_sleep_contracts, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    work, variants, rows, _ = source_sleep_contracts
    facts = json.loads((work/"sleep.source-facts.json").read_text())
    barrier = next(row for row in facts if row["function"] == "barrier_balanced")
    assembly = next(event for block in barrier["derived_cfg"]["blocks"]
                    for event in block["events"] if event["operation"] == "assembly")
    assert assembly["context_preserved"] and assembly["clobbers"] == ["memory"]
    for name in ['barrier_balanced', 'barrier_under_lock', 'flags_barrier', 'barrier_call']:
        row = next(row for row in rows if row['name'] == name)
        assert row['resources']['complete'], row['resources']['unresolved']
        assert name in variants
    for name in ['operand_barrier', 'input_barrier', 'instruction_barrier', 'branch_barrier']:
        row = next(row for row in rows if row['name'] == name)
        assert not row['resources']['complete'] and not row['resources']['certificates'], name
    library = tmp_path/'barrier-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    admit(library, variants['barrier_balanced'])
    admit(library, variants['barrier_call'])
    admit(library, variants['flags_barrier'])
    with pytest.raises(OSError, match='sleep in atomic context'):
        admit(library, variants['barrier_under_lock'])


@pytest.fixture(scope='module')
def source_declared_contracts(artifacts):
    return _source_declared_contracts(artifacts, shared=False)


@pytest.fixture(scope='module')
def source_shared_contracts(artifacts):
    return _source_declared_contracts(artifacts, shared=True)


@pytest.fixture(scope='module')
def source_semantic_contracts(artifacts):
    return _source_declared_contracts(artifacts, shared=True, semantic=True)


@pytest.fixture(scope='module')
def source_multiple_contracts(artifacts):
    return _source_declared_contracts(artifacts, shared=True, multiple=True)


def _source_declared_contracts(artifacts, *, shared, multiple=False, semantic=False):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    label = ('semantic-' if semantic else '') + ('multi-' if multiple else '') + ('shared' if shared else 'declared')
    source, facts = work/(label+'.c'), work/(label+'.source-facts.json')
    text = r'''
#include "compiler-context-analysis.h"
token_context_lock(RCU);
extern void primitive_enter(void) __acquires(RCU);
extern void primitive_exit(void) __releases(RCU);
void enter(void) __acquires(RCU);
void enter(void) { primitive_enter(); }
void leave(void) __releases(RCU);
void leave(void) { primitive_exit(); }
void assumption(void) __assumes_ctx_lock(RCU);
void assumption(void) {}
#define nested_assume(lock) __assume_ctx_lock(lock)
void statement(void) { __assume_ctx_lock(RCU); }
void nested_statement(void) { nested_assume(RCU); }
void guarded_assumption(void) { enter(); assumption(); leave(); }
void missing_assumption(void) { assumption(); }
void guarded_statement(void) { enter(); statement(); nested_statement(); leave(); }
void missing_statement(void) { statement(); nested_statement(); }
void requirement(void) __must_hold(RCU);
void requirement(void) {}
void exclusion(void) __must_not_hold(RCU);
void exclusion(void) {}
void pretend_enter(void) __acquires(RCU);
void pretend_enter(void) {}
void pretend_exit(void) __releases(RCU);
void pretend_exit(void) {}
void guarded(void) { enter(); requirement(); leave(); }
void missing(void) { requirement(); }
void excluded(void) { enter(); exclusion(); leave(); }
void unproved(void) { pretend_enter(); requirement(); pretend_exit(); }
int attempt(void) __cond_acquires(true, RCU);
int attempt(void) { return 0; }
void malformed(void) __attribute__((btf_decl_tag("context_require:RCU,")));
void malformed(void) {}
void compound(void) __attribute__((btf_decl_tag("context_require:RCU,(RCU,RCU)")));
void compound(void) {}
extern void unnamed(const struct __ctx_lock_RCU *) __attribute__((btf_decl_tag("context_acquire:")));
void empty_contract(void) { unnamed(RCU); }
// Shared and exclusive spellings must reach every BTF reader, not only the
// source effect extractor. These bodies are compile-only controls.
struct __attribute__((capability("raw_spinlock"))) raw_spinlock { int value; };
extern void raw_enter(struct raw_spinlock *lock) __acquires(lock);
extern void raw_leave(struct raw_spinlock *lock) __releases(lock);
#ifdef CONTEXT_READER_DEFINITIONS
// Definitions retain formal names in native-image BTF. LLVM 18 omits those
// names from extern-only BTF prototypes; consumers must not guess the slot.
void raw_enter(struct raw_spinlock *lock) { }
void raw_leave(struct raw_spinlock *lock) { }
#endif
unsigned guard_reader(struct raw_spinlock *lock) __acquires(lock);
unsigned guard_reader(struct raw_spinlock *lock) { return lock->value; }
extern void bpf_rcu_read_lock(void), bpf_rcu_read_unlock(void);
void stock_declarations(void) { bpf_rcu_read_lock(); bpf_rcu_read_unlock(); }
void pointer_region(struct raw_spinlock *lock, void ***slot) {
 raw_enter(lock); void **item=*slot; *item=lock; raw_leave(lock);
}
int body_reader(const void *aa, const void *bb, unsigned long n) __acquires(RCU);
__attribute__((noinline)) int body_reader(const void *aa, const void *bb, unsigned long n) {
 const unsigned char *a=aa, *b=bb; return a[n]+b[n];
}
int body_caller(const void *a, const void *b, unsigned long n) { return body_reader(a,b,n); }
struct file_operations { void (*guarded)(void); void (*missing)(void); void (*ga)(void); void (*ma)(void); void (*gs)(void); void (*ms)(void); };
const struct file_operations operations = { guarded, missing, guarded_assumption, missing_assumption, guarded_statement, missing_statement };
'''
    if shared:
        text = text.replace('__acquires(', '__acquires_shared(').replace('__releases(', '__releases_shared(')
        text = text.replace('__must_hold(', '__must_hold_shared(').replace('__cond_acquires(', '__cond_acquires_shared(')
        text = text.replace('__assumes_ctx_lock(', '__assumes_shared_ctx_lock(').replace('__assume_ctx_lock(', '__assume_shared_ctx_lock(')
    if multiple:
        text = text.replace('token_context_lock(RCU);', 'token_context_lock(RCU);\ntoken_context_lock_instance(RCU, RCU_BH);')
        for attribute in ['__acquires_shared', '__releases_shared', '__must_hold_shared', '__must_not_hold', '__assumes_shared_ctx_lock']:
            text = text.replace(attribute+'(RCU)', attribute+'(RCU, RCU_BH)')
        text = text.replace('__assume_shared_ctx_lock(RCU);', '__assume_shared_ctx_lock(RCU); __assume_shared_ctx_lock(RCU_BH);')
        text = text.replace('nested_assume(RCU);', 'nested_assume(RCU); nested_assume(RCU_BH);')
        text = text.replace('struct file_operations {',
            'extern void primitive_first(void) __acquires_shared(RCU);\n'
            'void partial(void) { primitive_first(); requirement(); leave(); }\n'
            'struct file_operations {')
        text = text.replace('void (*ms)(void); };', 'void (*ms)(void); void (*partial)(void); };')
        text = text.replace('missing_statement };', 'missing_statement, partial };')
    source.write_text(text)
    compile_args = ['clang-18', '-I'+str(ROOT/'kernel/include/linux')]
    if semantic:
        compile_args += ['-DWARN_CONTEXT_ANALYSIS', '-Dbool=_Bool',
                         '-D__always_inline=inline __attribute__((always_inline))']
    observe = ['-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
               '-Xclang', 'ebpfos-source-context-effects',
               '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts]
    subprocess.run([*compile_args, '-fsyntax-only', *observe, source], check=True)
    out = work/(label+'.derived.json')
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', out], check=True)
    rows = {row['name']: row['resources'] for row in json.loads(out.read_text())['functions']}
    variants = {name: next(c for c in rows[name]['certificates']
                           if not c['functions'][0]['before']['irq_disabled'])
                for name in ['guarded', 'missing', 'guarded_assumption', 'missing_assumption',
                             'guarded_statement', 'missing_statement', *(['partial'] if multiple else [])] if rows[name]['certificates']}
    for name, extra in [('plain', []), ('observed', observe)]:
        subprocess.run([*compile_args, '-O1', '-g', '-emit-llvm', '-c', source,
                        *extra, '-o', work/(name+'-'+label+'.bc')], check=True)
    subprocess.run(['llvm-diff-18', work/('plain-'+label+'.bc'), work/('observed-'+label+'.bc')], check=True)
    subprocess.run([*compile_args, '-DCONTEXT_READER_DEFINITIONS', '-target', 'bpf', '-O1', '-g', '-c', source,
                    '-o', work/(label+'-reader.o')], check=True)
    subprocess.run([*compile_args, '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c', source,
                    '-o', work/(label+'-reader.bc')], check=True)
    subprocess.run([*compile_args, '-D__CHECKER__', '-O1', '-g', '-emit-llvm', '-c', source,
                    '-o', work/(label+'-body.bc')], check=True)
    return work, rows, variants


@pytest.mark.parametrize('contracts', ['source_declared_contracts', 'source_shared_contracts', 'source_multiple_contracts', 'source_semantic_contracts'])
def test_source_bodies_preserve_declared_context_contracts(request, contracts, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants = request.getfixturevalue(contracts)
    expected = ['global:RCU', 'global:RCU_BH'] if contracts == 'source_multiple_contracts' else ['global:RCU']
    assert rows['requirement']['required'] == expected
    for name in ['assumption', 'statement', 'nested_statement']:
        assert rows[name]['required'] == expected, name
        assert rows[name]['acquired'] == [] and rows[name]['released'] == [], name
    assert rows['exclusion']['excluded'] == expected
    assert rows['enter']['acquired'] == expected
    assert rows['leave']['released'] == expected
    assert rows['guarded']['complete'] and rows['missing']['complete']
    for name in ['pretend_enter', 'pretend_exit', 'excluded', 'unproved', 'attempt', 'malformed', 'compound', 'empty_contract']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    library = tmp_path/'declared-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    admit(library, variants['guarded'])
    for name in ['guarded_assumption', 'guarded_statement']:
        admit(library, variants[name])
    for name in ['missing_assumption', 'missing_statement']:
        with pytest.raises(OSError, match='original caller context differs'):
            admit(library, variants[name])
    with pytest.raises(OSError, match='original caller context differs'):
        admit(library, variants['missing'])
    if 'partial' in variants:
        with pytest.raises(OSError, match='original caller context differs'):
            admit(library, variants['partial'])


@pytest.mark.parametrize('contracts', ['source_declared_contracts', 'source_shared_contracts'])
def test_context_tags_reach_all_btf_readers(request, contracts):
    work, _, _ = request.getfixturevalue(contracts)
    label = 'shared' if contracts == 'source_shared_contracts' else 'declared'
    tool = build('component_link/test_atomic_rcu_regions.cpp')
    types = build('btf_type_pass.cpp', plugin=True)
    typed = work/(label+'-typed.bc')
    produced = subprocess.run(['opt-18', '-load-pass-plugin='+str(types),
        '-passes=ebpfos-btf-call-types,verify', work/(label+'-reader.bc'), '-o', typed],
        env={**os.environ, 'EBPFOS_TYPE_BTF': str(work/(label+'-reader.o'))},
        capture_output=True, check=True)
    (work/(label+'-call-contracts.log')).write_bytes(produced.stdout+produced.stderr)
    subprocess.run([tool, work/(label+'-reader.o'), typed,
                    work/(label+'-body.bc'), work/('plain-'+label+'.bc')], check=True)


@pytest.mark.parametrize('contracts', ['source_shared_contracts', 'source_multiple_contracts'])
def test_shared_context_metadata_matches_both_annotation_modes(request, contracts):
    work, _, _ = request.getfixturevalue(contracts)
    label = 'multi-shared' if contracts == 'source_multiple_contracts' else 'shared'
    arity = 2 if contracts == 'source_multiple_contracts' else 1
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    facts = json.loads((work/(label+'.source-facts.json')).read_text())
    def declared(rows, name):
        return next(row for row in rows if row['function'] == name)['derived_cfg']['declared_resources']
    for name, operation in [('enter', 'acquire'), ('leave', 'release'), ('requirement', 'require'), ('assumption', 'require')]:
        effects = declared(facts, name)
        assert len(effects) == (1 if name == 'attempt' else arity)
        assert all(effect['operation'] == operation and effect['shared'] for effect in effects)
    conditional = declared(facts, 'attempt')
    assert len(conditional) == 1 and conditional[0]['operation'] == 'unresolved' and conditional[0]['shared']
    source = work/(label+'.c')
    # Suppress only this header's annotation branch to compare executable
    # graphs with and without retained context tags, using Clang in both arms.
    bare = work/(label+'-no-tags.bc')
    subprocess.run(['clang-18', '-D__CHECKER__', '-I'+str(ROOT/'kernel/include/linux'),
                    '-O1', '-g', '-emit-llvm', '-c', source, '-o', bare], check=True)
    subprocess.run(['llvm-diff-18', bare, work/('plain-'+label+'.bc')], check=True)
    semantic = work/(label+'-capabilities.json')
    subprocess.run(['clang-18', '-DWARN_CONTEXT_ANALYSIS', '-Dbool=_Bool',
                    '-D__always_inline=inline __attribute__((always_inline))',
                    '-I'+str(ROOT/'kernel/include/linux'), '-fsyntax-only',
                    '-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
                    '-Xclang', 'ebpfos-source-context-effects',
                    '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', semantic,
                    source], check=True)
    rows = json.loads(semantic.read_text())
    for name, operation in [('enter', 'acquire'), ('leave', 'release'), ('requirement', 'require'), ('assumption', 'require'), ('attempt', 'try_acquire')]:
        effects = declared(rows, name)
        assert len(effects) == (1 if name == 'attempt' else arity)
        assert all(effect['operation'] == operation and effect['shared'] for effect in effects)


@pytest.fixture(scope='module')
def source_blocking_contracts(artifacts):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source, facts = work/'blocking.c', work/'blocking.source-facts.json'
    source.write_text(r'''
#define might_sleep() do {} while (0)
struct raw_spinlock { int value; };
struct mutex { int value; };
struct owner { struct raw_spinlock spin; struct mutex mutex; };
extern int condition;
extern void hold(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void drop(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_release:p")));
extern void mhold(struct mutex *p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void mdrop(struct mutex *p) __attribute__((btf_decl_tag("context_release:p")));
void drop_wait(struct raw_spinlock *p) { drop(p); might_sleep(); }
void wait_drop(struct raw_spinlock *p) { might_sleep(); drop(p); }
void local_wait(struct raw_spinlock *p) { hold(p); might_sleep(); drop(p); }
void branch_drop_wait(struct raw_spinlock *p) { drop(p); if(condition) might_sleep(); }
void branch_wait_drop(struct raw_spinlock *p) { if(condition) might_sleep(); drop(p); }
void mixed_wait(struct raw_spinlock *p) {
 if(condition) { might_sleep(); drop(p); } else { drop(p); might_sleep(); }
}
void loop_drop_wait(struct raw_spinlock *p) { drop(p); do { might_sleep(); } while(condition); }
void loop_wait_drop(struct raw_spinlock *p) { do { might_sleep(); } while(condition); drop(p); }
void drop_mutex(struct owner *p) { drop(&p->spin); mhold(&p->mutex); mdrop(&p->mutex); }
void mutex_drop(struct owner *p) { mhold(&p->mutex); mdrop(&p->mutex); drop(&p->spin); }
void wait_only(void) { might_sleep(); }
void restore_wait(struct raw_spinlock *p) { drop(p); might_sleep(); hold(p); }
void good(struct raw_spinlock *p) { hold(p); drop_wait(p); }
void bad(struct raw_spinlock *p) { hold(p); wait_drop(p); }
void bad_local(struct raw_spinlock *p) { local_wait(p); }
void good_branch(struct raw_spinlock *p) { hold(p); branch_drop_wait(p); }
void bad_branch(struct raw_spinlock *p) { hold(p); branch_wait_drop(p); }
void bad_mixed(struct raw_spinlock *p) { hold(p); mixed_wait(p); }
void good_loop(struct raw_spinlock *p) { hold(p); loop_drop_wait(p); }
void bad_loop(struct raw_spinlock *p) { hold(p); loop_wait_drop(p); }
void good_mutex(struct owner *p) { hold(&p->spin); drop_mutex(p); }
void bad_mutex(struct owner *p) { hold(&p->spin); mutex_drop(p); }
void bad_frame(struct raw_spinlock *p) { hold(p); wait_only(); drop(p); }
void good_nested(struct raw_spinlock *p) { good(p); }
void bad_nested(struct raw_spinlock *p) { bad_local(p); }
void good_cycle(struct raw_spinlock *p) { hold(p); restore_wait(p); drop(p); }
void lifetime(struct raw_spinlock *p) { restore_wait(p); }
struct file_operations {
 void (*good)(struct raw_spinlock *); void (*bad)(struct raw_spinlock *);
 void (*bad_local)(struct raw_spinlock *); void (*good_branch)(struct raw_spinlock *);
 void (*bad_branch)(struct raw_spinlock *); void (*bad_mixed)(struct raw_spinlock *);
 void (*good_loop)(struct raw_spinlock *); void (*bad_loop)(struct raw_spinlock *);
 void (*good_mutex)(struct owner *); void (*bad_mutex)(struct owner *);
 void (*bad_frame)(struct raw_spinlock *); void (*good_nested)(struct raw_spinlock *);
 void (*bad_nested)(struct raw_spinlock *); void (*good_cycle)(struct raw_spinlock *);
 void (*lifetime)(struct raw_spinlock *);
};
const struct file_operations operations = { good, bad, bad_local, good_branch, bad_branch,
 bad_mixed, good_loop, bad_loop, good_mutex, bad_mutex, bad_frame, good_nested, bad_nested, good_cycle, lifetime };
''')
    observe = ['-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
               '-Xclang', 'ebpfos-source-context-effects',
               '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts]
    subprocess.run(['clang-18', '-fsyntax-only', *observe, source], check=True)
    out = work/'blocking.derived.json'
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', out], check=True)
    document = json.loads(out.read_text())
    rows = {row['name']: row['resources'] for row in document['functions']}
    roots = {row['name'] for row in document['functions'] if row['root_context_mask']}
    variants = {name: next(c for c in row['certificates'] if not c['functions'][0]['before']['irq_disabled'])
                for name, row in rows.items() if name in roots and row['certificates']}
    assert set(variants) == roots
    for name, extra in [('plain', []), ('observed', observe)]:
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                        *extra, '-o', work/(name+'-blocking.bc')], check=True)
    subprocess.run(['llvm-diff-18', work/'plain-blocking.bc', work/'observed-blocking.bc'], check=True)
    return work, rows, variants


@pytest.mark.parametrize('accepted', [True, False])
def test_calls_preserve_blocking_resource_states(source_blocking_contracts, tmp_path, accepted):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants = source_blocking_contracts
    assert all(rows[name]['complete'] for name in variants)
    assert rows['drop_wait']['blocking_held'] == []
    assert rows['wait_drop']['blocking_held'] == ['arg:0']
    assert rows['local_wait']['blocking_held'] == ['arg:0']
    assert rows['mixed_wait']['blocking_held'] == ['arg:0']
    assert rows['lifetime']['invalidated'] == ['arg:0']
    library = tmp_path/'blocking-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name, variant in variants.items():
        if name.startswith('good') and accepted:
            admit(library, variant)
        elif name.startswith('bad') and not accepted:
            with pytest.raises(OSError, match='blocking lock in atomic context' if name == 'bad_mutex' else 'sleep in atomic context'):
                admit(library, variant)
    with pytest.raises(OSError, match='invalid block context'):
        admit(library, variants['lifetime'])


@pytest.fixture(scope='module')
def source_alias_contracts(artifacts):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source, facts = work/'aliases.c', work/'aliases.source-facts.json'
    source.write_text(r'''
#include "compiler-context-analysis.h"
#define lockdep_assert_held(lock) __assume_ctx_lock(lock)
#define lockdep_assert_held_read(lock) __assume_shared_ctx_lock(lock)
#define lockdep_assert_held_write(lock) __assume_ctx_lock(lock)
#define lockdep_assert_held_once(lock) do { (void)(lock); } while (0)
#define lockdep_assert_not_held(lock) do { (void)(lock); } while (0)
#define CHECK_LOCK(lock) do { lockdep_assert_held(lock); lockdep_assert_held_read(lock); lockdep_assert_held_write(lock); lockdep_assert_held_once(lock); } while (0)
struct raw_spinlock { int value; };
struct owner { struct raw_spinlock guard, other; struct { struct raw_spinlock guard; } nested; };
extern int condition;
extern void hold(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void drop(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_release:p")));
extern void redirect(struct raw_spinlock **p, struct raw_spinlock *unrelated)
 __attribute__((btf_decl_tag("context_exclude:unrelated")));
void hold_forward(struct raw_spinlock *p) { hold(p); }
void drop_forward(struct raw_spinlock *p) { drop(p); }
void aliased(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(q); drop(q); }
void chained(struct owner *p) { struct raw_spinlock *q=&p->guard; struct raw_spinlock *r=q; hold_forward(r); drop_forward(r); }
void branched(struct owner *p) { struct raw_spinlock *q=&p->guard; if(condition) { hold(q); drop(q); } else { hold(q); drop(q); } }
void loop_alias(struct owner *p) { struct raw_spinlock *q=&p->guard; while(condition) { hold(q); drop(q); } }
void address_of_deref(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(&*q); drop(q); }
void deref_address(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(*&q); drop(q); }
void round_trip_chain(struct owner *p) { struct raw_spinlock *q=&p->guard; hold_forward(&*(*(&q))); drop_forward(q); }
void parameter_round_trip(struct raw_spinlock *p) { hold(*&p); drop(&*p); }
void loaded_pointer(struct raw_spinlock **p) { hold(*p); drop(*p); }
void round_trip_load(struct raw_spinlock **p) { hold(&*(*p)); drop(*p); }
void assumed_member(struct owner *p) { __assume_ctx_lock(&p->guard); }
#define nested_resource(lock) __assume_ctx_lock(lock)
void assumed_alias(struct owner *p) { struct raw_spinlock *q=&p->guard; nested_resource(q); }
void guarded_assumed_member(struct owner *p) { hold(&p->guard); assumed_member(p); assumed_alias(p); drop(&p->guard); }
void missing_assumed_member(struct owner *p) { assumed_member(p); }
void assumed_escaped(struct owner *p) { struct raw_spinlock *q=&p->guard; redirect(&q,q); __assume_ctx_lock(q); }
void assumed_loaded(struct raw_spinlock **p) { __assume_ctx_lock(*p); }
void check_direct(struct owner *p) { lockdep_assert_held(&p->guard); }
void check_nested(struct owner *p) { CHECK_LOCK(&p->guard); }
void check_once(struct owner *p) { lockdep_assert_held_once(&p->guard); }
void check_absent(struct owner *p) { lockdep_assert_not_held(&p->guard); }
void check_released(struct owner *p) { drop(&p->guard); lockdep_assert_not_held(&p->guard); }
void good_released_absence(struct owner *p) { hold(&p->guard); check_released(p); }
void good_diagnostics(struct owner *p) { hold(&p->guard); check_direct(p); check_nested(p); check_once(p); drop(&p->guard); }
void missing_once(struct owner *p) { check_once(p); }
void good_absence(struct owner *p) { check_absent(p); }
void bad_absence(struct owner *p) { hold(&p->guard); check_absent(p); drop(&p->guard); }
void changed(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(q); q=&p->other; drop(q); }
void escaped(struct owner *p) { struct raw_spinlock *q=&p->guard; redirect(&q,q); hold(q); drop(q); }
void round_trip_escape(struct owner *p) { struct raw_spinlock *q=&p->guard; redirect(&*(&q),q); hold(q); drop(q); }
void round_trip_changed(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(q); *&q=&p->other; drop(q); }
void redirected(struct raw_spinlock *p) { redirect(&p,p); hold(p); drop(p); }
extern void hold_slot(struct raw_spinlock **p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void drop_slot(struct raw_spinlock **p) __attribute__((btf_decl_tag("context_release:p")));
void pointer_slot(struct raw_spinlock **p) { struct raw_spinlock **q=p; hold_slot(q); drop_slot(q); }
struct raw_spinlock global_guard, global_other;
struct raw_spinlock *global_slot=&global_guard;
union partial_locks { struct raw_spinlock whole; struct { char pad; struct raw_spinlock tail; } __attribute__((packed)) shifted; } partial;
extern void hold_global(void) __attribute__((btf_decl_tag("context_acquire:global_guard")));
extern void drop_global(void) __attribute__((btf_decl_tag("context_release:global_guard")));
extern void drop_other(void) __attribute__((btf_decl_tag("context_release:global_other")));
void global_mixed(struct owner *unused) { hold(&global_guard); drop_global(); }
void global_reverse(struct owner *unused) { hold_global(); drop(&global_guard); }
void global_nested(struct owner *unused) { struct raw_spinlock *q=&global_guard; hold_forward(q); drop_global(); }
void global_wrong(struct owner *unused) { hold(&global_guard); drop_other(); }
void global_double(struct owner *unused) { hold_global(); hold(&global_guard); drop(&global_guard); }
void global_pointer_slot(struct owner *unused) { hold_slot(&global_slot); drop_slot(&global_slot); }
void global_partial_overlap(struct owner *unused) { hold(&partial.whole); drop(&partial.shifted.tail); }
struct raw_spinlock *return_lock(struct raw_spinlock *p) { return p; }
struct owner *return_owner(struct owner *p) { return p; }
struct raw_spinlock *return_guard(struct owner *p) { return &p->guard; }
struct raw_spinlock *return_nested_guard(struct owner *p) { return return_lock(return_guard(p)); }
struct raw_spinlock *return_branch_guard(struct owner *p) { if(condition) return &p->guard; return &(*p).guard; }
struct raw_spinlock *return_global_guard(void) { return &global_guard; }
struct raw_spinlock *return_slot(struct raw_spinlock **p) { return *p; }
struct owner *return_owner_slot(struct owner **p) { return *p; }
void drop_return_slot(struct raw_spinlock **p) { drop(return_slot(p)); }
void return_cleanup(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(drop_return_slot)))=&p->guard; hold(q); }
struct raw_spinlock *return_choice(struct owner *p) { if(condition) return &p->guard; return &p->other; }
struct raw_spinlock *return_changed(struct raw_spinlock *p) { p=&global_other; return p; }
struct raw_spinlock *return_escape(struct raw_spinlock *p) { redirect(&p,p); return p; }
struct raw_spinlock *return_global_load(void) { return global_slot; }
struct raw_spinlock *return_cast(struct owner *p) { return (struct raw_spinlock *)(void *)p; }
void *return_erased(struct raw_spinlock *p) { return p; }
struct raw_spinlock *return_local(void) { struct raw_spinlock local; return &local; }
struct raw_spinlock *return_copy(struct raw_spinlock p) { return &p; }
struct raw_spinlock **return_parameter_storage(struct raw_spinlock *p) { return &p; }
struct raw_spinlock **return_pointer_storage(struct raw_spinlock *p) { struct raw_spinlock *q=p; return &q; }
void return_parameter_storage_caller(struct owner *p) { hold(*return_parameter_storage(&p->guard)); drop(&p->guard); }
void return_pointer_storage_caller(struct owner *p) { hold(*return_pointer_storage(&p->guard)); drop(&p->guard); }
struct raw_spinlock *return_recursive(struct owner *p) { return return_recursive(p); }
struct raw_spinlock *return_fallthrough(struct owner *p) { if(condition) return &p->guard; }
extern struct raw_spinlock *return_native(struct owner *p);
extern void return_opaque(void);
struct raw_spinlock *return_with_opaque(struct owner *p) { return_opaque(); return &p->guard; }
struct raw_spinlock *return_released(struct raw_spinlock *p) { drop(p); return p; }
void return_recreated(struct owner *p) { struct raw_spinlock *q=return_released(&p->guard); hold(q); }
struct raw_spinlock *return_assumed(struct owner *p) { __assume_ctx_lock(&p->guard); return &p->guard; }
void return_pair(struct owner *p) { struct raw_spinlock *q=return_lock(&p->guard); hold(q); drop(&p->guard); }
void return_member(struct owner *p) { struct owner *q=return_owner(p); hold(&q->guard); drop(&p->guard); }
void return_nested(struct owner *p) { hold(return_nested_guard(p)); drop(&p->guard); }
void return_global(struct owner *unused) { hold(return_global_guard()); drop_global(); }
void return_branch(struct owner *p) { hold(return_branch_guard(p)); drop(&p->guard); }
void return_private_slot(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(return_slot(&q)); drop(&p->guard); }
void return_second(int unused, struct owner *p) { hold(return_nested_guard(p)); drop(&p->guard); }
void return_wrong(struct owner *p) { hold(return_nested_guard(p)); drop(&p->other); }
void return_duplicate(struct owner *p) { hold(&p->guard); hold(return_guard(p)); drop(&p->guard); }
void return_ambiguous(struct owner *p) { hold(return_choice(p)); drop(&p->guard); }
void return_mutated(struct owner *p) { hold(return_changed(&p->guard)); drop(&p->guard); }
void return_escaped(struct owner *p) { hold(return_escape(&p->guard)); drop(&p->guard); }
void return_loaded(struct owner *unused) { hold(return_global_load()); drop_global(); }
void return_casted(struct owner *p) { hold(return_cast(p)); drop(&p->guard); }
void return_erased_caller(struct owner *p) { hold(return_erased(&p->guard)); drop(&p->guard); }
void return_local_caller(struct owner *unused) { hold(return_local()); drop_global(); }
void return_copy_caller(struct owner *p) { hold(return_copy(p->guard)); drop(&p->guard); }
void return_cycle(struct owner *p) { hold(return_recursive(p)); drop(&p->guard); }
void return_incomplete(struct owner *p) { hold(return_fallthrough(p)); drop(&p->guard); }
void return_unavailable(struct owner *p) { hold(return_native(p)); drop(&p->guard); }
void return_unknown_effect(struct owner *p) { hold(return_with_opaque(p)); drop(&p->guard); }
void return_held_assumption(struct owner *p) { hold(&p->guard); drop(return_assumed(p)); }
void return_missing_assumption(struct owner *p) { drop(return_assumed(p)); }
void return_unbound_member(struct owner **p) { hold(&return_owner_slot(p)->guard); drop(&return_owner_slot(p)->guard); }
struct owner member_global;
void mixed_member(struct owner *p) { hold(&p->guard); drop(&(*p).guard); }
void reverse_member(struct owner *p) { hold(&(*p).guard); drop(&p->guard); }
void local_member(struct owner *p) { struct owner *q=p; hold(&(*q).guard); drop(&p->guard); }
void nested_member(struct owner *p) { hold(&p->nested.guard); drop(&(&(*p).nested)->guard); }
void global_member(struct owner *unused) { hold(&member_global.guard); drop(&(&member_global)->guard); }
void member_release(struct owner *p) { drop(&(*p).guard); }
void global_helper_member(struct owner *unused) { hold(&member_global.guard); member_release(&member_global); }
void distinct_member(struct owner *p) { hold(&p->guard); drop(&(*p).other); }
void duplicate_member(struct owner *p) { hold(&p->guard); hold(&(*p).guard); drop(&p->guard); }
void mixed_recreate(struct owner *p) { drop(&(*p).guard); hold(&p->guard); }
void partial_member(struct owner *unused) { hold(&partial.whole); drop(&(&partial.shifted)->tail); }
void byvalue_member(struct owner p) { hold(&p.guard); drop(&(&p)->guard); }
void loaded_member(struct owner **p) { hold(&(*p)->guard); drop(&(**p).guard); }
void read_member_hold(struct owner **p) { hold(&(*p)->guard); }
void read_member_drop(struct owner **p) { drop(&(**p).guard); }
void private_member(struct owner *p) { struct owner *q=p; read_member_hold(&q); read_member_drop(&q); }
void cast_member(struct owner *p) { hold(&p->guard); drop(&(*(struct owner *)(void *)p).guard); }
void read_hold_slot(struct raw_spinlock **slot) { hold(*slot); }
void read_drop_slot(struct raw_spinlock **slot) { drop(*slot); }
void forward_drop_slot(struct raw_spinlock **slot) { read_drop_slot(slot); }
void readonly_slot_pair(struct owner *p) { struct raw_spinlock *q=&p->guard; read_hold_slot(&q); read_drop_slot(&q); }
void readonly_slot_cleanup(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(read_drop_slot)))=&p->guard; hold(q); }
void readonly_slot_forward(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(forward_drop_slot)))=&p->guard; hold(q); }
void readonly_slot_alias(struct owner *p) { struct raw_spinlock *q=&p->guard; struct raw_spinlock **r=&q; read_hold_slot(r); read_drop_slot(r); }
void readonly_slot_assumption(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(q); assumed_loaded(&q); drop(q); }
void missing_slot_assumption(struct owner *p) { struct raw_spinlock *q=&p->guard; assumed_loaded(&q); }
void readonly_slot_loop(struct owner *p) { while(condition) { struct raw_spinlock *q __attribute__((cleanup(read_drop_slot)))=&p->guard; hold(q); } }
void readonly_slot_early(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(read_drop_slot)))=&p->guard; hold(q); if(condition) return; }
void skipped_slot(struct owner *p) { if(condition) goto use; struct raw_spinlock *q=&p->guard; use: read_hold_slot(&q); read_drop_slot(&q); }
void changed_slot_cleanup(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(read_drop_slot)))=&p->guard; hold(q); q=&p->other; }
void copied_pointer_slot(struct raw_spinlock *p) { hold(p); read_drop_slot(&p); }
void global_read_slot(struct owner *unused) { read_hold_slot(&global_slot); read_drop_slot(&global_slot); }
void readonly_slot_same_object(struct owner *p) { struct raw_spinlock *q=&p->guard; struct raw_spinlock *r=&p->guard; read_hold_slot(&q); read_drop_slot(&r); }
void readonly_slot_different(struct owner *p) { struct raw_spinlock *q=&p->guard; struct raw_spinlock *r=&p->other; read_hold_slot(&q); read_drop_slot(&r); }
void readonly_slot_second(int unused, struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(read_drop_slot)))=&p->guard; hold(q); }
void conditional_drop_slot(struct raw_spinlock **slot) { if(*slot) drop(*slot); }
void conditional_slot_cleanup(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(conditional_drop_slot)))=&p->guard; hold(q); }
void atomic_drop_slot(struct raw_spinlock **slot) { __atomic_store_n(slot,&global_other,0); drop(*slot); }
void atomic_slot_cleanup(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(atomic_drop_slot)))=&p->guard; hold(q); }
void write_drop_slot(struct raw_spinlock **slot) { *slot=&global_other; drop(*slot); }
void volatile_drop_slot(struct raw_spinlock *volatile *slot) { drop(*slot); }
void escape_drop_slot(struct raw_spinlock **slot) { redirect(slot,*slot); drop(*slot); }
void mutable_slot_cleanup(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(write_drop_slot)))=&p->guard; hold(q); }
void volatile_slot_cleanup(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(volatile_drop_slot)))=&p->guard; hold(q); }
void escaping_slot_cleanup(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(escape_drop_slot)))=&p->guard; hold(q); }
void cast_slot(struct owner *p) { struct raw_spinlock *q=&p->guard; read_hold_slot((struct raw_spinlock **)(void *)&q); read_drop_slot(&q); }
void by_value(struct raw_spinlock p) { struct raw_spinlock *q=&p; hold(q); drop(q); }
extern void hold_copy(struct raw_spinlock p) __attribute__((btf_decl_tag("context_acquire:p")));
void copied(struct owner *p) { hold_copy(p->guard); }
void zero_second(int unused, struct owner *p) { hold(&p[0].guard); drop(&p->guard); }
void zero_caller(struct owner *p) { zero_second(0,p); }
void zero_pair(struct owner *p) { hold(&p[0].guard); drop(&p->guard); }
void zero_reverse(struct owner *p) { hold(&p->guard); drop(&p[0].guard); }
void zero_alias(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(&q[0]); drop(q); }
void zero_nested(struct owner *p) { hold_forward(&p[0].guard); drop_forward(&p->guard); }
void zero_global(struct owner *unused) { hold(&(&global_guard)[0]); drop_global(); }
void zero_wrong(struct owner *p) { hold(&p[0].guard); drop(&p->other); }
void zero_duplicate(struct owner *p) { hold(&p[0].guard); hold(&p->guard); drop(&p->guard); }
void zero_nonzero(struct owner *p) { hold(&p[1].guard); drop(&p->guard); }
void zero_unknown(struct owner *p) { hold(&p[condition].guard); drop(&p->guard); }
void zero_loaded(struct owner **p) { hold(&(*p)[0].guard); drop(&(*p)->guard); }
void zero_slot(struct raw_spinlock **p) { hold_slot(&p[0]); drop_slot(p); }
void zero_mutated(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(&q[0]); q=&p->other; drop(q); }
void zero_partial(struct owner *unused) { hold(&(&partial)[0].whole); drop(&partial.shifted.tail); }
extern int zero_opaque(void);
void zero_effects(struct owner *p) { hold(&p[(zero_opaque(),0)].guard); drop(&p->guard); }
void zero_copy(struct owner p) { hold(&(&p)[0].guard); drop(&p.guard); }
void vla_release(int n,struct raw_spinlock *p,int a[(drop(p),n)]) { }
void vla_release_caller(struct owner *p) { int a[1]; hold(&p->guard); vla_release(1,&p->guard,a); drop(&p->guard); }
void selected_pair(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(_Generic(q, struct raw_spinlock *: q)); drop(q); }
void chosen_pair(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(__builtin_choose_expr(1,q,&p->other)); drop(q); }
void selected_control(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(_Generic((q=&p->other),struct raw_spinlock *: q)); drop(q); }
void selected_unused(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(_Generic(q,struct raw_spinlock *: q,default: (redirect(&q,q),q))); drop(q); }
void chosen_unused(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(__builtin_choose_expr(1,q,(redirect(&q,q),q))); drop(q); }
void selected_cleanup(struct owner *p) { struct raw_spinlock *q __attribute__((cleanup(read_drop_slot)))=&p->guard; hold(_Generic(q,struct raw_spinlock *: q)); }
void selected_nested(struct owner *p) { struct raw_spinlock *q=&p->guard; hold_forward(_Generic(q,struct raw_spinlock *: __builtin_choose_expr(1,(q),&p->other))); drop_forward(q); }
void selected_round_trip(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(*_Generic(&q,struct raw_spinlock **: &q)); drop(q); }
void selected_address_escape(struct owner *p) { struct raw_spinlock *q=&p->guard; redirect(_Generic(&q,struct raw_spinlock **: &q),q); hold(q); drop(q); }
void selected_wrong(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(_Generic(q,struct raw_spinlock *: q)); drop(&p->other); }
void selected_duplicate(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(_Generic(q,struct raw_spinlock *: q)); hold(q); drop(q); }
void selected_mutated(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(_Generic(q,struct raw_spinlock *: (q=&p->other))); drop(q); }
void selected_escaped(struct owner *p) { struct raw_spinlock *q=&p->guard; _Generic(q,struct raw_spinlock *: redirect(&q,q)); hold(q); drop(q); }
void selected_recreated(struct owner *p) { struct raw_spinlock *q=&p->guard; hold(_Generic(q,struct raw_spinlock *: return_released(q))); }
void selected_loaded(struct owner **p) { struct owner *q=*p; hold(_Generic(q,struct owner *: &q->guard)); drop(&q->guard); }
void conditional_pair(struct owner *p) { hold(condition ? &p->guard : &(*p).guard); drop(&p->guard); }
void conditional_local(struct owner *p) { struct raw_spinlock *q=condition ? &p->guard : &(*p).guard; hold(q); drop(&p->guard); }
void conditional_global(struct owner *unused) { hold(condition ? &global_guard : &global_guard); drop_global(); }
struct raw_spinlock *return_conditional(struct owner *p) { return condition ? &p->guard : &(*p).guard; }
void conditional_return(struct owner *p) { hold(return_conditional(p)); drop(&p->guard); }
void conditional_owner(struct owner *p) { hold(&(condition ? p : p)->guard); drop(&p->guard); }
void statement_pointer(struct owner *p) { hold(({ &p->guard; })); drop(&p->guard); }
void conditional_gnu_pointer(struct owner *p) { hold(&p->guard ?: &p->guard); drop(&p->guard); }
void conditional_ambiguous(struct owner *p) { hold(condition ? &p->guard : &p->other); drop(&p->guard); }
extern int conditional_opaque(void);
void conditional_unknown(struct owner *p) { hold(conditional_opaque() ? &p->guard : &p->guard); drop(&p->guard); }
int conditional_release(struct raw_spinlock *p) { drop(p); return condition; }
void conditional_recreated(struct owner *p) { struct raw_spinlock *q=conditional_release(&p->guard) ? &p->guard : &p->guard; hold(q); }
void conditional_unbound_member(struct owner **p) { hold(&(condition ? *p : *p)->guard); drop(&(condition ? *p : *p)->guard); }
void conditional_partial_overlap(struct owner *unused) { hold(condition ? &partial.whole : &partial.whole); drop(&partial.shifted.tail); }
void conditional_copied(struct owner *p) { hold_copy(condition ? p->guard : p->guard); }
void skipped(struct owner *p) { if(condition)goto use; struct raw_spinlock *q=&p->guard; use: hold(q); drop(q); }
void shadowed(struct owner *p) { { struct raw_spinlock *q=&p->guard; hold(q); } { struct raw_spinlock *q=&p->other; drop(q); } }
struct file_operations { void (*a)(struct owner *); void (*b)(struct owner *); void (*c)(struct owner *); void (*d)(struct owner *); void (*s)(struct owner *); void (*slot)(struct raw_spinlock **); void (*round_a)(struct owner *); void (*round_b)(struct owner *); void (*round_c)(struct owner *); void (*parameter)(struct raw_spinlock *); void (*assume_good)(struct owner *); void (*assume_bad)(struct owner *); void (*diag_good)(struct owner *); void (*diag_missing)(struct owner *); void (*diag_absent)(struct owner *); void (*diag_bad_absent)(struct owner *); void (*diag_released)(struct owner *); void (*global_a)(struct owner *),(*global_b)(struct owner *),(*global_c)(struct owner *),(*global_d)(struct owner *),(*global_e)(struct owner *),(*global_f)(struct owner *),(*global_g)(struct owner *); void (*slot_a)(struct owner *),(*slot_b)(struct owner *),(*slot_c)(struct owner *),(*slot_d)(struct owner *),(*slot_e)(struct owner *),(*slot_f)(struct owner *),(*slot_g)(struct owner *); void (*slot_unbound)(struct raw_spinlock **); void (*slot_assume_unbound)(struct raw_spinlock **); void (*slot_h)(struct owner *),(*slot_i)(struct owner *),(*slot_j)(struct owner *),(*slot_k)(struct owner *),(*slot_l)(struct owner *),(*slot_m)(struct owner *),(*slot_n)(struct owner *),(*slot_o)(struct owner *); void (*slot_param_copy)(struct raw_spinlock *); void (*slot_same)(struct owner *),(*slot_different)(struct owner *); void (*slot_second)(int,struct owner *); void (*slot_conditional)(struct owner *); void (*slot_atomic)(struct owner *); void (*member_loaded)(struct owner **); void (*member_copy)(struct owner); };
const struct file_operations operations = { aliased, chained, branched, loop_alias, shadowed, pointer_slot, address_of_deref, deref_address, round_trip_chain, parameter_round_trip, guarded_assumed_member, missing_assumed_member, good_diagnostics, missing_once, good_absence, bad_absence, good_released_absence, global_mixed, global_reverse, global_nested, global_wrong, global_double, global_pointer_slot, global_partial_overlap, readonly_slot_pair, readonly_slot_cleanup, readonly_slot_forward, mutable_slot_cleanup, volatile_slot_cleanup, escaping_slot_cleanup, cast_slot, loaded_pointer, assumed_loaded, readonly_slot_alias, readonly_slot_assumption, missing_slot_assumption, readonly_slot_loop, readonly_slot_early, skipped_slot, changed_slot_cleanup, global_read_slot, copied_pointer_slot, readonly_slot_same_object, readonly_slot_different, readonly_slot_second, conditional_slot_cleanup, atomic_slot_cleanup };
const struct file_operations member_operations = { .a=mixed_member, .b=reverse_member, .c=local_member, .d=nested_member, .s=global_member, .global_a=global_helper_member, .global_b=distinct_member, .global_c=duplicate_member, .global_d=partial_member, .global_e=cast_member, .global_f=mixed_recreate, .global_g=private_member, .member_loaded=loaded_member, .member_copy=byvalue_member };
const struct file_operations return_operations = { .a=return_pair, .b=return_member, .c=return_nested, .d=return_global, .s=return_branch, .global_a=return_private_slot, .global_b=return_wrong, .global_c=return_duplicate, .global_d=return_ambiguous, .global_e=return_mutated, .global_f=return_escaped, .global_g=return_loaded, .slot_a=return_casted, .slot_b=return_erased_caller, .slot_c=return_local_caller, .slot_d=return_copy_caller, .slot_e=return_cycle, .slot_f=return_incomplete, .slot_g=return_unavailable, .slot_h=return_unknown_effect, .slot_i=return_held_assumption, .slot_j=return_missing_assumption, .slot_second=return_second, .member_loaded=return_unbound_member, .slot_k=return_recreated, .slot_l=return_cleanup, .slot_m=return_parameter_storage_caller, .slot_n=return_pointer_storage_caller };
const struct file_operations zero_operations = { .a=zero_pair, .b=zero_reverse, .c=zero_alias, .d=zero_nested, .s=zero_global, .global_a=zero_wrong, .global_b=zero_duplicate, .global_c=zero_nonzero, .global_d=zero_unknown, .global_e=zero_mutated, .global_f=zero_partial, .global_g=zero_effects, .member_loaded=zero_loaded, .slot_unbound=zero_slot, .member_copy=zero_copy, .slot_second=zero_second, .slot_a=zero_caller };
const struct file_operations vla_resource_operations = { .a=vla_release_caller };
const struct file_operations selected_operations = { .a=selected_pair, .b=chosen_pair, .c=selected_control, .d=selected_unused, .s=chosen_unused, .global_a=selected_cleanup, .global_b=selected_nested, .global_c=selected_wrong, .global_d=selected_duplicate, .global_e=selected_mutated, .global_f=selected_escaped, .global_g=selected_recreated, .slot_a=selected_round_trip, .slot_b=selected_address_escape, .member_loaded=selected_loaded };
const struct file_operations conditional_operations = { .a=conditional_pair, .b=conditional_local, .c=conditional_global, .d=conditional_return, .s=conditional_owner, .global_a=conditional_ambiguous, .global_b=conditional_unknown, .global_c=conditional_partial_overlap, .global_d=conditional_copied, .global_e=conditional_recreated, .global_f=conditional_gnu_pointer, .global_g=statement_pointer, .member_loaded=conditional_unbound_member };
''')
    observe = ['-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
               '-Xclang', 'ebpfos-source-context-effects',
               '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts]
    compile_args = ['clang-18', '-I'+str(ROOT/'kernel/include/linux')]
    subprocess.run([*compile_args, '-fsyntax-only', *observe, source], check=True)
    out = work/'aliases.derived.json'
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', out], check=True)
    document = json.loads(out.read_text())
    rows = {row['name']: row['resources'] for row in document['functions']}
    variants = {row['name']: next(c for c in row['resources']['certificates'] if not c['functions'][0]['before']['irq_disabled'])
                for row in document['functions'] if row['root_context_mask'] and row['resources']['certificates']}
    for name, extra in [('plain', []), ('observed', observe)]:
        subprocess.run([*compile_args, '-O1', '-g', '-emit-llvm', '-c', source,
                        *extra, '-o', work/(name+'-aliases.bc')], check=True)
    subprocess.run(['llvm-diff-18', work/'plain-aliases.bc', work/'observed-aliases.bc'], check=True)
    return work, rows, variants


def test_source_compile_time_selection_preserves_actual_uses(source_alias_contracts, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants = source_alias_contracts
    for name in ['selected_pair', 'chosen_pair', 'selected_control', 'selected_unused', 'chosen_unused', 'selected_cleanup', 'selected_nested', 'selected_round_trip']:
        assert rows[name]['complete'] and name in variants, name
        assert rows[name]['kinds'] == {'arg:0->guard': 'spin'}, name
        assert not rows[name]['required'] and not rows[name]['acquired'] and not rows[name]['released'], name
    for name in ['selected_duplicate', 'selected_mutated', 'selected_escaped', 'selected_address_escape']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    assert not rows['selected_loaded']['certificates']
    assert rows['selected_recreated']['invalidated'] == ['arg:0->guard']
    library = tmp_path/'selection-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['selected_pair', 'chosen_pair', 'selected_control', 'selected_unused', 'chosen_unused', 'selected_cleanup', 'selected_nested', 'selected_round_trip']:
        admit(library, variants[name])
    with pytest.raises(OSError, match='original caller context differs'):
        admit(library, variants['selected_wrong'])
    with pytest.raises(OSError, match='invalid block context'):
        admit(library, variants['selected_recreated'])


@pytest.mark.parametrize('accepted', [True, False])
def test_source_resource_aliases_require_stable_values(source_alias_contracts, tmp_path, accepted):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants = source_alias_contracts
    if accepted:
        for name in ['aliased', 'chained', 'branched', 'loop_alias', 'address_of_deref', 'deref_address', 'round_trip_chain', 'parameter_round_trip', 'guarded_assumed_member', 'good_diagnostics', 'good_absence', 'good_released_absence', 'zero_pair', 'zero_reverse', 'zero_alias', 'zero_nested', 'zero_second', 'zero_caller']:
            assert rows[name]['complete'] and name in variants, name
            token = {'parameter_round_trip': 'arg:0', 'zero_second': 'arg:1->guard'}.get(name, 'arg:0->guard')
            assert rows[name]['kinds'] == {token: 'spin'}, name
    else:
        for name in ['changed', 'escaped', 'redirected', 'skipped', 'by_value', 'copied', 'round_trip_escape', 'round_trip_changed', 'assumed_escaped', 'bad_absence', 'global_double', 'global_pointer_slot', 'global_partial_overlap']:
            assert not rows[name]['complete'] and not rows[name]['certificates'], name
        return
    for name in ['assumed_member', 'assumed_alias']:
        assert rows[name]['required'] == ['arg:0->guard']
        assert rows[name]['acquired'] == []
    for name in ['loaded_pointer', 'round_trip_load', 'read_hold_slot', 'read_drop_slot', 'forward_drop_slot', 'assumed_loaded']:
        assert not rows[name]['certificates'], name
    assert not rows['pointer_slot']['certificates']
    assert rows['pointer_slot']['kinds'] == {'arg:0': 'unresolved'}
    assert rows['shadowed']['acquired'] == ['arg:0->guard']
    assert rows['shadowed']['released'] == ['arg:0->other']
    library = tmp_path/'alias-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name, variant in variants.items():
        if name in ['selected_wrong', 'shadowed', 'missing_assumed_member', 'missing_once', 'global_wrong', 'zero_wrong', 'missing_slot_assumption', 'readonly_slot_different', 'distinct_member', 'return_wrong', 'return_missing_assumption']:
            with pytest.raises(OSError, match='original caller context differs'):
                admit(library, variant)
        elif name in ['return_recreated', 'conditional_recreated', 'selected_recreated']:
            with pytest.raises(OSError, match='invalid block context'):
                admit(library, variant)
        elif name == 'mixed_recreate':
            with pytest.raises(OSError, match='return obligations differ: inherited token released'):
                admit(library, variant)
        else:
            admit(library, variant)


def test_typed_member_spelling_identity(source_alias_contracts, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants = source_alias_contracts
    for name, token in [('mixed_member', 'arg:0->guard'), ('reverse_member', 'arg:0->guard'),
                        ('local_member', 'arg:0->guard'), ('private_member', 'arg:0->guard'), ('nested_member', 'arg:0->nested.guard'),
                        ('global_member', 'global:member_global.guard'),
                        ('global_helper_member', 'global:member_global.guard')]:
        assert rows[name]['complete'] and name in variants, name
        assert rows[name]['kinds'] == {token: 'spin'}, name
        assert not rows[name]['required'] and not rows[name]['acquired'] and not rows[name]['released'], name
    for name in ['duplicate_member', 'partial_member', 'byvalue_member', 'loaded_member', 'cast_member']:
        assert not rows[name]['certificates'], name
    assert 'source resource storage overlaps' in rows['partial_member']['unresolved']
    assert 'resource acquired while held: arg:0->guard' in rows['duplicate_member']['unresolved']
    assert rows['distinct_member']['acquired'] == ['arg:0->guard']
    assert rows['distinct_member']['released'] == ['arg:0->other']
    assert rows['mixed_recreate']['required'] == rows['mixed_recreate']['invalidated'] == ['arg:0->guard']
    library = tmp_path/'member-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['mixed_member', 'reverse_member', 'local_member', 'private_member', 'nested_member', 'global_member', 'global_helper_member']:
        admit(library, variants[name])
    with pytest.raises(OSError, match='original caller context differs'):
        admit(library, variants['distinct_member'])
    with pytest.raises(OSError, match='return obligations differ: inherited token released'):
        admit(library, variants['mixed_recreate'])


def test_source_pointer_returns_preserve_only_proved_identity(source_alias_contracts, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants = source_alias_contracts
    for name, token in [('return_pair', 'arg:0->guard'), ('return_member', 'arg:0->guard'),
                        ('return_nested', 'arg:0->guard'), ('return_global', 'global:global_guard'),
                        ('return_branch', 'arg:0->guard'), ('return_private_slot', 'arg:0->guard'),
                        ('return_second', 'arg:1->guard'), ('return_cleanup', 'arg:0->guard'), ('return_held_assumption', 'arg:0->guard'),
                        ('conditional_pair', 'arg:0->guard'), ('conditional_local', 'arg:0->guard'),
                        ('conditional_global', 'global:global_guard'), ('conditional_return', 'arg:0->guard'), ('conditional_owner', 'arg:0->guard')]:
        assert rows[name]['complete'] and name in variants, name
        assert rows[name]['kinds'] == {token: 'spin'}, name
        assert not rows[name]['required'] and not rows[name]['acquired'] and not rows[name]['released'], name
    for name in ['return_duplicate', 'return_ambiguous', 'return_mutated', 'return_escaped', 'return_loaded',
                 'return_casted', 'return_erased_caller', 'return_local_caller', 'return_copy_caller', 'return_cycle',
                 'return_incomplete', 'return_unavailable', 'return_unknown_effect', 'return_unbound_member',
                 'return_parameter_storage_caller', 'return_pointer_storage_caller',
                 'conditional_ambiguous', 'conditional_unknown', 'conditional_unbound_member', 'conditional_partial_overlap', 'conditional_copied', 'conditional_gnu_pointer', 'statement_pointer', 'zero_duplicate', 'zero_nonzero', 'zero_unknown', 'zero_loaded', 'zero_slot', 'zero_mutated', 'zero_partial', 'zero_effects', 'zero_copy']:
        assert not rows[name]['certificates'], name
    library = tmp_path/'return-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['return_pair', 'return_member', 'return_nested', 'return_global', 'return_branch',
                 'return_private_slot', 'return_second', 'return_cleanup', 'return_held_assumption',
                 'conditional_pair', 'conditional_local', 'conditional_global', 'conditional_return', 'conditional_owner']:
        admit(library, variants[name])
    for name in ['return_wrong', 'return_missing_assumption']:
        with pytest.raises(OSError, match='original caller context differs'):
            admit(library, variants[name])
    assert rows['return_recreated']['invalidated'] == ['arg:0->guard']
    assert rows['conditional_recreated']['invalidated'] == ['arg:0->guard']
    assert 'source resource storage overlaps' in rows['zero_partial']['unresolved']
    assert 'resource acquired while held: arg:0->guard' in rows['zero_duplicate']['unresolved']
    assert rows['zero_global']['kinds'] == {'global:global_guard': 'spin'}
    admit(library, variants['zero_global'])
    with pytest.raises(OSError, match='original caller context differs'):
        admit(library, variants['zero_wrong'])
    assert 'source resource storage overlaps' in rows['conditional_partial_overlap']['unresolved']
    with pytest.raises(OSError, match='invalid block context'):
        admit(library, variants['return_recreated'])
    with pytest.raises(OSError, match='invalid block context'):
        admit(library, variants['conditional_recreated'])


@pytest.mark.parametrize('missing', ['binding', 'predicates'])
def test_switch_decisions_need_complete_edge_facts(source_irq_flag_reads, tmp_path, missing):
    import ctypes
    from runtime.link.context_contract import admit
    work, _, _, _, _ = source_irq_flag_reads
    facts = json.loads((work/'irq-flag-reads.json').read_text())
    for row in facts:
        if row['source_name'] != 'switch_restore':
            continue
        for block in row['derived_cfg']['blocks']:
            if block.get('terminator') != 'SwitchStmt':
                continue
            edges = block['condition_edges']
            if missing == 'binding':
                edges.pop()
            else:
                for edge in edges:
                    edge.pop('predicate')
    source, output = tmp_path/'incomplete-switch.json', tmp_path/'incomplete-switch.derived.json'
    source.write_text(json.dumps(facts))
    Path(str(source)+'.types.json').write_bytes((work/'irq-flag-reads.json.types.json').read_bytes())
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', source, '--output', output], check=True)
    row = next(r['resources'] for r in json.loads(output.read_text())['functions'] if r['name'] == 'switch_helper_restore')
    assert row['complete'] and row['certificates']
    library = tmp_path/'switch-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for certificate in row['certificates']:
        with pytest.raises(OSError, match='return obligations differ'):
            admit(library, certificate)


def test_integer_comparisons_need_operand_signedness(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    work, _, _, _, _ = source_irq_flag_reads
    facts = json.loads((work/'irq-flag-reads.json').read_text())
    for row in facts:
        if row['source_name'] != 'compare_mixed_restore':
            continue
        for block in row['derived_cfg']['blocks']:
            condition = block.get('condition', {})
            if condition.get('operation') == '>':
                for side in ['left', 'right']:
                    condition[side]['type'].pop('signed')
    source, output = tmp_path/'untyped-comparison.json', tmp_path/'untyped-comparison.derived.json'
    source.write_text(json.dumps(facts))
    Path(str(source)+'.types.json').write_bytes((work/'irq-flag-reads.json.types.json').read_bytes())
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', source, '--output', output], check=True)
    row = next(r['resources'] for r in json.loads(output.read_text())['functions'] if r['name'] == 'compare_mixed_restore')
    assert row['complete'] and row['certificates']
    library = tmp_path/'comparison-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for certificate in row['certificates']:
        with pytest.raises(OSError, match='return obligations differ'):
            admit(library, certificate)


def test_resource_aliases_need_captured_pointer_stability(source_alias_contracts):
    work, _, _ = source_alias_contracts
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source = work/'aliases.source-facts.json'
    facts = json.loads(source.read_text())
    for row in facts:
        for parameter in row['derived_cfg'].get('parameters', []):
            parameter.pop('stable_pointer', None)
    legacy, output = work/'aliases-legacy.json', work/'aliases-legacy.derived.json'
    legacy.write_text(json.dumps(facts))
    Path(str(legacy)+'.types.json').write_bytes(Path(str(source)+'.types.json').read_bytes())
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', legacy, '--output', output], check=True)
    row = next(row for row in json.loads(output.read_text())['functions'] if row['name'] == 'aliased')
    assert not row['resources']['complete'] and not row['resources']['certificates']


def test_irq_assertions_bind_source_points_and_propagate_calls(source_sleep_contracts, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, _, rows, legacy = source_sleep_contracts
    library = tmp_path/'irq-assert-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    names = {'irq_off', 'irq_on', 'irq_off_forward', 'irq_on_forward',
             'irq_off_branch', 'irq_off_loop', 'irq_conflict', 'irq_off_nested', 'irq_on_nested'}
    for row in rows:
        name = row['name']
        if name not in names:
            continue
        summary = row['resources']
        assert summary['complete'] and summary['certificates'], name
        operations = {step['operation'] for cert in summary['certificates']
                      for block in cert['functions'][0]['blocks'] for step in block['steps']}
        assert ('require_irqs_enabled' if name.startswith('irq_on') else 'require_irqs_disabled') in operations, name
        for cert in summary['certificates']:
            irq = cert['functions'][0]['before']['irq_disabled']
            valid = name != 'irq_conflict' and irq == (not name.startswith('irq_on'))
            if valid:
                admit(library, cert)
            else:
                with pytest.raises(OSError, match='interrupts must be'):
                    admit(library, cert)
    for row in legacy:
        if row['name'] in names:
            assert not row['resources']['complete'] and not row['resources']['certificates'], row['name']
    opaque = next(row for row in rows if row['name'] == 'irq_opaque')
    assert not opaque['resources']['complete'] and not opaque['resources']['certificates']


@pytest.fixture(scope='module')
def source_entry_contracts(source_shared_contracts):
    work, _, _ = source_shared_contracts
    source = work/'shared.c'
    for name, flags in [('assertion', []), ('weaker', ['-D__CHECKER__'])]:
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g',
                        '-I'+str(ROOT/'kernel/include/linux'), *flags,
                        '-c', source, '-o', work/(name+'-entry.o')], check=True)
    checker = work/'entry-context-check'
    library = libbpf()
    subprocess.run(['clang++-18', '-std=c++17', '-O1', '-static',
                    '-I'+str(ROOT/'kernel/tools/lib'), '-I'+str(library.parent.parent/'uapi'),
                    ROOT/'tools/componentizer/component_link/test_native_context_requirements.cpp',
                    library, '-lelf', '-lz', '-lzstd', '-o', checker], check=True)
    cases = [('identical', 'assertion-entry.o', 'assertion-entry.o', 'assumption', 'compatible'),
             ('weaker', 'assertion-entry.o', 'weaker-entry.o', 'assumption', 'compatible'),
             ('stronger', 'weaker-entry.o', 'assertion-entry.o', 'assumption', 'context_contract'),
             ('transfer', 'assertion-entry.o', 'assertion-entry.o', 'enter', 'context_contract'),
             ('release', 'assertion-entry.o', 'assertion-entry.o', 'leave', 'context_contract'),
             ('conditional', 'assertion-entry.o', 'assertion-entry.o', 'attempt', 'context_contract')]
    return work, checker, cases


def test_source_assumptions_use_existing_cold_preconditions(source_entry_contracts):
    work, checker, cases = source_entry_contracts
    subprocess.run([checker], check=True)
    for _, native, compiled, function, verdict in cases:
        subprocess.run([checker, work/native, work/compiled, function, verdict], check=True)


@pytest.fixture(scope='module')
def source_interrupt_sharing(artifacts):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    (work/'sharing.h').write_text(r'''
struct raw_spinlock { int value; };
struct lock_pair { struct raw_spinlock first, second; };
union lock_union { struct raw_spinlock first, second; };
static struct raw_spinlock same_name;
void exclude(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_exclude:p")));
extern void opaque_exclude(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_exclude:p")));
extern void hold(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void drop(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_release:p")));
extern int request_irq(unsigned, int (*)(int,void *), unsigned long, const char *, void *);
extern int condition;
''')
    sources = [r'''
#include "sharing.h"
struct raw_spinlock shared_guard, private_guard, bound_guard, opaque_guard, incomplete_guard, slot_irq_guard;
void exclude(struct raw_spinlock *p) {}
struct lock_pair pair;
union lock_union overlap;
struct raw_spinlock *shared_return(void) { return &shared_guard; }
struct raw_spinlock *local_return(void) { return condition ? &same_name : &same_name; }
void task_shared(void) { hold(condition ? shared_return() : shared_return()); drop(&shared_guard); }
void task_private(void) { hold(&private_guard); drop(&private_guard); }
void task_disjoint(void) { hold(&pair.second); drop(&pair.second); }
void task_first(void) { hold(&pair.first); drop(&pair.first); }
void task_overlap(void) { hold(&overlap.second); drop(&overlap.second); }
void task_bound(void) { hold(&bound_guard); drop(&bound_guard); }
void task_local(void) { hold(local_return()); drop(&same_name); }
void task_opaque(void) { hold(&opaque_guard); drop(&opaque_guard); }
void task_incomplete(void) { hold(&incomplete_guard); drop(&incomplete_guard); }
void task_readonly_shared(void) { hold(&slot_irq_guard); drop(&slot_irq_guard); }
void irq_read_slot(struct raw_spinlock **p) { hold(*p); drop(*p); }
int slot_irq(int irq, void *data) { struct raw_spinlock *q=&slot_irq_guard; irq_read_slot(&q); return 0; }
void recursive_leaf(struct raw_spinlock *p);
void relay(struct raw_spinlock *p) { recursive_leaf(p); }
void recursive_leaf(struct raw_spinlock *p) { if(condition) relay(p); hold(p); drop(p); }
void field_helper(struct lock_pair *p) { struct raw_spinlock *q=&(*p).first; hold(q); drop(q); }
int field_irq(int irq, void *data) { field_helper(&pair); return 0; }
int union_irq(int irq, void *data) { hold(&overlap.first); drop(&overlap.first); return 0; }
int bound_irq(int irq, void *data) { relay(&bound_guard); return 0; }
int excluded_irq(int irq, void *data) { exclude(&private_guard); return 0; }
int opaque_irq(int irq, void *data) { opaque_exclude(&opaque_guard); return 0; }
void register_first(void) {
 request_irq(9,slot_irq,0,"slot",0); request_irq(1,field_irq,0,"field",0); request_irq(2,union_irq,0,"union",0);
 request_irq(3,bound_irq,0,"bound",0); request_irq(6,excluded_irq,0,"excluded",0); request_irq(7,opaque_irq,0,"opaque",0);
}
struct file_operations { void (*a)(void),(*b)(void),(*c)(void),(*d)(void),(*e)(void),(*f)(void),(*g)(void),(*h)(void),(*i)(void),(*j)(void); };
const struct file_operations operations = { task_shared, task_private, task_disjoint, task_overlap, task_bound, task_local, task_opaque, task_incomplete, task_first, task_readonly_shared };
''', r'''
#include "sharing.h"
extern struct raw_spinlock shared_guard;
int external_irq(int irq, void *data) { hold(condition ? &shared_guard : &shared_guard); drop(&shared_guard); return 0; }
int local_irq(int irq, void *data) { hold(&same_name); drop(&same_name); return 0; }
void register_second(void) { request_irq(4,external_irq,0,"external",0); request_irq(5,local_irq,0,"local",0); }
''', r'''
struct raw_spinlock;
extern struct raw_spinlock incomplete_guard;
extern void hold(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void drop(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_release:p")));
extern int request_irq(unsigned, int (*)(int,void *), unsigned long, const char *, void *);
int incomplete_irq(int irq, void *data) { hold(&incomplete_guard); drop(&incomplete_guard); return 0; }
void register_third(void) { request_irq(8,incomplete_irq,0,"incomplete",0); }
''']
    facts = []
    for number, text in enumerate(sources):
        source, observed = work/f'sharing-{number}.c', work/f'sharing-{number}.json'
        source.write_text(text)
        observe = ['-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
                   '-Xclang', 'ebpfos-source-context-effects',
                   '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', observed]
        subprocess.run(['clang-18', '-fsyntax-only', *observe, source], check=True)
        facts.append(observed)
        for label, flags in [('plain', []), ('observed', observe)]:
            subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                            *flags, '-o', work/f'{label}-sharing-{number}.bc'], check=True)
        subprocess.run(['llvm-diff-18', work/f'plain-sharing-{number}.bc',
                        work/f'observed-sharing-{number}.bc'], check=True)
    output = work/'sharing.derived.json'
    derive_fixture([tool, '--btf', work/'types.o', '--output', output,
                    *[arg for path in facts for arg in ['--source-facts', path]]], check=True)
    rows = {row['name']: row for row in json.loads(output.read_text())['functions']}
    shared = {'task_shared', 'task_overlap', 'task_bound', 'task_opaque', 'task_incomplete', 'task_first', 'task_readonly_shared'}
    private = {'task_private', 'task_disjoint', 'task_local'}
    handlers = {'field_irq', 'union_irq', 'external_irq', 'local_irq', 'excluded_irq', 'opaque_irq', 'incomplete_irq', 'slot_irq'}
    variants, rejected = {}, {}
    for name in shared | private | handlers:
        row = rows[name]
        assert row['resources']['complete'] and row['resources']['certificates'], name
        for cert in row['resources']['certificates']:
            off = cert['functions'][0]['before']['irq_disabled']
            label = name+('-off' if off else '-on')
            variants[label] = cert
            if name in shared and not off:
                rejected[label] = 'IRQ-shared lock requires disabled interrupts'
    return work, rows, variants, rejected


def test_interrupt_resource_sharing_follows_global_storage(source_interrupt_sharing, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants, rejected = source_interrupt_sharing
    for name in ['task_shared', 'task_overlap', 'task_bound', 'task_opaque', 'task_incomplete', 'task_first', 'task_readonly_shared']:
        cert = variants[name+'-on']
        assert {resource['kind'] for resource in cert['resources']} == {'spin_irq'}, name
    for name in ['task_private', 'task_disjoint', 'task_local']:
        assert {resource['kind'] for resource in variants[name+'-on']['resources']} == {'spin'}, name
    assert not rows['bound_irq']['resources']['complete']
    assert not rows['bound_irq']['resources']['certificates']
    library = tmp_path/'sharing-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name, cert in variants.items():
        if name in rejected:
            with pytest.raises(OSError, match=rejected[name]):
                admit(library, cert)
        else:
            admit(library, cert)


def test_lock_diagnostics_bind_typed_resources_at_the_source_point(source_alias_contracts):
    work, rows, _ = source_alias_contracts
    token = 'arg:0->guard'
    for name in ['check_direct', 'check_nested', 'check_once']:
        assert rows[name]['complete'] and rows[name]['required'] == [token], name
        assert rows[name]['acquired'] == [] and rows[name]['released'] == [], name
    assert rows['check_absent']['complete'] and rows['check_absent']['excluded'] == [token]
    assert rows['check_released']['complete'] and rows['check_released']['required'] == [token]
    assert rows['check_released']['released'] == [token] and rows['check_released']['excluded'] == []
    assert not rows['bad_absence']['complete'] and not rows['bad_absence']['certificates']
    assert any('excluded resource held' in reason for reason in rows['bad_absence']['unresolved'])
    facts = json.loads((work/'aliases.source-facts.json').read_text())
    nested = next(row for row in facts if row['function'] == 'check_nested')
    for marker in ['lockdep_assert_held', 'lockdep_assert_held_read', 'lockdep_assert_held_write', 'lockdep_assert_held_once']:
        event, = [e for e in nested['effects'] if e['macro'] == marker]
        assert event['effect'] == 'requires_resource'
        assert event['shared'] == (marker == 'lockdep_assert_held_read')


@pytest.fixture(scope='module')
def source_irq_transitions(artifacts):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source, facts, output = (work/name for name in ['irq-transitions.c', 'irq-transitions.json', 'irq-transitions.derived.json'])
    source.write_text(r'''
struct raw_spinlock { int value; };
struct raw_spinlock guard;
extern int condition;
extern void hold(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void drop(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_release:p")));
extern int request_irq(unsigned, int (*)(int,void *), unsigned long, const char *, void *);
#define lockdep_assert_irqs_disabled() do { asm volatile("" ::: "memory"); } while (0)
#define lockdep_assert_irqs_enabled() do { asm volatile("" ::: "memory"); } while (0)
#define might_sleep() do { asm volatile("" ::: "memory"); } while (0)
void off(void) { asm volatile("cli # source IRQ off" ::: "memory"); }
void on(void) { asm volatile("sti" ::: "memory", "cc"); }
void pulse(void) { on(); off(); }
void good(void) { off(); hold(&guard); lockdep_assert_irqs_disabled(); drop(&guard); on(); }
void nested(void) { good(); }
void guarded(struct raw_spinlock *p) { off(); hold(p); drop(p); on(); }
void good_binding(void) { guarded(&guard); }
void bad_return(void) { if(condition) off(); else on(); }
void bad_pulse(void) { off(); hold(&guard); pulse(); drop(&guard); on(); }
void bad_sleep(void) { off(); might_sleep(); on(); }
void good_sleep(void) { good(); might_sleep(); }
void good_join(void) { if(condition) off(); on(); lockdep_assert_irqs_enabled(); }
void good_loop(void) { while(condition) { off(); on(); } on(); }
void bad_assert(void) { off(); lockdep_assert_irqs_enabled(); on(); }
void unsupported_pair(void) { asm volatile("cli; sti" ::: "memory"); }
void unsupported_data(void) { asm volatile(".byte 0xfa" ::: "memory"); }
void unsupported_input(void) { asm volatile("cli" :: "r"(condition) : "memory"); }
int handler(int irq, void *data) { hold(&guard); drop(&guard); return 0; }
void registration(void) { request_irq(1,handler,0,"irq",0); }
struct file_operations { void (*a)(void),(*b)(void),(*c)(void),(*d)(void),(*e)(void),(*f)(void),(*g)(void),(*h)(void),(*i)(void),(*j)(void),(*k)(void),(*l)(void),(*m)(void); };
const struct file_operations operations = { good, nested, bad_pulse, bad_sleep, good_sleep, good_join, good_loop, bad_assert, unsupported_pair, unsupported_data, unsupported_input, good_binding, bad_return };
''')
    observe = ['-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
               '-Xclang', 'ebpfos-source-context-effects', '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts]
    subprocess.run(['clang-18', '-fsyntax-only', *observe, source], check=True)
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', output], check=True)
    rows = {r['name']: r['resources'] for r in json.loads(output.read_text())['functions']}
    names = ['good', 'nested', 'bad_pulse', 'bad_sleep', 'good_sleep', 'good_join', 'good_loop', 'bad_assert', 'good_binding', 'bad_return']
    variants = {name+('-off' if c['functions'][0]['before']['irq_disabled'] else '-on'): c
                for name in names for c in rows[name]['certificates']}
    rejected = {label: ('invalid block context' if label.startswith('bad_pulse-') else
                       'return obligations differ' if label.startswith('bad_return-') else
                       'sleep in atomic context' if label.startswith('bad_sleep-') else 'interrupts must be enabled')
                for label in variants if label.startswith('bad_')}
    for label, flags in [('plain', []), ('observed', observe)]:
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                        *flags, '-o', work/(label+'-irq-transitions.bc')], check=True)
    subprocess.run(['llvm-diff-18', work/'plain-irq-transitions.bc', work/'observed-irq-transitions.bc'], check=True)
    return work, rows, variants, rejected


def test_source_irq_transitions_keep_calls_and_transient_states(source_irq_transitions, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    work, rows, variants, rejected = source_irq_transitions
    for name in ['good', 'nested', 'bad_pulse', 'bad_sleep', 'good_sleep', 'good_join', 'good_loop', 'bad_assert', 'good_binding', 'bad_return']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
    for name in ['unsupported_pair', 'unsupported_data', 'unsupported_input']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    assert all(c['functions'][0]['after']['irq_disabled'] is False
               for name in ['good', 'nested', 'good_join', 'good_loop'] for c in rows[name]['certificates'])
    assert any(step['operation'] == 'enable_irq' for c in rows['bad_pulse']['certificates']
               for block in c['functions'][0]['blocks'] for step in block['steps'])
    library = tmp_path/'physical-irq-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for label, data in variants.items():
        if label in rejected:
            with pytest.raises(OSError, match=rejected[label]):
                admit(library, data)
        else:
            admit(library, data)


def test_source_irq_decoding_uses_the_configured_target(source_irq_transitions):
    work, _, _, _ = source_irq_transitions
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    facts, output = work/'non-x86-irq.json', work/'non-x86-irq.derived.json'
    subprocess.run(['clang-18', '--target=aarch64-linux-gnu', '-fsyntax-only',
                    '-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
                    '-Xclang', 'ebpfos-source-context-effects', '-Xclang', '-plugin-arg-ebpfos-source-context-effects',
                    '-Xclang', facts, work/'irq-transitions.c'], check=True)
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', output], check=True)
    rows = {r['name']: r['resources'] for r in json.loads(output.read_text())['functions']}
    for name in ['off', 'on', 'good']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name


@pytest.fixture(scope='module')
def source_irq_flag_reads(artifacts):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source, facts, output = (work/name for name in ['irq-flag-reads.c', 'irq-flag-reads.json', 'irq-flag-reads.derived.json'])
    source.write_text(r'''
struct __attribute__((capability("mutex"))) raw_spinlock { int value; };
struct flags_record { unsigned long flags; };
struct raw_spinlock flag_guard;
extern void hold(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_acquire:p")));
extern void drop(struct raw_spinlock *p) __attribute__((btf_decl_tag("context_release:p")));
extern int request_irq(unsigned, int (*)(int,void *), unsigned long, const char *, void *);
#define might_sleep() do { asm volatile("" ::: "memory"); } while(0)
#define lockdep_assert_irqs_enabled() do { asm volatile("" ::: "memory"); } while(0)
unsigned long snapshot(void) {
 unsigned long flags;
 asm volatile("# original flags read\n\tpushfq; popq %0" : "=r"(flags) :: "memory");
 return flags;
}
void task_read(void) { snapshot(); might_sleep(); }
void still_enabled(void) { snapshot(); lockdep_assert_irqs_enabled(); }
void no_irq_grant(void) { snapshot(); hold(&flag_guard); drop(&flag_guard); }
void protected_read(void) { asm volatile("cli" ::: "memory"); snapshot(); hold(&flag_guard); drop(&flag_guard); asm volatile("sti" ::: "memory"); }
void read_field(struct flags_record *p) { asm volatile("pushf; pop %0" : "=r"(p->flags) :: "memory"); }
void read_write_field(struct flags_record *p) { asm volatile("" : "+r"(p->flags)); }
void pointer_output(unsigned long **p) { asm volatile("pushfq; popq %0" : "=r"(*p) :: "memory"); }
void narrow_output(void) { unsigned flags; asm volatile("pushfq; popq %0" : "=r"(flags) :: "memory"); }
void extra_instruction(void) { unsigned long flags; asm volatile("pushfq; popq %0; cli" : "=r"(flags) :: "memory"); }
void data_output(void) { unsigned long flags; asm volatile("pushfq; popq %0; .byte 0xfa" : "=r"(flags) :: "memory"); }
void conditional_restore(void) { unsigned long flags=snapshot(); asm volatile("cli" ::: "memory"); if(flags & 512) asm volatile("sti" ::: "memory"); }
extern int loop_condition;
unsigned long saved_off(void) { unsigned long flags=snapshot(); asm volatile("cli" ::: "memory"); return flags; }
void ternary_enable(void) { asm volatile("sti" ::: "memory"); }
void restore_ternary(unsigned long flags) { (flags & 512) ? ternary_enable() : (void)0; }
void ternary_restore(void) { restore_ternary(saved_off()); }
void ternary_reverse(void) { unsigned long flags=saved_off(); !(flags & 512) ? (void)0 : ternary_enable(); }
void ternary_sequenced(void) { unsigned long flags=saved_off(); (flags & 512) ? (flags=0,ternary_enable()) : (void)0; }
void ternary_nested(void) { unsigned long flags=saved_off(); (flags & 512) ? (loop_condition ? ternary_enable() : ternary_enable()) : (void)0; }
void ternary_loop(void) { while(loop_condition) restore_ternary(saved_off()); }
void ternary_wrong_mask(void) { unsigned long flags=saved_off(); (flags & 1024) ? ternary_enable() : (void)0; }
void ternary_toggle(void) { unsigned long flags=saved_off(); (flags & 512) ? (void)0 : ternary_enable(); }
int disabled_flags(unsigned long flags) { return !(flags & 512); }
void restore_value(unsigned long flags) { if(!disabled_flags(flags)) asm volatile("sti" ::: "memory"); }
unsigned long select_flag_value(unsigned long flags) { return (flags & 512) ? 512UL : 0UL; }
void ternary_value_restore(void) { restore_value(select_flag_value(saved_off())); }
void ternary_value_local(void) { unsigned long flags=saved_off(); unsigned long selected=(flags & 512) ? 512UL : 0UL; restore_value(selected); }
void ternary_value_sequenced(void) { unsigned long flags=saved_off(); unsigned long selected=(flags & 512) ? (flags=0,512UL) : 0UL; restore_value(selected); }
void select_flag_store(unsigned long *slot, unsigned long flags) { *slot=(flags & 512) ? 512UL : 0UL; }
void ternary_value_private(void) { unsigned long flags=saved_off(); select_flag_store(&flags,flags); restore_value(flags); }
void ternary_value_precision(void) { unsigned long flags=saved_off(); unsigned _BitInt(10) selected=(flags & 512) ? (unsigned _BitInt(10))512 : (unsigned _BitInt(10))0; restore_value(selected); }
void ternary_value_boolean(void) { unsigned long flags=saved_off(); _Bool selected=(flags & 512) ? 1 : 0; if(selected) ternary_enable(); }
void ternary_value_common(void) { unsigned long flags=saved_off(); unsigned long selected=(flags & 512) ? (loop_condition ? 512UL : 1536UL) : 0UL; restore_value(selected); }
void ternary_value_unknown(void) { saved_off(); unsigned long selected=loop_condition ? 512UL : 0UL; restore_value(selected); }
void ternary_value_narrowed(void) { unsigned long flags=saved_off(); unsigned char selected=(flags & 512) ? 512UL : 0UL; restore_value(selected); lockdep_assert_irqs_enabled(); }
void ternary_value_signed_conversion(void) { unsigned long flags=saved_off(); long selected=(flags & 512) ? (signed _BitInt(7))-1 : (unsigned _BitInt(7))0; restore_value(selected); lockdep_assert_irqs_enabled(); }
void ternary_value_unsupported(void) { unsigned long flags=saved_off(); long selected=(flags & 512) ? (long)flags+0 : 0; restore_value(selected); }
unsigned long gnu_flag_value(unsigned long flags) { return (flags & 512) ?: 0UL; }
void gnu_value_restore(void) { restore_value(gnu_flag_value(saved_off())); }
void gnu_value_local(void) { unsigned long flags=saved_off(); restore_value((flags & 512) ?: 0UL); }
void gnu_value_postfix(void) { unsigned long flags=saved_off() & 512; unsigned long selected=flags++ ?: 0UL; restore_value(selected); }
unsigned long gnu_counted(unsigned *count, unsigned long flags) { ++*count; return flags & 512; }
void gnu_value_once(void) { unsigned count=0; unsigned long flags=saved_off(); unsigned long selected=gnu_counted(&count,flags) ?: 0UL; if(count==1) restore_value(selected); }
void gnu_value_false_mutation(void) { unsigned long flags=saved_off(); unsigned long selected=(flags & 512) ?: (flags=512,0UL); restore_value(selected); }
void gnu_value_precision(void) { unsigned _BitInt(10) flags=saved_off(); restore_value((flags & (unsigned _BitInt(10))512) ?: (unsigned _BitInt(10))0); }
void gnu_fallback_sleep(void) { might_sleep(); }
void gnu_value_sleep(void) { unsigned long flags=saved_off(); unsigned long selected=(flags & 512) ?: (gnu_fallback_sleep(),0UL); restore_value(selected); }
void gnu_value_unknown(void) { saved_off(); restore_value(loop_condition ?: 512UL); }
void gnu_value_narrowed(void) { unsigned char flags=saved_off(); restore_value(flags ?: 0UL); lockdep_assert_irqs_enabled(); }
void gnu_value_unsupported(void) { long flags=saved_off(); restore_value((flags+0) ?: 0UL); }
void compare_restore(unsigned long flags) { if((flags & 512) >= 512UL) asm volatile("sti" ::: "memory"); }
void compare_gt_restore(void) { unsigned long flags=saved_off() & 512; if(flags>0UL) asm volatile("sti" ::: "memory"); }
void compare_ge_restore(void) { compare_restore(saved_off()); }
void compare_lt_restore(void) { unsigned long flags=saved_off() & 512; if(flags<512UL) {} else asm volatile("sti" ::: "memory"); }
void compare_le_restore(void) { unsigned long flags=saved_off() & 512; if(flags<=0UL) {} else asm volatile("sti" ::: "memory"); }
void compare_signed_restore(void) { long flags=saved_off() & 512; if(flags>0L) asm volatile("sti" ::: "memory"); }
void compare_negative_restore(void) { unsigned long flags=saved_off(); long selected=(flags & 512) ? -1L : 0L; if(selected<0L) asm volatile("sti" ::: "memory"); }
void compare_promoted_restore(void) { unsigned char enabled=(saved_off() >> 9) & 1; if(enabled>=1) asm volatile("sti" ::: "memory"); }
void compare_precision_restore(void) { unsigned _BitInt(10) flags=saved_off() & 512; if(flags>=(unsigned _BitInt(10))512) asm volatile("sti" ::: "memory"); }
void compare_signed_precision(void) { signed _BitInt(10) flags=saved_off(); if(flags<0) asm volatile("sti" ::: "memory"); }
void compare_mixed_restore(void) { unsigned long flags=saved_off(); long selected=(flags & 512) ? -1L : 0L; if(selected>0UL) asm volatile("sti" ::: "memory"); }
void compare_signed_le(void) { unsigned long flags=saved_off(); long selected=(flags & 512) ? -1L : 0L; if(selected<=-1L) asm volatile("sti" ::: "memory"); }
void compare_signed_ge(void) { long flags=saved_off() & 512; if(flags>=512L) asm volatile("sti" ::: "memory"); }
void compare_wide_restore(void) { unsigned __int128 flags=saved_off() & 512; if(flags>=512) asm volatile("sti" ::: "memory"); }
void compare_unknown(void) { unsigned long flags=saved_off(); if(flags>512UL) asm volatile("sti" ::: "memory"); }
void compare_signed_unknown(void) { long flags=saved_off(); if(flags>0L) asm volatile("sti" ::: "memory"); }
void compare_mixed_wrong(void) { saved_off(); long negative=-1; if(negative<0UL) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
void compare_narrowed(void) { unsigned char enabled=saved_off() & 512; if(enabled>=1) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
void compare_wrong_threshold(void) { unsigned long flags=saved_off() & 512; if(flags>1024UL) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
void switch_restore(unsigned long flags) { switch(flags & 512) { case 512: asm volatile("sti" ::: "memory"); break; default: break; } }
void switch_helper_restore(void) { switch_restore(saved_off()); }
void switch_default_restore(void) { unsigned long flags=saved_off() & 512; switch(flags) { case 0: break; default: asm volatile("sti" ::: "memory"); } }
void switch_no_default(void) { unsigned long flags=saved_off() & 512; switch(flags) { case 512: asm volatile("sti" ::: "memory"); } }
void switch_grouped_restore(void) { unsigned long flags=saved_off() & 512; switch(flags) { case 512: case 513: asm volatile("sti" ::: "memory"); break; case 0: break; } }
void switch_range_restore(void) { unsigned long flags=saved_off() & 512; switch(flags) { case 1 ... 1023: asm volatile("sti" ::: "memory"); break; default: break; } }
void switch_partial_bits(void) { unsigned long flags=saved_off() & 512; flags |= loop_condition & 1; switch(flags) { case 512 ... 513: asm volatile("sti" ::: "memory"); break; case 0 ... 1: break; default: break; } }
void switch_signed_restore(void) { unsigned long flags=saved_off(); long value=(flags & 512) ? -1L : 0L; switch(value) { case -2 ... -1: asm volatile("sti" ::: "memory"); break; default: break; } }
void switch_unsigned_case(void) { unsigned long flags=saved_off(); unsigned long value=(flags & 512) ? -1UL : 0UL; switch(value) { case -1: asm volatile("sti" ::: "memory"); break; default: break; } }
void switch_selector_once(void) { unsigned count=0; unsigned long flags=saved_off(); switch(gnu_counted(&count,flags)) { case 512: if(count==1) asm volatile("sti" ::: "memory"); break; default: break; } }
void switch_unknown(void) { unsigned long flags=saved_off() & 1024; switch(flags) { case 1024: asm volatile("sti" ::: "memory"); break; default: break; } }
void switch_full_unknown(void) { unsigned long flags=saved_off(); switch(flags) { case 512: asm volatile("sti" ::: "memory"); break; default: break; } }
void switch_narrowed(void) { unsigned char flags=saved_off() & 512; switch(flags) { case 1: asm volatile("sti" ::: "memory"); break; default: break; } lockdep_assert_irqs_enabled(); }
#define lockdep_assert_irqs_disabled() do { asm volatile("" ::: "memory"); } while(0)
void switch_fallthrough(void) { unsigned long flags=saved_off() & 512; switch(flags) { case 0: ; case 512: asm volatile("sti" ::: "memory"); break; default: break; } lockdep_assert_irqs_disabled(); }
void switch_sleep(void) { unsigned long flags=saved_off() & 512; switch(flags) { case 512: asm volatile("sti" ::: "memory"); break; default: might_sleep(); } }
void switch_nested(void) { unsigned long flags=saved_off() & 512; switch(loop_condition) { case 0: switch(flags) { case 512: asm volatile("sti" ::: "memory"); break; } break; default: switch_restore(flags); } }
void switch_goto(void) { unsigned long flags=saved_off() & 512; if(loop_condition) goto forced; switch(flags) { case 512: asm volatile("sti" ::: "memory"); break; default: forced: lockdep_assert_irqs_enabled(); break; } }
extern unsigned long switch_opaque_selector(void);
void switch_opaque(void) { saved_off(); switch(switch_opaque_selector()) { case 512: asm volatile("sti" ::: "memory"); break; default: break; } }
void vla_parameter_assert(int n,int a[(saved_off(),n)]) { lockdep_assert_irqs_enabled(); }
void vla_pointer_assert(int n,int (*a)[(saved_off(),n)]) { lockdep_assert_irqs_enabled(); }
void vla_nested_assert(int n,int a[1][(saved_off(),n)]) { lockdep_assert_irqs_enabled(); }
void vla_pure_parameter(int n,int a[n]) { }
void vla_parameter_caller(void) { int a[1]; vla_parameter_assert(1,a); }
void vla_pointer_caller(void) { int a[1]; vla_pointer_assert(1,&a); }
void vla_nested_caller(void) { int a[1][1]; vla_nested_assert(1,a); }
void vla_pure_caller(void) { int a[1]; vla_pure_parameter(1,a); }
void fixed_parameter(int a[1]) { lockdep_assert_irqs_enabled(); }
void unevaluated_parameter(int a[sizeof(saved_off())]) { lockdep_assert_irqs_enabled(); }
void fixed_parameter_caller(void) { int a[1]; fixed_parameter(a); }
void unevaluated_parameter_caller(void) { int a[8]; unevaluated_parameter(a); }
void local_vla_effect(void) { int a[(saved_off(),1)]; lockdep_assert_irqs_enabled(); }
void selected_flags(void) { unsigned long flags=saved_off(); restore_value(_Generic(flags,unsigned long: flags)); }
void chosen_flags(void) { unsigned long flags=saved_off(); restore_value(__builtin_choose_expr(1,flags,(flags=0))); }
void selected_unevaluated(void) { unsigned count=0; unsigned long flags=saved_off(); long selected=_Generic(count++,unsigned: gnu_counted(&count,flags)); if(count==1) restore_value(selected); }
void selected_flag_write(void) { unsigned long flags=saved_off(); _Generic(flags,unsigned long: flags)=0; restore_value(flags); lockdep_assert_irqs_enabled(); }
void selected_flag_sleep(void) { unsigned long flags=saved_off(); restore_value(_Generic(flags,unsigned long: (gnu_fallback_sleep(),flags))); }
void selected_flag_escape(void) { unsigned long flags=saved_off(); long address=_Generic(flags,unsigned long: (long)&flags); restore_value(flags); }
void hint_restore(void) { unsigned long flags=saved_off(); if(__builtin_expect(!!(flags & 512),1)) asm volatile("sti" ::: "memory"); }
void hint_unlikely(void) { unsigned long flags=saved_off(); if(__builtin_expect(flags & 512,0)) asm volatile("sti" ::: "memory"); }
void hint_probability(void) { unsigned long flags=saved_off(); if(__builtin_expect_with_probability(flags & 512,1,0.99)) asm volatile("sti" ::: "memory"); }
void hint_nested(void) { restore_value(__builtin_expect(__builtin_expect(saved_off(),0),1)); }
void hint_result(void) { unsigned long flags=saved_off(); long selected=__builtin_expect(flags & 512,1); restore_value(selected); }
void hint_postfix(void) { unsigned long flags=saved_off() & 512; restore_value(__builtin_expect(flags++,1)); }
long hinted_word(const unsigned long *slot) { return __builtin_expect(*slot,0); }
void hint_private(void) { unsigned long flags=saved_off(); restore_value(hinted_word(&flags)); }
void hint_borrowed(const unsigned long *slot) { restore_value(hinted_word(slot)); }
long hint_disable(unsigned long flags) { asm volatile("cli" ::: "memory"); return flags; }
void hint_source_effect(void) { unsigned long flags=snapshot(); if(__builtin_expect(hint_disable(flags) & 512,1)) asm volatile("sti" ::: "memory"); }
void hint_counted(void) { unsigned count=0; unsigned long flags=saved_off(); long selected=__builtin_expect(gnu_counted(&count,flags),1); if(count==1) restore_value(selected); }
void hint_metadata_write(void) { unsigned long flags=saved_off(); long selected=__builtin_expect(flags & 512,(flags=0,1)); restore_value(selected); }
void hint_metadata_sleep(void) { unsigned long flags=saved_off(); restore_value(__builtin_expect(flags,(gnu_fallback_sleep(),1))); }
void hint_unknown(void) { saved_off(); if(__builtin_expect(loop_condition,1)) asm volatile("sti" ::: "memory"); }
void hint_certain_unknown(void) { saved_off(); if(__builtin_expect_with_probability(loop_condition,1,1.0)) asm volatile("sti" ::: "memory"); }
void hint_sleep(void) { unsigned long flags=saved_off(); if(__builtin_expect(flags & 512,1)) asm volatile("sti" ::: "memory"); might_sleep(); }
long effectful_hint(long flags,long expected) { asm volatile("cli" ::: "memory"); return flags; }
void hint_plain_effect(void) { effectful_hint(0,1); might_sleep(); }
void hint_cast_address(void) { unsigned long flags=saved_off(); long escaped=__builtin_expect((long)&flags,0); restore_value(flags); }
extern long pretend_hint(long,long) __asm__("__builtin_expect");
void hint_fake_builtin(void) { unsigned long flags=saved_off(); restore_value(pretend_hint(flags,1)); }
extern long unknown_hint_effect(void);
void hint_unknown_metadata(void) { unsigned long flags=saved_off(); restore_value(__builtin_expect(flags,unknown_hint_effect())); }
void helper_restore(void) { unsigned long flags=saved_off(); restore_value(flags); }
void atomic_store_restore(void) { unsigned long flags=saved_off(); __atomic_store_n(&flags,0,__ATOMIC_RELAXED); restore_value(flags); }
void atomic_fetch_restore(void) { unsigned long flags=saved_off(); __atomic_fetch_and(&flags,0,__ATOMIC_RELAXED); restore_value(flags); }
static void atomic_clear(unsigned long *slot) { __atomic_store_n(slot,0,__ATOMIC_RELAXED); }
void atomic_helper_restore(void) { unsigned long flags=saved_off(); atomic_clear(&flags); restore_value(flags); }
void atomic_exchange_restore(void) { unsigned long flags=saved_off(); __atomic_exchange_n(&flags,0,__ATOMIC_RELAXED); restore_value(flags); }
void atomic_compare_restore(void) { unsigned long flags=saved_off(), expected=flags; __atomic_compare_exchange_n(&flags,&expected,0,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED); restore_value(flags); }
void c11_atomic_effect(_Atomic(unsigned long) *slot) { __c11_atomic_exchange(slot,0,__ATOMIC_RELAXED); }
unsigned long atomic_field_read(struct flags_record *p) { return __atomic_load_n(&p->flags,__ATOMIC_RELAXED); }
void atomic_field_store(struct flags_record *p) { __atomic_store_n(&p->flags,0,__ATOMIC_RELAXED); }

void copied_restore(void) { unsigned long flags=saved_off(); unsigned long copy=flags; restore_value(copy); }
void nested_restore(void) { unsigned long first=saved_off(); unsigned long second=saved_off(); restore_value(second); restore_value(first); }
void boolean_restore(void) { unsigned long flags=saved_off(); _Bool enabled=(_Bool)(flags & 512); if(enabled) asm volatile("sti" ::: "memory"); }
void loop_restore(void) { unsigned long flags=saved_off(); while(loop_condition) { restore_value(flags); asm volatile("cli" ::: "memory"); } restore_value(flags); }
void lexical_loop_restore(void) { unsigned long flags=saved_off(); while(loop_condition) { unsigned long inner=saved_off(); restore_value(inner); } restore_value(flags); }
void integer_conversion_restore(void) { unsigned long flags=saved_off(); signed _BitInt(7) neg=-1; unsigned _BitInt(7) maximum=127; if(neg==maximum) restore_value(flags); }
void sequenced_restore(void) { unsigned long flags=saved_off(); _Bool enabled=(flags & 512) && (flags=0,1); if(enabled) asm volatile("sti" ::: "memory"); }
void poison(unsigned long *p) { *p=0; }
void escaped_restore(void) { unsigned long flags=saved_off(); poison(&flags); restore_value(flags); }
void wrong_mask(void) { unsigned long flags=saved_off(); if(flags & 1024) asm volatile("sti" ::: "memory"); }
void changed_restore(void) { unsigned long flags=saved_off(); flags=0; restore_value(flags); lockdep_assert_irqs_enabled(); }
void truncated_restore(void) { unsigned long flags=saved_off(); unsigned char low=flags; if(low & 512) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
void increment_loop_restore(void) { unsigned long flags=saved_off(); unsigned long counter=0; while(loop_condition) ++counter; restore_value(flags); }
void decrement_loop_restore(void) { unsigned long flags=saved_off(); unsigned long counter=0; while(loop_condition) --counter; restore_value(flags); }
void increment_loop_unknown(void) { unsigned long flags=saved_off(); unsigned long counter=0; while(loop_condition) ++counter; if(counter & 512) asm volatile("sti" ::: "memory"); }
void post_increment_restore(void) { unsigned long flags=saved_off(); if(flags++ & 512) asm volatile("sti" ::: "memory"); }
void post_decrement_restore(void) { unsigned long flags=saved_off(); if(flags-- & 512) asm volatile("sti" ::: "memory"); }
void pre_increment_restore(void) { unsigned long flags=saved_off() & 512; if(++flags & 512) asm volatile("sti" ::: "memory"); }
void pre_decrement_restore(void) { unsigned long flags=(saved_off() & 512) | 1; if(--flags & 512) asm volatile("sti" ::: "memory"); }
unsigned long post_increment_helper(unsigned long flags) { return flags++; }
void post_helper_restore(void) { restore_value(post_increment_helper(saved_off())); }
unsigned long post_memory_helper(unsigned long *p) { return (*p)++; }
void post_memory_restore(void) { unsigned long flags=saved_off(); restore_value(post_memory_helper(&flags)); }
void post_sequenced_restore(void) { unsigned long flags=saved_off(); _Bool enabled=(flags++ & 512) && (flags=0,1); if(enabled) asm volatile("sti" ::: "memory"); }
void increment_store_restore(void) { unsigned long flags=saved_off() & 512; flags++; restore_value(flags); }
void increment_wrap_enabled(void) { unsigned int flags=(saved_off() & 512) | (~1023U | 511U); if(++flags & 512) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
void decrement_wrap_enabled(void) { unsigned int flags=saved_off() & 512; if(--flags & 512) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
void increment_carry_unknown(void) { unsigned long flags=saved_off(); if(++flags & 512) asm volatile("sti" ::: "memory"); }
void decrement_borrow_unknown(void) { unsigned long flags=saved_off(); if(--flags & 512) asm volatile("sti" ::: "memory"); }
void bitint_prefix_unknown(void) { unsigned _BitInt(10) flags=saved_off() & 512; if(++flags & 512) asm volatile("sti" ::: "memory"); }
void signed_prefix_unknown(void) { long flags=(long)saved_off(); if(++flags & 512) asm volatile("sti" ::: "memory"); }
void post_narrowed(void) { unsigned _BitInt(9) flags=saved_off(); if(flags++ & 512) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
extern unsigned long unknown_high;
void unsigned_add_restore(void) { unsigned long flags=saved_off(); flags += 1024UL; restore_value(flags); }
void unsigned_sub_restore(void) { unsigned long flags=saved_off(); flags -= 1024UL; restore_value(flags); }
void unsigned_masked_restore(void) { unsigned long flags=saved_off(); flags += unknown_high & ~1023UL; restore_value(flags); }
unsigned long unsigned_helper(unsigned long flags) { return flags-1024UL; }
void unsigned_helper_restore(void) { unsigned long flags=saved_off(); restore_value(unsigned_helper(flags+1024UL)); }
void unsigned_result_restore(void) { unsigned long flags=saved_off(); if((flags+=1024UL) & 512) asm volatile("sti" ::: "memory"); }
void unsigned_wrap_restore(void) { unsigned _BitInt(10) flags=saved_off(); flags+=(unsigned _BitInt(10))512; flags+=(unsigned _BitInt(10))512; restore_value(flags); }
void unsigned_memory_helper(unsigned long *p) { *p+=1024UL; }
void unsigned_memory_restore(void) { unsigned long flags=saved_off(); unsigned_memory_helper(&flags); restore_value(flags); }
void unsigned_add_toggle(void) { unsigned long flags=saved_off(); flags+=512UL; restore_value(flags); lockdep_assert_irqs_enabled(); }
void unsigned_sub_toggle(void) { unsigned long flags=saved_off(); flags-=512UL; restore_value(flags); lockdep_assert_irqs_enabled(); }
void unsigned_carry_unknown(void) { unsigned long flags=saved_off(); flags+=1UL; restore_value(flags); }
void signed_add_unknown(void) { long flags=(long)saved_off(); flags+=0; restore_value((unsigned long)flags); }
void unsigned_narrowed(void) { unsigned _BitInt(9) flags=saved_off(); flags+=(unsigned _BitInt(9))0; restore_value(flags); lockdep_assert_irqs_enabled(); }
void shift_right_restore(void) { unsigned long flags=saved_off(); if((flags >> 9) & 1) asm volatile("sti" ::: "memory"); }
void shift_left_restore(void) { unsigned long flags=saved_off(); flags <<= 3; flags >>= 3; restore_value(flags); }
void shift_compound_restore(void) { unsigned long flags=saved_off(); flags >>= 9; flags <<= 9; restore_value(flags); }
unsigned long shift_helper(unsigned long flags, int count) { return flags >> count; }
void shift_helper_restore(void) { unsigned long flags=saved_off(); restore_value(shift_helper(flags,9) << 9); }
void shift_memory_helper(unsigned long *slot) { *slot >>= 9; *slot <<= 9; }
void shift_memory_restore(void) { unsigned long flags=saved_off(); shift_memory_helper(&flags); restore_value(flags); }
void shift_precision_restore(void) { unsigned _BitInt(10) flags=saved_off(); flags >>= 9; flags <<= 9; restore_value(flags); }
void shift_variable_restore(void) { unsigned long flags=saved_off() & 512; flags |= flags << (unknown_high & 7); restore_value(flags); }
void shift_signed_count_restore(void) { unsigned long flags=saved_off() & 512; int count=unknown_high & 7; flags |= flags << count; restore_value(flags); }
void shift_edge_restore(void) { unsigned long flags=saved_off() & 512; flags |= flags << 63; restore_value(flags); }
void shift_wide_count(void) { unsigned long flags=saved_off(); unsigned __int128 count=(unsigned __int128)1 << 64; restore_value(flags >> count); }
void shift_zero_restore(void) { unsigned long flags=saved_off(); restore_value((flags << 0) >> 0); }
void shift_narrow_count_restore(void) { unsigned long flags=saved_off(); unsigned _BitInt(1) count=0; restore_value(flags >> count); }
void shift_wrong_bit(void) { unsigned long flags=saved_off(); if((flags >> 8) & 1) asm volatile("sti" ::: "memory"); }
void shift_unknown_count(void) { unsigned long flags=saved_off(); restore_value(flags >> unknown_high); }
void shift_zero_invalid(void) { saved_off(); restore_value(0UL << unknown_high); }
void shift_width_count(void) { unsigned long flags=saved_off(); unsigned count=64; restore_value(flags >> count); }
void shift_negative_count(void) { unsigned long flags=saved_off(); signed _BitInt(2) count=-1; restore_value(flags >> count); }
void shift_signed_left(void) { long flags=(long)saved_off(); restore_value((unsigned long)(flags << 0)); }
void shift_signed_right(void) { long flags=(long)saved_off(); restore_value((unsigned long)(flags >> 0)); }
void shift_lost_bit(void) { unsigned _BitInt(10) flags=saved_off(); flags <<= 1; restore_value(flags); lockdep_assert_irqs_enabled(); }
void masked_compound_restore(void) { unsigned long flags=saved_off(); flags &= 512; restore_value(flags); }
void or_compound_restore(void) { unsigned long flags=saved_off(); flags |= 0; restore_value(flags); }
void xor_compound_restore(void) { unsigned long flags=saved_off(); flags ^= 0; restore_value(flags); }
void result_compound_restore(void) { unsigned long flags=saved_off(); if(flags &= 512) asm volatile("sti" ::: "memory"); }
unsigned long mask_compound_helper(unsigned long flags) { flags &= 512; return flags; }
void helper_compound_restore(void) { unsigned long flags=saved_off(); restore_value(mask_compound_helper(flags)); }
void cleared_compound(void) { unsigned long flags=saved_off(); flags &= 0; restore_value(flags); lockdep_assert_irqs_enabled(); }
void toggled_compound(void) { unsigned long flags=saved_off(); flags ^= 512; restore_value(flags); lockdep_assert_irqs_enabled(); }
void narrowed_compound(void) { unsigned long flags=saved_off(); unsigned char low=0; low |= flags & 512; if(low) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
void boolean_compound_restore(void) { unsigned long flags=saved_off(); _Bool enabled=0; if(enabled |= flags & 512) asm volatile("sti" ::: "memory"); }
void precision_compound_restore(void) { unsigned long flags=saved_off(); unsigned _BitInt(10) masked=0; masked |= flags & 512; restore_value(masked); }
void assignment_condition_restore(void) { unsigned long flags=saved_off(); unsigned long copy; if((copy=flags) & 512) asm volatile("sti" ::: "memory"); }
void assignment_chain_restore(void) { unsigned long flags=saved_off(); unsigned long first; unsigned long second; if((first=second=flags) & 512) asm volatile("sti" ::: "memory"); }
unsigned long assignment_helper(unsigned long flags) { unsigned long copy; return copy=flags; }
void assignment_return_restore(void) { unsigned long flags=saved_off(); restore_value(assignment_helper(flags)); }
void assignment_argument_restore(void) { unsigned long flags=saved_off(); unsigned long copy; restore_value(copy=flags); }
void assignment_boolean_restore(void) { unsigned long flags=saved_off(); _Bool enabled; if((enabled=flags & 512)) asm volatile("sti" ::: "memory"); }
void assignment_precision_restore(void) { unsigned long flags=saved_off(); unsigned _BitInt(10) copy; if((copy=flags) & 512) asm volatile("sti" ::: "memory"); }
void assignment_sequenced_restore(void) { unsigned long flags=saved_off(); unsigned long copy; if(((copy=flags) & 512) && (copy=0,1)) asm volatile("sti" ::: "memory"); }
unsigned long assignment_memory_helper(unsigned long *slot, unsigned long flags) { return *slot=flags; }
void assignment_memory_restore(void) { unsigned long flags=saved_off(); unsigned long copy; restore_value(assignment_memory_helper(&copy,flags)); }
unsigned long assignment_leak_helper(unsigned long *slot) { unsigned long address; return address=(unsigned long)slot; }
unsigned long assignment_hidden_helper(unsigned long *slot) { unsigned long address; return address=_Generic(slot, unsigned long *: (unsigned long)slot); }
void assignment_hidden_escape(void) { unsigned long flags=saved_off(); assignment_hidden_helper(&flags); restore_value(flags); }
void assignment_address_escape(void) { unsigned long flags=saved_off(); assignment_leak_helper(&flags); restore_value(flags); }
void assignment_or_restore(void) { unsigned long flags=saved_off(); unsigned long copy; if(((copy=flags) & 512) || (copy=0,0)) asm volatile("sti" ::: "memory"); }
void assignment_unknown_branch(void) { unsigned long flags=saved_off(); unsigned long copy; if(((copy=flags) & 512) && loop_condition) asm volatile("sti" ::: "memory"); }
void assignment_narrowed(void) { unsigned long flags=saved_off(); unsigned char copy; if((copy=flags) & 512) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
void assignment_wrong_mask(void) { unsigned long flags=saved_off(); unsigned long copy; if((copy=flags & 1024)) asm volatile("sti" ::: "memory"); }
struct flag_bits { unsigned low:1; signed sign:1; unsigned wide:10; };
void assignment_bitfield_restore(void) { unsigned long flags=saved_off(); struct flag_bits bits; if((bits.wide=flags) & 512) asm volatile("sti" ::: "memory"); }
void assignment_signed_bitfield_restore(void) { unsigned long flags=saved_off(); struct flag_bits bits; if((bits.sign=1)==-1) restore_value(flags); }
void assignment_bitfield_narrowed(void) { unsigned long flags=saved_off(); struct flag_bits bits; if((bits.low=flags & 512)) asm volatile("sti" ::: "memory"); lockdep_assert_irqs_enabled(); }
void compound_field(struct flags_record *p) { p->flags &= 512; }
void arithmetic_field(struct flags_record *p) { p->flags += 1; }
void increment_field(struct flags_record *p) { p->flags++; }
void decrement_field(struct flags_record *p) { --p->flags; }
void write_word(unsigned long *slot) { *slot=snapshot(); asm volatile("cli" ::: "memory"); }
void read_word_restore(const unsigned long *slot) { if(*slot & 512) asm volatile("sti" ::: "memory"); }
void forward_word(unsigned long *slot) { unsigned long *alias=slot; write_word(alias); }
void zero_word(unsigned long *slot) { slot[0]=snapshot(); asm volatile("cli" ::: "memory"); }
void zero_read_restore(const unsigned long *slot) { if(slot[0] & 512) asm volatile("sti" ::: "memory"); }
void zero_memory_restore(void) { unsigned long flags; zero_word(&flags); zero_read_restore(&flags); }
void zero_memory_changed(void) { unsigned long flags; zero_word(&flags); flags=0; zero_read_restore(&flags); lockdep_assert_irqs_enabled(); }
void memory_restore(void) { unsigned long flags; write_word(&flags); read_word_restore(&flags); }
void memory_forwarded(void) { unsigned long flags; unsigned long *alias=&flags; forward_word(alias); read_word_restore(alias); }
void memory_nested(void) { unsigned long first; unsigned long second; write_word(&first); write_word(&second); read_word_restore(&second); read_word_restore(&first); }
void memory_lock_restore(void) { unsigned long flags; write_word(&flags); hold(&flag_guard); drop(&flag_guard); read_word_restore(&flags); }
extern void opaque_word(unsigned long *slot, struct raw_spinlock *guard) __attribute__((btf_decl_tag("context_require:guard")));
void memory_opaque(void) { unsigned long flags; write_word(&flags); hold(&flag_guard); opaque_word(&flags,&flag_guard); drop(&flag_guard); read_word_restore(&flags); }
unsigned long *return_word(unsigned long *p) { return p; }
void memory_return_escape(void) { unsigned long flags; write_word(&flags); return_word(&flags); read_word_restore(&flags); }
void partial_word(unsigned *slot) { *slot=0; }
void memory_partial(void) { unsigned long flags; write_word(&flags); partial_word((unsigned *)&flags); read_word_restore(&flags); }
void volatile_word(volatile unsigned long *slot) { *slot=snapshot(); asm volatile("cli" ::: "memory"); }
void memory_volatile(void) { unsigned long flags; volatile_word(&flags); read_word_restore(&flags); }
void copy_word(unsigned long *dst, const unsigned long *src) { *dst=*src; }
void memory_same_alias(void) { unsigned long flags; write_word(&flags); copy_word(&flags,&flags); read_word_restore(&flags); }
void different_word(unsigned long long *slot) { *slot=0; }
void memory_wrong_type(void) { unsigned long flags; write_word(&flags); different_word(&flags); read_word_restore(&flags); }
unsigned long *generic_word(unsigned long *p) { return _Generic(p, unsigned long *: p); }
void memory_generic_escape(void) { unsigned long flags; write_word(&flags); hold(&flag_guard); opaque_word(generic_word(&flags),&flag_guard); drop(&flag_guard); read_word_restore(&flags); }
void cleanup_restore(unsigned long *slot) { restore_value(*slot); }
void cleanup_unlock(unsigned *unused) { drop(&flag_guard); }
void cleanup_sleep(unsigned *unused) { might_sleep(); }
extern void cleanup_native_drop(unsigned *slot) __attribute__((release_capability(&flag_guard)));
extern void cleanup_opaque(unsigned *slot);
void cleanup_flags_restore(void) { unsigned long flags __attribute__((cleanup(cleanup_restore)))=saved_off(); }
void cleanup_nested_restore(void) { unsigned long outer __attribute__((cleanup(cleanup_restore)))=saved_off(); unsigned long inner __attribute__((cleanup(cleanup_restore)))=saved_off(); }
void cleanup_lock_restore(void) { unsigned long flags __attribute__((cleanup(cleanup_restore)))=saved_off(); unsigned unlock __attribute__((cleanup(cleanup_unlock)))=0; hold(&flag_guard); }
void cleanup_wrong_order(void) { unsigned unlock __attribute__((cleanup(cleanup_unlock)))=0; unsigned long flags __attribute__((cleanup(cleanup_restore)))=saved_off(); hold(&flag_guard); }
void cleanup_native_release(void) { unsigned unlock __attribute__((cleanup(cleanup_native_drop)))=0; asm volatile("cli" ::: "memory"); hold(&flag_guard); }
void cleanup_missing_release(void) { unsigned unlock __attribute__((cleanup(cleanup_native_drop)))=0; }
void cleanup_atomic_sleep(void) { unsigned sleep __attribute__((cleanup(cleanup_sleep)))=0; asm volatile("cli" ::: "memory"); }
void cleanup_unknown(void) { unsigned slot __attribute__((cleanup(cleanup_opaque)))=0; }
unsigned long cleanup_return_flags(void) { unsigned long flags __attribute__((cleanup(cleanup_restore)))=saved_off(); return flags; }
void cleanup_return_restore(void) { unsigned long flags=cleanup_return_flags(); asm volatile("cli" ::: "memory"); restore_value(flags); }
void cleanup_early_restore(int early) { unsigned long flags __attribute__((cleanup(cleanup_restore)))=saved_off(); if(early) return; }
void cleanup_early_caller(void) { cleanup_early_restore(loop_condition); }
void cleanup_loop_restore(void) { while(loop_condition) { unsigned long flags __attribute__((cleanup(cleanup_restore)))=saved_off(); } }
void cleanup_shadow_restore(void) { unsigned long flags __attribute__((cleanup(cleanup_restore)))=saved_off(); { unsigned long flags __attribute__((cleanup(cleanup_restore)))=saved_off(); } }
void cleanup_goto(int jump) { { unsigned long flags __attribute__((cleanup(cleanup_restore)))=saved_off(); if(jump) goto done; } done: ; }
void cleanup_goto_caller(void) { cleanup_goto(loop_condition); }
void cleanup_clear(unsigned long *slot) { *slot=0; restore_value(*slot); }
unsigned long cleanup_return_changed(void) { unsigned long flags __attribute__((cleanup(cleanup_clear)))=saved_off(); return flags; }
void cleanup_changed_return_caller(void) { unsigned long flags=cleanup_return_changed(); asm volatile("cli" ::: "memory"); restore_value(flags); }
void cleanup_clobber(void) { unsigned long flags __attribute__((cleanup(cleanup_clear)))=saved_off(); }
void switch_cleanup_value(void) { switch(({ unsigned long flags __attribute__((cleanup(cleanup_clear)))=saved_off(); flags & 512; })) { case 512: asm volatile("sti" ::: "memory"); break; default: break; } }
#define STMT_FLAGS() ({ unsigned long flags=saved_off(); flags; })
void stmt_value_restore(void) { restore_value(({ unsigned long flags=saved_off(); flags; })); }
void stmt_value_null_tail(void) { restore_value(({ unsigned long flags=saved_off(); flags;;; })); }
void stmt_value_macro(void) { restore_value(STMT_FLAGS()); restore_value(STMT_FLAGS()); }
unsigned long stmt_flags(void) { return ({ unsigned long flags=saved_off(); flags; }); }
void stmt_value_return(void) { restore_value(stmt_flags()); }
void stmt_value_cleanup(void) { restore_value(({ unsigned long flags __attribute__((cleanup(cleanup_clear)))=saved_off(); flags; })); }
void stmt_value_postfix(void) { unsigned long flags=saved_off() & 512; restore_value(({ flags++; })); }
void stmt_value_precision(void) { restore_value(({ unsigned _BitInt(10) flags=saved_off(); flags; })); }
void stmt_value_sleep(void) { saved_off(); restore_value(({ might_sleep(); 0UL; })); }
void stmt_value_unknown(void) { saved_off(); restore_value(({ long flags=loop_condition; flags+0; })); }
void stmt_value_narrowed(void) { restore_value(({ unsigned char flags=saved_off(); flags; })); lockdep_assert_irqs_enabled(); }
void stmt_value_last(void) { unsigned long flags=saved_off(); restore_value(({ flags=512; flags=0; flags; })); lockdep_assert_irqs_enabled(); }
void stmt_value_opaque(void) { restore_value(({ unsigned slot __attribute__((cleanup(cleanup_opaque)))=0; saved_off(); })); }

int flag_handler(int irq, void *data) { hold(&flag_guard); drop(&flag_guard); return 0; }
void flag_registration(void) { request_irq(1,flag_handler,0,"flags",0); }
struct file_operations { void (*a)(void),(*b)(void),(*c)(void),(*d)(void),(*e)(struct flags_record *),(*f)(void),(*g)(void),(*h)(void),(*i)(void),(*j)(void),(*k)(void),(*l)(void),(*m)(void),(*n)(void),(*o)(void),(*p)(void),(*q)(void),(*r)(void),(*s)(void),(*t)(void),(*u)(void),(*v)(void),(*w)(void),(*x)(void),(*y)(void),(*z)(void),(*aa)(void),(*ab)(void); void (*word)(const unsigned long *); };
const struct file_operations cleanup_operations = { .a=cleanup_flags_restore, .b=cleanup_nested_restore, .c=cleanup_lock_restore, .d=cleanup_wrong_order, .f=cleanup_native_release, .g=cleanup_missing_release, .h=cleanup_atomic_sleep, .i=cleanup_unknown, .j=cleanup_return_restore, .k=cleanup_early_caller, .l=cleanup_loop_restore, .m=cleanup_clobber, .n=cleanup_shadow_restore, .o=cleanup_goto_caller, .p=cleanup_changed_return_caller };
const struct file_operations assignment_operations = { .a=assignment_condition_restore, .b=assignment_chain_restore, .c=assignment_return_restore, .d=assignment_argument_restore, .f=assignment_boolean_restore, .g=assignment_precision_restore, .h=assignment_sequenced_restore, .i=assignment_narrowed, .j=assignment_wrong_mask, .k=assignment_bitfield_restore, .l=assignment_signed_bitfield_restore, .m=assignment_bitfield_narrowed, .n=assignment_memory_restore, .o=assignment_address_escape, .p=assignment_or_restore, .q=assignment_unknown_branch, .r=assignment_hidden_escape };
const struct file_operations increment_operations = { .a=post_increment_restore, .b=post_decrement_restore, .c=pre_increment_restore, .d=pre_decrement_restore, .f=post_helper_restore, .g=post_memory_restore, .h=post_sequenced_restore, .i=increment_store_restore, .j=increment_wrap_enabled, .k=decrement_wrap_enabled, .l=increment_carry_unknown, .m=decrement_borrow_unknown, .n=signed_prefix_unknown, .o=post_narrowed, .p=bitint_prefix_unknown, .q=increment_loop_restore, .r=decrement_loop_restore, .s=increment_loop_unknown };
const struct file_operations shift_operations = { .a=shift_right_restore, .b=shift_left_restore, .c=shift_compound_restore, .d=shift_helper_restore, .f=shift_memory_restore, .g=shift_precision_restore, .h=shift_variable_restore, .i=shift_zero_restore, .j=shift_narrow_count_restore, .k=shift_wrong_bit, .l=shift_unknown_count, .m=shift_width_count, .n=shift_negative_count, .o=shift_signed_left, .p=shift_signed_right, .q=shift_lost_bit, .r=shift_signed_count_restore, .s=shift_edge_restore, .t=shift_wide_count, .u=shift_zero_invalid };
const struct file_operations arithmetic_operations = { .a=unsigned_add_restore, .b=unsigned_sub_restore, .c=unsigned_masked_restore, .d=unsigned_helper_restore, .f=unsigned_result_restore, .g=unsigned_wrap_restore, .h=unsigned_memory_restore, .i=unsigned_add_toggle, .j=unsigned_sub_toggle, .k=unsigned_carry_unknown, .l=signed_add_unknown, .m=unsigned_narrowed };
const struct file_operations flag_operations = { task_read, still_enabled, no_irq_grant, protected_read, read_field, conditional_restore, helper_restore, copied_restore, nested_restore, boolean_restore, loop_restore, escaped_restore, wrong_mask, changed_restore, truncated_restore, lexical_loop_restore, integer_conversion_restore, sequenced_restore, masked_compound_restore, or_compound_restore, xor_compound_restore, result_compound_restore, helper_compound_restore, cleared_compound, toggled_compound, narrowed_compound, boolean_compound_restore, precision_compound_restore };
const struct file_operations atomic_flag_operations = { .a=atomic_store_restore, .b=atomic_fetch_restore,
 .c=atomic_helper_restore, .d=atomic_exchange_restore, .f=atomic_compare_restore };
const struct file_operations ternary_operations = { .a=ternary_restore, .b=ternary_reverse, .c=ternary_sequenced, .d=ternary_nested, .f=ternary_loop, .g=ternary_wrong_mask, .h=ternary_toggle };
const struct file_operations vla_operations = { .a=vla_parameter_caller, .b=vla_pointer_caller, .c=vla_nested_caller, .d=vla_pure_caller, .f=fixed_parameter_caller, .g=unevaluated_parameter_caller, .h=local_vla_effect };
const struct file_operations selection_operations = { .a=selected_flags, .b=chosen_flags, .c=selected_unevaluated, .d=selected_flag_sleep, .f=selected_flag_escape, .g=selected_flag_write };
const struct file_operations hint_borrowed_operations = { .word=hint_borrowed };
const struct file_operations hint_operations = { .a=hint_restore, .b=hint_unlikely, .c=hint_probability, .d=hint_nested, .f=hint_result, .g=hint_postfix, .h=hint_private, .i=hint_source_effect, .j=hint_counted, .k=hint_metadata_write, .l=hint_metadata_sleep, .m=hint_unknown, .n=hint_certain_unknown, .o=hint_sleep, .p=hint_plain_effect };
const struct file_operations hint_opaque_operations = { .a=hint_cast_address, .b=hint_fake_builtin, .c=hint_unknown_metadata };
const struct file_operations switch_additional_operations = { .a=switch_sleep, .b=switch_nested, .c=switch_goto, .d=switch_cleanup_value };
const struct file_operations switch_operations = { .a=switch_helper_restore, .b=switch_default_restore, .c=switch_no_default, .d=switch_grouped_restore, .f=switch_range_restore, .g=switch_partial_bits, .h=switch_signed_restore, .i=switch_unsigned_case, .j=switch_selector_once, .k=switch_unknown, .l=switch_full_unknown, .m=switch_narrowed, .n=switch_fallthrough, .o=switch_opaque };
const struct file_operations compare_signed_operations = { .a=compare_signed_le, .b=compare_signed_ge, .c=compare_wide_restore };
const struct file_operations compare_operations = { .a=compare_gt_restore, .b=compare_ge_restore, .c=compare_lt_restore, .d=compare_le_restore, .f=compare_signed_restore, .g=compare_negative_restore, .h=compare_promoted_restore, .i=compare_precision_restore, .j=compare_signed_precision, .k=compare_mixed_restore, .l=compare_unknown, .m=compare_signed_unknown, .n=compare_mixed_wrong, .o=compare_narrowed, .p=compare_wrong_threshold };
const struct file_operations stmt_value_operations = { .a=stmt_value_restore, .b=stmt_value_null_tail, .c=stmt_value_macro, .d=stmt_value_return, .f=stmt_value_cleanup, .g=stmt_value_postfix, .h=stmt_value_precision, .i=stmt_value_sleep, .j=stmt_value_unknown, .k=stmt_value_narrowed, .l=stmt_value_opaque, .m=stmt_value_last };
const struct file_operations gnu_value_operations = { .a=gnu_value_restore, .b=gnu_value_local, .c=gnu_value_postfix, .d=gnu_value_once, .f=gnu_value_false_mutation, .g=gnu_value_precision, .h=gnu_value_unknown, .i=gnu_value_narrowed, .j=gnu_value_unsupported, .k=gnu_value_sleep };
const struct file_operations ternary_value_operations = { .a=ternary_value_restore, .b=ternary_value_local, .c=ternary_value_sequenced, .d=ternary_value_private, .f=ternary_value_precision, .g=ternary_value_boolean, .h=ternary_value_common, .i=ternary_value_unknown, .j=ternary_value_narrowed, .k=ternary_value_signed_conversion, .l=ternary_value_unsupported };
const struct file_operations zero_memory_operations = { .a=zero_memory_restore, .b=zero_memory_changed };
const struct file_operations memory_flag_operations = { .a=memory_restore, .b=memory_forwarded, .c=memory_nested, .d=memory_lock_restore,
 .f=memory_opaque, .g=memory_return_escape, .h=memory_partial, .i=memory_volatile, .j=memory_same_alias, .k=memory_wrong_type, .l=memory_generic_escape };
''')
    observe = ['-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
               '-Xclang', 'ebpfos-source-context-effects', '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts]
    subprocess.run(['clang-18', '-fsyntax-only', *observe, source], check=True)
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', output], check=True)
    document = json.loads(output.read_text())
    rows = {r['name']: r['resources'] for r in document['functions']}
    names = ['task_read', 'still_enabled', 'no_irq_grant', 'protected_read', 'read_field', 'conditional_restore',
             'helper_restore', 'copied_restore', 'nested_restore', 'boolean_restore', 'loop_restore', 'lexical_loop_restore', 'integer_conversion_restore', 'sequenced_restore',
             'escaped_restore', 'wrong_mask', 'changed_restore', 'truncated_restore',
             'masked_compound_restore', 'or_compound_restore', 'xor_compound_restore', 'result_compound_restore',
             'helper_compound_restore', 'cleared_compound', 'toggled_compound', 'narrowed_compound',
             'boolean_compound_restore', 'precision_compound_restore',
             'assignment_condition_restore', 'assignment_chain_restore', 'assignment_return_restore', 'assignment_argument_restore',
             'assignment_boolean_restore', 'assignment_precision_restore', 'assignment_sequenced_restore',
             'assignment_memory_restore', 'assignment_address_escape', 'assignment_hidden_escape', 'assignment_or_restore', 'assignment_unknown_branch', 'assignment_narrowed', 'assignment_wrong_mask', 'assignment_bitfield_restore',
             'assignment_signed_bitfield_restore', 'assignment_bitfield_narrowed',
             'cleanup_flags_restore', 'cleanup_nested_restore', 'cleanup_lock_restore', 'cleanup_wrong_order',
             'cleanup_native_release', 'cleanup_missing_release', 'cleanup_atomic_sleep', 'cleanup_return_restore', 'cleanup_early_caller', 'cleanup_loop_restore', 'cleanup_clobber', 'cleanup_shadow_restore', 'cleanup_goto_caller', 'cleanup_changed_return_caller',
             'memory_restore', 'memory_forwarded', 'memory_nested', 'memory_lock_restore',
             'memory_opaque', 'memory_return_escape', 'memory_partial', 'memory_volatile', 'memory_same_alias', 'memory_wrong_type', 'memory_generic_escape']
    names += ['increment_loop_restore', 'decrement_loop_restore', 'increment_loop_unknown']
    names += ['ternary_restore', 'ternary_reverse', 'ternary_sequenced', 'ternary_nested', 'ternary_loop', 'ternary_wrong_mask', 'ternary_toggle']
    names += ['vla_parameter_caller', 'vla_pointer_caller', 'vla_nested_caller', 'vla_pure_caller', 'fixed_parameter_caller', 'unevaluated_parameter_caller', 'local_vla_effect']
    names += ['selected_flags', 'chosen_flags', 'selected_unevaluated', 'selected_flag_sleep', 'selected_flag_escape', 'selected_flag_write']
    names += ['hint_borrowed']
    names += ['hint_restore', 'hint_unlikely', 'hint_probability', 'hint_nested', 'hint_result', 'hint_postfix', 'hint_private', 'hint_source_effect', 'hint_counted', 'hint_metadata_write', 'hint_metadata_sleep', 'hint_unknown', 'hint_certain_unknown', 'hint_sleep', 'hint_plain_effect', 'hint_cast_address']
    names += ['switch_sleep', 'switch_nested', 'switch_goto', 'switch_cleanup_value']
    names += ['switch_helper_restore', 'switch_default_restore', 'switch_no_default', 'switch_grouped_restore', 'switch_range_restore', 'switch_partial_bits', 'switch_signed_restore', 'switch_unsigned_case', 'switch_selector_once', 'switch_unknown', 'switch_full_unknown', 'switch_narrowed', 'switch_fallthrough']
    names += ['compare_signed_le', 'compare_signed_ge', 'compare_wide_restore']
    names += ['compare_gt_restore', 'compare_ge_restore', 'compare_lt_restore', 'compare_le_restore', 'compare_signed_restore', 'compare_negative_restore', 'compare_promoted_restore', 'compare_precision_restore', 'compare_signed_precision', 'compare_mixed_restore', 'compare_unknown', 'compare_signed_unknown', 'compare_mixed_wrong', 'compare_narrowed', 'compare_wrong_threshold']
    names += ['zero_memory_restore', 'zero_memory_changed']
    names += ['stmt_value_restore', 'stmt_value_null_tail', 'stmt_value_macro', 'stmt_value_return', 'stmt_value_cleanup', 'stmt_value_postfix', 'stmt_value_precision', 'stmt_value_sleep', 'stmt_value_unknown', 'stmt_value_narrowed', 'stmt_value_last']
    names += ['gnu_value_restore', 'gnu_value_local', 'gnu_value_postfix', 'gnu_value_once', 'gnu_value_false_mutation', 'gnu_value_precision', 'gnu_value_unknown', 'gnu_value_narrowed', 'gnu_value_unsupported', 'gnu_value_sleep']
    names += ['ternary_value_restore', 'ternary_value_local', 'ternary_value_sequenced', 'ternary_value_private',
              'ternary_value_precision', 'ternary_value_boolean', 'ternary_value_common', 'ternary_value_unknown',
              'ternary_value_narrowed', 'ternary_value_signed_conversion', 'ternary_value_unsupported']
    names += ['post_increment_restore', 'post_decrement_restore', 'pre_increment_restore', 'pre_decrement_restore',
              'post_helper_restore', 'post_memory_restore', 'post_sequenced_restore', 'increment_store_restore',
              'increment_wrap_enabled', 'decrement_wrap_enabled', 'increment_carry_unknown', 'decrement_borrow_unknown',
              'signed_prefix_unknown', 'bitint_prefix_unknown', 'post_narrowed']
    names += ['unsigned_add_restore', 'unsigned_sub_restore', 'unsigned_masked_restore', 'unsigned_helper_restore',
              'unsigned_result_restore', 'unsigned_wrap_restore', 'unsigned_memory_restore', 'unsigned_add_toggle',
              'unsigned_sub_toggle', 'unsigned_carry_unknown', 'signed_add_unknown', 'unsigned_narrowed']
    names += ['shift_right_restore', 'shift_left_restore', 'shift_compound_restore', 'shift_helper_restore',
              'shift_memory_restore', 'shift_precision_restore', 'shift_variable_restore', 'shift_zero_restore',
              'shift_narrow_count_restore', 'shift_wrong_bit', 'shift_unknown_count', 'shift_width_count',
              'shift_negative_count', 'shift_signed_left', 'shift_signed_right', 'shift_lost_bit',
              'shift_signed_count_restore', 'shift_edge_restore', 'shift_wide_count', 'shift_zero_invalid']
    variants = {name+('-off' if c['functions'][0]['before']['irq_disabled'] else '-on'): c
                for name in names for c in rows[name]['certificates']}
    rejected = {}
    for label in variants:
        if label == 'task_read-off':
            rejected[label] = 'sleep in atomic context'
        elif label == 'still_enabled-off':
            rejected[label] = 'interrupts must be enabled'
        elif label == 'no_irq_grant-on':
            rejected[label] = 'IRQ-shared lock requires disabled interrupts'
        elif label == 'cleanup_missing_release-on':
            rejected[label] = 'invalid function context contract'
        elif label == 'cleanup_missing_release-off':
            rejected[label] = 'original caller context differs'
        elif label == 'cleanup_wrong_order-on':
            rejected[label] = 'invalid block context'
        elif label.startswith('cleanup_atomic_sleep-'):
            rejected[label] = 'sleep in atomic context'
        elif label == 'assignment_unknown_branch-on':
            rejected[label] = 'return obligations differ'
        elif label == 'local_vla_effect-on' or label == 'local_vla_effect-off' or label in ['vla_parameter_caller-off', 'vla_pointer_caller-off', 'vla_nested_caller-off', 'fixed_parameter_caller-off', 'unevaluated_parameter_caller-off']:
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith('selected_flag_write-'):
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith('selected_flag_sleep-'):
            rejected[label] = 'sleep in atomic context'
        elif label.startswith('selected_flag_escape-'):
            rejected[label] = 'return obligations differ'
        elif label == 'hint_borrowed-off':
            rejected[label] = 'return obligations differ'
        elif label.startswith(('hint_unknown-', 'hint_certain_unknown-', 'hint_cast_address-')):
            rejected[label] = 'return obligations differ'
        elif label.startswith(('hint_metadata_sleep-', 'hint_plain_effect-')) or label == 'hint_sleep-off':
            rejected[label] = 'sleep in atomic context'
        elif label == 'switch_sleep-off':
            rejected[label] = 'sleep in atomic context'
        elif label.startswith('switch_goto-'):
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith('switch_unknown-') or label == 'switch_full_unknown-on':
            rejected[label] = 'return obligations differ'
        elif label.startswith('switch_narrowed-'):
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith('switch_fallthrough-'):
            rejected[label] = 'interrupts must be disabled'
        elif label.startswith(('compare_unknown-', 'compare_signed_unknown-')):
            rejected[label] = 'return obligations differ'
        elif label.startswith(('compare_mixed_wrong-', 'compare_narrowed-', 'compare_wrong_threshold-')):
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith('zero_memory_changed-'):
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith('stmt_value_sleep-'):
            rejected[label] = 'sleep in atomic context'
        elif label.startswith('stmt_value_unknown-'):
            rejected[label] = 'return obligations differ'
        elif label.startswith(('stmt_value_narrowed-', 'stmt_value_last-')):
            rejected[label] = 'interrupts must be enabled'
        elif label == 'gnu_value_sleep-off':
            rejected[label] = 'sleep in atomic context'
        elif label.startswith(('gnu_value_unknown-', 'gnu_value_unsupported-')):
            rejected[label] = 'return obligations differ'
        elif label.startswith('gnu_value_narrowed-'):
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith('ternary_value_unknown-') or label == 'ternary_value_unsupported-on':
            rejected[label] = 'return obligations differ'
        elif label.startswith(('ternary_value_narrowed-', 'ternary_value_signed_conversion-')):
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith(('increment_carry_unknown-', 'decrement_borrow_unknown-', 'signed_prefix_unknown-', 'bitint_prefix_unknown-', 'increment_loop_unknown-')):
            rejected[label] = 'return obligations differ'
        elif label.startswith('post_narrowed-') or label in ['increment_wrap_enabled-on', 'decrement_wrap_enabled-on']:
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith(('shift_wrong_bit-', 'shift_unknown_count-', 'shift_width_count-', 'shift_negative_count-', 'shift_signed_left-', 'shift_signed_right-', 'shift_wide_count-', 'shift_zero_invalid-', 'ternary_wrong_mask-')):
            rejected[label] = 'return obligations differ'
        elif label.startswith('shift_lost_bit-'):
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith(('unsigned_carry_unknown-', 'signed_add_unknown-')):
            rejected[label] = 'return obligations differ'
        elif label.startswith('unsigned_narrowed-') or label in ['unsigned_add_toggle-on', 'unsigned_sub_toggle-on']:
            rejected[label] = 'interrupts must be enabled'
        elif label.startswith(('assignment_hidden_escape-', 'assignment_address_escape-', 'assignment_wrong_mask-', 'wrong_mask-', 'memory_opaque-', 'memory_return_escape-', 'memory_partial-', 'memory_volatile-', 'memory_wrong_type-', 'memory_generic_escape-')):
            rejected[label] = 'return obligations differ'
        elif label.startswith(('assignment_narrowed-', 'assignment_bitfield_narrowed-', 'changed_restore-', 'truncated_restore-', 'cleared_compound-', 'narrowed_compound-')) or label == 'toggled_compound-on':
            rejected[label] = 'interrupts must be enabled'
    # Without a caller's scalar relation the helper's off-entry contract
    # retains both return states; an on-entry helper can only remain on.
    for helper, prefix in [('restore_value', 'unbound_restore'), ('restore_ternary', 'unbound_ternary'), ('compare_restore', 'unbound_comparison'), ('switch_restore', 'unbound_switch')]:
        for c in rows[helper]['certificates']:
            disabled = c['functions'][0]['before']['irq_disabled']
            label = prefix+('-off' if disabled else '-on')
            variants[label] = c
            if disabled:
                rejected[label] = 'return obligations differ'
    for name, prefix in [('read_word_restore', 'unbound_word'), ('zero_read_restore', 'unbound_zero_word')]:
        for c in rows[name]['certificates']:
            disabled = c['functions'][0]['before']['irq_disabled']
            label = prefix+('-off' if disabled else '-on')
            variants[label] = c
            if disabled:
                rejected[label] = 'return obligations differ'
    for label, flags in [('plain', []), ('observed', observe)]:
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                        *flags, '-o', work/(label+'-irq-flag-reads.bc')], check=True)
    subprocess.run(['llvm-diff-18', work/'plain-irq-flag-reads.bc', work/'observed-irq-flag-reads.bc'], check=True)
    return work, rows, variants, rejected, document


def test_source_flag_reads_preserve_irq_without_granting_permissions(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants, rejected, _ = source_irq_flag_reads
    for name in ['snapshot', 'task_read', 'still_enabled', 'no_irq_grant', 'protected_read', 'read_field', 'conditional_restore']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
    for name in ['pointer_output', 'narrow_output', 'extra_instruction', 'data_output', 'read_write_field']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    library = tmp_path/'flag-read-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for label, data in variants.items():
        if label in rejected:
            with pytest.raises(OSError, match=rejected[label]):
                admit(library, data)
        else:
            admit(library, data)


def test_source_assembly_outputs_remain_memory_obligations(source_irq_flag_reads):
    _, rows, _, _, document = source_irq_flag_reads
    writer = next(r for r in document['functions'] if r['name'] == 'read_field')
    stores = [s for s in writer['source']['derived_cfg']['blocks'] for s in s['events']
              if s['operation'] == 'store']
    assert any(s['address'].get('field') == 'flags' for s in stores)
    assert any(s['event']['address'].get('field') == 'flags' for s in rows['read_field']['accesses'])
    record = next(r for r in document['types'] if r['name'] == 'flags_record')
    users = next(f for f in record['fields'] if f['name'] == 'flags')['source_users']
    assert any(u['function'] == writer['id'] and u['operation'] == 'store' for u in users)
    read_write = next(r for r in document['functions'] if r['name'] == 'read_write_field')
    assert {u['operation'] for u in users if u['function'] == read_write['id']} == {'load', 'store'}
    assert not record['derived_protocol']['complete']
    assert not record['derived_protocol']['memory_users_complete']


def test_source_flag_read_facts_require_the_x86_64_target(source_irq_flag_reads):
    work, _, _, _, _ = source_irq_flag_reads
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    facts, output = work/'non-x86-flag-reads.json', work/'non-x86-flag-reads.derived.json'
    subprocess.run(['clang-18', '--target=aarch64-linux-gnu', '-fsyntax-only',
                    '-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
                    '-Xclang', 'ebpfos-source-context-effects', '-Xclang', '-plugin-arg-ebpfos-source-context-effects',
                    '-Xclang', facts, work/'irq-flag-reads.c'], check=True)
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', output], check=True)
    row = next(r for r in json.loads(output.read_text())['functions'] if r['name'] == 'snapshot')
    assert not row['resources']['complete'] and not row['resources']['certificates']


def test_saved_irq_flags_restore_original_state(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, _, _, _ = source_irq_flag_reads
    library = tmp_path/'saved-flag-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['conditional_restore', 'helper_restore', 'copied_restore', 'nested_restore', 'boolean_restore', 'loop_restore', 'lexical_loop_restore', 'integer_conversion_restore', 'sequenced_restore',
                 'ternary_restore', 'ternary_reverse', 'ternary_sequenced', 'ternary_nested', 'ternary_loop',
                 'ternary_value_restore', 'ternary_value_local', 'ternary_value_sequenced', 'ternary_value_private',
                 'ternary_value_precision', 'ternary_value_boolean', 'ternary_value_common',
                 'gnu_value_restore', 'gnu_value_local', 'gnu_value_postfix', 'gnu_value_once', 'gnu_value_false_mutation', 'gnu_value_precision',
                 'stmt_value_restore', 'stmt_value_null_tail', 'stmt_value_macro', 'stmt_value_return', 'stmt_value_cleanup', 'stmt_value_postfix', 'stmt_value_precision', 'zero_memory_restore',
                 'compare_gt_restore', 'compare_ge_restore', 'compare_lt_restore', 'compare_le_restore', 'compare_signed_restore', 'compare_negative_restore', 'compare_promoted_restore', 'compare_precision_restore', 'compare_signed_precision', 'compare_mixed_restore', 'compare_signed_le', 'compare_signed_ge', 'compare_wide_restore',
                 'switch_helper_restore', 'switch_default_restore', 'switch_no_default', 'switch_grouped_restore', 'switch_range_restore', 'switch_partial_bits', 'switch_signed_restore', 'switch_unsigned_case', 'switch_selector_once', 'switch_nested', 'switch_cleanup_value',
                 'selected_flags', 'chosen_flags', 'selected_unevaluated', 'hint_restore', 'hint_unlikely', 'hint_probability', 'hint_nested', 'hint_result', 'hint_postfix', 'hint_private', 'hint_source_effect', 'hint_counted', 'hint_metadata_write']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
        for c in rows[name]['certificates']:
            admit(library, c)
            assert c['functions'][0]['before'] == c['functions'][0]['after'], name
    assert rows['restore_ternary']['certificates']
    for c in rows['ternary_toggle']['certificates']:
        admit(library, c)
        assert c['functions'][0]['before']['irq_disabled'] != c['functions'][0]['after']['irq_disabled']


def test_bitwise_compound_updates_preserve_saved_flag_values(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, _, _, _ = source_irq_flag_reads
    library = tmp_path/'compound-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['masked_compound_restore', 'or_compound_restore', 'xor_compound_restore',
                 'result_compound_restore', 'helper_compound_restore', 'boolean_compound_restore', 'precision_compound_restore']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
        for c in rows[name]['certificates']:
            admit(library, c)
            assert c['functions'][0]['before'] == c['functions'][0]['after'], name


def test_increment_values_capture_old_and_stored_results(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants, rejected, _ = source_irq_flag_reads
    library = tmp_path/'increment-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['post_increment_restore', 'post_decrement_restore', 'pre_increment_restore', 'pre_decrement_restore',
                 'post_helper_restore', 'post_memory_restore', 'post_sequenced_restore', 'increment_store_restore',
                 'increment_loop_restore', 'decrement_loop_restore']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
        for c in rows[name]['certificates']:
            admit(library, c)
            assert c['functions'][0]['before'] == c['functions'][0]['after'], name
    for label, c in variants.items():
        if label.startswith(('increment_wrap_enabled-', 'decrement_wrap_enabled-', 'increment_carry_unknown-', 'decrement_borrow_unknown-', 'signed_prefix_unknown-', 'bitint_prefix_unknown-', 'increment_loop_unknown-', 'post_narrowed-')):
            if label in rejected:
                with pytest.raises(OSError, match=rejected[label]):
                    admit(library, c)
            else:
                admit(library, c)


def test_unsigned_arithmetic_preserves_defined_flag_bits(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants, rejected, _ = source_irq_flag_reads
    library = tmp_path/'unsigned-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['unsigned_add_restore', 'unsigned_sub_restore', 'unsigned_masked_restore', 'unsigned_helper_restore',
                 'unsigned_result_restore', 'unsigned_wrap_restore', 'unsigned_memory_restore']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
        for c in rows[name]['certificates']:
            admit(library, c)
            assert c['functions'][0]['before'] == c['functions'][0]['after'], name
    for label, c in variants.items():
        if label.startswith(('unsigned_add_toggle-', 'unsigned_sub_toggle-', 'unsigned_carry_unknown-', 'signed_add_unknown-', 'unsigned_narrowed-')):
            if label in rejected:
                with pytest.raises(OSError, match=rejected[label]):
                    admit(library, c)
            else:
                admit(library, c)


def test_unsigned_shifts_require_defined_counts(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants, rejected, _ = source_irq_flag_reads
    library = tmp_path/'shift-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['shift_right_restore', 'shift_left_restore', 'shift_compound_restore', 'shift_helper_restore',
                 'shift_memory_restore', 'shift_precision_restore', 'shift_variable_restore', 'shift_zero_restore',
                 'shift_narrow_count_restore', 'shift_signed_count_restore', 'shift_edge_restore']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
        for c in rows[name]['certificates']:
            admit(library, c)
            assert c['functions'][0]['before'] == c['functions'][0]['after'], name
    for label, c in variants.items():
        if label.startswith('shift_'):
            if label in rejected:
                with pytest.raises(OSError, match=rejected[label]):
                    admit(library, c)
            else:
                admit(library, c)


@pytest.mark.parametrize('operators,function,side', [(['+', '-'], 'unsigned_add_restore', 'result'),
                                                   (['<<', '>>'], 'shift_right_restore', 'result'),
                                                   (['<<', '>>'], 'shift_right_restore', 'count')])
def test_arithmetic_needs_recorded_unsigned_expression_type(source_irq_flag_reads, tmp_path, operators, function, side):
    import ctypes
    from runtime.link.context_contract import admit
    work, _, _, _, _ = source_irq_flag_reads
    source = work/'irq-flag-reads.json'
    facts = json.loads(source.read_text())

    def forget(value):
        if isinstance(value, list):
            for element in value:
                forget(element)
        elif isinstance(value, dict):
            if value.get('root') == 'binary' and value.get('operation') in operators:
                typed = value['right'] if side == 'count' else value
                typed['type'].pop('signed', None)
            for element in value.values():
                forget(element)

    forget(facts)
    unknown, output = work/'arithmetic-untyped.json', work/'arithmetic-untyped.derived.json'
    unknown.write_text(json.dumps(facts))
    Path(str(unknown)+'.types.json').write_bytes(Path(str(source)+'.types.json').read_bytes())
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', unknown, '--output', output], check=True)
    row = next(r for r in json.loads(output.read_text())['functions'] if r['name'] == function)
    assert row['resources']['certificates']
    library = tmp_path/'arithmetic-untyped-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for c in row['resources']['certificates']:
        with pytest.raises(OSError, match='return obligations differ'):
            admit(library, c)


def test_source_read_modify_writes_retain_input_reads(source_irq_flag_reads):
    _, rows, _, _, document = source_irq_flag_reads
    for name in ['compound_field', 'arithmetic_field', 'increment_field', 'decrement_field']:
        accesses = [a['event'] for a in rows[name]['accesses'] if a['event']['address'].get('field') == 'flags']
        assert [a['operation'] for a in accesses] == ['load', 'store'], name
    record = next(r for r in document['types'] if r['name'] == 'flags_record')
    users = next(f for f in record['fields'] if f['name'] == 'flags')['source_users']
    for row in document['functions']:
        if row['name'] in ['compound_field', 'arithmetic_field', 'increment_field', 'decrement_field']:
            assert {u['operation'] for u in users if u['function'] == row['id']} == {'load', 'store'}


def test_variable_parameter_extents_do_not_claim_complete_body_cfg(source_irq_flag_reads, source_alias_contracts):
    _, rows, _, _, _ = source_irq_flag_reads
    for name in ['vla_parameter_assert', 'vla_pointer_assert', 'vla_nested_assert', 'vla_pure_parameter', 'vla_parameter_caller', 'vla_pointer_caller', 'vla_nested_caller', 'vla_pure_caller']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    for name in ['fixed_parameter_caller', 'unevaluated_parameter_caller', 'local_vla_effect']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
    _, aliases, _ = source_alias_contracts
    for name in ['vla_release', 'vla_release_caller']:
        assert not aliases[name]['complete'] and not aliases[name]['certificates'], name


def test_prediction_builtin_keeps_explicit_source_contracts(artifacts):
    import ctypes
    from runtime.link.context_contract import admit
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source, facts, output = (work/('annotated-hint'+suffix) for suffix in ['.c', '.json', '.derived.json'])
    source.write_text(r"""
struct raw_spinlock { int value; };
struct raw_spinlock hint_guard;
long __builtin_expect(long,long) __attribute__((btf_decl_tag("context_require:hint_guard")));
void annotated_hint(void) { __builtin_expect(1,1); }
struct file_operations { void (*a)(void); };
const struct file_operations operations = { .a=annotated_hint };
""")
    subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                    '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                    '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts, source], check=True)
    derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', output], check=True)
    row = next(r['resources'] for r in json.loads(output.read_text())['functions'] if r['name'] == 'annotated_hint')
    assert row['required'] == ['global:hint_guard']
    assert row['complete'] and row['certificates']
    library = work/'annotated-hint-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for certificate in row['certificates']:
        with pytest.raises(OSError, match='original caller context differs'):
            admit(library, certificate)


@pytest.mark.parametrize("operation", ["&=", "="])
@pytest.mark.parametrize("prediction", [False, True])
def test_compound_store_projection_preserves_control_uses(artifacts, operation, prediction):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    protocols = {}
    for control in [False, True]:
        for mask in [7, 3]:
            label = ('control' if control else 'field')+str(mask)
            filename = label+('-hint' if prediction else '-plain')
            source, facts, output = (work/(filename+suffix) for suffix in ['.c', '.json', '.derived.json'])
            value = 'p->value '+operation+' '+str(mask)
            if prediction:
                value = '__builtin_expect(('+value+'),1)'
            body = ('if('+value+') return 1; return 0;' if control else value+'; return 0;')
            source.write_text('struct rmw_protocol { unsigned value; }; unsigned update(struct rmw_protocol *p) {'+body+'}\n')
            subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                            '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                            '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts, source], check=True)
            derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', output], check=True)
            record = next(r for r in json.loads(output.read_text())['types'] if r['name'] == 'rmw_protocol')
            protocol = record['derived_protocol']
            assert protocol['complete'] and protocol['memory_users_complete']
            protocols[label] = protocol['protocol']
    # Changed field values are delegated to F7's range check. Their use as
    # source control remains part of the independently compared protocol.
    assert protocols['field7'] == protocols['field3']
    assert protocols['control7'] != protocols['control3']


def test_increment_projection_retains_observed_postfix(artifacts):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    protocols = {}
    for observed in [False, True]:
        for postfix in [False, True]:
            label = 'increment-%s-%s' % (observed, postfix)
            source, facts, output = (work/(label+suffix) for suffix in ['.c', '.json', '.derived.json'])
            expression = 'p->value++' if postfix else '++p->value'
            body = 'return '+expression+';' if observed else expression+'; return 0;'
            source.write_text('struct increment_protocol { unsigned value; }; unsigned update(struct increment_protocol *p) {'+body+'}\n')
            subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                            '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                            '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts, source], check=True)
            derive_fixture([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', output], check=True)
            record = next(r for r in json.loads(output.read_text())['types'] if r['name'] == 'increment_protocol')
            protocol = record['derived_protocol']
            assert protocol['complete'] and protocol['memory_users_complete']
            protocols[observed, postfix] = protocol['protocol']
    assert protocols[False, False] == protocols[False, True]
    assert protocols[True, False] != protocols[True, True]


def test_private_memory_saved_flags_follow_typed_source_helpers(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, _, _, _ = source_irq_flag_reads
    library = tmp_path/'private-memory-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['memory_restore', 'memory_forwarded', 'memory_nested', 'memory_lock_restore', 'memory_same_alias']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
        for c in rows[name]['certificates']:
            admit(library, c)
            assert c['functions'][0]['before'] == c['functions'][0]['after'], name


def test_known_source_pointer_write_changes_the_saved_value(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, _, _, _ = source_irq_flag_reads
    library = tmp_path/'known-pointer-write.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    # poison() is available source that writes zero without escaping the
    # pointer. Its established write must replace the earlier saved IF bit.
    for c in rows['escaped_restore']['certificates']:
        admit(library, c)
        assert c['functions'][0]['after']['irq_disabled'] is True


def test_assignment_results_preserve_converted_values_at_source_points(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, _, _, _ = source_irq_flag_reads
    library = tmp_path/'assignment-result-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['assignment_condition_restore', 'assignment_chain_restore', 'assignment_return_restore',
                 'assignment_argument_restore', 'assignment_boolean_restore', 'assignment_precision_restore',
                 'assignment_sequenced_restore', 'assignment_or_restore', 'assignment_memory_restore', 'assignment_bitfield_restore', 'assignment_signed_bitfield_restore']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
        for c in rows[name]['certificates']:
            admit(library, c)
            assert c['functions'][0]['before'] == c['functions'][0]['after'], name


def test_source_cleanup_calls_preserve_scope_exit_order(source_irq_flag_reads, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, _, _, _ = source_irq_flag_reads
    library = tmp_path/'cleanup-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['cleanup_flags_restore', 'cleanup_nested_restore', 'cleanup_lock_restore',
                 'cleanup_return_restore', 'cleanup_early_caller', 'cleanup_loop_restore', 'cleanup_shadow_restore', 'cleanup_goto_caller', 'cleanup_changed_return_caller']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
        for c in rows[name]['certificates']:
            admit(library, c)
            assert c['functions'][0]['before'] == c['functions'][0]['after'], name
    for name in ['cleanup_native_release', 'cleanup_missing_release', 'cleanup_wrong_order', 'cleanup_atomic_sleep', 'cleanup_clobber']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
    for name in ['cleanup_native_release', 'cleanup_clobber']:
        for c in rows[name]['certificates']:
            admit(library, c)
            assert c['functions'][0]['after']['irq_disabled'] is True, name
    assert not rows['cleanup_unknown']['complete'] and not rows['cleanup_unknown']['certificates']
    assert not rows['stmt_value_opaque']['certificates']
    assert not rows['switch_opaque']['certificates']
    assert not rows['hint_fake_builtin']['certificates']
    assert not rows['hint_unknown_metadata']['certificates']


def test_source_capability_objects_and_addresses_share_identity(source_alias_contracts, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants = source_alias_contracts
    library = tmp_path/'object-address-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['global_mixed', 'global_reverse', 'global_nested']:
        assert rows[name]['complete'] and name in variants, name
        admit(library, variants[name])
        assert variants[name]['functions'][0]['before'] == variants[name]['functions'][0]['after']
    assert len(rows['global_mixed']['kinds']) == 1
    assert rows['global_wrong']['complete'] and 'global_wrong' in variants
    with pytest.raises(OSError, match='original caller context differs'):
        admit(library, variants['global_wrong'])
    for name in ['global_double', 'global_pointer_slot', 'global_partial_overlap']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    assert any('resource acquired while held' in error for error in rows['global_double']['unresolved'])
    assert 'source resource storage overlaps' in rows['global_partial_overlap']['unresolved']


def test_shared_binding_domains_keep_private_bodies_and_recursive_closure(artifacts):
    """Synthetic entry facts test the shared join, not physical context discovery."""
    work, _ = artifacts
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')

    def function(name, calls=(), internal=True):
        return dict(function=name, internal=internal, derived_cfg=dict(
            complete=True, entry=0, blocks=[dict(id=0, successors=[], events=[
                dict(operation='call', callee=target, callee_internal=private)
                for target, private in calls])]))

    paths, nodes = [], []
    for unit, rows, root, kind in [
        ('left', [function('entry', [('helper', True), ('shared', False)]),
                  function('helper', [('helper', True)]), function('unreached')], 'entry', 'task'),
        ('right', [function('entry', [('helper', True), ('shared', False)]),
                   function('helper'), function('shared', internal=False)], 'entry', 'nmi'),
    ]:
        path = work / f'domain-{unit}.json'
        path.write_text(json.dumps(rows))
        Path(str(path) + '.types.json').write_text(json.dumps(dict(records=[], globals=[],
            entry_bindings=[dict(function=root, internal=True, kind=kind)])))
        paths.append(path)
        nodes.extend(dict(unit=str(path), function=row['function'], context_complete=True,
                          entry_contexts=[kind] if row['function'] == root else []) for row in rows)
    graph = work / 'domain-shared.bindings.json'
    graph.write_text(json.dumps(dict(nodes=nodes)))
    output = work / 'domain-shared.json'
    subprocess.run([tool, '--btf', work / 'types.o', '--output', output, '--binding-domains', graph,
                    *[arg for path in paths for arg in ['--source-facts', path]]], check=True)
    result = json.loads(output.read_text())
    left, right = str(paths[0]), str(paths[1])
    by_id = {row['id']: row for row in result['functions']}
    assert by_id[left + '::helper']['contexts'] == ['task']
    assert by_id[right + '::helper']['contexts'] == ['nmi']
    assert by_id[right + '::shared']['contexts'] == ['task', 'nmi']
    assert by_id[left + '::helper']['callees'] == [left + '::helper']
    assert by_id[left + '::unreached']['contexts'] == []
    assert by_id[left + '::entry']['root_context_mask'] == 1
    assert by_id[right + '::entry']['root_context_mask'] == 8
    assert not by_id[right + '::shared']['root_context_mask']


def test_readonly_pointer_slots_bind_private_source_storage(source_alias_contracts, tmp_path):
    import ctypes
    from runtime.link.context_contract import admit
    _, rows, variants = source_alias_contracts
    library = tmp_path/'readonly-slot-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name in ['readonly_slot_pair', 'readonly_slot_cleanup', 'readonly_slot_forward', 'readonly_slot_alias',
                 'readonly_slot_assumption', 'readonly_slot_loop', 'readonly_slot_early', 'readonly_slot_same_object', 'readonly_slot_second']:
        assert rows[name]['complete'] and name in variants, name
        admit(library, variants[name])
        assert rows[name]['kinds'] == {('arg:1->guard' if name == 'readonly_slot_second' else 'arg:0->guard'): 'spin'}
    for name in ['mutable_slot_cleanup', 'volatile_slot_cleanup', 'escaping_slot_cleanup', 'cast_slot',
                 'skipped_slot', 'changed_slot_cleanup', 'copied_pointer_slot', 'global_read_slot', 'conditional_slot_cleanup']:
        assert not rows[name]['certificates'], name


def test_atomic_pointer_slot_write_is_not_readonly(source_alias_contracts):
    _, rows, _ = source_alias_contracts
    assert not rows['atomic_slot_cleanup']['certificates']


@pytest.fixture(scope="module")
def unproved_binding_contexts(artifacts, tmp_path_factory):
    """BTF shapes and familiar names provide no physical entry permission."""
    tmp_path = tmp_path_factory.mktemp("unproved-bindings")
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source, facts, obj, output = [tmp_path / name for name in ('unlisted.c', 'unlisted.json', 'unlisted.o', 'unlisted.derived.json')]
    source.write_text(r'''
#define might_sleep() do {} while(0)
void callback(void) { might_sleep(); }
void neutral(void) {}
struct never_listed_dispatch { void (*action)(void); };
const struct never_listed_dispatch novel_table = { neutral };
struct file_operations { void (*action)(void); };
const struct file_operations familiar_table = { callback };
extern void timer_setup(void *, void (*)(void), unsigned);
extern void unlisted_registration(void (*)(void));
void connect(void) { timer_setup(0,callback,0); unlisted_registration(neutral); }
''')
    subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                    '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                    '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts, source], check=True)
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O1', '-c', source, '-o', obj], check=True)
    data = json.loads(facts.read_text())
    assert all('entry_contexts' not in row for row in data)
    types = json.loads(Path(str(facts) + '.types.json').read_text())
    assert 'entry_bindings' not in types
    # Old producer hints cannot narrow a root after this producer change.
    for row in data:
        row['entry_contexts'] = [dict(kind='task')]
    facts.write_text(json.dumps(data))
    types['entry_bindings'] = [dict(function='callback', kind='task', internal=False)]
    Path(str(facts) + '.types.json').write_text(json.dumps(types))
    subprocess.run([tool, '--btf', obj, '--source-facts', facts, '--output', output], check=True)
    result = json.loads(output.read_text())
    rows = {row['name']: row for row in result['functions']}
    expected = ['task', 'softirq', 'hardirq', 'nmi', 'boot']
    assert all(rows[name]['contexts'] == expected and rows[name]['root_context_mask'] == 31
               for name in ['callback', 'neutral', 'connect'])
    records = {row['name']: row for row in result['binding_points']['records']}
    assert records['never_listed_dispatch']['slots'][0]['path'] == 'action'
    assert records['file_operations']['slots'][0]['path'] == 'action'
    assert any(row['name'] == 'neutral' for row in result['binding_points']['entries'])
    # A partial domain record is still unknown, even if it names task context.
    graph = tmp_path / 'partial-domains.json'
    graph.write_text(json.dumps(dict(nodes=[dict(unit=str(facts), function='callback',
        context_complete=False, entry_contexts=['task'])])))
    subprocess.run([tool, '--btf', obj, '--source-facts', facts, '--binding-domains', graph,
                    '--output', output], check=True)
    row = next(row for row in json.loads(output.read_text())['functions'] if row['name'] == 'callback')
    assert row['contexts'] == expected and row['root_context_mask'] == 31
    graph.write_text(json.dumps(dict(nodes=[
        dict(unit=str(facts), function='callback', context_complete=True, entry_contexts=['task']),
        dict(unit=str(facts), function='callback', context_complete=True, entry_contexts=['hardirq'])])))
    subprocess.run([tool, '--btf', obj, '--source-facts', facts, '--binding-domains', graph,
                    '--output', output], check=True)
    row = next(row for row in json.loads(output.read_text())['functions'] if row['name'] == 'callback')
    assert row['contexts'] == ['task', 'hardirq'] and row['root_context_mask'] == 5
    partial = json.loads(graph.read_text())
    partial['nodes'].append(dict(unit=str(facts), function='callback', context_complete=False))
    graph.write_text(json.dumps(partial))
    subprocess.run([tool, '--btf', obj, '--source-facts', facts, '--binding-domains', graph,
                    '--output', output], check=True)
    row = next(row for row in json.loads(output.read_text())['functions'] if row['name'] == 'callback')
    assert row['contexts'] == expected and row['root_context_mask'] == 31
    # Source/debug qualification may match one body, but it cannot choose
    # among separate configured units compiled from the same source path.
    graph.write_text(json.dumps(dict(nodes=[dict(source=str(source), function='callback',
        context_complete=True, entry_contexts=['task'])])))
    duplicate = tmp_path / 'duplicated-unit.json'
    duplicate.write_bytes(facts.read_bytes())
    Path(str(duplicate) + '.types.json').write_bytes(Path(str(facts) + '.types.json').read_bytes())
    subprocess.run([tool, '--btf', obj, '--source-facts', facts, '--source-facts', duplicate,
                    '--binding-domains', graph, '--output', output], check=True)
    callbacks = [row for row in json.loads(output.read_text())['functions'] if row['name'] == 'callback']
    assert callbacks and all(row['root_context_mask'] == 31 for row in callbacks)
    return work, rows


def test_unproved_generic_binding_points_keep_every_context(unproved_binding_contexts):
    import ctypes
    from runtime.link.context_contract import admit
    work, rows = unproved_binding_contexts
    library = work / 'unknown-context-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT / 'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for certificate in rows['neutral']['resources']['certificates']:
        admit(library, certificate)
    interrupt = next(c for c in rows['callback']['resources']['certificates']
                     if c['functions'][0]['before']['kind'] == 'hardirq')
    with pytest.raises(OSError, match='sleep in atomic context'):
        admit(library, interrupt)


def test_memory_buffer_source_unit_remains_discoverable(artifacts, tmp_path):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    facts, output = tmp_path / 'memory-buffer.json', tmp_path / 'memory-buffer.derived.json'
    subprocess.run(['clang-18', '-x', 'c', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                    '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                    '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts, '-'],
                   input='void source_buffer_entry(void) {}', text=True, check=True)
    source = json.loads(facts.read_text())
    assert source[0]['translation_unit']
    subprocess.run([tool, '--btf', work / 'types.o', '--source-facts', facts, '--output', output], check=True)
    row = next(row for row in json.loads(output.read_text())['functions'] if row['name'] == 'source_buffer_entry')
    assert row['root_context_mask'] == 31


@pytest.fixture(scope='module')
def immutable_callback_dispatch(tmp_path_factory):
    """Actual shared table facts resolve a call, without granting entry kinds."""
    work = tmp_path_factory.mktemp('immutable-callback-dispatch')
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    reader = build('binding_domains.cpp')
    source, facts, obj, ir, graph, output = [work / name for name in
        ('dispatch.c', 'dispatch.json', 'dispatch.o', 'dispatch.bc', 'dispatch.domains.json', 'dispatch.derived.json')]
    source.write_text(r'''
#define lockdep_assert_irqs_disabled() do {} while(0)
#define might_sleep() do {} while(0)
#define KEEP __attribute__((used))
static void assert_off(void) { lockdep_assert_irqs_disabled(); }
static void sleep_callback(void) { might_sleep(); }
static void neutral_callback(void) {}
static void wrong_prototype(int value) { (void)value; }
extern void unavailable_callback(void);
__attribute__((weak)) void replaceable_callback(void) {}
struct unlisted_dispatch { void (*action)(void); };
struct __attribute__((packed)) nested_dispatch { char prefix; struct unlisted_dispatch inner; };
static const struct unlisted_dispatch fixed KEEP = { assert_off };
static const struct nested_dispatch nested KEEP = { 1, { assert_off } };
static const struct unlisted_dispatch array[2] KEEP = { { neutral_callback }, { assert_off } };
static void (*const direct)(void) KEEP = assert_off;
static const struct unlisted_dispatch sleeping KEEP = { sleep_callback };
static struct unlisted_dispatch mutable = { assert_off };
static const volatile struct unlisted_dispatch volatile_table KEEP = { assert_off };
static const struct unlisted_dispatch incompatible KEEP = { (void (*)(void))wrong_prototype };
static const struct unlisted_dispatch unavailable KEEP = { unavailable_callback };
static const struct unlisted_dispatch replaceable KEEP = { replaceable_callback };
__attribute__((weak)) const struct unlisted_dispatch overridable_table KEEP = { assert_off };
void direct_dispatch(void) { __asm__ volatile("cli" ::: "memory"); direct(); }
void field_dispatch(void) { __asm__ volatile("cli" ::: "memory"); fixed.action(); }
void nested_dispatch(void) { __asm__ volatile("cli" ::: "memory"); nested.inner.action(); }
void indexed_dispatch(void) { __asm__ volatile("cli" ::: "memory"); array[1].action(); }
void enabled_dispatch(void) { fixed.action(); }
void sleep_atomic_dispatch(void) { __asm__ volatile("cli" ::: "memory"); sleeping.action(); }
void mutable_dispatch(void) { mutable.action(); }
void mutate(void (*callback)(void)) { mutable.action = callback; }
void volatile_dispatch(void) { volatile_table.action(); }
void incompatible_dispatch(void) { incompatible.action(); }
void unavailable_dispatch(void) { unavailable.action(); }
void replaceable_dispatch(void) { replaceable.action(); }
void overridable_table_dispatch(void) { overridable_table.action(); }
void unknown_index(unsigned index) { array[index].action(); }
void pointer_base(const struct unlisted_dispatch *p) { p->action(); }
void cast_dispatch(void) { ((void (*)(void))fixed.action)(); }
''')
    subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                    '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                    '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts, source], check=True)
    subprocess.run(['clang-18', '-O0', '-g', '-c', source, '-o', obj], check=True)
    subprocess.run(['pahole', '-J', obj], check=True)
    subprocess.run(['clang-18', '-O0', '-g', '-emit-llvm', '-c', source, '-o', ir], check=True)
    graph.write_bytes(subprocess.check_output([reader, ir]))
    # No test context labels: the real graph remains context-incomplete.
    model = json.loads(graph.read_text())
    assert all(not node['context_complete'] for node in model['nodes'])
    subprocess.run([tool, '--btf', obj, '--source-facts', facts, '--binding-domains', graph,
                    '--output', output], check=True)
    document = json.loads(output.read_text())
    rows = {row['name']: row['resources'] for row in document['functions']}
    assert all(row['root_context_mask'] == 31 for row in document['functions'])
    variants, rejected = {}, {}
    for name in ['direct_dispatch', 'field_dispatch', 'nested_dispatch', 'indexed_dispatch',
                 'enabled_dispatch', 'sleep_atomic_dispatch']:
        assert rows[name]['complete'] and rows[name]['certificates'], name
        for certificate in rows[name]['certificates']:
            state = certificate['functions'][0]['before']
            label = name + '-' + state['kind'] + ('-sleep' if state['sleepable'] else '-nosleep') + ('-off' if state['irq_disabled'] else '-on')
            variants[label] = certificate
            if name == 'enabled_dispatch' and not state['irq_disabled']:
                rejected[label] = 'interrupts must be disabled'
            if name == 'sleep_atomic_dispatch':
                rejected[label] = 'sleep in atomic context'
    for name in ['mutable_dispatch', 'volatile_dispatch', 'incompatible_dispatch',
                 'unavailable_dispatch', 'replaceable_dispatch', 'overridable_table_dispatch', 'unknown_index', 'pointer_base', 'cast_dispatch']:
        assert not rows[name]['certificates'], name
    # Layout and conflicting-table facts cannot select a convenient target.
    for mode in ['layout', 'ambiguous']:
        altered = json.loads(graph.read_text())
        table = next(t for t in altered['callback_tables']['tables'] if t['symbol'] == 'fixed')
        if mode == 'layout':
            table['bits'] += 8
        else:
            altered['callback_tables']['tables'].append(dict(table))
        bad_graph, bad_output = work / (mode + '.json'), work / (mode + '.derived.json')
        bad_graph.write_text(json.dumps(altered))
        subprocess.run([tool, '--btf', obj, '--source-facts', facts, '--binding-domains', bad_graph,
                        '--output', bad_output], check=True)
        row = next(r for r in json.loads(bad_output.read_text())['functions'] if r['name'] == 'field_dispatch')
        assert not row['resources']['certificates'], mode
    plain, observed = work / 'plain.ll', work / 'observed.ll'
    subprocess.run(['clang-18', '-O1', '-S', '-emit-llvm', source, '-o', plain], check=True)
    subprocess.run(['clang-18', '-O1', '-S', '-emit-llvm', '-Xclang', '-load', '-Xclang', plugin,
                    '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects', source, '-o', observed], check=True)
    assert plain.read_bytes() == observed.read_bytes()
    return work, rows, variants, rejected


def test_immutable_callback_effects_stay_at_the_dispatch(immutable_callback_dispatch):
    import ctypes
    from runtime.link.context_contract import admit
    work, _, variants, rejected = immutable_callback_dispatch
    library = work / 'dispatch-check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT / 'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for name, certificate in variants.items():
        if name in rejected:
            with pytest.raises(OSError, match=rejected[name]):
                admit(library, certificate)
        else:
            admit(library, certificate)


def test_atomic_source_effects_cannot_preserve_saved_flags(source_irq_flag_reads):
    _, rows, _, _, document = source_irq_flag_reads
    for name in ['atomic_store_restore', 'atomic_fetch_restore', 'atomic_helper_restore',
                 'atomic_exchange_restore', 'atomic_compare_restore', 'c11_atomic_effect',
                 'atomic_field_read', 'atomic_field_store']:
        assert not rows[name]['certificates'] and not rows[name]['complete'], name
    record = next(row for row in document['types'] if row['name'] == 'flags_record')
    assert not record['derived_protocol']['memory_users_complete']
    for name in ['atomic_store_restore', 'atomic_fetch_restore', 'atomic_exchange_restore',
                 'atomic_compare_restore', 'c11_atomic_effect', 'atomic_field_read', 'atomic_field_store']:
        row = next(row for row in document['functions'] if row['name'] == name)
        atomics = [e for b in row['source']['derived_cfg']['blocks'] for e in b['events'] if e['operation'] == 'atomic']
        assert atomics and all(e['atomic_operation'] and e['arguments'] and e['address']['type'] for e in atomics)
        assert any(a['event']['operation'] == 'atomic' for a in rows[name]['accesses'])


@pytest.mark.parametrize('body', [
    'return __atomic_load_n(&p->value,__ATOMIC_RELAXED);',
    '__atomic_store_n(&p->value,0,__ATOMIC_RELEASE); return 0;',
    'return __atomic_exchange_n(&p->value,0,__ATOMIC_ACQ_REL);',
])
def test_atomic_field_users_keep_memory_closure_unproved(artifacts, body):
    work, _ = artifacts
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source, facts, output = [work / name for name in ['atomic-field.c', 'atomic-field.json', 'atomic-field.derived.json']]
    source.write_text('struct atomic_protocol { unsigned value; }; unsigned access(struct atomic_protocol *p) {'+body+'}\n')
    observe = ['-Xclang', '-load', '-Xclang', plugin, '-Xclang', '-add-plugin',
               '-Xclang', 'ebpfos-source-context-effects', '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts]
    subprocess.run(['clang-18', '-fsyntax-only', *observe, source], check=True)
    subprocess.run([tool, '--btf', work/'types.o', '--source-facts', facts, '--output', output], check=True)
    document = json.loads(output.read_text())
    record = next(row for row in document['types'] if row['name'] == 'atomic_protocol')
    assert not record['derived_protocol']['memory_users_complete']
    assert not record['derived_protocol']['complete']
    users = record['fields'][0]['source_users']
    assert any(user['operation'] == 'atomic' for user in users)
    for label, flags in [('plain', []), ('observed', observe)]:
        subprocess.run(['clang-18', '-O1', '-S', '-emit-llvm', *flags, source, '-o', work/(label+'-atomic-field.ll')], check=True)
    assert (work/'plain-atomic-field.ll').read_bytes() == (work/'observed-atomic-field.ll').read_bytes()


@pytest.fixture(scope='module')
def recorded_entry_sleepability(artifacts, tmp_path_factory):
    work, _ = artifacts
    root = tmp_path_factory.mktemp('recorded-sleepability')
    plugin = Path(os.environ['F8_DERIVED_PLUGIN']) if 'F8_DERIVED_PLUGIN' in os.environ else build('native_set/source_context_effects.cpp', plugin=True)
    tool = Path(os.environ['F8_DERIVED_TOOL']) if 'F8_DERIVED_TOOL' in os.environ else build('effects/derived_obligations.cpp')
    source, facts = root/'dispatch.c', root/'dispatch.json'
    source.write_text('#define might_sleep() do {} while(0)\nvoid leaf(void) { might_sleep(); }\nvoid dispatch(void) { leaf(); }\nvoid cycle(int again) { if(again) cycle(0); leaf(); }\nvoid cycle_root(void) { cycle(1); }\n')
    subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang', plugin,
                    '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-context-effects',
                    '-Xclang', '-plugin-arg-ebpfos-source-context-effects', '-Xclang', facts, source], check=True)
    profiles = {
        'kind_only': ['task'],
        'kind_object': [dict(kind='task')],
        'records_union': [dict(kind='task', sleepable=True)],
        'cannot_sleep': [dict(kind='task', sleepable=False)],
        'can_sleep': [dict(kind='task', sleepable=True)],
        'correlated': [dict(kind='task', sleepable=True), dict(kind='boot', sleepable=False)],
        'both': [dict(kind='task', sleepable=True), dict(kind='task', sleepable=False)],
        'partial': [dict(kind='task', sleepable=True)],
        'malformed': [dict(kind='task', sleepable='yes')],
    }
    results = {}
    for label, entries in profiles.items():
        graph, output = root/(label+'.domains.json'), root/(label+'.derived.json')
        nodes = [dict(unit=str(facts), function=name, context_complete=True, entry_contexts=[])
                 for name in ['leaf','cycle']]
        nodes += [dict(unit=str(facts), function=name, context_complete=(label != 'partial'), entry_contexts=entries)
                  for name in ['dispatch','cycle_root']]
        if label == 'records_union':
            nodes += [dict(unit=str(facts), function=name, context_complete=True,
                           entry_contexts=[dict(kind='task', sleepable=False)]) for name in ['dispatch','cycle_root']]
        graph.write_text(json.dumps(dict(nodes=nodes)))
        subprocess.run([tool, '--btf', work/'types.o', '--source-facts', facts,
                        '--binding-domains', graph, '--output', output], check=True)
        results[label] = {row['name']: row for row in json.loads(output.read_text())['functions']}
    return root, results


def test_task_kind_does_not_grant_sleepability(recorded_entry_sleepability):
    import ctypes
    from runtime.link.context_contract import admit
    root, results = recorded_entry_sleepability
    expected = {
        'kind_only': {('task', False), ('task', True)},
        'kind_object': {('task', False), ('task', True)},
        'records_union': {('task', False), ('task', True)},
        'cannot_sleep': {('task', False)},
        'can_sleep': {('task', True)},
        'correlated': {('task', True), ('boot', False)},
        'both': {('task', False), ('task', True)},
        'partial': {(kind, sleep) for kind in ['task','softirq','hardirq','nmi','boot'] for sleep in [False,True]},
        'malformed': {(kind, sleep) for kind in ['task','softirq','hardirq','nmi','boot'] for sleep in [False,True]},
    }
    library = root/'check.so'
    subprocess.run(['clang-18', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                    ROOT/'runtime/link/context_contract.c', '-o', library], check=True)
    library = ctypes.CDLL(str(library), use_errno=True)
    for profile, rows in results.items():
        for name in ['cycle_root','cycle']:
            assert {(s['kind'],s['sleepable']) for s in rows[name]['context_states']} == expected[profile]
            assert not rows[name]['resources']['certificates']  # recursive resource effects remain open
        assert not rows['leaf']['root_context_states']
        for name in ['dispatch', 'leaf']:
            certificates = rows[name]['resources']['certificates']
            actual = {(c['functions'][0]['before']['kind'], c['functions'][0]['before']['sleepable']) for c in certificates}
            assert actual == expected[profile], (profile,name,actual)
            assert {(s['kind'],s['sleepable']) for s in rows[name]['context_states']} == actual
            for certificate in certificates:
                state = certificate['functions'][0]['before']
                if state['kind'] not in ['task','boot'] or not state['sleepable'] or state['irq_disabled']:
                    with pytest.raises(OSError, match='sleep in atomic context'):
                        admit(library, certificate)
                else:
                    admit(library, certificate)
