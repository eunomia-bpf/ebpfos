#!/usr/bin/env python3
"""Native import declarations recover precise BTF after an erased IR fallback."""
import argparse
import json
import os
import struct
from pathlib import Path
import subprocess
import tempfile
from test_elf_types import sections
from test_abi_frame_types import btf_types

ROOT = Path(__file__).resolve().parents[2]
SOURCE = r'''
struct child { unsigned long value; struct child *next; };
#ifdef NATIVE_BTF
struct child *native_import(struct child *p) { return p->next; }
const struct child *native_const(const struct child *p) { return p->next; }
struct child *native_tag(const struct child __attribute__((btf_type_tag("borrowed"))) *p) { return p->next; }
#else
#ifdef WRONG_ABI
extern struct child *native_import(unsigned long p) __attribute__((section(".ksyms")));
#elif defined(LOST_TYPES)
struct other { unsigned long value; struct other *next; };
extern struct other *native_import(struct other *p) __attribute__((section(".ksyms")));
#else
extern struct child *native_import(struct child *p) __attribute__((section(".ksyms")));
#endif
#ifdef LOST_TYPES
extern struct child *native_const(struct child *p) __attribute__((section(".ksyms")));
#else
extern const struct child *native_const(const struct child *p) __attribute__((section(".ksyms")));
#endif
#ifdef PRECISE_TAG
extern struct child *native_tag(const struct child __attribute__((btf_type_tag("borrowed"))) *p) __attribute__((section(".ksyms")));
#else
extern struct child *native_tag(struct child *p) __attribute__((section(".ksyms")));
#endif
#endif
struct child *call_import(struct child *p) {
#ifdef WRONG_ABI
  return native_import((unsigned long)p);
#elif defined(LOST_TYPES)
  return (void *)native_import((void *)p);
#else
  return native_import(p);
#endif
}
const struct child *call_const(const struct child *p) { return native_const((void *)p); }
struct child *call_tag(struct child *p) { return native_tag(p); }
#ifdef SOURCE_TAGGED_VALUES
struct child *source_only_tagged(const struct child __attribute__((btf_type_tag("borrowed"))) *p) { return p->next; }
struct child *source_only_unknown_tag(const struct child __attribute__((btf_type_tag("unknown"))) *p) { return p->next; }
#endif
'''
SHAPES = r'''
struct child { unsigned long value; struct child *next; };
enum choice { FIRST = -1, LAST = 3 };
typedef struct { unsigned long first; } anonymous_a;
typedef struct { unsigned long second; } anonymous_b;
struct callback_graph;
typedef void callback_type(struct callback_graph *);
struct callback_graph { void (*callback)(struct callback_graph *); };
#ifdef NATIVE_BTF
unsigned long callback_named_a(struct child *a) { return a->value; }
unsigned long callback_named_b(struct child *b) { return b->value; }
enum choice *shape_enum(enum choice *p) { return p; }
anonymous_a *shape_anon(anonymous_a *p) { return p; }
anonymous_b *other_anon(anonymous_b *p) { return p; }
callback_type *shape_recursive(callback_type *p) { return p; }
struct child (*shape_array(struct child (*p)[3]))[3] { return p; }
unsigned long (*shape_callback(unsigned long (*p)(struct child *)))(struct child *) { return p; }
#else
extern enum choice *shape_enum(enum choice *p) __attribute__((section(".ksyms")));
extern anonymous_a *shape_anon(anonymous_a *p) __attribute__((section(".ksyms")));
extern callback_type *shape_recursive(callback_type *p) __attribute__((section(".ksyms")));
extern struct child (*shape_array(struct child (*p)[3]))[3] __attribute__((section(".ksyms")));
extern unsigned long (*shape_callback(unsigned long (*p)(struct child *)))(struct child *) __attribute__((section(".ksyms")));
enum choice *use_enum(enum choice *p) { return shape_enum(p); }
anonymous_a *use_anon(anonymous_a *p) { return shape_anon(p); }
callback_type *use_recursive(callback_type *p) { return shape_recursive(p); }
struct child (*use_array(struct child (*p)[3]))[3] { return shape_array(p); }
unsigned long (*use_callback(unsigned long (*p)(struct child *)))(struct child *) { return shape_callback(p); }
#endif
'''


