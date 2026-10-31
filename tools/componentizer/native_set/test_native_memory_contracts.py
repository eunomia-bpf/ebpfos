"""Native provider facts follow the complete body and preserve machine code."""
import os
from pathlib import Path
import re
import subprocess


def test_native_provider_memory_contracts(tmp_path):
    supplied = os.environ.get('NATIVE_MEMORY_CONTRACTS_PLUGIN')
    if supplied:
        plugin = Path(supplied)
    else:
        from tests.toolchain import build
        plugin = build('native_set/native_memory_contracts.cpp', plugin=True)

    def run(argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout

    source = tmp_path / 'provider.c'
    source.write_text('''
#include <stdarg.h>
#define N __attribute__((noinline))
typedef unsigned long word;
struct pair { word first, second; };
struct node { struct node *next; };
extern word unknown(const word *);
extern const word *hidden;
extern word *published;
word read_word(const word *);
N word pure(word x) { return x * 17 + 3; }
N word local_scalar(word x) {volatile word value=x*3+7;return value;}
N word local_array(word x) {volatile word values[2]={x,x+1};return values[0]*3+values[1]*5;}
N word local_forward(const word *p) {volatile word value=read_word(p);return value+1;}
N word local_variable(word x) {volatile word values[2]={x,x+1};return values[x&1];}
N __attribute__((optnone)) word local_past(word x) {volatile word values[2]={x,x+1};return values[2];}
N word local_escape(word x) {word value=x;return unknown(&value);}
N word local_publish(word x) {word value=x;published=&value;return x;}
N word local_address(word x) {word value=x;return (word)&value+x;}
N word local_pointer(word x) {const word *volatile value=hidden;return *value+x;}
N word local_write_input(word *p,word x) {volatile word value=x;*p=value;return x;}

N word variadic_unused(word x,...) {return x+9;}
N word variadic_pointer(const word *p,...) {return *p;}
N word variadic_forward(word x,...) {return variadic_unused(x,x+1);}
N word variadic_helper(word x,...) {return pure(x);}
N word variadic_read(word x,...) {va_list ap;va_start(ap,x);word r=va_arg(ap,word);va_end(ap);return x+r;}
N word variadic_unused_fixed(word x,...) {va_list ap;va_start(ap,x);word r=va_arg(ap,word);va_end(ap);return r;}
N word variadic_frame(word x,...) {return *(const word *)__builtin_frame_address(0)+x;}
N word variadic_assembly(word x,...) {asm volatile("" ::: "memory");return x;}
N word forward_variadic_read(word x) {return variadic_read(x,x);}
N word read_word(const word *p) { return *p; }
N word read_record(const struct pair *p) { return p->second; }
N word read_array(const unsigned char (*p)[4]) { return (*p)[3]; }
N word read_byte(const unsigned char *p) { return p[0]; }
N word variable(const unsigned char *p, word n) { return p[n]; }
N word oversized(const unsigned char *p) { return p[1]; }
N void write_word(word *p, word x) { *p = x; }
N word atomic_word(const word *p) { return __atomic_load_n(p, __ATOMIC_ACQUIRE); }
N word pointer_field(const struct node *p) { return p->next != 0; }
N word global_read(word x) { return *hidden + x; }
N word outgoing(const word *p) { return unknown(p); }
N word assembly(word x) { __asm__ volatile("" ::: "memory"); return x; }
N word opaque(const void *p) { return *(const word *)p; }
N __attribute__((btf_decl_tag("provider_protocol"))) word protocol(word x) { return x + 1; }
N word parameter(const word *p __attribute__((btf_decl_tag("arg:untrusted")))) { return *p; }
N word user_pointer(const word __attribute__((btf_type_tag("user"))) *p) { return *p; }
N word size_role(const word *p, word count__sz) { return *p; }
N word ignored_role(const word *p__ignore) { return *p__ignore; }
N word unused_address(void *unused) { return unknown(hidden); }
N word unused_scalar(word unused) { return unknown(hidden); }
N word mixed_unused(const word *p, void *unused) { return *p; }
N word unused_global(void *unused) { return *hidden; }
N word hidden_register(void *unused) {
 word value; __asm__ volatile("movq (%%rdi), %0" : "=r"(value) : : "memory"); return value;
}
N word hidden_frame(void *unused) { return *(const word *)__builtin_frame_address(0); }
N word forward_word(const word *p) { return read_word(p) + 1; }
N word forward_record(const struct pair *p) { return forward_word(&p->second) + 1; }
N word forward_scalar(word x) { return pure(x) + 1; }
N word forward_short(const unsigned char *p) { return read_word((const word *)p); }
N word forward_past(const struct pair *p) { return read_word(&p->second + 1); }
N word forward_null(word x) { return read_word((void *)0) + x; }
N word forward_unknown(const word *p) { return outgoing(p); }
N word forward_opaque(void *unused) { return hidden_register(0); }
N word forward_frame(void *unused) { return hidden_frame(0); }
N word forward_protocol(word x) { return protocol(x); }
__attribute__((weak)) N word weak_reader(const word *p) { return *p; }
N word forward_weak(const word *p) { return weak_reader(p); }
N word recursive(word x) { return x < 2 ? x : recursive(x - 1) + recursive(x - 2); }
extern word attributed_unknown(const word *) __attribute__((pure));
N word attributed_forward(const word *p) { return attributed_unknown(p); }
N word indirect(word (*reader)(const word *), const word *p) { return reader(p); }

''')
    before, after, again = (tmp_path / n for n in ('before.ll', 'after.ll', 'again.ll'))
    run(['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks', '-S', '-emit-llvm', source, '-o', before])
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=native-memory-contracts,verify',
         '-S', before, '-o', after])
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=native-memory-contracts,verify',
         '-S', after, '-o', again])

    def contracts(path,tag='native:memory_contract'):
        text = path.read_text()
        metadata = dict(re.findall(r'^!(\d+) = (.+)$', text, re.M))
        found = set()
        for name, scope in re.findall(r'^define .*?@([\w.]+)\([^\n]*!dbg !(\d+)', text, re.M):
            tags = re.search(r'annotations: !(\d+)', metadata[scope])
            if tags and any('!"'+tag+'"' in metadata[node]
                            for node in re.findall(r'!(\d+)', metadata[tags[1]])):
                found.add(name)
        return found

    expected = {'pure', 'read_word', 'read_record', 'read_array', 'read_byte',
                'local_scalar', 'local_array', 'local_forward', 'unused_global', 'mixed_unused', 'forward_word', 'forward_record',
                'forward_scalar','variadic_unused','variadic_pointer','variadic_forward','variadic_helper'}
    assert contracts(before) == set()
    assert contracts(after) == expected
    assert contracts(again) == expected
    tails={'variadic_unused','variadic_pointer','variadic_forward','variadic_helper'}
    assert contracts(after,'native:variadic_tail_unused')==tails
    assert contracts(again,'native:variadic_tail_unused')==tails
    production = os.environ.get('NATIVE_RETENTION_PLUGIN')
    if not production:
        from tests.toolchain import build
        production = build('native_set/native_retention.cpp', plugin=True)
    # Production Native compilation infers facts for all definitions, even
    # with no selected entry in the separate C-ABI retention inventory.
    selection, owners = tmp_path / 'native.def', tmp_path / 'owners.json'
    selection.write_text('')
    owners.write_text('[]\n')
    emitted = tmp_path / 'production.ll'
    result = subprocess.run(['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks', '-S', '-emit-llvm', str(source),
                             '-fpass-plugin=' + str(production), '-o', str(emitted)],
                            env={**os.environ, 'EBPFOS_NATIVE_SET': str(selection),
                                 'EBPFOS_NATIVE_OWNERS': str(owners)},
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert contracts(emitted) == expected
    assert contracts(emitted,'native:variadic_tail_unused')==tails
    assert '!"arg:address"' in emitted.read_text()
    # No selected-body list or name matching is supplied to the inference.
    # Native machine instructions remain identical, including rejected facts.
    machine = []
    for path in (before, after):
        obj = path.with_suffix('.o')
        run(['clang-18', '-c', path, '-o', obj])
        machine.append(run(['llvm-objdump-18', '-d', obj]).split('Disassembly of section .text:', 1)[1])
    assert machine[0] == machine[1]
    no_debug = tmp_path / 'no-debug.ll'
    run(['clang-18', '-O2', '-S', '-emit-llvm', source, '-o', no_debug])
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=native-memory-contracts,verify',
         '-S', no_debug, '-o', again])
    assert 'native:memory_contract' not in again.read_text()
    run(['clang-18', '-target', 'bpf', '-O2', '-g', '-S', '-emit-llvm', source, '-o', no_debug])
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=native-memory-contracts,verify',
         '-S', no_debug, '-o', again])
    assert 'native:memory_contract' not in again.read_text()
