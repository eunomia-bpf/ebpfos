#!/usr/bin/env python3
"""Scoped LLVM controls; host execution is diagnostic, not kernel evidence."""
import argparse
import ctypes
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(plugin, work):
    work.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(argv, name):
        argv = [str(x) for x in argv]
        result = subprocess.run(argv, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        (work / (name + '.log')).write_text(result.stdout)
        commands.append({'argv': argv, 'rc': result.returncode})
        (work / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()

    prefix = '''target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
target triple = "bpf"
@a = internal global [10 x i64] zeroinitializer
@b = internal global [10 x i64] zeroinitializer
@short = internal global [9 x i64] zeroinitializer
@callbacks = internal global [10 x { ptr }] zeroinitializer
@weak = weak global [10 x i64] zeroinitializer
@external = external global [10 x i64]
@percpu = internal global [10 x i64] zeroinitializer, section ".data..percpu"
@tls = internal thread_local global [10 x i64] zeroinitializer
@floats = internal global [10 x double] zeroinitializer
@large = internal global [10 x { i64, i64 }] zeroinitializer
@integer_rows = internal global [17 x { i16, i16, i32 }] zeroinitializer
@float_rows = internal global [17 x { i32, float }] zeroinitializer
@atomic_rows = internal global [10 x i64] zeroinitializer
@records = internal global [17 x { i64, i32, i8, ptr }] zeroinitializer
@tagged_fields = internal global [17 x { ptr addrspace(1) }] zeroinitializer
@nested = internal global [17 x { i32, [2 x i64] }] zeroinitializer
@dense_prefix = internal global { [7 x i32], [7 x i32] } zeroinitializer
@padded_prefix = internal global { [7 x i32], i64 } zeroinitializer
@bitmap_rows = internal global [7 x { [512 x i64] }] zeroinitializer
@sink = internal global ptr null
declare i64 @observe(ptr)
declare void @may_not_return()
'''
    narrow = '%index = sext i32 %i to i64\n'
    gep = '%p = getelementptr [10 x i64], ptr @a, i64 0, i64 %index\n'
    load = '%value = load volatile i64, ptr %p\nret i64 %value'
    cases = {
        'signed_narrow': ('i64', 'i32 %i', narrow + gep + load, 1),
        'inbounds_wide': ('i64', 'i64 %index', gep.replace('getelementptr ', 'getelementptr inbounds ') + load, 1),
        'selected': ('i64', 'i32 %i, i1 %which', narrow + gep +
                     '%q = getelementptr [10 x i64], ptr @b, i64 0, i64 %index\n'
                     '%cell = select i1 %which, ptr %p, ptr %q\n'
                     '%value = load volatile i64, ptr %cell\n'
                     'store volatile i64 %value, ptr %cell\nret i64 %value', 2),
        'joined': ('i64', 'i32 %i, i1 %which', narrow + gep +
                   'br i1 %which, label %left, label %right\nleft:\n'
                   'br label %join\nright:\n'
                   '%q = getelementptr [10 x i64], ptr @b, i64 0, i64 %index\n'
                   'br label %join\njoin:\n'
                   '%cell = phi ptr [ %p, %left ], [ %q, %right ]\n'
                   '%value = load i64, ptr %cell\nret i64 %value', 2),
        'scalar_union': ('void', 'i32 %i, ptr %callback', narrow +
                         '%p = getelementptr [10 x { ptr }], ptr @callbacks, i64 0, i64 %index\n'
                         'store ptr %callback, ptr %p\nret void', 1),
        'record_field': ('i32', 'i32 %i', narrow +
                         '%p = getelementptr [17 x { i64, i32, i8, ptr }], ptr @records, i64 0, i64 %index, i32 1\n'
                         '%value = load volatile i32, ptr %p\nret i32 %value', 1),
        'record_first': ('i64', 'i32 %i', narrow +
                         '%p = getelementptr [17 x { i64, i32, i8, ptr }], ptr @records, i64 0, i64 %index, i32 0\n'
                         '%value = load i64, ptr %p\nret i64 %value', 1),
        'nested_field': ('i64', 'i32 %i', narrow +
                         '%p = getelementptr [17 x { i32, [2 x i64] }], ptr @nested, i64 0, i64 %index, i32 1, i64 1\n'
                         '%value = load i64, ptr %p\nret i64 %value', 1),
        # Scaling a wide non-inbounds index can wrap into a valid cell.
        'wrapping_wide': ('i64', 'i64 %index', gep + load, 0),
        'already_bounded': ('i64', 'i64 %i', '%index = and i64 %i, 7\n' + gep + load, 0),
        'returned': ('ptr', 'i32 %i', narrow + gep + 'ret ptr %p', 0),
        'compared': ('i1', 'i32 %i', narrow + gep +
                     '%value = load i64, ptr %p\n%equal = icmp eq ptr %p, @a\nret i1 %equal', 0),
        'stored_pointer': ('void', 'i32 %i', narrow + gep +
                           'store ptr %p, ptr @sink\nret void', 0),
        'forwarded': ('i64', 'i32 %i', narrow + gep +
                      '%previous = getelementptr i64, ptr %p, i64 -1\n'
                      '%value = load i64, ptr %previous\nret i64 %value', 0),
        'partial': ('i32', 'i32 %i', narrow + gep +
                    '%value = load i32, ptr %p\nret i32 %value', 0),
        'weak_extent': ('i64', 'i32 %i', narrow + gep.replace('@a', '@weak') + load, 0),
        'external_extent': ('i64', 'i32 %i', narrow + gep.replace('@a', '@external') + load, 0),
        'percpu_case': ('i64', 'i32 %i', narrow + gep.replace('@a', '@percpu') + load, 0),
        'tls_case': ('i64', 'i32 %i', narrow + gep.replace('@a', '@tls') + load, 0),
        'atomic': ('i64', 'i32 %i', narrow + gep +
                   '%value = load atomic i64, ptr %p monotonic, align 8\nret i64 %value', 0),
        'float_cell': ('double', 'i32 %i', narrow +
                       '%p = getelementptr [10 x double], ptr @floats, i64 0, i64 %index\n'
                       '%value = load double, ptr %p\nret double %value', 0),
        'large_record': ('i64', 'i32 %i', narrow +
                         '%p = getelementptr [10 x { i64, i64 }], ptr @large, i64 0, i64 %index\n' + load, 1),
        'whole_array_step': ('i64', 'i32 %i', narrow +
                             gep.replace('i64 0,', 'i64 1,') + load, 0),
    }
    base_choice = '%base = select i1 %which, ptr @a, ptr @b\n'
    chosen_gep = gep.replace('ptr @a', 'ptr %base')
    cases['selected_allocation'] = ('i64', 'i32 %i, i1 %which', narrow + base_choice + chosen_gep + load, 1)
    cases['joined_allocation'] = ('i64', 'i32 %i, i1 %which', narrow +
        'br i1 %which, label %left, label %right\nleft:\nbr label %join\nright:\nbr label %join\njoin:\n'
        '%base = phi ptr [ @a, %left ], [ @b, %right ]\n' + chosen_gep + load, 1)
    cases['selected_allocation_store'] = ('i64', 'i32 %i, i1 %which, i64 %bits', narrow +
        base_choice + chosen_gep + 'store volatile i64 %bits, ptr %p\n' + load, 1)
    for name, replacement in (('unequal_allocation', '@short'), ('weak_allocation', '@weak'),
                              ('external_allocation', '@external'), ('percpu_allocation', '@percpu'),
                              ('tls_allocation', '@tls'), ('null_allocation', 'null')):
        cases[name] = ('i64', 'i32 %i, i1 %which', narrow +
            base_choice.replace('@b', replacement) + chosen_gep + load, 0)
    cases['unknown_allocation'] = ('i64', 'i32 %i, i1 %which, ptr %unknown', narrow +
        base_choice.replace('@b', '%unknown') + chosen_gep + load, 0)
    cases['selected_allocation_escape'] = ('ptr', 'i32 %i, i1 %which', narrow +
        base_choice + chosen_gep + 'ret ptr %p', 0)
    row = '%p = getelementptr { i16, i16, i32 }, ptr @integer_rows, i64 %index\n'
    field = '%q = getelementptr i8, ptr %p, i64 4\n%value = load volatile i32, ptr %q\nret i32 %value'
    cases['row_field'] = ('i32', 'i32 %i', narrow + row + field, 1)
    cases['row_array_form'] = ('i32', 'i32 %i', narrow + row.replace(
        'getelementptr { i16, i16, i32 }', 'getelementptr [17 x { i16, i16, i32 }]').replace(
            'i64 %index', 'i64 0, i64 %index') + field, 1)
    cases['row_nested_offset'] = ('i32', 'i32 %i', narrow + row +
        '%half = getelementptr i8, ptr %p, i64 2\n' + field.replace('ptr %p, i64 4', 'ptr %half, i64 2'), 1)
    cases['row_store'] = ('i64', 'i32 %i, i64 %bits', narrow + row +
        '%q = getelementptr i8, ptr %p, i64 2\n%short = trunc i64 %bits to i16\n'
        'store volatile i16 %short, ptr %q\n%value = load i64, ptr %p\nret i64 %value', 1)
    combined = '%p = getelementptr [17 x { i16, i16, i32 }], ptr @integer_rows, i64 0, i64 %index, i32 1\n'
    cases['combined_store'] = ('i16', 'i32 %i, i64 %bits', narrow + combined +
        '%short = trunc i64 %bits to i16\nstore volatile i16 %short, ptr %p\n'
        '%value = load volatile i16, ptr %p\nret i16 %value', 1)
    cases['combined_first_store'] = ('i16', 'i32 %i, i64 %bits', narrow +
        combined.replace('i32 1\n', 'i32 0\n') +
        '%short = trunc i64 %bits to i16\nstore i16 %short, ptr %p\n'
        '%value = load i16, ptr %p\nret i16 %value', 1)
    cases['combined_nested_store'] = ('i64', 'i32 %i, i64 %bits', narrow +
        '%p = getelementptr [17 x { i32, [2 x i64] }], ptr @nested, i64 0, i64 %index, i32 1, i64 1\n'
        'store volatile i64 %bits, ptr %p\n%value = load volatile i64, ptr %p\nret i64 %value', 1)
    cases['combined_wrapping'] = ('i16', 'i64 %index', combined +
        '%value = load i16, ptr %p\nret i16 %value', 0)
    cases['combined_crossing'] = ('i64', 'i32 %i', narrow + combined +
        '%value = load i64, ptr %p, align 1\nret i64 %value', 0)
    cases['combined_one_past'] = ('i64', 'i32 %i', narrow +
        '%p = getelementptr [17 x { i32, [2 x i64] }], ptr @nested, i64 0, i64 %index, i32 1, i64 2\n'
        '%value = load i64, ptr %p\nret i64 %value', 0)
    cases['combined_escape'] = ('ptr', 'i32 %i', narrow + combined + 'ret ptr %p', 0)
    cases['combined_vector_store'] = ('void', 'i32 %i', narrow + combined +
        'store <2 x i16> zeroinitializer, ptr %p, align 1\nret void', 0)
    atomic = '%old = atomicrmw volatile or ptr %p, i64 %bits seq_cst, align 8\nret i64 %old'
    cases['row_rmw'] = ('i64', 'i32 %i, i64 %bits', narrow +
        '%p = getelementptr i64, ptr @atomic_rows, i64 %index\n' + atomic, 1)
    cases['array_rmw'] = ('i64', 'i32 %i, i64 %bits', narrow + gep.replace('@a', '@atomic_rows') + atomic, 1)
    for name, args, body in (
        ('row_crossing', 'i32 %i', narrow + row + field.replace('i64 4', 'i64 6')),
        ('row_negative_field', 'i32 %i', narrow + row + field.replace('i64 4', 'i64 -4')),
        ('row_one_past', 'i32 %i', narrow + row + field.replace('i64 4', 'i64 8')),
        ('row_variable_field', 'i32 %i, i64 %offset', narrow + row + field.replace('i64 4', 'i64 %offset')),
        ('row_wrapping', 'i64 %index', row + field),
        ('row_pointer_payload', 'i32 %i', narrow +
            '%p = getelementptr { i64, i32, i8, ptr }, ptr @records, i64 %index\n' + field.replace('i64 4', 'i64 8')),
        ('row_float_payload', 'i32 %i', narrow + row.replace('{ i16, i16, i32 }', '{ i32, float }').replace('@integer_rows', '@float_rows') + field),
        ('row_atomic', 'i32 %i', narrow + row + field.replace('load volatile i32, ptr %q', 'load atomic i32, ptr %q monotonic, align 4')),
        ('row_escape', 'i32 %i', narrow + row + 'store ptr %p, ptr @sink\n' + field),
    ):
        cases[name] = ('i32', args, body, 0)
    for name, target in (('row_rmw_percpu', '@percpu'), ('row_rmw_weak', '@weak'), ('row_rmw_external', '@external')):
        cases[name] = ('i64', 'i32 %i, i64 %bits', narrow +
            '%p = getelementptr i64, ptr ' + target + ', i64 %index\n' + atomic, 0)
    field_gep = '%p = getelementptr [17 x { i64, i32, i8, ptr }], ptr @records, i64 0, i64 %index, i32 1\n'
    for name, result, args, body in (
        ('record_partial', 'i16', 'i32 %i', narrow + field_gep + '%value = load i16, ptr %p\nret i16 %value'),
        ('record_store', 'void', 'i32 %i', narrow + field_gep + 'store i32 7, ptr %p\nret void'),
        ('record_escape', 'ptr', 'i32 %i', narrow + field_gep + 'ret ptr %p'),
        ('record_pointer', 'ptr', 'i32 %i', narrow + field_gep.replace('i32 1\n', 'i32 3\n') + '%value = load ptr, ptr %p\nret ptr %value'),
        ('record_atomic', 'i32', 'i32 %i', narrow + field_gep + '%value = load atomic i32, ptr %p monotonic, align 4\nret i32 %value'),
        ('record_wrapping', 'i32', 'i64 %index', field_gep + '%value = load i32, ptr %p\nret i32 %value'),
        ('nested_dynamic', 'i64', 'i32 %i, i64 %j', narrow + '%p = getelementptr [17 x { i32, [2 x i64] }], ptr @nested, i64 0, i64 %index, i32 1, i64 %j\n%value = load i64, ptr %p\nret i64 %value'),
    ):
        cases[name] = (result, args, body, int(name in ('record_store', 'record_pointer')))
    pointer_field = field_gep.replace('i32 1\n', 'i32 3\n')
    cases['record_code_update'] = ('i64', 'i32 %i, ptr %bits', narrow + pointer_field +
        '%old = load volatile ptr, ptr %p\nstore volatile ptr %bits, ptr %p\n'
        '%value = ptrtoint ptr %old to i64\nret i64 %value', 1)
    cases['record_word_update'] = ('i64', 'i32 %i, i64 %bits', narrow + pointer_field +
        '%old = load volatile i64, ptr %p\nstore volatile i64 %bits, ptr %p\nret i64 %old', 1)
    cases['record_pointer_partial'] = ('i32', 'i32 %i', narrow + pointer_field +
        '%value = load i32, ptr %p\nret i32 %value', 0)
    cases['record_pointer_escape'] = ('ptr', 'i32 %i', narrow + pointer_field + 'ret ptr %p', 0)
    cases['record_pointer_atomic'] = ('ptr', 'i32 %i', narrow + pointer_field +
        '%value = load atomic ptr, ptr %p monotonic, align 8\nret ptr %value', 0)
    cases['record_pointer_wrapping'] = ('ptr', 'i64 %index', pointer_field +
        '%value = load ptr, ptr %p\nret ptr %value', 0)
    cases['record_pointer_address_space'] = ('ptr addrspace(1)', 'i32 %i', narrow +
        '%p = getelementptr [17 x { ptr addrspace(1) }], ptr @tagged_fields, i64 0, i64 %index, i32 0\n'
        '%value = load ptr addrspace(1), ptr %p\nret ptr addrspace(1) %value', 0)
    loop = '''%end = sext i32 %count to i64
%enter = icmp sgt i32 %count, 0
br i1 %enter, label %preheader, label %done
preheader:
br label %loop
loop:
%index = phi i64 [0, %preheader], [%next, %loop]
%sum = phi i64 [0, %preheader], [%total, %loop]
ADDRESS
READ
%total = add i64 %sum, %value
%next = add nuw nsw i64 %index, 1
%finished = icmp eq i64 %next, %end
br i1 %finished, label %done, label %loop
done:
%result = phi i64 [0, %0], [%total, %loop]
ret i64 %result
'''
    cases['loop_cell'] = ('i64', 'i32 %count', loop.replace('ADDRESS', gep.strip()).replace(
        'READ', '%value = load volatile i64, ptr %p'), 1)
    cases['loop_record'] = ('i64', 'i32 %count', loop.replace('ADDRESS', field_gep.strip()).replace(
        'READ', '%word = load volatile i32, ptr %p\n%value = zext i32 %word to i64'), 1)
    cases['loop_guarded_direct'] = ('i64', 'i32 %count', cases['loop_cell'][2].replace(
        'label %preheader', 'label %loop').replace('preheader:\nbr label %loop\n', '').replace(
            '[0, %preheader]', '[0, %0]'), 1)
    # A narrow trip count does not bound an independently supplied address
    # index. Its full-width scale can still wrap into a valid allocation.
    cases['loop_wrapping'] = ('i64', 'i32 %count, i64 %base', loop.replace(
        'ADDRESS', '%address = add i64 %base, %index\n' + gep.replace(
            'i64 %index', 'i64 %address').strip()).replace(
                'READ', '%value = load volatile i64, ptr %p'), 0)
    cases['loop_implicit_exit'] = ('i64', 'i32 %count', loop.replace(
        'ADDRESS', 'call void @may_not_return()\n' + gep.strip()).replace(
            'READ', '%value = load volatile i64, ptr %p'), 1)
    early_loop = loop.replace('[%next, %loop]', '[%next, %access]').replace(
        '[%total, %loop]', '[%total, %access]').replace(
            'ADDRESS', '%stop = icmp eq i64 %index, 10\n'
            'br i1 %stop, label %done, label %access\naccess:\n' + gep.strip()).replace(
                'READ', '%value = load volatile i64, ptr %p').replace(
                    '[%total, %access]\nret', '[%total, %access], [%sum, %loop]\nret')
    cases['loop_exit_before_read'] = ('i64', 'i32 %count', early_loop, 1)
    search = '''%end = sext i32 %count to i64
br label %loop
loop:
%index = phi i64 [0, %0], [%next, %latch]
ADDRESS
%value = load volatile i64, ptr %p
%matched = icmp eq i64 %value, %needle
br i1 %matched, label %found, label %latch
latch:
%next = add nuw nsw i64 %index, 1
%finished = icmp eq i64 %next, %end
br i1 %finished, label %done, label %loop
found:
ret i64 %index
done:
ret i64 -1
'''.replace('ADDRESS', gep.replace('getelementptr ', 'getelementptr inbounds ').strip())
    cases['loop_zero_count'] = ('i64', 'i32 %count, i64 %needle', search, 1)
    cases['loop_reversed_ne'] = ('i64', 'i32 %count, i64 %needle', search.replace(
        'icmp eq i64 %next, %end', 'icmp ne i64 %end, %next').replace(
            'br i1 %finished, label %done, label %loop',
            'br i1 %finished, label %loop, label %done'), 1)
    cases['loop_unsigned_zero'] = ('i64', 'i32 %count, i64 %needle', search.replace(
        'icmp eq i64 %next, %end', 'icmp uge i64 %next, %end'), 1)
    cases['selected_scalar_view'] = ('i64', 'i32 %i, i1 %which', narrow + base_choice +
        chosen_gep.replace('getelementptr [10 x i64]', 'getelementptr i64').replace('i64 0, i64 %index', 'i64 %index') + load, 1)
    cases['joined_scalar_view'] = ('i64', 'i32 %i, i1 %which', cases['joined_allocation'][2].replace(
        'getelementptr [10 x i64]', 'getelementptr i64').replace('i64 0, i64 %index', 'i64 %index'), 1)
    cases['selected_scalar_store'] = ('i64', 'i32 %i, i1 %which, i64 %bits', cases['selected_allocation_store'][2].replace(
        'getelementptr [10 x i64]', 'getelementptr i64').replace('i64 0, i64 %index', 'i64 %index'), 1)
    cases['selected_allocation_wrapping'] = ('i64', 'i64 %index, i1 %which', base_choice + chosen_gep + load, 0)
    cases['cyclic_allocation'] = ('i64', 'i32 %i, i1 %which', narrow +
        'br label %loop\nloop:\n%base = phi ptr [ @a, %0 ], [ %base, %loop ]\n' +
        chosen_gep + '%value = load i64, ptr %p\nbr i1 %which, label %loop, label %done\ndone:\nret i64 %value', 0)
    prefix_read = '%index = zext i32 %i to i64\n%p = getelementptr [7 x i32], ptr @dense_prefix, i64 0, i64 %index\n%value = load volatile i32, ptr %p\nret i32 %value'
    cases['dense_prefix_read'] = ('i32', 'i32 %i', prefix_read, 1)
    cases['padded_prefix_read'] = ('i32', 'i32 %i', prefix_read.replace('@dense_prefix', '@padded_prefix'), 0)
    cases['prefix_wrapping'] = ('i32', 'i64 %index', prefix_read.replace('%index = zext i32 %i to i64\n', ''), 0)
    cases['prefix_escape'] = ('ptr', 'i32 %i', prefix_read.split('%value')[0] + 'ret ptr %p', 0)
    bitmap = '''%index = zext i32 %i to i64
%valid = icmp ult i32 %bit, 32768
br i1 %valid, label %access, label %done
access:
%row = getelementptr [7 x { [512 x i64] }], ptr @bitmap_rows, i64 0, i64 %index
%wide = zext i32 %bit to i64
%word = ashr i64 %wide, 6
%p = getelementptr i64, ptr %row, i64 %word
%value = load volatile i64, ptr %p
%observed = call i64 @observe(ptr %row)
ret i64 %value
done:
ret i64 0
'''
    cases['guarded_bitmap_call'] = ('i64', 'i32 %i, i32 %bit', bitmap, 1)
    cases['guarded_bitmap_leaf'] = ('i64', 'i32 %i, i32 %bit', bitmap.replace('%observed = call i64 @observe(ptr %row)\n', ''), 1)
    cases['bitmap_call_before_read'] = ('i64', 'i32 %i, i32 %bit', bitmap.replace('%value = load volatile i64, ptr %p\n%observed = call i64 @observe(ptr %row)', '%observed = call i64 @observe(ptr %row)\n%value = load volatile i64, ptr %p'), 0)
    cases['bitmap_cross_row'] = ('i64', 'i32 %i, i32 %bit', bitmap.replace('32768', '32832'), 0)
    cases['bitmap_no_guard'] = ('i64', 'i32 %i, i32 %bit', bitmap.replace('br i1 %valid, label %access, label %done', 'br label %access'), 0)
    cases['bitmap_shift_negative'] = ('i64', 'i32 %i, i32 %bit', bitmap.replace('%wide = zext', '%wide = sext'), 0)
    cases['bitmap_call_only'] = ('i64', 'i32 %i, i32 %bit', bitmap.replace('%value = load volatile i64, ptr %p\n', '').replace('ret i64 %value','ret i64 %observed'), 0)
    cases['bitmap_call_partial_path'] = ('i64', 'i32 %i, i32 %bit', bitmap.replace('%value = load volatile i64, ptr %p\n', 'br i1 %valid, label %read, label %call\nread:\n%value = load volatile i64, ptr %p\nbr label %call\ncall:\n').replace('ret i64 %value', 'ret i64 %observed'), 0)
    cases['bitmap_narrow_index'] = ('i64', 'i32 %i, i32 %bit', bitmap.replace('%word = ashr i64 %wide, 6', '%word = lshr i32 %bit, 6').replace('i64 %word', 'i32 %word'), 1)
    cases['bitmap_narrow_negative'] = ('i64', 'i32 %i, i8 %small', '%index = zext i32 %i to i64\n%row = getelementptr [7 x { [512 x i64] }], ptr @bitmap_rows, i64 0, i64 %index\n%p = getelementptr i64, ptr %row, i8 %small\n%value = load volatile i64, ptr %p\nret i64 %value', 0)
    prefix = prefix.replace('@dense_prefix = internal global { [7 x i32], [7 x i32] } zeroinitializer',
        '@dense_prefix = internal global { [7 x i32], [7 x i32] } { [7 x i32] [' +
        ', '.join('i32 ' + str(101 + i * 31) for i in range(7)) + '], [7 x i32] [' +
        ', '.join('i32 ' + str(101 + i * 31) for i in range(7, 14)) + '] }')
    bitmap_values = ', '.join('{ [512 x i64] } { [512 x i64] [' +
        ', '.join('i64 ' + str(17 + r * 1009 + c * 37) for c in range(512)) + '] }'
        for r in range(7))
    prefix = prefix.replace('@bitmap_rows = internal global [7 x { [512 x i64] }] zeroinitializer',
        '@bitmap_rows = internal global [7 x { [512 x i64] }] [' + bitmap_values + ']')
    cells = ', '.join('i64 ' + str(101 + i * 37) for i in range(10))
    prefix = prefix.replace('@a = internal global [10 x i64] zeroinitializer',
                            '@a = internal global [10 x i64] [' + cells + ']')
    integer_rows = ', '.join('{ i16, i16, i32 } { i16 ' + str(i * 11) + ', i16 ' +
        str(i * 23) + ', i32 ' + str(i * 109) + ' }' for i in range(17))
    prefix = prefix.replace('@integer_rows = internal global [17 x { i16, i16, i32 }] zeroinitializer',
                            '@integer_rows = internal global [17 x { i16, i16, i32 }] [' + integer_rows + ']')
    records = ', '.join('{ i64, i32, i8, ptr } { i64 ' + str(i * 7001) +
                        ', i32 ' + str(9001 + i * 237) + ', i8 ' + str(i * 13) +
                        ', ptr null }' for i in range(17))
    prefix = prefix.replace('@records = internal global [17 x { i64, i32, i8, ptr }] zeroinitializer',
                            '@records = internal global [17 x { i64, i32, i8, ptr }] [' + records + ']')
    nested = ', '.join('{ i32, [2 x i64] } { i32 ' + str(i) +
                       ', [2 x i64] [i64 ' + str(i * 103) + ', i64 ' + str(i * 709 + 17) + '] }'
                       for i in range(17))
    prefix = prefix.replace('@nested = internal global [17 x { i32, [2 x i64] }] zeroinitializer',
                            '@nested = internal global [17 x { i32, [2 x i64] }] [' + nested + ']')
    source = prefix + '\n'.join('define ' + result + ' @' + name + '(' + args +
                                ') {\n' + body + '\n}\n'
                                for name, (result, args, body, _) in cases.items())
    (work / 'controls.ll').write_text(source)
    passes = '-passes=function(ebpfos-constant-pointer-offsets),verify'
    command(['opt-18', '-load-pass-plugin=' + str(plugin), passes, '-S',
             work / 'controls.ll', '-o', work / 'lowered.ll'], 'lower')
    lowered = (work / 'lowered.ll').read_text()
    for name, (_, _, _, expected) in cases.items():
        body = lowered.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
        actual = len(re.findall(r'= urem ', body))
        assert actual == expected, (name, actual, expected)
        clamps = len(re.findall(r'call i64 @llvm.umin.i64', body))
        assert clamps == int(name in ('loop_cell', 'loop_record', 'loop_guarded_direct', 'loop_zero_count',
                                      'loop_reversed_ne', 'loop_unsigned_zero')), (name, clamps)
    command(['opt-18', '-load-pass-plugin=' + str(plugin), passes, '-S',
             work / 'lowered.ll', '-o', work / 'repeated.ll'], 'repeat')
    normalize = lambda text: '\n'.join(line for line in text.splitlines()
                                      if not line.startswith('; ModuleID'))
    assert normalize(lowered) == normalize((work / 'repeated.ll').read_text())
    (work / 'native.ll').write_text(source.replace('target triple = "bpf"',
                                                  'target triple = "x86_64-pc-linux-gnu"'))
    command(['opt-18', '-load-pass-plugin=' + str(plugin), passes, '-S',
             work / 'native.ll', '-o', work / 'native-after.ll'], 'native-pass')
    assert 'array.access.index' not in (work / 'native-after.ll').read_text()
    libraries = []
    for variant, path in [('before', work / 'controls.ll'), ('after', work / 'lowered.ll')]:
        # Also observe address identity in the modular-pointer control.
        text = path.read_text().replace('declare i64 @observe(ptr)', '').replace('target triple = "bpf"',
                                       'target triple = "x86_64-pc-linux-gnu"')
        # Supply the diagnostic library's unresolved declaration after the
        # pass; the exclusion check above still uses an external allocation.
        text = text.replace('@external = external global [10 x i64]',
                            '@external = internal global [10 x i64] zeroinitializer')
        text = text.replace('declare void @may_not_return()',
                            'define i64 @observe(ptr %p) { ret i64 0 }\ndefine void @may_not_return() { ret void }')
        text += '''\ndefine i1 @wrap_returns_cell_one() {
  %p = getelementptr [10 x i64], ptr @a, i64 0, i64 2305843009213693953
  %q = getelementptr [10 x i64], ptr @a, i64 0, i64 1
  %same = icmp eq ptr %p, %q
  ret i1 %same
}
'''
        ir = work / (variant + '.ll')
        ir.write_text(text)
        command(['clang-18', '-shared', '-fPIC', '-O2', ir, '-o',
                 work / (variant + '.so')], variant + '-host')
        library = ctypes.CDLL(str((work / (variant + '.so')).resolve()))
        library.wrap_returns_cell_one.restype = ctypes.c_bool
        assert library.wrap_returns_cell_one()
        libraries.append(library)
    pairs = 0
    for library in libraries:
        library.dense_prefix_read.argtypes = [ctypes.c_uint32]
        library.dense_prefix_read.restype = ctypes.c_uint32
    for index in range(14):
        before, after = (library.dense_prefix_read(index) for library in libraries)
        assert before == after == 101 + index * 31, (index, before, after)
        pairs += 1
    for library in libraries:
        library.bitmap_narrow_negative.argtypes = [ctypes.c_uint32, ctypes.c_int8]
        library.bitmap_narrow_negative.restype = ctypes.c_uint64
    for row in range(1, 7):
        for small in (-128, -1, 0, 127):
            before, after = (library.bitmap_narrow_negative(row, small) for library in libraries)
            cell = row * 512 + small
            expected = 17 + (cell // 512) * 1009 + (cell % 512) * 37
            assert before == after == expected, (row, small, before, after)
            pairs += 1
    for name in ('guarded_bitmap_call', 'guarded_bitmap_leaf', 'bitmap_narrow_index'):
        for library in libraries:
            getattr(library, name).argtypes = [ctypes.c_uint32, ctypes.c_uint32]
            getattr(library, name).restype = ctypes.c_uint64
        for row in range(7):
            for bit in (0, 1, 63, 64, 127, 128, 16383, 32704, 32767, 32768, 0xffffffff):
                before, after = (getattr(library, name)(row, bit) for library in libraries)
                expected = 17 + row * 1009 + (bit >> 6) * 37 if bit < 32768 else 0
                assert before == after == expected, (name, row, bit, before, after)
                pairs += 1
    for name in ('row_field', 'row_array_form', 'row_nested_offset', 'row_store'):
        for library in libraries:
            function = getattr(library, name)
            function.restype = ctypes.c_uint64 if name == 'row_store' else ctypes.c_uint32
            function.argtypes = [ctypes.c_int32] + ([ctypes.c_uint64] if name == 'row_store' else [])
        for index in range(17):
            for bits in (0, 0xffff, 0x12345678abcdef01) if name == 'row_store' else (None,):
                args = [index] if bits is None else [index, bits]
                before, after = (getattr(library, name)(*args) for library in libraries)
                expected = index * 109 if bits is None else index * 11 | ((bits & 0xffff) << 16) | (index * 109 << 32)
                assert before == after == expected, (name, args, before, after, expected)
                pairs += 1
    for name in ('row_rmw', 'array_rmw'):
        for library in libraries:
            getattr(library, name).restype = ctypes.c_uint64
            getattr(library, name).argtypes = [ctypes.c_int32, ctypes.c_uint64]
        for index in range(10):
            for bits in (0, 0x8000000000000000, 0x12345678):
                before, after = (getattr(library, name)(index, bits) for library in libraries)
                assert before == after, (name, index, bits, before, after)
                pairs += 1
    for library in libraries:
        library.row_wrapping.restype = ctypes.c_uint32
        library.row_wrapping.argtypes = [ctypes.c_int64]
    for base in (1 << 61, 1 << 62, -(1 << 61)):
        for index in range(17):
            before, after = (library.row_wrapping(base + index) for library in libraries)
            assert before == after == index * 109, (base, index, before, after)
            pairs += 1
    for name in ('signed_narrow', 'inbounds_wide', 'wrapping_wide', 'selected', 'joined',
                 'record_field', 'record_first', 'nested_field'):
        for library in libraries:
            function = getattr(library, name)
            function.restype = ctypes.c_uint64
            function.argtypes = [ctypes.c_int64 if name in ('inbounds_wide', 'wrapping_wide')
                                 else ctypes.c_int32]
            if name in ('selected', 'joined'):
                function.argtypes.append(ctypes.c_bool)
        indices = [offset + i for offset in (0, 1 << 61, 1 << 62, -(1 << 61))
                   for i in range(10)] if name == 'wrapping_wide' else range(
                       17 if name in ('record_field', 'record_first', 'nested_field') else 10)
        for index in indices:
            for which in (False, True) if name in ('selected', 'joined') else (None,):
                args = [index] if which is None else [index, which]
                before, after = (getattr(library, name)(*args) for library in libraries)
                assert before == after, (name, args, before, after)
                if name == 'wrapping_wide':
                    assert before == 101 + (index % (1 << 61)) * 37
                if name in ('record_field', 'record_first', 'nested_field'):
                    expected = {'record_field': 9001 + index * 237,
                                'record_first': index * 7001,
                                'nested_field': index * 709 + 17}[name]
                    assert before == expected, (name, index, before, expected)
                pairs += 1
    for name, count in (('loop_cell', 10), ('loop_record', 17), ('loop_guarded_direct', 10), ('loop_wrapping', 10)):
        for library in libraries:
            function = getattr(library, name)
            function.restype = ctypes.c_uint64
            function.argtypes = [ctypes.c_int32] + ([ctypes.c_int64] if name == 'loop_wrapping' else [])
        for n in range(count + 1):
            for base in (0, 1 << 61, -(1 << 61)) if name == 'loop_wrapping' else (None,):
                args = [n] if base is None else [n, base]
                before, after = (getattr(library, name)(*args) for library in libraries)
                expected = sum(9001 + i * 237 if name == 'loop_record' else
                               101 + i * 37 for i in range(n))
                assert before == after == expected, (name, args, before, after, expected)
                pairs += 1
    for library in libraries:
        library.loop_exit_before_read.argtypes = [ctypes.c_int32]
        library.loop_exit_before_read.restype = ctypes.c_uint64
    for count in (0, 1, 5, 10, 11, 100, 0x7fffffff):
        before, after = (library.loop_exit_before_read(count) for library in libraries)
        assert before == after == sum(101 + i * 37 for i in range(min(count, 10)))
        pairs += 1
    for name in ('loop_zero_count', 'loop_reversed_ne', 'loop_unsigned_zero'):
        for library in libraries:
            function = getattr(library, name)
            function.argtypes = [ctypes.c_int32, ctypes.c_uint64]
            function.restype = ctypes.c_uint64
        for count in (0, 1, 5, 10, 11, 100, 0x7fffffff):
            for index in range(10):
                before, after = (getattr(library, name)(count, 101 + index * 37)
                                 for library in libraries)
                found = index < count or (count <= 0 and (name != 'loop_unsigned_zero' or index == 0))
                expected = index if found else (1 << 64) - 1
                assert before == after == expected, (name, count, index, before, after)
                pairs += 1
    for name in ('combined_store', 'combined_first_store', 'combined_nested_store'):
        for library in libraries:
            function = getattr(library, name)
            function.restype = ctypes.c_uint64 if name == 'combined_nested_store' else ctypes.c_uint16
            function.argtypes = [ctypes.c_int32, ctypes.c_uint64]
        for index in range(17):
            for bits in (0, 1, 0xffff, 0x12345678abcdef01, (1 << 64) - 1):
                expected = bits if name == 'combined_nested_store' else bits & 0xffff
                assert [getattr(library, name)(index, bits) for library in libraries] == [expected, expected]
                pairs += 1
    for name in ('selected_allocation', 'joined_allocation', 'selected_allocation_store',
                 'selected_scalar_view', 'joined_scalar_view', 'selected_scalar_store'):
        for library in libraries:
            function = getattr(library, name)
            function.argtypes = [ctypes.c_int32, ctypes.c_bool] + ([ctypes.c_uint64] if name.endswith('store') else [])
            function.restype = ctypes.c_uint64
        for index in range(10):
            for which in (False, True):
                for bits in (0, 0x8000000000000001, 0xffffffffffffffff) if name.endswith('store') else (None,):
                    args = [index, which] + ([bits] if bits is not None else [])
                    before, after = (getattr(library, name)(*args) for library in libraries)
                    assert before == after, (name, args, before, after)
                    if bits is not None: assert before == bits
                    pairs += 1
    for name in ('record_code_update', 'record_word_update'):
        for library in libraries:
            function = getattr(library, name)
            function.argtypes = [ctypes.c_int32, ctypes.c_void_p if name == 'record_code_update' else ctypes.c_uint64]
            function.restype = ctypes.c_uint64
        for index in range(17):
            for bits in (0, 1, 0x8000000000000001, 0xffffffffffffffff):
                before, after = (getattr(library, name)(index, bits) for library in libraries)
                assert before == after, (name, index, bits, before, after)
                assert [library.record_first(index) for library in libraries] == [index * 7001] * len(libraries)
                assert [library.record_field(index) for library in libraries] == [9001 + index * 237] * len(libraries)
                pairs += 1
    summary = {'positive_functions': sum(case[3] > 0 for case in cases.values()),
               'bounded_geps': sum(case[3] for case in cases.values()),
               'bounded_loop_counts': 6,
               'implicit_and_early_exit_counts_unchanged': True,
               'excluded_functions': sum(case[3] == 0 for case in cases.values()),
               'idempotent': True, 'native_no_change': True,
               'wrapping_pointer_identity_controls': len(libraries),
               'host_pairs': pairs, 'host_differences': 0}
    (work / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plugin', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        work = args.out or Path(temporary)
        plugin = args.plugin
        if plugin is None:
            plugin = Path(temporary) / 'offsets.so'
            flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                             '--libs', 'core', 'passes', 'analysis',
                                             '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC',
                            HERE / 'constant_pointer_offsets.cpp', *flags,
                            '-std=c++17', '-O2', '-o', plugin], check=True)
        run(plugin.resolve(), work)


if __name__ == '__main__':
    main()
