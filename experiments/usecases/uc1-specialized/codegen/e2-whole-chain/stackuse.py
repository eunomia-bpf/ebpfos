"""Stack traffic and frame size of a body: the cost of giving up frame pointers.

The compiled bodies keep a frame pointer and spill live values to fixed stack
slots, so a hot body pays extra stores, extra loads and a larger frame. This
measures that directly per function: frame adjustment, stores to and loads
from the frame, and instructions whose operand is an rbp- or rsp-relative
slot.

usage: stackuse.py NATIVE AOT [FUNCTION...] [--out DIR]
       stackuse.py NATIVE AOT --pressure-cohort COHORT.json --out DIR
       stackuse.py --units TREE/units --entries ENTRIES --codegen CODEGEN --out DIR

Image inspection also retains calls and unconditional jumps outside each
symbol's extent. These are static instructions, not execution counts or an
inlining proof. Outgoing jumps include return thunks; tracing calls may be
patched at boot. Review the recorded targets before interpreting a difference.
"""
import argparse
import collections
import csv
import os
from concurrent.futures import ThreadPoolExecutor
import json
import re
import subprocess
import struct
import sys
import time
from pathlib import Path

def reachable(entries, root='__x64_sys_pread64'):
    """The functions the compiled entry actually inlines, from its own record.

    A hand-written list is how this directory once measured `filemap_read` as
    part of a chain it is not in. The entry's source origins are the authority
    for membership, so derive from them.
    """
    record = json.loads(entries.read_text())
    origins = record[0]['scope_records'][root]['source_origins'][root]
    return tuple([root] + [item['name'] for item in origins['inlined']])


# READ is derived from the compiler's own reachability record when
# --entries is given; FORK has no such record and stays explicit.
READ_ENTRIES = None
READ = ()


def read_chain(entries):
    """Fill READ from a --entries path, if one was supplied."""
    global READ
    if entries:
        READ = reachable(Path(entries))


FORK = ('copy_process', 'dup_task_struct', 'copy_mm', 'copy_files', 'copy_fs',
        'copy_sighand', 'copy_namespaces', 'copy_creds', 'copy_thread',
        'sched_fork', 'cgroup_can_fork', 'pidfd_prepare', 'alloc_pid', 'copy_signal')
SLOT = re.compile(r'\((?:%r(?:bp|sp)|%[er]sp|%rbp)\)')
ADJUST = re.compile(r'(subq|addq)\s+\$0x[0-9a-f]+, %rsp')


def symbols(path):
    rows = subprocess.check_output(['llvm-nm-18', '--defined-only', '-S', str(path)],
                                   text=True)
    found = {}
    for row in rows.splitlines():
        parts = row.split()
        if len(parts) == 4 and parts[2] in 'tTwW' and int(parts[1], 16):
            found.setdefault(parts[3], (int(parts[0], 16), int(parts[1], 16)))
    return found