def run(*args, **kwargs):
    proc = subprocess.run(list(map(str, args)), capture_output=True, text=True, **kwargs)
    if proc.returncode:
        raise RuntimeError(proc.stdout + proc.stderr)
    return proc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='btf-imports-') as directory:
        out = Path(directory)
        (out / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-target', 'bpf', '-DNATIVE_BTF', '-c', out / 'source.c', '-o', out / 'native.o')
        assert any(t['kind'] == 18 and t['name'] == 'borrowed' for t in btf_types(out / 'native.o').values())
        flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs', 'core', 'irreader', 'bitwriter').stdout.split()
        lib = ROOT / '.build/libbpf-syscall-probe/build'
        run('clang++', ROOT / 'tools/componentizer/test_btf_type_ir.cpp', '-I', ROOT / 'kernel/tools/lib',
            '-L', lib, '-lbpf', '-Wl,-rpath,' + str(lib), '-o', out / 'inspect', *flags)
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str(out / 'native.o')}
        plugin = '-load-pass-plugin=' + str(args.plugin.resolve())
        reports = []
        run('clang', '-O1', '-g', '-emit-llvm', '-c', '-DSOURCE_TAGGED_VALUES',
            out / 'source.c', '-o', out / 'tag-values.bc')
        run('opt', plugin, '-passes=ebpfos-btf-types,verify', out / 'tag-values.bc',
            '-o', out / 'tag-values-typed.bc', env=env)
        run(out / 'inspect', '--check-tags', out / 'tag-values-typed.bc')
        # Both declarations still have pointer LLVM ABIs, but their source
        # descriptions disagree with matching BTF. Check actual emitted
        # pointees and qualifiers rather than merely counting recovered nodes.
        for define, expected in (('LOST_TYPES', 3), ('PRECISE_TAG', 0)):
            run('clang', '-O1', '-g', '-emit-llvm', '-c', '-D' + define,
                out / 'source.c', '-o', out / 'descriptions.bc')
            report = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'descriptions.bc', '-o', out / 'descriptions-typed.bc', env=env).stdout)
            assert report['import_prototypes'] == expected, report
            second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'descriptions-typed.bc', '-o', out / 'descriptions-twice.bc', env=env).stdout)
            assert second['import_prototypes'] == 0, second
            for variant in ('descriptions', 'descriptions-typed', 'descriptions-twice'):
                run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    out / (variant + '.bc'), '-o', out / (variant + '.o'))
            control = sections((out / 'descriptions.o').read_bytes())[1]
            typed = sections((out / 'descriptions-typed.o').read_bytes())[1]
            twice = sections((out / 'descriptions-twice.o').read_bytes())[1]
            assert typed['.BTF'][1] == twice['.BTF'][1]
            assert all(data == typed[section][1] for section, (header, data) in control.items() if header[2] & 4)
            run(out / 'inspect', out / 'native.o', out / 'descriptions-typed.bc', out / 'descriptions-typed.o', 'imports')
            reports.append(report)
        for wrong in (False, True):
            name = 'wrong' if wrong else 'source'
            run('clang', '-O1', '-g', '-emit-llvm', '-c', *(['-DWRONG_ABI'] if wrong else []),
                out / 'source.c', '-o', out / (name + '.bc'))
            precise = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / (name + '.bc'), '-o', out / 'missing-recovered.bc', env=env).stdout)
            assert precise['import_prototypes'] == 1, precise  # omitted pointer tag
            run('opt', '-strip-debug', out / (name + '.bc'), '-o', out / 'missing.bc')
            missing = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'missing.bc', '-o', out / 'missing-recovered.bc', env=env).stdout)
            assert missing['import_prototypes'] == (2 if wrong else 3), missing
            run(out / 'inspect', '--erase-imports', out / (name + '.bc'), out / 'erased.bc')
            report = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'erased.bc', '-o', out / 'typed.bc', env=env).stdout)
            assert report['import_prototypes'] == (2 if wrong else 3), report
            reports.append(report)
            second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'typed.bc', '-o', out / 'twice.bc', env=env).stdout)
            assert second['import_prototypes'] == 0, second
            for variant in ('erased', 'typed', 'twice'):
                run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    out / (variant + '.bc'), '-o', out / (variant + '.o'))
            control = sections((out / 'erased.o').read_bytes())[1]
            typed = sections((out / 'typed.o').read_bytes())[1]
            twice = sections((out / 'twice.o').read_bytes())[1]
            assert typed['.BTF'][1] == twice['.BTF'][1]
            assert control['.BTF'][1] != typed['.BTF'][1]
            assert all(data == typed[section][1] for section, (header, data) in control.items() if header[2] & 4)
            if not wrong:
                run(out / 'inspect', out / 'native.o', out / 'typed.bc', out / 'typed.o', 'imports')
        (out / 'shapes.c').write_text(SHAPES)
        run('clang', '-O1', '-g', '-target', 'bpf', '-DNATIVE_BTF', '-c', out / 'shapes.c', '-o', out / 'shapes-native.o')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', out / 'shapes.c', '-o', out / 'shapes.bc')
        shape_env = {**env, 'EBPFOS_TYPE_BTF': str(out / 'shapes-native.o')}
        precise = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'shapes.bc', '-o', out / 'shapes-precise.bc', env=shape_env).stdout)
        assert precise['import_prototypes'] == 0, precise
        run(out / 'inspect', '--erase-imports', out / 'shapes.bc', out / 'shapes-erased.bc')
        recovered = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'shapes-erased.bc', '-o', out / 'shapes-typed.bc', env=shape_env).stdout)
        assert recovered['import_prototypes'] == 5, recovered
        second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'shapes-typed.bc', '-o', out / 'shapes-twice.bc', env=shape_env).stdout)
        assert second['import_prototypes'] == 0, second
        for variant in ('shapes-erased', 'shapes-typed', 'shapes-twice'):
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                out / (variant + '.bc'), '-o', out / (variant + '.o'))
        typed = sections((out / 'shapes-typed.o').read_bytes())[1]
        twice = sections((out / 'shapes-twice.o').read_bytes())[1]
        erased = sections((out / 'shapes-erased.o').read_bytes())[1]
        assert typed['.BTF'][1] == twice['.BTF'][1]
        assert all(data == typed[section][1] for section, (header, data) in erased.items() if header[2] & 4)
        run(out / 'inspect', out / 'shapes-native.o', out / 'shapes-typed.bc', out / 'shapes-typed.o', 'imports-only')
        # Matching-image BTF can retain same-name records from different C
        # translation units. Their recursive edges must not be merged while
        # the importer is still populating initially empty LLVM records.
        units = []
        for suffix in ('a', 'b'):
            source = out / ('duplicate-' + suffix + '.c')
            source.write_text('struct duplicate { unsigned long ' + suffix + '; struct duplicate *next; };\n'
                '#ifdef NATIVE_BTF\nstruct duplicate *duplicate_' + suffix + '(struct duplicate *p) { return p->next; }\n'
                '#else\nextern struct duplicate *duplicate_' + suffix + '(struct duplicate *p) __attribute__((section(".ksyms")));\n'
                'struct duplicate *use_duplicate_' + suffix + '(struct duplicate *p) { return duplicate_' + suffix + '(p); }\n#endif\n')
            run('clang', '-O1', '-g', '-DNATIVE_BTF', '-c', source, '-o', out / ('duplicate-' + suffix + '.o'))
            run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', out / ('duplicate-' + suffix + '.bc'))
            units.append(out / ('duplicate-' + suffix + '.bc'))
        run('ld', '-r', out / 'duplicate-a.o', out / 'duplicate-b.o', '-o', out / 'duplicate-native.o')
        run('pahole', '-J', out / 'duplicate-native.o')
        run('llvm-link', *units, '-o', out / 'duplicates.bc')
        run(out / 'inspect', '--erase-imports', out / 'duplicates.bc', out / 'duplicates-erased.bc')
        duplicate_env = {**env, 'EBPFOS_TYPE_BTF': str(out / 'duplicate-native.o')}
        first = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'duplicates-erased.bc', '-o', out / 'duplicates-typed.bc', env=duplicate_env).stdout)
        assert first['import_prototypes'] == 2, first
        second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'duplicates-typed.bc', '-o', out / 'duplicates-twice.bc', env=duplicate_env).stdout)
        assert second['import_prototypes'] == 0, second
        for variant in ('duplicates-typed', 'duplicates-twice'):
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                out / (variant + '.bc'), '-o', out / (variant + '.o'))
        run(out / 'inspect', out / 'duplicate-native.o', out / 'duplicates-typed.bc', out / 'duplicates-typed.o', 'imports-only')
        typed = sections((out / 'duplicates-typed.o').read_bytes())[1]
        twice = sections((out / 'duplicates-twice.o').read_bytes())[1]
        assert typed['.BTF'][1] == twice['.BTF'][1]
        (out / 'definition-native.c').write_text('''
struct key { long value; struct key *next; };
struct detail { long value; };
int forward_parameter(struct key *p, const struct detail *q, int n) { return p->value + q->value + n; }
void ignored_parameter(struct detail *p, struct detail *q) { __asm__ volatile("" ::: "memory"); }
void forwards_ignored(struct detail *p, struct detail *q) { ignored_parameter(p, q); }
long mixed_parameter(struct detail *p, struct detail *unused) { return p->value; }
void explicit_ignored(struct detail *p __attribute__((btf_decl_tag("arg:untrusted")))) { }
__attribute__((nonnull(1))) void nonnull_ignored(struct detail *p) { }
''')
        (out / 'definition-source.c').write_text('''
struct key;
struct detail { long value; };
int forward_parameter(struct key *p __attribute__((btf_decl_tag("source_parameter"))),
    const struct detail *q __attribute__((btf_decl_tag("detail_parameter"))), int n) {
  return (p != 0) + q->value + n;
}
__attribute__((noinline)) void ignored_parameter(struct detail *p, struct detail *q) { __asm__ volatile("" ::: "memory"); }
void forwards_ignored(struct detail *p, struct detail *q) { ignored_parameter(p, q); }
long mixed_parameter(struct detail *p, struct detail *unused) { return p->value; }
void explicit_ignored(struct detail *p __attribute__((btf_decl_tag("arg:untrusted")))) { }
__attribute__((nonnull(1))) void nonnull_ignored(struct detail *p) { }
''')
        run('clang', '-O1', '-g', '-target', 'bpf', '-c',
            out / 'definition-native.c', '-o', out / 'definition-native.o')
        run('clang', '-O1', '-g', '-emit-llvm', '-c',
            out / 'definition-source.c', '-o', out / 'definition-source.bc')
        definition_env = {**env, 'EBPFOS_TYPE_BTF': str(out / 'definition-native.o')}
        first = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'definition-source.bc', '-o', out / 'definition-typed.bc',
            env=definition_env).stdout)
        assert first['prototypes'] == 1, first
        run(out / 'inspect', '--check-definition-variables', out / 'definition-typed.bc')
        second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'definition-typed.bc', '-o', out / 'definition-twice.bc',
            env=definition_env).stdout)
        assert second['prototypes'] == 0, second
        for variant in ('definition-source', 'definition-typed', 'definition-twice'):
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                out / (variant + '.bc'), '-o', out / (variant + '.o'))
        run(out / 'inspect', out / 'definition-native.o', out / 'definition-typed.bc',
            out / 'definition-typed.o', 'definitions-only')
        control = sections((out / 'definition-source.o').read_bytes())[1]
        revised = sections((out / 'definition-typed.o').read_bytes())[1]
        assert all(data == revised[name][1] for name, (header, data) in control.items() if header[2] & 4)
        run(out / 'inspect', '--add-admission-root', out / 'definition-source.bc',
            out / 'definition-admission.bc')
        admitted = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'definition-admission.bc', '-o', out / 'definition-contract.bc',
            env=definition_env).stdout)
        assert admitted['prototypes'] == 1 and admitted['call_parameters'] == 4, admitted
        assert admitted['unused_pointer_operands'] == 2, admitted
        run(out / 'inspect', '--check-definition-variables', out / 'definition-contract.bc')
        repeated = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'definition-contract.bc', '-o', out / 'definition-contract-twice.bc',
            env=definition_env).stdout)
        assert repeated['prototypes'] == 0 and repeated['call_parameters'] == 0, repeated
        assert repeated['unused_pointer_operands'] == 0, repeated
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
            out / 'definition-contract.bc', '-o', out / 'definition-contract.o')
        tags = {t['name'] for t in btf_types(out / 'definition-contract.o').values() if t['kind'] == 17}
        assert {'source_parameter', 'detail_parameter', 'arg:untrusted'} <= tags, tags
        types = btf_types(out / 'definition-contract.o')
        for name, indices in {'ignored_parameter': set(), 'forwards_ignored': set(),
                              'mixed_parameter': {0}, 'explicit_ignored': {0},
                              'nonnull_ignored': {0}}.items():
            ident = next(i for i, t in types.items() if t['kind'] == 12 and t['name'] == name)
            actual = {struct.unpack('<i', t['payload'])[0] for t in types.values()
                      if t['kind'] == 17 and t['target'] == ident and t['name'] == 'arg:untrusted'}
            assert actual == indices, (name, actual, indices)
        print(json.dumps(reports))
        print('Erased imports and forward-only definition parameters recovered from matching BTF; repeat is idempotent; non-admission executable bytes unchanged; unused admission operands canonicalized with native signatures intact')


if __name__ == '__main__':
    main()
