"""How the compiled bodies reach their data, for the functions the ratio covers.

The earlier emitter materialized symbolic addresses in a register before a
load. AOT ELF relocations can instead retain RIP-relative addressing at the
final image location. This measures the retained bodies, scans adjacent
address/load opportunities and exercises source address-model export through
the shared kernel JIT. Static differences are not workload speedups.

usage: addressing.py NATIVE AOT [--out DIR]
       addressing.py --objects TREE/units [--out DIR]
       addressing.py --model-controls TREE --out DIR
"""
import argparse
import collections
import csv
import json
import re
import subprocess
import struct
import sys
import os
import gzip
import tempfile
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[5]))
from tools.aot.elf import ELF
from tools import toolchain

READ = ('__x64_sys_pread64', 'ksys_pread64', 'vfs_read', 'rw_verify_area',
        'shmem_file_read_iter')
FORK = ('copy_process', 'dup_task_struct', 'copy_mm', 'copy_files', 'copy_fs',
        'copy_sighand', 'copy_namespaces', 'copy_creds', 'copy_thread',
        'sched_fork', 'cgroup_can_fork', 'pidfd_prepare', 'alloc_pid', 'copy_signal')


def symbols(path):
    rows = subprocess.check_output(['llvm-nm-18', '--defined-only', '-S', str(path)],
                                   text=True)
    found = {}
    for row in rows.splitlines():
        parts = row.split()
        if len(parts) == 4 and parts[2] in 'tTwW' and int(parts[1], 16):
            found.setdefault(parts[3], (int(parts[0], 16), int(parts[1], 16)))
    return found


def counts(path, functions):
    """Per function: total instructions, movabs, and RIP-relative operands."""
    table = symbols(path)
    total = collections.Counter()
    spans = [(name, *table[name]) for name in functions if name in table]
    if not spans:
        return total
    for name, start, size in spans:
        text = subprocess.check_output(
            ['llvm-objdump-18', '-d', '--no-show-raw-insn',
             '--start-address=' + hex(start), '--stop-address=' + hex(start + size),
             str(path)], text=True, errors='replace')
        rows = pushes = pops = divisions = multiplications = 0
        absolute = 0
        relative = 0
        for line in text.splitlines():
            head, colon, body = line.partition(':')
            if not colon or not re.fullmatch(r'[0-9a-f]{1,16}', head.strip()):
                continue
            rows += 1
            absolute += body.count('movabs')
            relative += body.count('(%rip)')
            words = body.split()
            if words:
                pushes += words[0].startswith('push')
                pops += words[0].startswith('pop')
                divisions += words[0].startswith(('div', 'idiv'))
                multiplications += words[0].startswith(('mul', 'imul'))
        total[name] = dict(instructions=rows, movabs=absolute, rip_relative=relative,
                           bytes=size, pushes=pushes, pops=pops,
                           divisions=divisions, multiplications=multiplications)
    return total


def branch_targets(insns):
    """Read structural targets without treating computed jumps as fallthrough.

    JCOND's offset also carries ordinary-call, store and KOperation recovery
    labels. NativeSequence goto payloads remain outside this object-level
    decoder; report that uncertainty instead of inventing a second parser.
    """
    targets, pseudo_targets = set(), set()
    indirect, native_sequences, index = 0, 0, 0
    while index < len(insns):
        op, regs, off, imm = insns[index]
        if op & 7 in (5, 6):
            operation = op & 0xf0
            if operation == 0 and op & 8:
                indirect += 1
            elif operation not in (0x80, 0x90):
                target = index+1+(imm if op == 0x06 else off)
                targets.add(target)
                if operation == 0xe0:
                    pseudo_targets.add(target)
            elif operation == 0x80 and regs >> 4 == 5:
                native_sequences += 1  # BPF_PSEUDO_NATIVE_SEQ in uapi/linux/bpf.h
        index += 2 if op == 0x18 else 1
    return targets, pseudo_targets, indirect, native_sequences


