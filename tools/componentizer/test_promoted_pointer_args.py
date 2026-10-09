#!/usr/bin/env python3
"""Exact caller field descriptions recover private promoted pointer inputs."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'units', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, mismatch=False):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(p.stdout + p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if mismatch:
            assert p.returncode and 'component unit source type mismatch' in p.stderr
        else:
            p.check_returncode()
        return p.stdout

    tables = {}
    fixture = (HERE / 'idioms/fixtures/promoted_scalar_args.c').read_text()
    original = None
    for name in ('good', 'bad'):
        source = a.out / (name + '.c')
        source.write_text('#define PROMOTED_POINTER_CONTROL\n' +
                          (fixture if name == 'good' else fixture.replace('u64 value; };', 'u64 value, extra; };')))
        run(name + '-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', a.out / (name + '-source.bc')])
        run(name + '-ipa', ['opt-18', '-passes=deadargelim,cgscc(argpromotion),verify',
                            a.out / (name + '-source.bc'), '-o', a.out / (name + '-ipa.bc')])
        text = run(name + '-ipa-ir', ['llvm-dis-18', a.out / (name + '-ipa.bc'), '-o', '-'])
        prototype = next(l for l in text.splitlines() if l.startswith('define') and '@promoted_pointer(' in l)
        assert 'i16 %.0.val, ptr %.8.val' in prototype and prototype.count(',') == 7
        if name == 'good': original = text
        prepared = a.out / (name + '-prepared')
        run(name + '-prepare', [a.units.resolve(), '--prepare', '--input', a.out / (name + '-ipa.bc'), '--out', prepared])
        run(name + '-prepare-code', ['llvm-diff-18', a.out / (name + '-ipa.bc'), prepared / 'linked.bc'])
        described = run(name + '-prepared-ir', ['llvm-dis-18', prepared / 'linked.bc', '-o', '-'])
        assert 'promoted_pointer_abi promoted_pointer pointers=1' in (a.out / (name + '-prepare.log')).read_text()
        assert '__ebpfos_bits16' in described and 'ebpfos.source.value-abi' in described
        run(name + '-prepare-repeat', [a.units.resolve(), '--prepare', '--input', prepared / 'linked.bc', '--out', a.out / (name + '-twice')])
        repeated = run(name + '-repeat-ir', ['llvm-dis-18', a.out / (name + '-twice/linked.bc'), '-o', '-'])
        assert described.splitlines()[1:] == repeated.splitlines()[1:]
        clean = a.out / (name + '-bpf.bc')
        run(name + '-retarget', ['opt-18', '-mtriple=bpf', '-passes=forceattrs,verify',
                                *['-force-remove-attribute=' + fn + ':' + attr
                                  for fn in ('promoted_pointer', 'record_call', 'abi_control', '__v_scalar_driver')
                                  for attr in ('target-cpu', 'target-features', 'tune-cpu')],
                                prepared / 'linked.bc', '-o', clean])
        run(name + '-pack', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                            '-passes=ebpfos-scalar-arg-packets,verify', clean, '-o', a.out / (name + '-packed.bc')])
        packed = run(name + '-packed-ir', ['llvm-dis-18', a.out / (name + '-packed.bc'), '-o', '-'])
        header = next(l for l in packed.splitlines() if l.startswith('define') and '@promoted_pointer(' in l)
        assert header.count(',') == 4 and header.count('ptr ') == 2
        run(name + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', a.out / (name + '-packed.bc'), '-o', a.out / (name + '.o')])
        units = a.out / (name + '-units')
        run(name + '-extract', [a.units.resolve(), '--input', a.out / (name + '-packed.bc'), '--out', units])
        rows = list(csv.DictReader((units / 'functions-0.tsv').open(), delimiter='\t'))
        tables[name] = {r['function']: (units / (r['id'] + '.bc')).resolve() for r in rows}
        declaration = run(name + '-declaration', ['llvm-dis-18', tables[name]['abi_control'], '-o', '-'])
        assert 'declare !dbg' in declaration and 'ebpfos.source.value-abi' in declaration
    (a.out / 'members').write_text('abi_control\npromoted_pointer\n')
    for name in ('good', 'bad'):
        table = a.out / (name + '-table.tsv')
        table.write_text('function\tunit\nabi_control\t' + str(tables['good']['abi_control']) +
                         '\npromoted_pointer\t' + str(tables[name]['promoted_pointer']) + '\n')
        run(name + '-link', [a.linker.resolve(), '--units', table.resolve(), '--members', (a.out / 'members').resolve(),
                            '--out', (a.out / (name + '-linked.bc')).resolve(), '--graph', (a.out / (name + '-graph.tsv')).resolve()], mismatch=name == 'bad')

    # Caller source evidence is required, even when parameter names encode a
    # convenient offset. Nothing infers a pointee from %.8.val or a use site.
    variants = dict(
        escape=original.replace('@__v_license =', '@escaped = global ptr @promoted_pointer\n@__v_license ='),
        union=re.sub(r'(DICompositeType\(tag: )DW_TAG_structure_type(, name: "pointer_record")', r'\1DW_TAG_union_type\2', original),
        missing_field=re.sub(r'(DIDerivedType\(tag: DW_TAG_member, name: "link"[^\n]*offset: )64', r'\g<1>56', original))
    # A second real call has the same LLVM pointer shape but a different
    # declared pointer field. Agreement is required across all call sites.
    nodes = dict(re.findall(r'^!(\d+) = (.*)$', original, re.MULTILINE))
    scope_line = next(v for v in nodes.values() if 'DISubprogram(name: "abi_control"' in v)
    file = re.search(r'file: !(\d+)', scope_line)[1]
    cu = re.search(r'unit: !(\d+)', scope_line)[1]
    word = next(k for k, v in nodes.items() if 'DIBasicType(name: "unsigned long long"' in v)
    short = next(k for k, v in nodes.items() if 'DIBasicType(name: "unsigned short"' in v)
    first = max(map(int, nodes)) + 1
    ids = [first + i for i in range(11)]
    loc, scope, sig, args, record, members, head, link, voidptr, variable, retained = ids
    extra = f"""