def scan(path, functions):
    table = symbols(path)
    def one(name):
        start, size = table[name]
        text = subprocess.check_output(
            ['llvm-objdump-18', '-d', '--no-show-raw-insn',
             '--start-address=' + hex(start), '--stop-address=' + hex(start + size),
             str(path)], text=True, errors='replace')
        rows, addresses = [], []
        for line in text.splitlines():
            head, colon, body = line.partition(':')
            if not colon or not re.fullmatch(r'[0-9a-f]{8,16}', head.strip()):
                continue
            rows.append(body.split('#')[0].strip())
            addresses.append(int(head.strip(), 16))
        frame = 0
        stores = loads = frame_pointer = 0
        pushes = pops = leaves = calls = returns = 0
        transfers = []
        for address, text_row in zip(addresses, rows):
            words = text_row.split()
            if not words:
                continue
            mnemonic = words[0]
            pushes += mnemonic.startswith('push')
            pops += mnemonic.startswith('pop')
            leaves += mnemonic.startswith('leave')
            calls += mnemonic.startswith('call')
            returns += mnemonic.startswith('ret')
            if mnemonic.startswith(('call', 'jmp')) and len(words) > 1:
                indirect = words[1].startswith('*')
                try:
                    target = None if indirect else int(words[1].rstrip(','), 0)
                except ValueError:
                    target = None
                if mnemonic.startswith('call') or indirect or target is None or not start <= target < start+size:
                    symbol = text_row.partition('<')[2].rpartition('>')[0] or None
                    transfers.append(dict(offset=address-start,
                        kind='call' if mnemonic.startswith('call') else 'jump_out',
                        indirect=indirect, target=target, symbol=symbol, instruction=text_row))
            if SLOT.search(text_row):
                if mnemonic.startswith('mov') and len(words) > 2:
                    # AT&T: source, destination. A slot as destination is a store.
                    if SLOT.search(words[-1]):
                        stores += 1
                    else:
                        loads += 1
                elif mnemonic.startswith(('push', 'pop')) is False and mnemonic.startswith('mov'):
                    loads += 1
            if mnemonic == 'pushq' and len(words) > 1 and words[1].rstrip(',') == '%rbp':
                frame_pointer = 1
            adjust = ADJUST.search(text_row)
            if adjust and mnemonic == 'subq':
                value = int(adjust.group(0).split('$')[1].split(',')[0], 16)
                frame = max(frame, value)
        return name, dict(instructions=len(rows), bytes=size, frame_bytes=frame,
                          frame_pointer=frame_pointer, frame_stores=stores,
                          frame_loads=loads, stack_pushes=pushes, stack_pops=pops,
                          stack_leaves=leaves,
                          tracked_stack_stores=stores+pushes,
                          tracked_stack_loads=loads+pops+leaves,
                          calls=calls, returns=returns, transfers=transfers)
    with ThreadPoolExecutor(max_workers=len(os.sched_getaffinity(0))) as pool:
        return dict(pool.map(one, (name for name in functions if name in table)))


def source_call_lines(cohort, out):
    """Retain LLVM's call/return spelling from the same matched definitions.

    llvm-extract selects the definition. The text projection is a diagnostic,
    not a parser, tail-call eligibility proof or production transformation.
    """
    def one(row):
        result = dict(function=row['function'], inputs={})
        for role, path in (('source', Path(row['source'])),
                           ('lowered', Path(row['unit'])/'type-names.bc')):
            bitcode = subprocess.check_output([
                'llvm-extract-18', '--func='+row['function'], str(path), '-o', '-'])
            text = subprocess.check_output(['llvm-dis-18', '-o', '-'], input=bitcode).decode()
            result['inputs'][role] = dict(path=str(path), lines=[
                line.strip() for line in text.splitlines()
                if (re.search(r'\bcall\b', line) and '@llvm.dbg.' not in line)
                or line.lstrip().startswith('ret ')])
        return result
    with ThreadPoolExecutor(max_workers=len(os.sched_getaffinity(0))) as pool:
        rows = list(pool.map(one, json.loads(cohort.read_text())))
    (out/'source-call-lines.json').write_text(json.dumps(rows, indent=2)+'\n')


def mir_body(text, function, phase):
    start = '# Machine code for function '+function+':'
    end = '# End machine code for function '+function+'.'
    for dump in text.split('# *** IR Dump '):
        header, _, rest = dump.partition('\n')
        if phase in header and start in rest and end in rest:
            return rest.partition(start)[2].partition(end)[0]
    return None


def allocation_input(body):
    """Strict machine-input control: keep operands, virtual IDs, CFG and memory."""
    if body is None:
        return None
    lines = body.splitlines()
    properties = [x.strip() for x in lines[0].split(',') if x.strip()!='TracksDebugUserValues']
    result = ['properties: '+', '.join(properties)]
    for line in lines[1:]:
        line = re.sub(r'^\s*\d+B\s*', '', line).strip()
        if not line or line.startswith('DBG_'):
            continue
        line = re.split(r',?\s+debug-location !', line, maxsplit=1)[0].strip()
        result.append(line)
    return result