def address_folds(path):
    """Static candidates, not emitted folds: preserve other entries and relocations."""
    image = ELF(path, machine=247)
    relocations = {}
    for index, section in enumerate(image.sections):
        if section.header[1] not in (4, 9):
            continue
        for offset, info, *_ in image.relocation_entries(index):
            relocations.setdefault(section.header[7], {}).setdefault(offset, []).append(info)
    rows = []
    for _, name, section, start, size in image.functions():
        code = image.sections[section].data[start:start+size]
        insns = list(struct.iter_unpack('<BBhi', code))
        entries, pseudo_entries, indirect, native_sequences = branch_targets(insns)
        counts = collections.Counter()
        index = 0
        while index + 2 < len(insns):
            op, regs, off, imm = insns[index]
            if op != 0x18:
                index += 1
                continue
            load, operands, displacement, _ = insns[index+2]
            register = regs & 15
            if (load & 7 == 1 and load & 0xe0 in (0x60, 0x80)
                    and operands >> 4 == register and operands & 15 != register):
                counts['distinct_register_load_pairs'] += 1
                if index+2 in entries:
                    counts['distinct_load_is_branch_target'] += 1
                elif bool(regs >> 4) or start+8*index in relocations.get(section, ()):
                    counts['distinct_symbolic_pairs'] += 1
                    counts['distinct_with_indirect_entry_uncertainty'] += bool(indirect)
                    counts['distinct_with_native_sequence_calls'] += bool(native_sequences)
            # Keep the distinct-register return class separate: the current
            # emitter only folds loads that overwrite their address register.
            terminal = (load & 7 == 1 and load & 0xe0 in (0x60, 0x80)
                        and operands >> 4 == register and operands & 15 == 0
                        and register != 0 and index+3 < len(insns)
                        and insns[index+3][0] == 0x95)
            if terminal:
                counts['terminal_return_load_pairs'] += 1
                if index+2 in entries:
                    counts['terminal_load_is_branch_target'] += 1
                elif bool(regs >> 4) or start+8*index in relocations.get(section, ()):
                    counts['terminal_symbolic_candidates'] += 1
                    counts['terminal_with_indirect_entry_uncertainty'] += bool(indirect)
                    counts['terminal_with_native_sequence_calls'] += bool(native_sequences)
            if (load & 7 == 1 and load & 0xe0 in (0x60, 0x80)
                    and operands & 15 == register and operands >> 4 == register):
                counts['overwrite_load_pairs'] += 1
                if index+2 in entries:
                    counts['load_is_branch_target'] += 1
                    counts['load_is_pseudo_jump_or_recovery_target'] += index+2 in pseudo_entries
                else:
                    # Symbolic values need a link relocation; a zero placeholder
                    # is not evidence that their address fits a displacement.
                    symbolic = bool(regs >> 4) or start+8*index in relocations.get(section, ())
                    if symbolic:
                        counts['symbolic_candidates'] += 1
                        counts['symbolic_with_indirect_entry_uncertainty'] += bool(indirect)
                        counts['symbolic_with_native_sequence_calls'] += bool(native_sequences)
                        width = {0: 32, 8: 16, 16: 8, 24: 64}[load & 0x18]
                        kind = 'signed' if load & 0xe0 == 0x80 else 'unsigned'
                        counts[f'symbolic_{kind}_{width}'] += 1
                        counts['symbolic_nonzero_load_offset'] += displacement != 0
                        records = relocations.get(section, {}).get(start+8*index, ())
                        counts['symbolic_with_relocation'] += bool(records)
                        counts['symbolic_pseudo_without_relocation'] += not bool(records)
                        if records:
                            targets = [image.symbols[info >> 32] for info in records]
                            counts['symbolic_weak_binding'] += any(t[1] >> 4 == 2 for t in targets)
                            counts['symbolic_undefined_target'] += any(t[3] == 0 for t in targets)
                            counts['symbolic_nonzero_visibility'] += any(t[2] & 3 for t in targets)
                            for form in {info & 0xffffffff for info in records}:
                                counts[f'symbolic_relocation_type_{form}'] += 1
                    else:
                        value = ((insns[index+1][3] & 0xffffffff) << 32) | (imm & 0xffffffff)
                        value = (value + displacement) & ((1 << 64)-1)
                        signed = value if value < 1 << 63 else value - (1 << 64)
                        counts['literal_disp32_candidates' if -(1 << 31) <= signed < 1 << 31
                               else 'literal_out_of_range'] += 1
            index += 2
        if counts:
            rows.append(dict(function=name, **counts))
    return dict(object=str(path), functions=rows)