define i64 @conflicting_origin() !dbg !{scope} {{
  %object = alloca %struct.pointer_record, align 8
  call void @llvm.dbg.declare(metadata ptr %object, metadata !{variable}, metadata !DIExpression()), !dbg !{loc}
  %slot = getelementptr i8, ptr %object, i64 8
  store ptr null, ptr %slot, align 8
  %field = load ptr, ptr %slot, align 8
  %result = call fastcc i64 @promoted_pointer(i16 7, ptr %field, i64 0, i64 0, i64 0, i64 0, i64 0, i64 0), !dbg !{loc}
  ret i64 %result
}}
!{loc} = !DILocation(line: 1, column: 1, scope: !{scope})
!{scope} = distinct !DISubprogram(name: "conflicting_origin", scope: !{file}, file: !{file}, line: 1, type: !{sig}, spFlags: DISPFlagDefinition, unit: !{cu}, retainedNodes: !{retained})
!{sig} = !DISubroutineType(types: !{args})
!{args} = !{{!{word}}}
!{record} = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "other_record", file: !{file}, line: 1, size: 128, elements: !{members})
!{members} = !{{!{head}, !{link}}}
!{head} = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !{record}, file: !{file}, line: 1, baseType: !{short}, size: 16)
!{link} = !DIDerivedType(tag: DW_TAG_member, name: "link", scope: !{record}, file: !{file}, line: 1, baseType: !{voidptr}, size: 64, offset: 64)
!{voidptr} = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!{variable} = !DILocalVariable(name: "source", scope: !{scope}, file: !{file}, line: 1, type: !{record})
!{retained} = !{{!{variable}}}
"""
    declaration = '' if 'declare void @llvm.dbg.declare(' in original else '\ndeclare void @llvm.dbg.declare(metadata, metadata, metadata)\n'
    variants['conflicting_callers'] = original + declaration + extra
    for name, text in variants.items():
        assert text != original
        path = a.out / (name + '.ll'); path.write_text(text)
        out = a.out / (name + '-prepared')
        run(name + '-prepare', [a.units.resolve(), '--prepare', '--input', path, '--out', out])
        run(name + '-code', ['llvm-diff-18', path, out / 'linked.bc'])
        assert 'promoted_pointer_abi promoted_pointer' not in (a.out / (name + '-prepare.log')).read_text()
        described = run(name + '-ir', ['llvm-dis-18', out / 'linked.bc', '-o', '-'])
        assert '__ebpfos_bits16' not in described
    # Original whole-value pointer/scalar bindings and ordinary frontend code
    # remain unchanged; recovery is solely a debug prototype projection.
    summary = dict(exact_caller_field_geometry=True, executable_instructions_unchanged=True,
                   pointer_values_unchanged=True, original_record_prototype_retained=True,
                   extracted_declaration_source_types_retained=True,
                   linker_refuses_different_pointer_member_targets=True, idempotent=True,
                   escaping_union_wrong_offset_and_conflicting_callers_excluded=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