def introduced_frame_traffic(before, after):
    """Count accesses to object IDs first seen between the two MIR dumps.

    Keep original locals separate from allocator-introduced objects. This
    records pass-boundary evidence, not dynamic traffic or a spill proof.
    """
    old = set(re.findall(r'^\s*fi#(-?\d+):', before, re.M))
    new = set(re.findall(r'^\s*fi#(-?\d+):', after, re.M)) - old
    stores = loads = 0
    for line in after.splitlines():
        store = re.search(r'\bST\w* [^\n]*, %stack\.(-?\d+)', line)
        load = re.search(r'= LD\w* %stack\.(-?\d+)', line)
        stores += bool(store and store[1] in new)
        loads += bool(load and load[1] in new)
    return dict(introduced_frame_objects=len(new), introduced_frame_stores=stores,
                introduced_frame_loads=loads)


def symbolic_load_lifetimes(folder, out):
    """Report symbolic-address def/use evidence before allocation, in parallel.

    A single ordinary load use suggests an allocation hint worth testing.
    This is not interference/liveness proof or permission for a JIT fold.
    Physical-register definitions and non-symbolic immediates stay outside
    this virtual-register diagnostic; the complete retained MIR stays raw.
    """
    with (folder/'pressure.csv').open() as stream:
        cohort = list(csv.DictReader(stream))

    def one(item):
        path = folder/(item['unit']+'-'+item['variant']+'.pre-ra.json')
        lines = json.loads(path.read_text()) or []
        definitions, uses, symbols = collections.Counter(), collections.defaultdict(list), []
        for index, line in enumerate(lines):
            left, separator, right = line.partition(' = ')
            for reg in re.findall(r'%(\d+)\b', left if separator else ''):
                definitions[reg] += 1
            for reg in re.findall(r'%(\d+)\b', right if separator else line):
                uses[reg].append(index)
            symbol = re.fullmatch(r'%(\d+):\w+ = LD_imm64 (@.*)', line)
            if symbol:
                symbols.append((symbol[1], symbol[2], index))
        rows = []
        for reg, symbol, definition in symbols:
            indices = uses[reg]
            use = lines[indices[0]] if len(indices)==1 else ''
            # Retain the memory annotation in evidence while matching the
            # instruction spelling, in both source and debug-stripped modes.
            instruction = use.split(' :: ', 1)[0]
            load = re.fullmatch(r'(?:undef )?%(\d+)(?:\.\w+)?(?::\w+)? = (LD[A-Z0-9]+) (?:killed )?%'+reg+r'(?::\w+)?, (-?\d+)(?:,.*)?', instruction)
            rows.append(dict(unit=item['unit'], function=item['function'], variant=item['variant'],
                address_vreg=reg, symbol=symbol, definition_index=definition,
                definitions=definitions[reg], uses=len(indices),
                single_definition_single_load=definitions[reg]==1 and bool(load),
                load_opcode=load[2] if load else '', load_result_vreg=load[1] if load else '',
                sole_use=use, input_mir=str(path)))
        dump = (folder/(item['unit']+'-'+item['variant']+'.mir')).read_text()
        physical = allocation_input(mir_body(dump, item['function'], 'After Virtual Register Rewriter')) or []
        pairs = []
        for index, line in enumerate(physical[:-1]):
            address = re.fullmatch(r'\$r(\d+) = LD_imm64 (@[^,]+)(?:,.*)?', line)
            if not address:
                continue
            load = re.fullmatch(r'\$[rw](\d+) = (LD[A-Z0-9]+) (?:killed )?\$r'+address[1]+r', (-?\d+)(?:\s+::.*|,.*)?', physical[index+1])
            if load:
                pairs.append(dict(unit=item['unit'], function=item['function'], variant=item['variant'],
                    symbol=address[2], address_register=address[1], result_register=load[1],
                    same_register=address[1]==load[1], load_opcode=load[2],
                    materialization=line, load=physical[index+1]))
        return rows, pairs

    with ThreadPoolExecutor(max_workers=len(os.sched_getaffinity(0))) as pool:
        groups = list(pool.map(one, cohort))
    rows = [row for virtual, _ in groups for row in virtual]
    pairs = [row for _, physical in groups for row in physical]
    out.mkdir(parents=True, exist_ok=True)
    (out/'symbolic-load-lifetimes.json').write_text(json.dumps(rows, indent=2)+'\n')
    (out/'symbolic-load-physical.json').write_text(json.dumps(pairs, indent=2)+'\n')
    summary = dict(input_folder=str(folder), definitions=len(cohort),
                   symbolic_virtual_definitions=len(rows),
                   single_definition_single_load=sum(row['single_definition_single_load'] for row in rows),
                   adjacent_physical_pairs={variant:dict(
                       pairs=sum(row['variant']==variant for row in pairs),
                       same_register=sum(row['variant']==variant and row['same_register'] for row in pairs),
                       distinct_register=sum(row['variant']==variant and not row['same_register'] for row in pairs))
                       for variant in sorted({row['variant'] for row in cohort})},
                   limits='Static retained MIR def/use spelling, not interference or CFG proof, allocator change, emitted fold or timing gain. No function selection or compiler admission changes.')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