def folding_report(root):
    paths = sorted(root.glob('*/program.o'))
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        objects = list(pool.map(address_folds, paths))
    total = collections.Counter()
    for obj in objects:
        for row in obj['functions']:
            total.update({key: value for key, value in row.items() if key != 'function'})
    return dict(objects_scanned=len(paths), totals=dict(total),
                objects=[obj for obj in objects if obj['functions']],
                limits='Adjacent same-register loads, all distinct-register loads and the terminal r0/EXIT subset are reported separately; the current emitter implements only the first. Distinct-register pairs have no address-liveness proof and are not counted as foldable candidates. Direct/JMP32 and JCOND recovery targets are excluded. Computed jumps and NativeSequence calls are overlapping uncertainty classes; NativeSequence payload targets, symbol strength, final relocation/range and emitted instruction handling still need the existing JIT metadata. No code is changed, and no speedup or equivalence is measured.')


def model_controls(tree, out, *, load_controls=False, llvm_options=()):
    """Export source address models through the shared real-kernel AOT path."""
    from tools.aot.export import export_units, csv_rows
    from tools.aot.frames import frames
    out.mkdir(parents=True, exist_ok=True)
    variants = [('small', False), ('kernel', False), ('pic', True), ('literal', False)]
    load_types = {'u8': 'unsigned char', 'u16': 'unsigned short',
                  'u32': 'unsigned int', 'u64': 'unsigned long',
                  's8': 'signed char', 's16': 'short', 's32': 'int'}
    if load_controls:
        variants += [(model+'_'+kind+suffix, model == 'pic')
                     for model in ('kernel', 'pic') for kind in load_types
                     for suffix in ('', '_overwrite')]
    retarget, packager = (toolchain.path(name) for name in ('inlineasm-retarget', 'census-unit'))

    def load_kind(name):
        return name.removesuffix('_overwrite').rsplit('_', 1)[-1]

    def build(spec):
        model, pic = spec
        address_model, _, kind = model.removesuffix('_overwrite').partition('_')
        name = 'address_model_'+model
        source, native, lowered, packaged, obj = [out/(model+suffix)
            for suffix in ('.c', '.native.bc', '.bpf.bc', '.packaged.bc', '.o')]
        source.write_text('extern void schedule(void);\n'
            'unsigned long '+name+'(void) { return '+
            (f'*(volatile {load_types[kind]} *)((char *)&schedule + 8)' if kind else
             '0x123456789abcdef0UL' if model == 'literal' else '(unsigned long)&schedule')+'; }\n')
        commands = [
            ['clang-18', '-target', 'x86_64-linux-gnu', '-O2', '-g',
             '-fPIC' if pic else '-fno-pic',
             '-mcmodel='+('kernel' if address_model == 'kernel' else 'small'),
             '-emit-llvm', '-c', str(source), '-o', str(native)],
            [str(retarget), str(native), str(lowered)],
            [str(packager), str(lowered), name, str(packaged)],
            [str(tree/'compiler/bpf-codegen'), '--source-invariants',
             '-stack-size-section', *('--llvm-option='+option for option in llvm_options),
             str(packaged), '-o', str(obj)]]
        (out/(model+'.build.json')).write_text(json.dumps(commands, indent=2)+'\n')
        with (out/(model+'.build.log')).open('w') as log:
            for command in commands:
                subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
        if kind:
            image = ELF(obj, machine=247)
            _, _, section, start, size = next(row for row in image.functions() if row[1] == name)
            insns = list(struct.iter_unpack('<BBhi', image.sections[section].data[start:start+size]))
            assert len(insns) == 4 and insns[0][0] == 0x18 and insns[3][0] == 0x95, insns
            address, target = insns[0][1] & 15, insns[2][1] & 15
            assert insns[2][0] & 7 == 1 and insns[2][1] >> 4 == address, insns
            (out/(model+'.source-registers.json')).write_text(json.dumps(dict(
                source_address_register=address, source_result_register=target,
                compiler_overwrite=address==target, explicit_overwrite=model.endswith('_overwrite'),
                llvm_options=list(llvm_options)), indent=2)+'\n')
        if model.endswith('_overwrite'):
            # A controlled register-coalescing fixture exercises the JIT's
            # in-place shape. Keep the compiler's distinct-register version
            # as a separate fallback control; this is not an LLVM result.
            data = bytearray(obj.read_bytes())
            image = ELF(bytes(data), machine=247)
            function = next(row for row in image.functions() if row[1] == name)
            _, _, section, start, size = function
            offset = image.sections[section].header[4]+start
            before = bytes(data[offset:offset+size])
            insns = list(struct.iter_unpack('<BBhi', before))
            assert len(insns) == 4 and insns[0][0] == 0x18 and insns[3][0] == 0x95, insns
            address, target = insns[0][1] & 15, insns[2][1] & 15
            assert insns[2][0] & 7 == 1 and insns[2][1] >> 4 == address and target == 0, insns
            data[offset+1] = (data[offset+1] & 0xf0) | target
            data[offset+17] = target | (target << 4)
            (out/(model+'.register-coalescing.json')).write_text(json.dumps(dict(
                input='compiler output; four-instruction leaf', old_address_register=address,
                result_register=target, before=before.hex(),
                after=bytes(data[offset:offset+size]).hex()), indent=2)+'\n')
            obj.write_bytes(data)
        frame = out/(model+'.frames.tsv')
        frame.write_text(''.join(f'{fn}\t{size}\n' for fn,size in frames(obj).items()))
        return model, name, obj, frame, commands
    with ThreadPoolExecutor(max_workers=len(variants)) as workers:
        prepared = list(workers.map(build, variants))
    (out/'build.json').write_text(json.dumps([cmd for *_,cmds in prepared for cmd in cmds], indent=2)+'\n')
    plan = out/'image.tsv'
    plan.write_text(''.join(f'{obj.name}\t{name}\t{name}\tauto\t{frame.name}\n'
                           for _,name,obj,frame,_ in prepared))
    files = {'image.tsv':plan}
    for _,_,obj,frame,_ in prepared:
        files.update({obj.name:obj, frame.name:frame})
    from experiments.perf.attribution.run import record_inputs
    record_inputs(tree, out, ','.join(map(str, sorted(os.sched_getaffinity(0)))),
                  extra=[Path(__file__), plan, *files.values()])
    options = SimpleNamespace(run=out/'raw', reload_plan=None,
        driver=tree/'inputs/exporter/image_export', kernel_image=tree/'inputs/native.bzImage',
        verify_only=False, private_prototypes=False, load_jobs=4, memory_mib=2048,
        cpus=4, timeout_seconds=180)
    options.run.mkdir()
    export_units(files, options)
    raw = options.run/'run'
    loads = list(csv_rows(raw/'objects/loads.csv.gz'))
    bodies = list(csv_rows(raw/'objects/objects.csv.gz'))
    report = dict(export_rc=int(gzip.decompress((raw/'export.rc.gz').read_bytes())),
                  loads=loads, bodies=bodies, relocations=[], text_bytes={}, literal_retained=False)
    names = {f'entry-{i}':name for i,(_,name,*_) in enumerate(prepared)}
    exported = []
    load_instructions = {}
    for row in bodies:
        if int(row['error']) or not row['file']:
            continue
        blob = gzip.decompress((raw/'objects'/(row['file']+'.gz')).read_bytes())
        image = ELF(blob)
        if load_controls:
            path = out/(row['program']+'-exported.o')
            path.write_bytes(blob)
            exported.append(path)
            if load_kind(names[row['program']]) in load_types:
                listing = subprocess.check_output(['llvm-objdump-18', '-dr', str(path)], text=True)
                (out/(row['program']+'-exported.txt')).write_text(listing)
                load_instructions[names[row['program']]] = [line.strip() for line in listing.splitlines()
                                                          if '(%rip)' in line]
        report['text_bytes'][names[row['program']]] = sum(len(section.data)
            for section in image.sections if section.header[2] & 4)
        if names[row['program']] == 'address_model_literal':
            report['literal_retained'] = any(struct.pack('<Q', 0x123456789abcdef0) in section.data
                for section in image.sections if section.header[2] & 4)
        for index,section in enumerate(image.sections):
            if section.header[1] != 4:
                continue
            for offset,info,addend in image.relocation_entries(index):
                symbol = image.symbol_name(image.symbols[info >> 32])
                if symbol == 'schedule':
                    report['relocations'].append(dict(program=names[row['program']], label=row['program'],
                        offset=offset, type=info & 0xffffffff, addend=addend))
    (out/'receipt.json').write_text(json.dumps(report, indent=2)+'\n')
    expected = dict(address_model_small=1, address_model_kernel=2, address_model_pic=2)
    if load_controls:
        expected.update({name: 2 for _, name, *_ in prepared
                         if load_kind(name) in load_types})
    observed = {r['program']:r['type'] for r in report['relocations']}
    if report['export_rc'] or len(bodies) != len(variants) or observed != expected or not report['literal_retained'] or any(
            int(row['error']) for row in bodies):
        raise AssertionError('address model export differs; see '+str(out/'receipt.json'))
    if load_controls:
        report['load_instructions'] = load_instructions
        (out/'receipt.json').write_text(json.dumps(report, indent=2)+'\n')
        report['register_coalescing'] = 'compiler allocation retained separately; _overwrite explicitly coalesces its controlled fixture'
        report['source_registers'] = {name:json.loads((out/(model+'.source-registers.json')).read_text())
            for model,name,*_ in prepared if load_kind(name) in load_types}
        (out/'receipt.json').write_text(json.dumps(report, indent=2)+'\n')
        if len(load_instructions) != 28 or any(len(lines) != 1 or
                ('mov' if (report['source_registers'][name]['compiler_overwrite'] or
                           report['source_registers'][name]['explicit_overwrite']) else 'lea') not in lines[0]
                for name, lines in load_instructions.items()):
            raise AssertionError('symbol load shape differs; see '+str(out/'receipt.json'))
        # Link the real guest-exported bytes to a controlled symbol provider,
        # then execute them in KVM. This exercises widths, sign extension and
        # relocation addends, rather than substituting a host-side encoder.
        source = out/'execution.c'
        declarations = '\n'.join(f'extern unsigned long {name}(void);' for _, name, *_ in prepared)
        comparisons = []
        for model, name, *_ in prepared:
            kind = model.removesuffix('_overwrite').partition('_')[2]
            expected_value = (f'(unsigned long)*(volatile {load_types[kind]} *)(schedule+8)' if kind else
                              '0x123456789abcdef0UL' if model == 'literal' else '(unsigned long)schedule')
            comparisons.append(f'if ({name}() != ({expected_value})) return {len(comparisons)+1};')
        source.write_text('#include <stdio.h>\nunsigned char schedule[128];\n'+declarations+'''
asm(".text\\n.globl __x86_return_thunk\\n__x86_return_thunk: ret\\n");
int main(void) {
  for (unsigned n=0; n<256; n++) {
    for (unsigned i=0; i<sizeof(schedule); i++) schedule[i]=(n+i*37)&255;
'''+ '\n'.join(comparisons)+'''
  }
  puts("exported address and load execution matched");
  return 0;
}
''')
        binary = out/'execution'
        with (out/'execution-build.log').open('w') as log:
            subprocess.run(['clang-18', '-O2', '-static', '-no-pie', str(source),
                            *map(str, exported), '-o', str(binary)], check=True,
                           stdout=log, stderr=subprocess.STDOUT)
        from tools.kvm_guest import guest
        with tempfile.TemporaryDirectory(prefix='address-load-', dir='/var/tmp') as staging:
            guest(Path(staging), out/'execution-guest', tree/'inputs/native.bzImage',
                  {'execution': binary},
                  '/execution > /output/execution.txt 2>&1\necho $? > /output/execution.rc\n',
                  'run', cpus=4, memory_mib=2048, timeout_seconds=90, retire_staging=True)
        execution = out/'execution-guest/run'
        report['execution_rc'] = int(gzip.decompress((execution/'execution.rc.gz').read_bytes()))
        (out/'receipt.json').write_text(json.dumps(report, indent=2)+'\n')
        if report['execution_rc']:
            raise AssertionError('exported load execution differs; see '+str(execution))
    print(json.dumps(dict(address_models=observed, literal_exported=True,
        limits='Real KVM AOT export'+(' and execution; no workload speedup claim.' if load_controls else
               ' and relocations only; no execution or performance claim.'))))


