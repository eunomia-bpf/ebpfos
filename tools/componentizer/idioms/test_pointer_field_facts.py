"""Host safety controls for all-writer facts; no KVM admission claim."""

import argparse

import csv

import hashlib

from pathlib import Path

import subprocess

record = 'struct node { struct node *next; unsigned count; };\n'

prefix = record + 'void live(struct node *n, struct node *v) { if(v) n->next=v; }\n'

ssa = {
    'guarded-loop-join': '''br label %loop
loop:
 %p = phi ptr [%v, %entry], [%next, %latch]
 %ok = icmp ne ptr %p, null
 br i1 %ok, label %write, label %done
write: store ptr %p, ptr %n
 br label %latch
latch:
 %keep = icmp ne i32 %c, 0
 %next = select i1 %keep, ptr %p, ptr null
 br i1 %keep, label %loop, label %done
done: ret void''',
    'guarded-loop-integer': '''br label %loop
loop:
 %p = phi ptr [%v, %entry], [inttoptr (i64 42 to ptr), %latch]
 %ok = icmp ne ptr %p, null
 br i1 %ok, label %write, label %done
write: store ptr %p, ptr %n
 br label %latch
latch:
 %again = icmp ne i32 %c, 0
 br i1 %again, label %loop, label %done
done: ret void''',
    'unchecked-loop-join': '''br label %loop
loop:
 %p = phi ptr [%v, %entry], [%next, %latch]
 store ptr %p, ptr %n
 br label %latch
latch:
 %keep = icmp ne i32 %c, 0
 %next = select i1 %keep, ptr %p, ptr null
 br i1 %keep, label %loop, label %done
done: ret void''',
    'mutual-loop-joins': '''br label %loop
loop:
 %p = phi ptr [%v, %entry], [%q, %latch]
 %q = phi ptr [%v, %entry], [%p, %latch]
 store ptr %p, ptr %n
 br label %latch
latch:
 %again = icmp ne i32 %c, 0
 br i1 %again, label %loop, label %done
done: ret void''',
    'selected-source-fallback': '''%fallback = alloca {ptr, i32}
 %ok = icmp ne ptr %v, null
 %p = select i1 %ok, ptr %v, ptr %fallback
 store ptr %p, ptr %n
 ret void''',
    'selected-source-null-edge': '''%fallback = alloca {ptr, i32}
 %isnull = icmp eq ptr %v, null
 %p = select i1 %isnull, ptr %fallback, ptr %v
 store ptr %p, ptr %n
 ret void''',
    'selected-source-conjunction': '''%fallback = alloca {ptr, i32}
 %take = icmp ne i32 %c, 0
 %ok = icmp ne ptr %v, null
 %both = and i1 %take, %ok
 %p = select i1 %both, ptr %v, ptr %fallback
 store ptr %p, ptr %n
 ret void''',
    'selected-source-opposite-edge': '''%fallback = alloca {ptr, i32}
 %ok = icmp ne ptr %v, null
 %p = select i1 %ok, ptr %fallback, ptr %v
 store ptr %p, ptr %n
 ret void''',
    'selected-source-null-fallback': '''%ok = icmp ne ptr %v, null
 %p = select i1 %ok, ptr %v, ptr null
 store ptr %p, ptr %n
 ret void''',
    'selected-source-unchecked-arm': '''%fallback = alloca {ptr, i32}
 %take = icmp ne i32 %c, 0
 %ok = icmp ne ptr %v, null
 %either = or i1 %take, %ok
 %p = select i1 %either, ptr %v, ptr %fallback
 store ptr %p, ptr %n
 ret void''',
    'selected-source-stale-load': '''%fallback = alloca {ptr, i32}
 %first = load ptr, ptr %v
 %ok = icmp ne ptr %first, null
 %again = load ptr, ptr %v
 %p = select i1 %ok, ptr %again, ptr %fallback
 store ptr %p, ptr %n
 ret void''',
    'guarded-null-join': '''%take = icmp ne i32 %c, 0
 %p = select i1 %take, ptr %v, ptr null
 %ok = icmp ne ptr %p, null
 br i1 %ok, label %write, label %done
write: store ptr %p, ptr %n
 br label %done
done: ret void''',
    'guarded-null-phi': '''%take = icmp ne i32 %c, 0
 br i1 %take, label %left, label %right
left: br label %join
right: br label %join
join: %p = phi ptr [%v, %left], [null, %right]
 %ok = icmp ne ptr %p, null
 br i1 %ok, label %write, label %done
write: store ptr %p, ptr %n
 br label %done
done: ret void''',
    'guarded-null-unchecked-arm': '''%take = icmp ne i32 %c, 0
 %p = select i1 %take, ptr %v, ptr null
 %ok = icmp ne ptr %v, null
 br i1 %ok, label %write, label %done
write: store ptr %p, ptr %n
 br label %done
done: ret void''',
    'guarded-null-integer': '''%take = icmp ne i32 %c, 0
 %p = select i1 %take, ptr inttoptr (i64 7 to ptr), ptr null
 %ok = icmp ne ptr %p, null
 br i1 %ok, label %write, label %done
write: store ptr %p, ptr %n
 br label %done
done: ret void''',
    'guarded-boolean-select': '''%take = icmp ne i32 %c, 0
 %checked = icmp ne ptr %v, null
 %ok = select i1 %take, i1 %checked, i1 false
 br i1 %ok, label %write, label %done
write: store ptr %v, ptr %n
 br label %done
done: ret void''',
    'guarded-boolean-select-false': '''%take = icmp ne i32 %c, 0
 %isnull = icmp eq ptr %v, null
 %ok = select i1 %take, i1 %isnull, i1 true
 br i1 %ok, label %done, label %write
write: store ptr %v, ptr %n
 br label %done
done: ret void''',
    'guarded-unchecked-select-arm': '''%take = icmp ne i32 %c, 0
 %checked = icmp ne ptr %v, null
 %ok = select i1 %take, i1 %checked, i1 true
 br i1 %ok, label %write, label %done
write: store ptr %v, ptr %n
 br label %done
done: ret void''',
    'guarded-stale-select-load': '''%take = icmp ne i32 %c, 0
 %first = load ptr, ptr %v
 %checked = icmp ne ptr %first, null
 %ok = select i1 %take, i1 %checked, i1 false
 br i1 %ok, label %write, label %done
write: %again = load ptr, ptr %v
 store ptr %again, ptr %n
 br label %done
done: ret void''',
    'poison-phi': '''%cond = icmp ne i32 %c, 0
 br i1 %cond, label %left, label %right
left:
 br label %join
right:
 br label %join
join:
 %p = phi ptr [ %v, %left ], [ inttoptr (i64 256 to ptr), %right ]
 store ptr %p, ptr %n
 ret void''',
    'poison-freeze': '''%p = freeze ptr inttoptr (i64 256 to ptr)
 store ptr %p, ptr %n
 ret void''',
    'poison-gep': '''%p = getelementptr inbounds i8, ptr inttoptr (i64 256 to ptr), i64 16
 store ptr %p, ptr %n
 ret void''',
    'nonnull-load': '''%p = load ptr, ptr %v, !nonnull !0
 store ptr %p, ptr %n
 ret void''',
    'nonnull-call': '''%p = call nonnull ptr @opaque_return()
 store ptr %p, ptr %n
 ret void''',
    'undef-freeze': '''%p = freeze ptr undef
 store ptr %p, ptr %n
 ret void''',
    'pointer-cycle': '''br label %loop
loop:
 %p = phi ptr [ %v, %entry ], [ %q, %loop ]
 %q = getelementptr inbounds i8, ptr %p, i64 0
 %cond = icmp ne i32 %c, 0
 br i1 %cond, label %exit, label %loop
exit:
 store ptr %p, ptr %n
 ret void''',
}

