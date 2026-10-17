#!/usr/bin/env python3
"""Ordinary atomic/scalar bitwise recovery; retry effects must survive."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

SOURCE = '''
%struct.atomic_t = type { i32 }
%struct.container = type { i64, %struct.atomic_t }
declare void @llvm.dbg.value(metadata, metadata, metadata)
declare void @effect(ptr)
define i32 @update(ptr %object) !dbg !4 {
entry:
  %p = getelementptr %struct.container, ptr %object, i64 0, i32 1
  call void @llvm.dbg.value(metadata ptr %p, metadata !12, metadata !DIExpression()), !dbg !13
  %initial = load volatile i32, ptr %p, align 4
  %initial.or = or i32 %initial, 35
  call void asm sideeffect "", "~{memory}"()
  %first = cmpxchg volatile ptr %p, i32 %initial, i32 %initial.or seq_cst seq_cst, align 4
  %success = extractvalue {i32,i1} %first, 1
  call void asm sideeffect "", "~{memory}"()
  br i1 %success, label %exit, label %retry
retry:
  %aggregate = phi {i32,i1} [%first, %entry], [%next, %retry]
  %old = extractvalue {i32,i1} %aggregate, 0
  %new = or i32 %old, 35
  call void asm sideeffect "", "~{memory}"()
  %next = cmpxchg volatile ptr %p, i32 %old, i32 %new seq_cst seq_cst, align 4
  %done = extractvalue {i32,i1} %next, 1
  call void asm sideeffect "", "~{memory}"()
  br i1 %done, label %exit, label %retry
exit:
  %result = phi i32 [%initial, %entry], [%old, %retry]
  ret i32 %result
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!14}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "atomic.c", directory: "/")
!2 = !DISubroutineType(types: !3)
!3 = !{!5}
!4 = distinct !DISubprogram(name: "update", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!5 = !DIBasicType(name: "int", size: 32, encoding: DW_ATE_signed)
!6 = !DICompositeType(tag: DW_TAG_structure_type, file: !1, size: 32, elements: !7)
!7 = !{!8}
!8 = !DIDerivedType(tag: DW_TAG_member, name: "counter", scope: !6, file: !1, baseType: !5, size: 32)
!9 = !DIDerivedType(tag: DW_TAG_typedef, name: "atomic_t", file: !1, baseType: !6)
!10 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !9, size: 64)
!12 = !DILocalVariable(name: "v", scope: !4, file: !1, line: 1, type: !10)
!13 = !DILocation(line: 1, scope: !4)
!14 = !{i32 2, !"Debug Info Version", i32 3}
'''

SCALAR = SOURCE.replace('  %p = getelementptr %struct.container, ptr %object, i64 0, i32 1\n', '') \
    .replace('%p', '%object').replace('!3 = !{!5}', '!3 = !{!5, !10}') \
    .replace('baseType: !9, size: 64', 'baseType: !5, size: 64') \
    .replace('name: "v", scope:', 'name: "v", arg: 1, scope:')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--data', type=Path)
    args = parser.parse_args()
    cases = [('old_word', SOURCE, True),
             ('renamed', SOURCE.replace('@update', '@unrelated_name'), True),
             ('region', SOURCE.replace('entry:\n', 'prefix:\n  call void @effect(ptr %object)\n  br label %entry\nentry:\n'), True)]
    for operation in ['and', 'xor']:
        cases.append(('atomic_'+operation, SOURCE.replace('or i32', operation+' i32'), True))
    for operation in ['or', 'and', 'xor']:
        cases.append(('scalar_'+operation, SCALAR.replace('or i32', operation+' i32'), True))
    cases.extend([
        ('scalar_unknown_source', SCALAR.replace('!3 = !{!5, !10}', '!3 = !{!5}'), False),
        ('scalar_wrong_extent', SCALAR.replace('!5 = !DIBasicType(name: "int", size: 32',
                                             '!5 = !DIBasicType(name: "int", size: 64'), False),
        ('scalar_mmio', SCALAR.replace('baseType: !5, size: 64)',
                                      'baseType: !5, size: 64, annotations: !15)')+
         '\n!15 = !{!16}\n!16 = !{!"btf_type_tag", !"__iomem"}\n', False),
        ('scalar_escape', SCALAR.replace('  %initial =',
                                        '  %escaped = ptrtoint ptr %object to i64\n  %initial ='), False),
    ])
    # A one-word debug layout is not an ordinary-memory contract when any
    # source layer retains a qualifier. Refuse these before erasing retries.
    annotations = '\n!15 = !{!16}\n!16 = !{!"btf_type_tag", !"__iomem"}\n'
    for name, needle in [
        ('atomic_variable_tag', 'line: 1, type: !10)'),
        ('atomic_pointer_tag', 'baseType: !9, size: 64)'),
        ('atomic_alias_tag', 'baseType: !6)'),
        ('atomic_record_tag', 'size: 32, elements: !7)'),
        ('atomic_field_tag', 'baseType: !5, size: 32)'),
    ]:
        assert needle in SOURCE
        cases.append((name, SOURCE.replace(needle, needle[:-1]+', annotations: !15)')+annotations, False))
    for qualifier in ('percpu', 'rcu'):
        cases.append(('atomic_'+qualifier, SOURCE.replace('baseType: !9, size: 64)',
            'baseType: !9, size: 64, annotations: !15)')+
            annotations.replace('__iomem', qualifier), False))
    for name, source, needle in [
        ('atomic_debug_space', SOURCE, 'baseType: !9, size: 64)'),
        ('scalar_debug_space', SCALAR, 'baseType: !5, size: 64)'),
    ]:
        cases.append((name, source.replace(needle, needle[:-1]+', dwarfAddressSpace: 3)'), False))
    # One ordinary debug alias must not hide another qualified view of the
    # same pointer, regardless of the order of their debug instructions.
    ordinary = '  call void @llvm.dbg.value(metadata ptr %p, metadata !12, metadata !DIExpression()), !dbg !13\n'
    qualified = ordinary.replace('metadata !12', 'metadata !17')
    extra = annotations + '\n!17 = !DILocalVariable(name: "other", scope: !4, file: !1, line: 1, type: !18)\n!18 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !9, size: 64, annotations: !15)\n'
    for order, views in [('before', qualified+ordinary), ('after', ordinary+qualified)]:
        cases.append(('atomic_conflicting_'+order, SOURCE.replace(ordinary, views)+extra, False))
    mutations = {
        'retry_load': ('  %new =', '  %extra = load volatile i32, ptr %p\n  %new ='),
        'retry_store': ('  %new =', '  store volatile i32 9, ptr %p\n  %new ='),
        'retry_call': ('  %new =', '  call void @effect(ptr %p)\n  %new ='),
        'retry_fence': ('  %new =', '  fence seq_cst\n  %new ='),
        'retry_asm': ('  %new =', '  call void asm sideeffect "nop", "~{memory}"()\n  %new ='),
        'different_mask': ('or i32 %old, 35', 'or i32 %old, 36'),
        'different_update': ('or i32 %old, 35', 'xor i32 %old, 35'),
        'different_pointer': ('%next = cmpxchg volatile ptr %p', '%next = cmpxchg volatile ptr %object'),
        'weak': ('cmpxchg volatile', 'cmpxchg weak volatile'),
        'ordering': ('seq_cst seq_cst', 'acq_rel acquire'),
        'scope': ('seq_cst seq_cst', 'syncscope("singlethread") seq_cst seq_cst'),
        'alignment': ('align 4', 'align 2'),
        'nonvolatile': ('cmpxchg volatile', 'cmpxchg'),
        'atomic_load': ('load volatile i32, ptr %p, align 4', 'load atomic volatile i32, ptr %p seq_cst, align 4'),
        'raw_scalar': ('type { i64, %struct.atomic_t }', 'type { i64, i32 }'),
        'unknown_source': ('name: "atomic_t"', 'name: "device_word"'),
        'unknown_layout': ('size: 32, elements: !7', 'size: 64, elements: !7'),
        'unsigned_counter': ('encoding: DW_ATE_signed', 'encoding: DW_ATE_unsigned'),
        'after_attempt_effect': ('  %success =', '  call void @effect(ptr %p)\n  %success ='),
        'success_escapes': ('  ret i32 %result', '  %escaped = zext i1 %success to i32\n  ret i32 %escaped'),
        'wrong_exit_word': ('[%old, %retry]', '[%new, %retry]'),
        'no_source_origin': ('metadata ptr %p, metadata !12', 'metadata ptr %object, metadata !12'),
    }
    for name, (before, after) in mutations.items():
        assert before in SOURCE, name
        cases.append((name, SOURCE.replace(before, after), False))
    rows = []
    with tempfile.TemporaryDirectory(prefix='atomic-retry-') as directory:
        work = Path(directory)
        for name, source, expected in cases:
            path, before, after = work/'input.ll', work/'before.bc', work/'after.bc'
            path.write_text(source)
            subprocess.run(['opt-18', '-passes=verify', path, '-o', before], check=True, capture_output=True)
            result = subprocess.run(['opt-18', '-load-pass-plugin='+str(args.plugin.resolve()),
                                     '-passes=ebpfos-memory-loops,verify', before, '-o', after],
                                    check=True, capture_output=True, text=True)
            changed = 'ATOMIC_RETRY_UPDATES ' in result.stderr
            assert changed == expected, (name, result.stderr)
            ir = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
            if changed:
                operation = 'and' if name.endswith('_and') else 'xor' if name.endswith('_xor') else 'or'
                assert 'cmpxchg ' not in ir and 'atomicrmw volatile '+operation+' ' in ir, name
                assert 'ret i32 %source.atomic.'+operation+'.old' in ir, name
                assert 'load volatile i32' in ir and ir.count('asm sideeffect "", "~{memory}"') == 2, name
                again = work/'again.bc'
                subprocess.run(['opt-18', '-load-pass-plugin='+str(args.plugin.resolve()),
                                '-passes=ebpfos-memory-loops,verify', after, '-o', again],
                               check=True, capture_output=True)
                subprocess.run(['llvm-diff-18', after, again], check=True, capture_output=True)
            else:
                subprocess.run(['llvm-diff-18', before, after], check=True, capture_output=True)
            rows.append(dict(case=name, transformed=changed, passed=True))
            print(name+' PASS', flush=True)
    if args.data:
        args.data.write_text(json.dumps(rows, indent=2)+'\n')
    print(f'{len(rows)} atomic retry controls PASS')


if __name__ == '__main__':
    main()