def hint_body_controls(tree, physical_pairs, out, *, division_comparison=None):
    """Export real bodies changed by the existing allocation or division trial.

    Reuse the retained component load IR, the target-binding resolver, pool
    preparation and ordinary exporter. This is a focused JIT body comparison,
    with no new source extraction, image or full-function execution claim.
    """
    from tools.aot.bind_koperations import TargetBindings, relocate
    from tools.aot.constant_pools import pool
    from tools.aot.frames import frames
    from tools.aot.export import export_units, csv_rows
    from tools.aot.prepare import prepare as prepare_export
    from runtime.link.image import prepare as prepare_image
    pairs = json.loads(physical_pairs.read_text()) if not division_comparison else []
    by_function = collections.defaultdict(collections.Counter)
    for row in pairs:
        if row['same_register']:
            by_function[row['function']][row['variant']] += 1
    variants = {row['variant'] for row in pairs}
    enabled, disabled = (('source-abi','symbolic-hints-off') if 'symbolic-hints-off' in variants
                         else ('symbolic-hints','source-abi'))
    selected = {name for name, row in by_function.items() if row[enabled] > row[disabled]}
    option, switch = '--bpf-symbolic-load-hints', 'hints'
    if division_comparison:
        with division_comparison.open() as stream:
            compared = list(csv.DictReader(stream))
        paired = {(r['function'], r['variant']):r for r in compared}
        selected = {name for name,variant in paired if variant=='source-abi' and
                    any(paired[(name,'source-abi')][key] != paired[(name,'cheap-division-control')][key]
                        for key in ('emitted_slots','emitted_divisions','emitted_modulos'))}
        option, switch = '--bpf-expand-constant-div32', 'enabled'
    entries = [entry for entry in json.loads((tree/'inputs/prepared/entries.json').read_text())
               if entry['target'] in selected]
    out.mkdir(parents=True, exist_ok=True)
    resolver = TargetBindings(tree/'inputs/native.vmlinux')

    def build(item):
        original, hint = item
        folder = out/Path(original['object']).parent.name/('on' if hint else 'off')
        folder.mkdir(parents=True, exist_ok=True)
        ir = Path(original['object']).parent/'load.bc'
        bindings = resolver(ir, original['program'], folder/'target-bindings')
        bound, obj, constants = (folder/name for name in ('bound.o', 'program.o', 'constants.o'))
        relocate(original['object'], bound, bindings, codegen=tree/'compiler/bpf-codegen',
                 ir=ir, pool_namespace=folder.parent.name, source_invariants=True,
                 codegen_options=('--type-btf='+str(tree/'inputs/native.vmlinux'),
                    '--llvm-option='+option+'='+str(hint).lower()))
        present = pool(bound, obj, constants)
        record = dict(original, object=str(obj), **({'constant_pool':str(constants)} if present else {}))
        if not present:
            record.pop('constant_pool', None)
        return record, dict(function=original['target'], **{switch:hint}, option=option,
                            ir=str(ir), object=str(obj))
    tasks = [(entry, hint) for entry in entries for hint in (False, True)]
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as workers:
        built = list(workers.map(build, tasks))
    (out/'source-comparisons.json').write_text(json.dumps([row for _,row in built], indent=2)+'\n')
    def export_arm(hint):
        group = [(entry,row) for entry,row in built if row[switch] == hint]
        folder = out/('on' if hint else 'off')
        folder.mkdir(exist_ok=True)
        (folder/'entries.json').write_text(json.dumps([entry for entry,_ in group], indent=2)+'\n')
        prepare_image([entry for entry,_ in group], folder, frame_reader=frames)
        prepare_export(folder, folder/'export')
        files = {name:Path(path) for name,path in json.loads((folder/'export/files.json').read_text()).items()}
        options = SimpleNamespace(run=folder/'raw', reload_plan=None,
            driver=tree/'inputs/exporter/image_export', kernel_image=tree/'inputs/native.bzImage',
            verify_only=False, private_prototypes=False, load_jobs=4, memory_mib=4096,
            cpus=4, timeout_seconds=180)
        options.run.mkdir(exist_ok=True)
        export_units(files, options)
        raw = options.run/'run'
        loads = [dict(row,**{switch:hint}) for row in csv_rows(raw/'objects/loads.csv.gz')]
        bodies = list(csv_rows(raw/'objects/objects.csv.gz'))
        rows = []
        for record in bodies:
            if record['index'] != '0' or int(record['error']) or not record['file']:
                continue
            index = int(record['program'].removeprefix('entry-'))
            source = group[index][1]
            obj = folder/(record['program']+'-jit.o')
            obj.write_bytes(gzip.decompress((raw/'objects'/(record['file']+'.gz')).read_bytes()))
            metrics = counts(obj, [source['function']])
            rows.append(dict(function=source['function'], **{switch:hint},
                **metrics[source['function']], exported_object=str(obj)))
        return dict(**{switch:hint},export_rc=int(gzip.decompress((raw/'export.rc.gz').read_bytes())),
                    loads=loads,bodies=rows)
    # A transaction plan has unique targets. Independent load-only versions
    # use two parallel guests of the same base, each retaining its own plan.
    with ThreadPoolExecutor(max_workers=2) as workers:
        arms = list(workers.map(export_arm, (False,True)))
    report = dict(selected=sorted(selected), source_comparisons=[row for _,row in built],
        arms=arms,
        option=option,
        limits='Same retained real component IR, one backend-option comparison. Parallel KVM load/JIT exports on the one Native base, no invocation of these full bodies, whole-image rebuild or workload speedup. Selection is diagnostic evidence, not an optimization/admission name list.')
    (out/'receipt.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))
    if any(arm['export_rc'] or len(arm['bodies']) != len(entries) for arm in arms):
        raise AssertionError('real body export incomplete; see '+str(out/'receipt.json'))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('native', type=Path, nargs='?')
    parser.add_argument('aot', type=Path, nargs='?')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--objects', type=Path, help='scan retained unit program.o files for address-load folds')
    parser.add_argument('--hint-body-controls', type=Path, metavar='TREE', help='export actual bodies with gained overwrite pairs')
    parser.add_argument('--hint-pairs', type=Path, help='existing symbolic-load-physical.json comparison')
    parser.add_argument('--division-comparison', type=Path, help='existing pressure.csv division-policy comparison')
    parser.add_argument('--model-controls', type=Path, metavar='TREE', help='real-kernel export of source address models')
    parser.add_argument('--llvm-option', action='append', default=[], help='forward one upstream backend option to every control')
    parser.add_argument('--load-controls', action='store_true', help='also export and execute all scalar symbol-load widths')
    args = parser.parse_args()
    if args.hint_body_controls:
        if not (args.hint_pairs or args.division_comparison) or not args.out:
            parser.error('--hint-body-controls requires --hint-pairs or --division-comparison, and --out')
        hint_body_controls(args.hint_body_controls, args.hint_pairs, args.out,
                           division_comparison=args.division_comparison)
        return
    if args.model_controls:
        if not args.out:
            parser.error('--model-controls requires --out')
        model_controls(args.model_controls, args.out, load_controls=args.load_controls,
                       llvm_options=args.llvm_option)
        return
    if args.objects:
        result = folding_report(args.objects)
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out/'address-folding.json').write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps({key:value for key,value in result.items() if key != 'objects'}))
        return
    if not args.native or not args.aot:
        parser.error('native and aot images are required without --objects')
    result = {}
    for label, functions in (('read', READ), ('fork', FORK)):
        native = counts(args.native, functions)
        aot = counts(args.aot, functions)
        rows = {}
        for name in sorted(set(native) | set(aot)):
            n, a = native.get(name), aot.get(name)
            rows[name] = dict(native=n, aot=a)
        result[label] = dict(
            functions=rows,
            total=dict(
                native_instructions=sum(r['instructions'] for r in native.values()),
                aot_instructions=sum(r['instructions'] for r in aot.values()),
                native_movabs=sum(r['movabs'] for r in native.values()),
                aot_movabs=sum(r['movabs'] for r in aot.values()),
                native_rip=sum(r['rip_relative'] for r in native.values()),
                aot_rip=sum(r['rip_relative'] for r in aot.values()),
            ))
    result['images'] = {}
    for label, path in (('native', args.native), ('aot', args.aot)):
        size = subprocess.check_output(['size', '-A', str(path)], text=True)
        for line in size.splitlines():
            fields = line.split()
            if len(fields) > 1 and fields[0] == '.text':
                result['images'][label] = dict(text_bytes=int(fields[1], 16)
                                               if fields[1].startswith('0x')
                                               else int(fields[1]))
    print(json.dumps(result, indent=2))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'addressing.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
