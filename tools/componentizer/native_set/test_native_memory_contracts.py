"""Native provider facts follow the complete body and preserve machine code."""
import os
from pathlib import Path
import re
import subprocess


from functools import partial
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
def test_native_provider_memory_contracts(tmp_path, *, supplied=None, production=None):
    if supplied:
        plugin = Path(supplied)
    else:
        from tests.toolchain import build
        plugin = build('native_set/native_memory_contracts.cpp', plugin=True)

    run = partial(run_logged, text=True, check=__debug__, failure=lambda result, label, expected: AssertionError(result.stdout + result.stderr))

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
    run(['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks', '-S', '-emit-llvm', source, '-o', before]).stdout
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=native-memory-contracts,verify', '-S', before, '-o', after]).stdout
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=native-memory-contracts,verify', '-S', after, '-o', again]).stdout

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
        run(['clang-18', '-c', path, '-o', obj]).stdout
        machine.append(run(['llvm-objdump-18', '-d', obj]).stdout.split('Disassembly of section .text:', 1)[1])
    assert machine[0] == machine[1]
    no_debug = tmp_path / 'no-debug.ll'
    run(['clang-18', '-O2', '-S', '-emit-llvm', source, '-o', no_debug]).stdout
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=native-memory-contracts,verify', '-S', no_debug, '-o', again]).stdout
    assert 'native:memory_contract' not in again.read_text()
    run(['clang-18', '-target', 'bpf', '-O2', '-g', '-S', '-emit-llvm', source, '-o', no_debug]).stdout
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=native-memory-contracts,verify', '-S', no_debug, '-o', again]).stdout
    assert 'native:memory_contract' not in again.read_text()