def command(label, argv):
    r = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
    (out / (label + '.log')).write_text(r.stdout + r.stderr)
    r.check_returncode()

rows = []


def main():
    global a, args, before, btf_source, c, candidate, cohorts, expected, f, facts, file, flags, guarded_source, image, initial, ir, ll, name, out, p, source, writer, x
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    cohorts = {
        'nonnull': prefix,
        'optimizer-only': record + '__attribute__((nonnull(2))) void live(struct node *n, struct node *v) { n->next=v; }\n',
        'checked-btf': record + 'void live(struct node *n, struct node *v __attribute__((btf_decl_tag("arg:nonnull")))) { n->next=v; }\n',
        'private-callers': record + '__attribute__((noinline)) static void live(struct node *n, struct node *v) { n->next=v; }\n'
            'void root(struct node *n, struct node *v) { if(v) live(n,v); }\n',
        'private-null-caller': record + '__attribute__((noinline)) static void live(struct node *n, struct node *v) { n->next=v; }\n'
            'void root(struct node *n, struct node *v) { if(v) live(n,v); live(n,0); }\n',
        'null-writer': prefix + 'void clear(struct node *n) { n->next=0; }\n',
        'poison': prefix + 'void poison(struct node *n) { n->next=(struct node *)0xdead000000000100UL; }\n',
        'poison-select': prefix + '__attribute__((nonnull(2))) void mixed(struct node *n, struct node *v, int c) { n->next=c?v:(struct node *)0xdead000000000100UL; }\n',
        'poison-gep-select': prefix + '__attribute__((nonnull(2))) void mixed(struct node *n, struct node *v, int c) { n->next=(c?v:(struct node *)0xdead000000000100UL)+1; }\n',
        'poison-return': prefix + '__attribute__((returns_nonnull,noinline)) struct node *bad_return(void) { return (struct node *)0xdead000000000100UL; }\n'
            'void returned(struct node *n) { n->next=bad_return(); }\n',
        'source-select': prefix + '__attribute__((nonnull(2,3))) void mixed(struct node *n, struct node *v, struct node *w, int c) { n->next=c?v:w; }\n',
        'guarded-select': prefix + 'void mixed(struct node *n, struct node *v, struct node *w, int c) { if(v && w) n->next=c?v:w; }\n',
        'guarded-source': prefix + 'void checked(struct node *n, struct node *v) { if(v) n->next=v; }\n',
        'guarded-source-return': prefix + 'void checked(struct node *n, struct node *v) { if(!v) return; n->next=v; }\n',
        'guarded-wrong-value': prefix + 'void checked(struct node *n, struct node *v, struct node *w) { if(v) n->next=w; }\n',
        'guarded-other-path': prefix + 'void checked(struct node *n, struct node *v) { if(v) n->count=1; n->next=v; }\n',
        'guarded-after-store': prefix + 'void checked(struct node *n, struct node *v) { n->next=v; if(v) n->count=1; }\n',
        'guarded-null-valid': prefix.replace('n->next=v;', 'if(v) n->next=v;') + 'void checked(struct node *n, struct node *v) { if(v) n->next=v; }\n',
        'guarded-integer': prefix + 'void checked(struct node *n, unsigned long address) { if(address) n->next=(struct node *)address; }\n',
        'guarded-load': prefix + 'void checked(struct node *n, struct node **cell) { struct node *v=*cell; if(v) n->next=v; }\n',
        'guarded-call': prefix + 'extern struct node *produce(void); void checked(struct node *n) { struct node *v=produce(); if(v) n->next=v; }\n',
        'unknown-alias': prefix + 'void unknown(void *p) { *(void **)p=0; }\n',
        'partial': prefix + 'void partial(struct node *n) { *(unsigned *)&n->next=7; }\n',
        'bulk': prefix + 'void bulk(struct node *n) { __builtin_memset(n,0,sizeof(*n)); }\n',
        'asm': prefix + 'void assembly(void) { asm volatile("" ::: "memory"); }\n',
        'module-asm-writer': prefix + 'asm(".text\\n.globl module_clear\\nmodule_clear:\\nmovq $0, (%rdi)\\nret\\n");\n',
        'module-asm-empty': prefix + 'asm("");\n',
        'initializer': prefix + 'struct node global;\n',
        'external-initializer': prefix + 'extern struct node global;\n'
            'struct node *external_address(void) { return &global; }\n',
    }
    for name in ssa:
        cohorts[name] = prefix + 'void mixed(struct node *n, struct node *v, int c) { n->next=v; }\n'
    for name, source in cohorts.items():
        c = out / (name + '.c')
        ir = out / (name + '.bc')
        image = out / (name + '.o')
        c.write_text(source)
        if name in ssa:
            ll = out / (name + '.ll')
            ll.write_text('target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"\n'
                          'define void @live(ptr %n, ptr %v) { %ok=icmp ne ptr %v,null\n br i1 %ok,label %yes,label %done\n'
                          'yes: store ptr %v,ptr %n\n br label %done\ndone:ret void }\n'
                          'define void @mixed(ptr %n, ptr %v, i32 %c) {\nentry:\n' + ssa[name] + '\n}\n'
                          'declare nonnull ptr @opaque_return()\n!0 = !{}\n')
            command(name + '-ir', ['llvm-as-18', ll, '-o', ir])
        else:
            flags = ['-fno-delete-null-pointer-checks'] if name == 'guarded-null-valid' else []
            if name.startswith('private-'):
                # Keep the caller graph and physical signature in this control;
                # target-specific constant-argument specialization differs in the
                # native IR and the BTF fixture and would test a different ABI.
                initial = out / (name + '-input.bc')
                command(name + '-ir', ['clang-18', '-O1', '-Xclang', '-disable-llvm-passes',
                                      '-g', '-emit-llvm', '-c', c, '-o', initial])
                command(name + '-ssa', ['opt-18', '-passes=mem2reg', initial, '-o', ir])
            else:
                command(name + '-ir', ['clang-18', '-O1', '-g', *flags, '-emit-llvm', '-c', c, '-o', ir])
        # The BTF view describes the same source record and live() signature.
        # The module-level writer is x86 assembly, so obtain that view without
        # asking the BPF assembler to assemble an unrelated instruction set.
        btf_source = c
        if name.startswith('module-asm-'):
            btf_source = out / (name + '-btf.c')
            btf_source.write_text(prefix)
        command(name + '-btf', ['clang-18', '-target', 'bpf', '-O0' if name.startswith('private-') else '-O1',
                               '-g', '-c', btf_source, '-o', image])
        before = hashlib.sha256(ir.read_bytes()).hexdigest()
        args = [a.tool.resolve(), '--input', ir, '--btf', image,
                '--table', out / (name + '-scalar.tsv'), '--report', out / (name + '-writes.tsv'),
                '--pointer-table', out / (name + '-pointers.tsv'),
                '--nullability', out / (name + '-facts.tsv')]
        command(name + '-facts', args)
        facts = list(csv.DictReader((out / (name + '-facts.tsv')).open(), delimiter='\t'))
        f = next(x for x in facts if x['type'] == 'node' and x['field'] == 'next')
        assert f['effective_nullable'] == '1', (name, f)
        guarded_source = name in ('guarded-source', 'guarded-source-return', 'guarded-null-valid', 'guarded-select',
                                 'guarded-loop-join', 'guarded-load', 'guarded-call',
                                 'guarded-boolean-select', 'guarded-boolean-select-false',
                                 'guarded-null-join', 'guarded-null-phi',
                                 'selected-source-fallback', 'selected-source-null-edge',
                                 'selected-source-conjunction')
        candidate = (name in ('nonnull', 'checked-btf', 'private-callers', 'guarded-select', 'module-asm-empty', 'asm')
                     or guarded_source) and name != 'guarded-call'
        assert f['candidate_nonnull'] == str(int(candidate)), (name, f)
        if name == 'optimizer-only':
            assert f['nonnull_candidates'] == '0' and f['maybe'] == '1', f
        if name == 'source-select':
            assert f['nonnull_candidates'] == '1' and f['maybe'] == '1', f
        if guarded_source:
            assert f['writes'] == '2' and f['nonnull_candidates'] == '2' and f['maybe'] == '0', f
        if name == 'guarded-call':
            # The exact returned value is checked, but the opaque call may also
            # write the field. Its unknown writer keeps the all-writer fact open.
            assert f['unknown_writers'] == '1', f
        if name.startswith('guarded-') and not guarded_source:
            assert f['writes'] == '2' and f['nonnull_candidates'] == '1' and f['maybe'] == '1', f
        if name == 'guarded-integer':
            assert f['integer_addresses'] == '1', f
        if name == 'null-writer':
            assert f['writes'] == '2' and f['nulls'] == '1', f
        if name in ('module-asm-writer', 'module-asm-empty'):
            assert f['writes'] == '1' and f['nulls'] == '0', f
            assert f['unknown_writers'] == str(int(name == 'module-asm-writer')), f
        if name in ('poison', 'poison-select', 'poison-gep-select', 'poison-return'):
            assert f['maybe'] == '1' and f['nonnull_candidates'] == '1', f
        if name in ssa and not guarded_source:
            assert f['maybe'] == '1' and f['nonnull_candidates'] == '1', f
        if name in ('poison', 'poison-select', 'poison-gep-select', 'poison-phi', 'poison-freeze', 'poison-gep'):
            assert f['integer_addresses'] == '1', f
        if name == 'initializer':
            assert f['initializers'] == '1' and f['nulls'] == '1', f
        if name == 'bulk':
            # The complete constant-zero memset is already an exact NULL writer,
            # not an omitted/opaque effect. It still prevents a nonnull field fact.
            assert f['writes'] == '2' and f['nulls'] == '1' and f['unknown_writers'] == '0', f
        if name == 'asm':
            assert f['writes'] == '1' and f['unknown_writers'] == '0', f
        if name in ('unknown-alias', 'partial', 'module-asm-writer', 'external-initializer'):
            assert int(f['unknown_writers']) > 0, (name, f)
        expected = (out / (name + '-facts.tsv')).read_bytes()
        command(name + '-repeat', args)
        assert expected == (out / (name + '-facts.tsv')).read_bytes()
        assert hashlib.sha256(ir.read_bytes()).hexdigest() == before
        rows.append({'case': name, 'candidate_nonnull': f['candidate_nonnull'],
                     'effective_nullable': f['effective_nullable'], 'writes': f['writes'],
                     'nulls': f['nulls'], 'maybe': f['maybe'],
                     'nonnull_candidates': f['nonnull_candidates'],
                     'integer_addresses': f['integer_addresses'],
                     'unknown_writers': f['unknown_writers'], 'pass': 1})
    with (out / 'checks.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(f'POINTER_FACT_CONTROLS passed={len(rows)} deterministic=1 source_unchanged=1 read_promotions=0')