def pressure_cohort(units, entries, codegen, out, allocator_variants=False, contract_btf=None,
                    scheduler_variants=False, cohort=None, symbolic_hints=False,
                    allocation_algorithms=False, division_variants=False):
    """Inspect actual allocation on the compiler-derived chain, using one backend.

    The control uses LLVM's debug stripping to retain the ordinary register
    reservation. It is an ABI/allocation control, not Native timing or a
    controlled old-compiler speedup. Object bytes stay in anonymous memory;
    compiler MIR, outcomes and per-definition metrics are retained as raw data.
    """
    names = {row['function'] for row in json.loads(cohort.read_text())} if cohort else set(reachable(entries))
    selected = [row for row in json.loads((units/'compilation.json').read_text())
                if row.get('stage') == 'compiled' and row.get('function') in names]
    out.mkdir(parents=True, exist_ok=True)

    variants = {'source-abi': (), 'reserved-control': ()}
    if division_variants:
        variants['cheap-division-control'] = ('--bpf-expand-constant-div32=false',)
    if allocation_algorithms:
        variants.update({'basic': ('--regalloc=basic',),
                         'pbqp': ('--regalloc=pbqp',)})
    if symbolic_hints:
        variants['symbolic-hints-off'] = ('--bpf-symbolic-load-hints=false',)
        variants['symbolic-multi-use'] = ('--bpf-symbolic-load-single-use=false',)
    if allocator_variants:
        variants.update({
            'split-size': ('--split-spill-mode=size',),
            'split-speed': ('--split-spill-mode=speed',),
            'eviction-wide': ('--regalloc-eviction-max-interference-cutoff=64',),
            'deferred-spilling': ('--enable-deferred-spilling=true',),
            'local-reassign': ('--enable-local-reassign=true',),
        })
    if contract_btf:
        variants['declared-registers']=()
    if scheduler_variants:
        scheduling = ('--enable-misched=true', '--misched-regpressure=true')
        variants.update({
            'machine-pressure': scheduling,
            'pressure-topdown': (*scheduling, '--misched-topdown=true'),
            'pressure-bottomup': (*scheduling, '--misched-bottomup=true'),
        })

    def one(item):
        row, variant = item
        source = units/row['id']/'type-names.bc'
        data = None
        if variant == 'reserved-control':
            data = subprocess.check_output(['opt-18', '--strip-debug', str(source), '-o', '-'])
        descriptor = os.memfd_create('bpf-pressure')
        allocator_pass, allocator_label = {
            'basic': ('regallocbasic', 'Basic Register Allocator'),
            # PBQP has no allocator-before callback in this LLVM. Its later
            # required analyses can already see allocated spill objects;
            # never present those snapshots as the allocator's input.
            'pbqp': (None, None),
        }.get(variant, ('greedy', 'Greedy Register Allocator'))
        command = [str(codegen), '--source-invariants',
                   '--type-btf='+str(contract_btf if variant=='declared-registers' else
                                     units.parent/'inputs/native.vmlinux'),
                   *(('--llvm-option=--print-before='+allocator_pass,) if allocator_pass else ()),
                   '--llvm-option=--print-after=virtregrewriter',
                   *('--llvm-option='+option for option in variants[variant]),
                   '/dev/stdin' if data is not None else str(source),
                   '-o', '/proc/self/fd/'+str(descriptor)]
        started = time.monotonic()
        emitted = {}
        try:
            result = subprocess.run(command, input=data, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, pass_fds=(descriptor,))
            if result.returncode == 0:
                sys.path.insert(0, str(Path(__file__).resolve().parents[5]))
                from tools.aot.elf import ELF
                from tools.eval.whole_image.helper_closure import instruction_words
                image = ELF(os.pread(descriptor, os.fstat(descriptor).st_size, 0), machine=247)
                _, _, section, start, size = next(item for item in image.functions()
                                                 if item[1]==row['function'])
                words = [struct.unpack('<BBhi', word[:8])[0] for _,word in
                         instruction_words(image.sections[section].data[start:start+size])]
                emitted = dict(emitted_slots=size//8,
                    emitted_divisions=sum(op&7 in (4,7) and op&0xf0==0x30 for op in words),
                    emitted_modulos=sum(op&7 in (4,7) and op&0xf0==0x90 for op in words),
                    emitted_multiplications=sum(op&7 in (4,7) and op&0xf0==0x20 for op in words))
        finally:
            os.close(descriptor)
        elapsed = time.monotonic()-started
        stem = out/(row['id']+'-'+variant)
        stem.with_suffix('.mir').write_bytes(result.stderr)
        stem.with_suffix('.stdout').write_bytes(result.stdout)
        text = result.stderr.decode(errors='replace')
        body = mir_body(text, row['function'], 'After Virtual Register Rewriter')
        before_body = mir_body(text, row['function'], 'Before '+allocator_label) if allocator_label else None
        before = allocation_input(before_body)
        stem.with_suffix('.pre-ra.json').write_text(json.dumps(before, indent=2)+'\n')
        complete = result.returncode == 0 and body is not None and (before is not None or variant=='pbqp')
        return dict(unit=row['id'], function=row['function'], variant=variant,
                    input_phase='Before '+allocator_label if allocator_label else 'unavailable',
                    contract_btf=str(contract_btf) if variant=='declared-registers' else '',
                    llvm_options=' '.join(variants[variant]), compile_seconds=elapsed,
                    returncode=result.returncode, complete=complete, _before=before,
                    **{key:emitted.get(key) for key in ('emitted_slots', 'emitted_divisions',
                        'emitted_modulos', 'emitted_multiplications')},
                    frame_stores=len(re.findall(r'\bST\w* [^\n]*, %stack\.', body)) if complete else None,
                    frame_loads=len(re.findall(r'= LD\w* %stack\.', body)) if complete else None,
                    r12_explicit=sum(bool(re.search(r'\$(?:r12|w12)\b', line.split(', implicit')[0]))
                                     for line in body.splitlines()) if complete else None,
                    **(introduced_frame_traffic(before_body, body) if complete and before_body is not None else dict(
                        introduced_frame_objects=None, introduced_frame_stores=None,
                        introduced_frame_loads=None)))

    tasks = [(row, variant) for row in selected for variant in variants]
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        rows = list(pool.map(one, tasks))
    paired = {(row['unit'], row['variant']): row for row in rows}
    for row in rows:
        reference = 'reserved-control' if row['variant']=='source-abi' else 'source-abi'
        peer = paired[(row['unit'], reference)]
        row['pre_ra_equal'] = bool(row['complete'] and peer['complete'] and row['_before']==peer['_before'])
        row['input_reference'] = reference
    for row in rows:
        row.pop('_before')
    with (out/'pressure.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(entries=str(entries), origin_names=len(names), matched_units=len(selected),
                   completed=sum(row['complete'] for row in rows), attempts=len(rows),
                   contract_btf=str(contract_btf) if contract_btf else None,
                   variant_frame_traffic={v: {key:(sum(r[key] for r in rows
                       if r['variant']==v and r['complete']) if all(r[key] is not None for r in rows
                       if r['variant']==v and r['complete']) else None) for key in (
                       'frame_stores','frame_loads','introduced_frame_objects',
                       'introduced_frame_stores','introduced_frame_loads')} for v in variants},
                   identical_pre_ra_units=sum(row['pre_ra_equal'] for row in rows if row['variant']=='source-abi'),
                   equal_input_frame_traffic={v: dict(stores=sum(r['frame_stores'] for r in rows if r['variant']==v and r['pre_ra_equal']),
                                                      loads=sum(r['frame_loads'] for r in rows if r['variant']==v and r['pre_ra_equal']))
                                              for v in variants},
                   explicit_r12={variant: sum(bool(row['r12_explicit']) for row in rows
                                 if row['variant']==variant and row['complete'])
                                 for variant in variants},
                   allocator_variants={variant: dict(
                       options=list(variants[variant]),
                       equal_input_units=sum(r['pre_ra_equal'] for r in rows if r['variant']==variant),
                       reference_stores=sum(paired[(r['unit'],'source-abi')]['frame_stores']
                           for r in rows if r['variant']==variant and r['pre_ra_equal']),
                       reference_loads=sum(paired[(r['unit'],'source-abi')]['frame_loads']
                           for r in rows if r['variant']==variant and r['pre_ra_equal']))
                       for variant in variants if variants[variant]},
                   limits='MIR frame accesses include locals; debug-stripped control can change debug-derived contracts. Each allocator variant is compared with source-abi only on identical pre-allocation machine inputs; source-abi pre_ra_equal retains its reserved-control comparison. Scheduler variants reuse the same source IR but may reorder pre-allocation instructions; their full totals are not isolated allocator comparisons. The declared-registers variant intentionally changes invocation scratch defs from supplied BTF fixture declarations, so its full totals are emission diagnostics, not an isolated allocator comparison or an installed-image result. Compile seconds include parallel contention. These are static per-definition metrics, not semantic execution or workload ratios.')
    (out/'pressure-summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))
    return 0 if all(row['complete'] for row in rows) else 1


def object_frames(cohort, out):
    """Direct BPF frame-base accesses, including locals; not allocator-only spills."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[5]))
    from tools.aot.elf import ELF
    def one(record):
        unit = Path(record['unit'])
        status = json.loads((unit/'result.json').read_text())['stage']
        row = dict(unit=unit.name, function=record['function'], stage=status,
                   instruction_slots=0, frame_stores=0, frame_loads=0)
        if status != 'compiled':
            return row
        image = ELF(unit/'program.o', machine=247)
        for section in image.sections:
            if not section.header[2] & 4:
                continue
            data = section.data
            row['instruction_slots'] += len(data)//8
            for opcode, registers, offset, immediate in struct.iter_unpack('<BBhi', data):
                kind, mode = opcode & 7, opcode & 0xe0
                row['frame_loads'] += kind == 1 and mode == 0x60 and registers >> 4 == 10
                row['frame_stores'] += kind in (2, 3) and mode == 0x60 and registers & 15 == 10
        return row
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        rows = list(pool.map(one, json.loads(cohort.read_text())))
    out.mkdir(parents=True, exist_ok=True)
    with (out/'object-frames.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    print(json.dumps(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('native', type=Path, nargs='?')
    parser.add_argument('aot', type=Path, nargs='?')
    parser.add_argument('functions', nargs='*')
    parser.add_argument('--object-cohort', type=Path, help='JSON unit/function records for static BPF frame accesses')
    parser.add_argument('--entries', type=Path,
                        help='package entries.json naming the chain')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--units', type=Path, help='inspect register pressure in retained chain units')
    parser.add_argument('--mir-folder', type=Path, help='report symbolic-address lifetimes from an existing pressure cohort')
    parser.add_argument('--contract-btf', type=Path,
                        help='also compile a declared-register comparison using this BTF fixture')
    parser.add_argument('--codegen', type=Path, help='the shared candidate compiler')
    parser.add_argument('--pressure-cohort', type=Path, help='diagnostic unit/function cohort instead of entry origins')
    parser.add_argument('--retain-call-ir', action='store_true',
                        help='retain source/lowered LLVM call and return lines from --pressure-cohort')
    parser.add_argument('--symbolic-hints', action='store_true', help='compare single-use symbolic-load allocation hints')
    parser.add_argument('--allocator-variants', action='store_true',
                        help='also compare upstream greedy spill splitting and wider bounded eviction')
    parser.add_argument('--allocation-algorithms', action='store_true',
                        help='compare upstream Basic and PBQP with default Greedy on the same source')
    parser.add_argument('--scheduler-variants', action='store_true',
                        help='compare upstream pre-allocation pressure scheduling on the same source IR')
    parser.add_argument('--division-variants', action='store_true',
                        help='compare the old cheap 32-bit division policy on the same source IR')
    args = parser.parse_args()
    if args.object_cohort:
        if not args.out:
            parser.error('--object-cohort requires --out')
        object_frames(args.object_cohort, args.out)
        return
    if args.mir_folder:
        if not args.out:
            parser.error('--mir-folder requires --out')
        symbolic_load_lifetimes(args.mir_folder, args.out)
        return
    if args.units:
        if not args.entries or not args.codegen or not args.out:
            parser.error('--units requires --entries, --codegen and --out')
        raise SystemExit(pressure_cohort(args.units, args.entries, args.codegen, args.out,
                                        args.allocator_variants,args.contract_btf,args.scheduler_variants,
                                        args.pressure_cohort,args.symbolic_hints,args.allocation_algorithms,
                                        args.division_variants))
    if not args.native or not args.aot:
        parser.error('native and aot images are required without --units')
    read_chain(args.entries)
    groups = [('read', READ), ('fork', FORK)]
    if args.functions:
        groups = [('named', tuple(args.functions))]
    if args.pressure_cohort:
        groups = [('cohort', tuple(row['function'] for row in
                                 json.loads(args.pressure_cohort.read_text())))]
    result = {}
    for label, functions in groups:
        native, aot = scan(args.native, functions), scan(args.aot, functions)
        rows = {name: dict(native=native.get(name), aot=aot.get(name))
                for name in sorted(set(native) | set(aot))}
        totals = {}
        for side in ('native', 'aot'):
            source = native if side == 'native' else aot
            totals[side] = dict(
                functions=len(source),
                instructions=sum(v['instructions'] for v in source.values()),
                frame_stores=sum(v['frame_stores'] for v in source.values()),
                frame_loads=sum(v['frame_loads'] for v in source.values()),
                frame_bytes=sum(v['frame_bytes'] for v in source.values()),
                with_frame_pointer=sum(v['frame_pointer'] for v in source.values()),
                **{key:sum(v[key] for v in source.values()) for key in (
                    'stack_pushes','stack_pops','stack_leaves','tracked_stack_stores',
                    'tracked_stack_loads','calls','returns')})
        result[label] = dict(functions=rows, totals=totals,
            limits='Static instruction forms per retained body, not dynamic memory operations or allocator-only spills. Legacy frame_stores/loads count mov accesses through the frame/stack base. Tracked totals add push/pop and the frame-pointer pop in leave, including register saves; call/ret stack effects are separate. Other memory addressing forms are not included.')
    print(json.dumps(result, indent=2))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'stackuse.json').write_text(json.dumps(result, indent=2) + '\n')
        metrics = [dict(group=group, function=name, image=side,
                        **{key:value for key,value in body.items() if key!='transfers'})
                   for group, data in result.items()
                   for name, images in data['functions'].items()
                   for side, body in images.items() if body]
        if metrics:
            with (args.out/'body-metrics.csv').open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=list(metrics[0]), lineterminator='\n')
                writer.writeheader();writer.writerows(metrics)
        transfers = [dict(group=group, function=name, image=side, **site)
                     for group, data in result.items()
                     for name, images in data['functions'].items()
                     for side, body in images.items() if body
                     for site in body['transfers']]
        with (args.out/'transfers.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=(
                'group','function','image','offset','kind','indirect','target','symbol','instruction'),
                lineterminator='\n')
            writer.writeheader();writer.writerows(transfers)
        if args.retain_call_ir:
            source_call_lines(args.pressure_cohort, args.out)


if __name__ == '__main__':
    main()