def test_scalar_fragment_read_contract(tmp_path):
    """Native pieces retain integer meaning without pointer or write rights."""
    import json
    from tests.toolchain import build
    encoder = build('native_set/append_static_vars.cpp')
    reader = build('native_set/test_encoded_storage.cpp')
    binder = build('native_set/typed_kernel_globals.cpp')

    run = partial(run_logged, text=True, check=__debug__, failure=lambda result, label, expected: AssertionError(result.stdout + result.stderr))

    source = tmp_path / 'fragments.c'
    source.write_text('''struct fragment_opaque { unsigned long value; };
struct __attribute__((btf_decl_tag("bpf:abi-align:8"))) fragment_inner { unsigned long first, second; };
struct __attribute__((btf_decl_tag("bpf:abi-align:8"))) fragment_record { unsigned short number; struct fragment_inner inner; struct fragment_opaque *pointer; };
static struct fragment_record record;
struct fragment_record whole;
unsigned long legacy_words[2];
unsigned short read_fragment(void) { return record.number; }
unsigned long read_nested(void) { return record.inner.second; }
void *read_pointer(void) { return record.pointer; }
void write_fragment(unsigned short x) { record.number=x; }
void write_inner(unsigned long x, unsigned long y) { record.inner.first=x;record.inner.second=y; }
void write_pointer(void *p) { record.pointer=p; }
int main(void) { return 0; }
''')
    native, vocab, image, completed = (tmp_path / n for n in ('native','old.btf','image','completed.btf'))
    run(['clang-18', '-O2', '-g', '-gdwarf-5', '-no-pie', source, '-o', native]).stdout
    run([reader, 'vocabulary', native, 'fragments', vocab]).stdout
    run(['llvm-objcopy-18', '--add-section=.BTF=' + str(vocab), native, image]).stdout
    run([encoder, image, vocab, completed, '--retained-storage']).stdout
    # Native Kbuild already has a nominal graph from pahole. The shared
    # wrapper must complete it without requiring a second graph encoder.
    from tools.componentizer.native_set.relink_registered_image import storage_encoder_wrapper
    detached = tmp_path/'kbuild.btf';detached.write_bytes(vocab.read_bytes())
    wrapper = tmp_path/'pahole-storage.py'
    wrapper.write_text(storage_encoder_wrapper(None, pahole=Path('/usr/bin/true'),
                                              storage_completer=encoder))
    run([sys.executable, wrapper, '--btf_encode_detached='+str(detached), image]).stdout
    assert detached.read_bytes() == completed.read_bytes()
    run(['llvm-objcopy-18', '--update-section=.BTF=' + str(completed), image, tmp_path / 'typed-image']).stdout
    run([reader, 'compare', image, tmp_path / 'typed-image']).stdout
    variables = {x['symbol']: x for x in json.loads(run([reader, 'read', tmp_path / 'typed-image']).stdout)}
    assert variables and 'whole' not in variables and variables['legacy_words']['bytes']==16 and all(x['bytes'] in (2,8) for n,x in variables.items()if n!='legacy_words'), variables
    # One stale extent in a retained DATASEC must not discard its neighbors.
    stale=tmp_path/'stale.btf';stale_image=tmp_path/'stale-image'
    run([reader, 'extent', tmp_path / 'typed-image', 'legacy_words', stale]).stdout
    run(['llvm-objcopy-18', '--update-section=.BTF=' + str(stale), tmp_path / 'typed-image', stale_image]).stdout
    repaired=tmp_path/'neighbors.btf';neighbors=tmp_path/'neighbors-image'
    run([encoder, stale_image, stale, repaired, '--retained-storage']).stdout
    run(['llvm-objcopy-18', '--update-section=.BTF=' + str(repaired), stale_image, neighbors]).stdout
    retained={row['symbol'] for row in json.loads(run([reader, 'read', neighbors]).stdout) if row['allocated']}
    expected={name for name,row in variables.items() if row['allocated']} - {'legacy_words'}
    assert expected and retained == expected, (retained,expected)
    # A flexible initializer extends ELF storage while pahole's DATASEC can
    # still carry sizeof(record). Repair only that allocation, not the type.
    flexible_source=tmp_path/'flexible.c'
    flexible_source.write_text('struct flexible_record { unsigned long head; unsigned char tail[]; };\n'
                              'struct flexible_record flexible={7,{1,2,3,4,5,6,7,8}};\n'
                              'int main(void) {return flexible.tail[7];}\n')
    flexible_native=tmp_path/'flexible-native';flexible_vocab=tmp_path/'flexible.btf'
    run(['clang-18','-O2','-g','-no-pie',flexible_source,'-o',flexible_native]).stdout
    run([reader,'vocabulary',flexible_native,'flexible-logical',flexible_vocab]).stdout
    localized=tmp_path/'flexible-localized'
    run(['llvm-objcopy-18','--localize-symbol=flexible',flexible_native,localized]).stdout
    for binding,executable in [('global',flexible_native),('local',localized)]:
        flexible_completed=tmp_path/('flexible-'+binding+'.btf')
        flexible_image=tmp_path/('flexible-'+binding+'-image')
        run([encoder,executable,flexible_vocab,flexible_completed,'--retained-storage']).stdout
        run(['llvm-objcopy-18','--add-section=.BTF='+str(flexible_completed),executable,flexible_image]).stdout
        run([reader,'graphs',flexible_vocab,flexible_image]).stdout
        flexible_rows=json.loads(run([reader,'read',flexible_image]).stdout)
        assert len(flexible_rows)==1 and flexible_rows[0]['allocated'],flexible_rows
        assert flexible_rows[0]['bytes']==8 and flexible_rows[0]['allocation_bytes']==16,flexible_rows
    run([reader, 'vocabulary', native, 'fragments-contract', tmp_path / 'contract.btf']).stdout
    run(['llvm-objcopy-18', '--update-section=.BTF=' + str(tmp_path / 'contract.btf'), image, tmp_path / 'contract-image']).stdout
    run([encoder, tmp_path / 'contract-image', tmp_path / 'contract.btf', tmp_path / 'contract-completed.btf', '--retained-storage']).stdout
    run(['llvm-objcopy-18', '--update-section=.BTF=' + str(tmp_path / 'contract-completed.btf'), image, tmp_path / 'contract-completed-image']).stdout
    assert {x['symbol']for x in json.loads(run([reader, 'read', tmp_path / 'contract-completed-image']).stdout)}=={'legacy_words'}
    # Fresh encoded global records can fill an absent allocation section.
    # All variants describe the existing strong global C object; only metadata
    # changes, and these host controls never load or execute their descriptions.
    run([reader, 'vocabulary', native, 'fragments-type-only', tmp_path / 'type-only.btf']).stdout
    run(['llvm-objcopy-18', '--update-section=.BTF=' + str(tmp_path / 'type-only.btf'), image, tmp_path / 'type-only-image']).stdout
    for mode in ['fragments-fresh','fragments-fresh-offset','fragments-fresh-extent',
                 'fragments-fresh-local','fragments-fresh-contract']:
        fresh, complete = tmp_path/(mode+'.btf'), tmp_path/(mode+'-complete.btf')
        run([reader, 'vocabulary', native, mode, fresh]).stdout
        run([encoder, tmp_path / 'type-only-image', fresh, complete]).stdout
        target = tmp_path/(mode+'-image')
        run(['llvm-objcopy-18', '--update-section=.BTF=' + str(complete), image, target]).stdout
        run([reader, 'compare', tmp_path / 'type-only-image', target]).stdout
        actual = {x['symbol'] for x in json.loads(run([reader, 'read', target]).stdout)}
        assert ('whole' in actual) == (mode=='fragments-fresh'), (mode,actual)
    original = tmp_path/'source.bc'
    run(['clang-18', '-O2', '-g', '-gdwarf-5', '-emit-llvm', '-c', source, '-o', original]).stdout
    results = {}
    for name in ('read_fragment','read_nested','read_pointer','write_fragment'):
        unit, bound = tmp_path/(name+'.bc'), tmp_path/(name+'-bound.bc')
        run(['opt-18', '--internalize-public-api-list=' + name, '-passes=internalize,globaldce,verify', original, '-o', unit]).stdout
        rows = json.loads(run([binder, unit, tmp_path / 'typed-image', bound]).stdout)
        results[name] = [r for r in rows if r['status']=='typed kernel symbol']
        run(['llvm-diff-18', unit, bound, name]).stdout
        run([binder, bound, tmp_path / 'typed-image', tmp_path / (name + '-again.bc')]).stdout
        run(['llvm-diff-18', bound, tmp_path / (name + '-again.bc')]).stdout
    assert results['read_fragment'] and results['read_nested'], results
    assert not results['read_pointer'] and not results['write_fragment'], results
    text = run(['llvm-dis-18', tmp_path / 'read_fragment.bc', '-o', '-']).stdout
    assert 'DW_OP_LLVM_fragment, 0, 16' in text
    symbol = results['read_fragment'][0]['symbol']
    escaped = re.sub(r'(^define[^\n]+@read_fragment[^\n]*\{\n)',
        lambda m:m[0]+'  call void @escape(ptr @'+symbol+')\n',text,flags=re.M)
    escaped += '\ndeclare void @escape(ptr)\n'
    for label, changed in [('offset',text.replace('DW_OP_LLVM_fragment, 0, 16','DW_OP_LLVM_fragment, 1, 16')),
                           ('width',text.replace('DW_OP_LLVM_fragment, 0, 16','DW_OP_LLVM_fragment, 0, 8')),
                           ('escape',escaped)]:
        path=tmp_path/(label+'.ll');path.write_text(changed)
        rows=json.loads(run([binder, path, tmp_path / 'typed-image', tmp_path / (label + '.bc')]).stdout)
        assert not any(r['status']=='typed kernel symbol' for r in rows), (label,rows)

    # Matching source definitions retain scalar storage even without native
    # DWARF locations. Model the native LTO linker's explicit local spelling.
    definitions=tmp_path/'definitions.c'
    definitions.write_text("""static _Bool ready;
static int count, compressed;
struct source_split {int unused;unsigned long value;};
static struct source_split split_state;
void set_split(unsigned long x){split_state.value=x;}
unsigned long read_split(void){return split_state.value;}
int public_count;
void *pointer_state;
__attribute__((weak)) int replaceable;
void set_values(_Bool b,int n){ready=b;count=n;compressed=!!n;public_count=n;}
int read_ready(void){return ready;}
int read_count(void){return count;}
int read_compressed(void){return compressed;}
int main(void){return 0;}
""")
    native_def, stripped, raw_def, src_def=(tmp_path/n for n in ('definition-native','definition-plain','definition.btf','definition.bc'))
    run(['clang-18', '-O2', '-g', '-no-pie', definitions, '-o', native_def]).stdout
    run(['llvm-objcopy-18', '--strip-debug', native_def, stripped]).stdout
    run([reader, 'vocabulary', stripped, 'source-definitions', raw_def]).stdout
    run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', definitions, '-o', src_def]).stdout
    text=run(['llvm-dis-18', src_def, '-o', '-']).stdout
    for name in ('ready','count','compressed'):
        text=re.sub(r'(!DIGlobalVariable\(name: "'+name+r'",)(?! linkageName:)',
                    r'\1 linkageName: "'+name+'",',text)
    assert '@split_state.0 = 'in text and 'DW_OP_LLVM_fragment, 64, 64'in text
    text=re.sub(r'(!DIGlobalVariable\(name: "split_state",)(?! linkageName:)',
                r'\1 linkageName: "split_state.0",',text)
    run([encoder, stripped, raw_def, tmp_path / 'definition-local.btf', '--retained-storage', '--source-storage=' + str(src_def)]).stdout
    run(['llvm-objcopy-18', '--add-section=.BTF=' + str(tmp_path / 'definition-local.btf'), stripped, tmp_path / 'definition-local-image']).stdout
    assert {r['symbol']for r in json.loads(run([reader, 'read', tmp_path / 'definition-local-image']).stdout)}=={'public_count'}
    promoted=tmp_path/'definition-promoted.ll';promoted.write_text(text)
    run([encoder, stripped, raw_def, tmp_path / 'definition-completed.btf', '--retained-storage', '--source-storage=' + str(promoted)]).stdout
    run(['llvm-objcopy-18', '--add-section=.BTF=' + str(tmp_path / 'definition-completed.btf'), stripped, tmp_path / 'definition-image']).stdout
    variables={r['symbol']:r for r in json.loads(run([reader, 'read', tmp_path / 'definition-image']).stdout)}
    assert set(variables)=={'ready','count','compressed','public_count','split_state.0'},variables
    assert variables['ready']['bytes']==1 and variables['count']['bytes']==4
    observed=tmp_path/'definition-reader.bc'
    run(['opt-18', '--internalize-public-api-list=read_ready', '-passes=internalize,globaldce,verify', src_def, '-o', observed]).stdout
    bound=tmp_path/'definition-reader-bound.bc'
    rows=json.loads(run([binder, observed, tmp_path / 'definition-image', bound]).stdout)
    assert any(r['symbol']=='ready'and r['status']=='typed kernel symbol'for r in rows),rows
    run(['llvm-diff-18', observed, bound, 'read_ready']).stdout
    observed_split=tmp_path/'definition-split-reader.bc'
    run(['opt-18', '--internalize-public-api-list=read_split', '-passes=internalize,globaldce,verify', src_def, '-o', observed_split]).stdout
    rows=json.loads(run([binder, observed_split, tmp_path / 'definition-image', tmp_path / 'definition-split-bound.bc']).stdout)
    assert any(r['symbol']=='split_state.0'and r['status']=='typed kernel symbol'for r in rows),rows
    run(['llvm-diff-18', observed_split, tmp_path / 'definition-split-bound.bc', 'read_split']).stdout
    # A source fragment cannot override the native parent's layout or contract.
    for mode in ['source-definitions-offset','source-definitions-contract']:
        vocabulary=tmp_path/(mode+'.btf');completed=tmp_path/(mode+'-completed.btf')
        run([reader, 'vocabulary', stripped, mode, vocabulary]).stdout
        run([encoder, stripped, vocabulary, completed, '--retained-storage', '--source-storage=' + str(promoted)]).stdout
        image=tmp_path/(mode+'-image')
        run(['llvm-objcopy-18', '--add-section=.BTF=' + str(completed), stripped, image]).stdout
        assert 'split_state.0'not in {r['symbol']for r in json.loads(run([reader, 'read', image]).stdout)}
    for label,replacement in [('offset','DW_OP_LLVM_fragment, 65, 64'),('width','DW_OP_LLVM_fragment, 64, 32')]:
        changed=tmp_path/('definition-fragment-'+label+'.ll');changed.write_text(text.replace('DW_OP_LLVM_fragment, 64, 64',replacement))
        completed=changed.with_suffix('.btf');image=changed.with_suffix('.image')
        run([encoder, stripped, raw_def, completed, '--retained-storage', '--source-storage=' + str(changed)]).stdout
        run(['llvm-objcopy-18', '--add-section=.BTF=' + str(completed), stripped, image]).stdout
        assert 'split_state.0'not in {r['symbol']for r in json.loads(run([reader, 'read', image]).stdout)}
    # A one-bit physical cell is not a C Boolean without its Boolean witness.
    count_variable=re.search(r'!DIGlobalVariable\(name: "count",[^\n]*type: !(\d+)',text);assert count_variable
    fake=re.sub(r'(!DIGlobalVariable\(name: "ready",[^\n]*type: !)\d+',
                lambda m:m[1]+count_variable[1],text)
    logical=tmp_path/'definition-logical.ll';logical.write_text(fake)
    run([encoder, stripped, raw_def, tmp_path / 'definition-logical.btf', '--retained-storage', '--source-storage=' + str(logical)]).stdout
    run(['llvm-objcopy-18', '--add-section=.BTF=' + str(tmp_path / 'definition-logical.btf'), stripped, tmp_path / 'definition-logical-image']).stdout
    assert 'ready'not in {r['symbol']for r in json.loads(run([reader, 'read', tmp_path / 'definition-logical-image']).stdout)}
    # A non-identity decoder cannot assert the native scalar value contract.
    match=re.search(r'@ready = [^\n]*!dbg !(\d+)',text);assert match
    expression='!'+match[1]+' = !DIGlobalVariableExpression'
    lines=text.splitlines()
    for i,line in enumerate(lines):
        if line.startswith(expression):
            lines[i]=re.sub(r'expr: !DIExpression\([^)]*\)',
                'expr: !DIExpression(DW_OP_deref_size, 1, DW_OP_constu, 2, DW_OP_mul, DW_OP_stack_value)',line)
    wrong=tmp_path/'definition-wrong.ll';wrong.write_text('\n'.join(lines)+'\n')
    run([encoder, stripped, raw_def, tmp_path / 'definition-wrong.btf', '--retained-storage', '--source-storage=' + str(wrong)]).stdout
    run(['llvm-objcopy-18', '--add-section=.BTF=' + str(tmp_path / 'definition-wrong.btf'), stripped, tmp_path / 'definition-wrong-image']).stdout
    assert 'ready'not in {r['symbol']for r in json.loads(run([reader, 'read', tmp_path / 'definition-wrong-image']).stdout)}

    # Missing native DWARF locations retain exact Native-IR encoding evidence.
    encoded_source=Path(__file__).with_name('encoded_value_fixture.c')
    encoded_native=tmp_path/'encoded-native';encoded_plain=tmp_path/'encoded-plain'
    encoded_ir=tmp_path/'encoded.ll';encoded_vocab=tmp_path/'encoded-vocabulary.btf'
    run(['clang-18', '-O2', '-g', '-DENCODED_EXECUTABLE', '-no-pie', encoded_source, '-o', encoded_native]).stdout
    run(['llvm-objcopy-18', '--strip-debug', encoded_native, encoded_plain]).stdout
    run(['clang-18', '-O2', '-g', '-S', '-emit-llvm', encoded_source, '-o', encoded_ir]).stdout
    encoded_text=encoded_ir.read_text()
    assert 'DW_TAG_typedef, name: "encoded_word"' in encoded_text
    for name in ['ordinary','inverse','offset','negative','wide']:
        encoded_text=re.sub(r'(!DIGlobalVariable\(name: "'+name+r'",)(?! linkageName:)',
                            r'\1 linkageName: "'+name+'",',encoded_text)
    encoded_ir.write_text(encoded_text)
    run([reader, 'vocabulary', encoded_plain, 'source-definitions', encoded_vocab]).stdout
    encoded_btf=tmp_path/'encoded.btf';encoded_image=tmp_path/'encoded-image'
    run([encoder, encoded_plain, encoded_vocab, encoded_btf, '--retained-storage', '--source-storage=' + str(encoded_ir)]).stdout
    run(['llvm-objcopy-18', '--add-section=.BTF=' + str(encoded_btf), encoded_plain, encoded_image]).stdout
    described=json.loads(run([reader, 'read', encoded_image]).stdout)
    assert len(described)==5 and all(r['encoded_contracts']==1 and r['bytes']==1 for r in described)
    encoded_bound=tmp_path/'encoded-bound.bc'
    bindings=json.loads(run([binder, encoded_ir, encoded_image, encoded_bound, '--require-bound']).stdout)
    assert sum(bool(r.get('encoded_value')) for r in bindings)==5,bindings
    wider=tmp_path/'encoded-uncomposed.ll'
    wide_text=re.sub(r'(@ordinary = [^\n]*global )i1 false',r'\1i8 0',encoded_text)
    loaded=re.search(r'(%[0-9]+) = load i1, ptr @ordinary',wide_text);assert loaded
    wide_text=wide_text.replace('load i1, ptr @ordinary','load i8, ptr @ordinary')
    wide_text=wide_text.replace('zext i1 '+loaded[1]+' to i32','zext i8 '+loaded[1]+' to i32')
    wide_text=wide_text.replace('store i1 false, ptr @ordinary','store i8 0, ptr @ordinary')
    wide_text=wide_text.replace('store i1 true, ptr @ordinary','store i8 1, ptr @ordinary')
    wider.write_text(wide_text)
    rows=json.loads(run([binder, wider, encoded_image, tmp_path / 'encoded-uncomposed-bound.bc']).stdout)
    assert not any(r.get('symbol')=='ordinary'and r.get('encoded_value')for r in rows),rows
    # Every part of the native value/declaration witness must match. Extra
    # contracts, wider physical source users and escaped cells still refuse.
    variants={
        'value':encoded_text.replace('DW_OP_constu, 10','DW_OP_constu, 11'),
        'identity':encoded_text.replace('encoded_value_fixture.c','different_source.c'),
        'escape':encoded_text.replace('define dso_local void @encoded_first',
            'declare void @escape(ptr)\ndefine dso_local void @encoded_first').replace(
            'store i1 false, ptr @ordinary','call void @escape(ptr @ordinary)\n  store i1 false, ptr @ordinary'),
    }
    for label,value in variants.items():
        assert value!=encoded_text,label
        changed=tmp_path/('encoded-'+label+'.ll');changed.write_text(value)
        rows=json.loads(run([binder, changed, encoded_image, tmp_path / ('encoded-' + label + '.bc')]).stdout)
        refused={r.get('symbol')for r in rows if r.get('status')!='typed kernel symbol'}
        assert {'value':'offset','identity':'ordinary','escape':'ordinary'}[label] in refused,rows
    for where in ['var','wrapper','physical']:
        tagged=tmp_path/('encoded-tag-'+where+'.btf');image=tagged.with_suffix('.image')
        run([reader, 'contract', encoded_image, tagged, where]).stdout
        run(['llvm-objcopy-18', '--update-section=.BTF=' + str(tagged), encoded_image, image]).stdout
        rows=json.loads(run([binder, encoded_ir, image, tmp_path / ('encoded-tag-' + where + '.bc')]).stdout)
        assert not any(r.get('symbol')=='ordinary'and r.get('status')=='typed kernel symbol'for r in rows),rows

    # Missing caller debug information can still read an exact native integer.
    named_c=tmp_path/'named-read.c'
    named_c.write_text('extern int public_count; int named_read(void){return public_count;}\n')
    named_ir=tmp_path/'named-read.ll'
    run(['clang-18', '-target', 'bpf', '-O2', '-S', '-emit-llvm', named_c, '-o', named_ir]).stdout
    named_bound=tmp_path/'named-read.bc'
    rows=json.loads(run([binder, named_ir, tmp_path / 'definition-image', named_bound]).stdout)
    assert any(r.get('symbol')=='public_count' and r['status']=='typed kernel symbol' and
               r.get('linker_alias') is False for r in rows),rows
    run(['llvm-diff-18', named_ir, named_bound, 'named_read']).stdout
    for label,body in {
        'write':'extern int public_count; void named_read(void){public_count=1;}',
        'escape':'extern int public_count; int *named_read(void){return &public_count;}',
        'width':'extern long public_count; long named_read(void){return public_count;}',
        'weak':'extern int public_count __attribute__((weak)); int named_read(void){return public_count;}',
        'pointer':'extern int *public_count; int *named_read(void){return public_count;}',
    }.items():
        path=tmp_path/('named-'+label+'.c');path.write_text(body)
        ir=path.with_suffix('.ll');run(['clang-18', '-target', 'bpf', '-O2', '-S', '-emit-llvm', path, '-o', ir]).stdout
        rows=json.loads(run([binder, ir, tmp_path / 'definition-image', path.with_suffix('.bc')]).stdout)
        assert not any(r.get('symbol')=='public_count' and r['status']=='typed kernel symbol' for r in rows),(label,rows)
    for mode in ['coordinate','variable-contract']:
        btf=tmp_path/('named-'+mode+'.btf');image=btf.with_suffix('.image')
        run([reader, mode, tmp_path / 'definition-image', 'public_count', btf]).stdout
        run(['llvm-objcopy-18', '--update-section=.BTF=' + str(btf), tmp_path / 'definition-image', image]).stdout
        rows=json.loads(run([binder, named_ir, image, tmp_path / ('named-' + mode + '.bc')]).stdout)
        assert not any(r.get('symbol')=='public_count' and r['status']=='typed kernel symbol' for r in rows),(mode,rows)
    weak_image=tmp_path/'named-weak-native'
    run(['llvm-objcopy-18', '--weaken-symbol=public_count', tmp_path / 'definition-image', weak_image]).stdout
    rows=json.loads(run([binder, named_ir, weak_image, tmp_path / 'named-weak-native.bc']).stdout)
    assert not any(r.get('symbol')=='public_count' and r['status']=='typed kernel symbol' for r in rows),rows
    # Changing ELF identity/coordinates or overstating caller alignment refuses.
    changed_image=tmp_path/'named-init-native'
    run(['llvm-objcopy-18', '--rename-section=.bss=.init.data', tmp_path / 'definition-image', changed_image]).stdout
    rows=json.loads(run([binder, named_ir, changed_image, tmp_path / 'named-init-native.bc']).stdout)
    assert not any(r.get('symbol')=='public_count' and r['status']=='typed kernel symbol' for r in rows),rows
    aligned=tmp_path/'named-alignment.ll'
    aligned.write_text(named_ir.read_text().replace('global i32, align 4','global i32, align 1073741824'))
    rows=json.loads(run([binder, aligned, tmp_path / 'definition-image', tmp_path / 'named-alignment.bc']).stdout)
    assert not any(r.get('symbol')=='public_count' and r['status']=='typed kernel symbol' for r in rows),rows

    # Enclosing-object layout retains known ABI alignment and exact offsets.
    containers=build('idioms/test_container_vocabulary.cpp')
    container_c=tmp_path/'containers.c'
    container_c.write_text('''struct __attribute__((btf_decl_tag("bpf:abi-align:8"))) source_split { int unused; unsigned long value; };
struct __attribute__((btf_decl_tag("bpf:abi-align:8"))) source_container { unsigned long head; struct source_split member; unsigned long tail; };
unsigned long enclosing_read(struct source_split *p) { struct source_container *whole=(void *)((char *)p-8);return whole->tail; }
''')
    container_ir=tmp_path/'containers.ll'
    run(['clang-18', '-O2', '-g', '-S', '-emit-llvm', container_c, '-o', container_ir]).stdout
    output=tmp_path/'containers.bc'
    assert run([containers, tmp_path / 'definition-image', container_ir, output]).stdout.strip()=='1 1'
    run(['llvm-diff-18', container_ir, output, 'enclosing_read']).stdout
    decoded=run(['llvm-dis-18', output, '-o', '-']).stdout
    assert 'arg:offset:8'in decoded and 'arg:trusted'in decoded
    for mode in ['source-definitions-offset','source-definitions-container-align','source-definitions-container-contract']:
        vocabulary=tmp_path/(mode+'-container.btf')
        run([reader, 'vocabulary', stripped, mode, vocabulary]).stdout
        assert run([containers, vocabulary, container_ir, tmp_path / (mode + '-container.bc')]).stdout.strip()=='1 0'
    # A fully inlined helper retains its parent view on a formal debug value.
    # The actual pointer must still be this member at its exact displacement.
    inline_c=tmp_path/'containers-inline.c'
    prefix=container_c.read_text().split('unsigned long enclosing_read')[0]
    inline_c.write_text(prefix+'''
static __attribute__((always_inline)) inline unsigned long parent_reader(struct source_container *whole) { return whole->tail; }
unsigned long inline_enclosing(struct source_split *p) {return parent_reader((void *)((char *)p-8));}
''')
    inline_ir=inline_c.with_suffix('.ll')
    run(['clang-18', '-O2', '-g', '-S', '-emit-llvm', inline_c, '-o', inline_ir]).stdout
    assert run([containers, tmp_path / 'definition-image', inline_ir, tmp_path / 'containers-inline.bc']).stdout.strip()=='1 1'
    run(['llvm-diff-18', inline_ir, tmp_path / 'containers-inline.bc', 'inline_enclosing']).stdout
    for label,body in {
        'offset':'unsigned long inline_enclosing(struct source_split *p) {return parent_reader((void *)((char *)p-16));}',
        'dynamic':'unsigned long inline_enclosing(struct source_split *p, unsigned long n) {return parent_reader((void *)((char *)p-n));}',
    }.items():
        changed=tmp_path/('containers-inline-'+label+'.c')
        changed.write_text(inline_c.read_text().split('unsigned long inline_enclosing')[0]+body+'\n')
        ir=changed.with_suffix('.ll')
        run(['clang-18', '-O2', '-g', '-S', '-emit-llvm', changed, '-o', ir]).stdout
        assert run([containers, tmp_path / 'definition-image', ir, changed.with_suffix('.bc')]).stdout.strip()=='1 0'
    unknown=tmp_path/'containers-unknown.c'
    unknown.write_text(container_c.read_text().replace('btf_decl_tag("bpf:abi-align:8"))) source_container',
        'btf_decl_tag("bpf:abi-align:8"), btf_decl_tag("unknown-view"))) source_container'))
    unknown_ir=unknown.with_suffix('.ll')
    run(['clang-18', '-O2', '-g', '-S', '-emit-llvm', unknown, '-o', unknown_ir]).stdout
    assert run([containers, tmp_path / 'definition-image', unknown_ir, tmp_path / 'containers-unknown.bc']).stdout.strip()=='1 0'
    # An explicit source protocol cannot be replaced by an enclosing contract.
    tagged=tmp_path/'containers-protocol.c'
    tagged.write_text(container_c.read_text().replace('source_split *p)',
        'source_split *p __attribute__((btf_decl_tag("arg:untrusted"))))'))
    tagged_ir=tagged.with_suffix('.ll')
    run(['clang-18', '-O2', '-g', '-S', '-emit-llvm', tagged, '-o', tagged_ir]).stdout
    assert run([containers, tmp_path / 'definition-image', tagged_ir, tmp_path / 'containers-protocol.bc']).stdout.strip()=='1 0'
    # A compiler-inferred role can hide the retained original signature.
    text=tagged_ir.read_text()
    metadata=dict(re.findall(r'^!(\d+) = (.+)$',text,re.M))
    scope=re.search(r'^define .*?@enclosing_read[^\n]*!dbg !(\d+)',text,re.M)
    signature=re.search(r'type: !(\d+)',metadata[scope[1]])[1]
    saved=max(map(int,metadata))+1
    text=re.sub(r'(^define .*?@enclosing_read\(ptr )',
        r'\1"ebpfos.inferred.memory.contract" ',text,count=1,flags=re.M)
    text=re.sub(r'(^define .*?@enclosing_read[^\n]*)( \{)$',
        lambda m:m[1]+' !ebpfos.source.value-abi !'+str(saved)+m[2],text,count=1,flags=re.M)
    text+='!'+str(saved)+' = !{!'+signature+'}\n'
    inferred=tmp_path/'containers-inferred.ll';inferred.write_text(text)
    assert run([containers, tmp_path / 'definition-image', inferred, tmp_path / 'containers-inferred.bc']).stdout.strip()=='1 1'
    run(['llvm-diff-18', inferred, tmp_path / 'containers-inferred.bc', 'enclosing_read']).stdout
