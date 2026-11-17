"""Compare the special instructions of AOT bodies with the native functions they replace.

Both images are read as booted on the captured CPU: an alternative whose
feature bit is set in feature-bits.tsv (clear, for ALT_FLAG_NOT) runs its
replacement, so the effective instructions of a function are its body's
minus the patched originals plus the replacements. For every AOT entry
(<function>__batch_<b>_entry_<n>) the effective special instructions
(privileged, ordering, cache, state save, port I/O, traps) are compared with
the native function's. Differences identify candidates for instruction-level
review: symbol extents can include unreachable padding, and this comparison
does not establish which paths execute. Rows also count native alternatives that run a
replacement, per feature, for the functions the AOT image replaces.

Every kernel patch table whose records start with a relative instruction
address (alternatives, exception entries, jump labels, static calls, SMP
locks, ORC, return/call sites) is counted per function: copies of one
function (its entries in several programs) that hold different numbers of
records can show a record bound to the wrong copy. Copies are specialized
per program, so JIT-made exception entries (probe loads) and ORC entries
may differ between them; alternatives come only from native sequences.
With --object (the AOT link's relocatable vmlinux.o), global names defined
more than once are listed: a relocation against such a name binds every
user to one definition, which is how one copy took every copy's records
(2026-11-08, tools/aot/native_sequence.py).

usage: python3 tools/aot/compare_bodies.py NATIVE AOT FEATURES [--object VMLINUX_O] [--out DIR]
"""
import argparse
import bisect
import collections
import csv
import json
import re
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.aot.elf import ELF

ALT = struct.Struct('<iiIBB')
# Patch tables whose records begin with an s32 offset to the patched instruction.
TABLES = {'.altinstructions': 14, '__ex_table': 12, '__jump_table': 16, '.static_call_sites': 8,
          '.smp_locks': 4, '.orc_unwind_ip': 4, '.return_sites': 4, '.call_sites': 4,
          '.retpoline_sites': 4, '.ibt_endbr_seal': 4}
ENTRY = re.compile(r'^(.*)__batch_\d+_entry_\d+$')
PREFIXES = {'rep', 'repe', 'repz', 'repne', 'repnz', 'lock', 'notrack', 'cs', 'ds', 'es', 'ss', 'fs', 'gs', 'data16'}
SPECIAL = {'stac', 'clac', 'cli', 'sti', 'pushf', 'popf', 'rdmsr', 'wrmsr', 'mov-cr', 'mov-dr', 'swapgs',
           'lfence', 'mfence', 'sfence', 'xsave', 'xsaves', 'xsavec', 'xsaveopt', 'xrstor', 'xrstors',
           'fxsave', 'fxrstor', 'invlpg', 'invpcid', 'rdtsc', 'rdtscp', 'serialize', 'clflush',
           'clflushopt', 'clwb', 'wbinvd', 'verw', 'hlt', 'in', 'out', 'ins', 'outs', 'rdpkru', 'wrpkru',
           'lgdt', 'lidt', 'ltr', 'lldt', 'sgdt', 'sidt', 'cpuid', 'pause', 'ud2', 'int3', 'sysretq', 'iretq',
           'rdpid', 'wrfsbase', 'wrgsbase', 'rdfsbase', 'rdgsbase', 'monitor', 'mwait', 'xgetbv', 'xsetbv'}


def mnemonic(text):
    """The normalized special mnemonic of one disassembled instruction, or None."""
    words = text.split()
    while words and words[0] in PREFIXES:
        words = words[1:]
    if not words:
        return None
    name, operands = words[0], ' '.join(words[1:])
    if name.startswith('mov') and ('%cr' in operands or '%db' in operands or '%dr' in operands):
        return 'mov-dr' if '%d' in operands.replace('%dx', '') else 'mov-cr'
    name = re.sub(r'64$', '', name)
    if name in ('pushfq', 'pushfl', 'pushfw'):
        name = 'pushf'
    if name in ('popfq', 'popfl', 'popfw'):
        name = 'popf'
    if re.fullmatch(r'(in|out|ins|outs)[bwl]', name):
        name = name[:-1]
    return name if name in SPECIAL else None


def functions(path):
    rows = subprocess.check_output(['llvm-nm-18', '--defined-only', '-S', str(path)], text=True)
    found = {}
    for row in rows.splitlines():
        parts = row.split()
        if len(parts) == 4 and parts[2] in 'tTwW' and int(parts[1], 16):
            found.setdefault(parts[3], (int(parts[0], 16), int(parts[1], 16)))
    return found


def special_instructions(path, observed=None):
    """Sorted (address, mnemonic) of every special instruction in the image's code."""
    found = []
    with subprocess.Popen(['llvm-objdump-18', '-d', '--no-show-raw-insn', '--no-leading-headers', str(path)],
                          stdout=subprocess.PIPE, text=True, errors='replace') as process:
        for line in process.stdout:
            head, colon, text = line.partition(':')
            if not colon or not text.startswith('\t') and not text.startswith(' '):
                continue
            head = head.strip()
            if not re.fullmatch(r'[0-9a-f]{8,16}', head):
                continue
            address = int(head, 16)
            if observed is not None and address in observed:
                observed[address] = text.strip()
            name = mnemonic(text)
            if name:
                found.append((address, name))
    found.sort()
    return found


class Image:
    def __init__(self, path, features, observed=None):
        self.functions = functions(path)
        self.ranges = sorted((start, start + size, name) for name, (start, size) in self.functions.items())
        self.starts = [row[0] for row in self.ranges]
        self.special = special_instructions(path, observed)
        self.addresses = [row[0] for row in self.special]
        elf = ELF(path, relocatable=False, machine=None, load_symbols=False)
        table = next(s for s in elf.sections if s.name == '.altinstructions')
        self.alternatives = collections.defaultdict(list)
        self.records = collections.defaultdict(collections.Counter)
        self.bpf_exception_records = collections.Counter()
        self.observed_patch_records = collections.defaultdict(set)
        sampled = sorted(observed) if observed is not None else []
        def mark(site, length, table):
            for address in sampled[bisect.bisect_left(sampled, site):
                                   bisect.bisect_left(sampled, site+length)]:
                self.observed_patch_records[address].add(table)
        for section in elf.sections:
            stride = TABLES.get(section.name)
            for at in range(0, len(section.data) - stride + 1, stride) if stride else ():
                site = section.header[3] + at + struct.unpack_from('<i', section.data, at)[0]
                owner = self.owner(site)
                if owner:
                    self.records[owner][section.name] += 1
                    # Stock x86 EX_DATA_TYPE_MASK=0xff, EX_TYPE_BPF=7.
                    # These are retained BPF fault-recovery records, including
                    # arena accesses, not a count of loads or range checks.
                    if section.name == '__ex_table' and struct.unpack_from('<I', section.data, at+8)[0] & 0xff == 7:
                        self.bpf_exception_records[owner] += 1
                if section.name not in ('.altinstructions', '.orc_unwind_ip'):
                    # Conservative window for one x86 patch instruction;
                    # alternatives carry their actual original span below.
                    mark(site, 15, section.name)
        for at in range(0, len(table.data) - ALT.size + 1, ALT.size):
            instr, repl, flags, length, repl_length = ALT.unpack_from(table.data, at)
            site, replacement = table.header[3] + at + instr, table.header[3] + at + 4 + repl
            mark(site, length, '.altinstructions')
            feature, negate = flags & 0xffff, bool((flags >> 16) & 1)
            owner = self.owner(site)
            if owner:
                self.alternatives[owner].append(dict(
                    site=site, length=length, replacement=replacement, replacement_length=repl_length,
                    feature=feature, negate=negate, runs=features.get(feature, False) != negate))

    def owner(self, address):
        index = bisect.bisect_right(self.starts, address) - 1
        if index >= 0 and address < self.ranges[index][1]:
            return self.ranges[index][2]
        return None

    def between(self, start, end):
        return [name for _, name in self.special[bisect.bisect_left(self.addresses, start):
                                                 bisect.bisect_left(self.addresses, end)]]

    def effective(self, function):
        start, size = self.functions[function]
        found = collections.Counter(self.between(start, start + size))
        for alternative in self.alternatives.get(function, []):
            if alternative['runs']:
                found.subtract(self.between(alternative['site'], alternative['site'] + alternative['length']))
                found.update(self.between(alternative['replacement'],
                                          alternative['replacement'] + alternative['replacement_length']))
        return +found


def replacement_entries(function_names, manifest=()):
    """Canonical linked names come from the actual replacement manifest."""
    entries = collections.defaultdict(list)
    for name in function_names:
        match = ENTRY.match(name)
        if match:
            entries[match.group(1)].append(name)
    for row in manifest:
        name = row['function']
        if name in function_names and name not in entries[name]:
            entries[name].append(name)
    return entries


def annotate_samples(paths, features, folder, out):
    """Map captured PCs to static image instructions, retaining patch ambiguity.

    This does not read live instruction bytes or infer dynamic spill counts.
    Missing exact disassembly matches stay missing; no nearest instruction
    is invented for a PC in a patched sequence, assembly gap or another image.
    """
    from tools.kvm_guest.rip_sampler import symbols_of
    def one(item):
        label, path = item
        raw = folder/label
        counts = collections.Counter(int(line, 16) for line in (raw/'rips-raw.txt').read_text().splitlines())
        observed = dict.fromkeys(counts)
        image = Image(path, features, observed)
        starts, names = symbols_of(kallsyms=raw/'kallsyms')
        rows = []
        for pc, count in counts.most_common():
            index = bisect.bisect_right(starts, pc)-1
            rows.append(dict(image=label, pc=hex(pc), samples=count,
                guest_symbol=names[index] if index>=0 else '',
                static_image_owner=image.owner(pc),
                static_image_instruction=observed[pc],
                nearby_patch_records=' '.join(sorted(image.observed_patch_records[pc]))))
        return rows
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = [row for group in pool.map(one, paths) for row in group]
    out.mkdir(parents=True, exist_ok=True)
    with (out/'sampled-instructions.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    summary = dict(samples=str(folder), observations=sum(row['samples'] for row in rows),
        exact_static_instruction_matches=sum(row['samples'] for row in rows if row['static_image_instruction']),
        near_patch_record=sum(row['samples'] for row in rows if row['nearby_patch_records']),
        limits='Static image annotation of captured PCs, not live-byte capture, executed instruction totals, spill counts or timing gain. Unmatched PCs stay unknown; patch windows are conservative.')
    (out/'sample-summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('native', type=Path)
    parser.add_argument('aot', type=Path)
    parser.add_argument('features', type=Path)
    parser.add_argument('--object', type=Path, help="the AOT link's relocatable vmlinux.o")
    parser.add_argument('--manifest', type=Path, help='bound replacement manifest for canonical function names')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--samples', type=Path, help='annotate retained native/aot RIP observations using the same image readers')
    args = parser.parse_args()
    features = {}
    for line in args.features.read_text().splitlines():
        if line and not line.startswith('#'):
            bit, value = line.split('\t')[:2]
            features[int(bit)] = value == '1'
    if args.samples:
        annotate_samples((('native', args.native), ('aot', args.aot)), features,
                         args.samples, args.out or args.samples/'annotation')
        return
    with ThreadPoolExecutor(max_workers=2) as pool:
        native, aot = list(pool.map(lambda path: Image(path, features), (args.native, args.aot)))
    entries = replacement_entries(aot.functions, json.loads(args.manifest.read_text()) if args.manifest else ())
    rows, lost, gained, running = [], collections.Counter(), collections.Counter(), collections.Counter()
    for function, names in sorted(entries.items()):
        if function not in native.functions:
            continue
        expected = native.effective(function)
        for feature in {a['feature'] for a in native.alternatives.get(function, []) if a['runs']}:
            running[feature] += 1
        for name in sorted(names):
            actual = aot.effective(name)
            missing, extra = expected - actual, actual - expected
            aot_alternatives = len(aot.alternatives.get(name, []))
            if missing or extra:
                rows.append(dict(function=function, entry=name,
                                 missing=' '.join(f'{k}:{v}' for k, v in sorted(missing.items())),
                                 extra=' '.join(f'{k}:{v}' for k, v in sorted(extra.items())),
                                 native_alternatives=len(native.alternatives.get(function, [])),
                                 aot_alternatives=aot_alternatives))
                lost.update(set(missing))
                gained.update(set(extra))
    differing = sorted({row['function'] for row in rows})
    uneven = []
    for function, names in sorted(entries.items()):
        for table in sorted({t for name in names for t in aot.records[name]}):
            counts = {name: aot.records[name][table] for name in sorted(names)}
            if len(set(counts.values())) > 1:
                uneven.append(dict(function=function, table=table,
                                   native=native.records[function][table] if function in native.functions else '',
                                   counts=' '.join(f'{name}:{count}' for name, count in counts.items())))
    duplicated = []
    if args.object:
        listing = subprocess.check_output(['llvm-readelf-18', '-s', '--wide', str(args.object)], text=True)
        defined = collections.Counter(fields[7] for fields in map(str.split, listing.splitlines())
                                      if len(fields) == 8 and fields[4] in ('GLOBAL', 'WEAK') and fields[6] != 'UND')
        duplicated = sorted(name for name, count in defined.items() if count > 1)
    summary = dict(native=str(args.native), aot=str(args.aot), aot_functions=len(entries),
                   aot_entries=sum(len(v) for v in entries.values()),
                   aot_entries_with_alternatives=sum(1 for v in entries.values() for n in v if aot.alternatives.get(n)),
                   functions_differing=len(differing), entries_differing=len(rows),
                   entries_missing_by_instruction=dict(lost.most_common()),
                   entries_extra_by_instruction=dict(gained.most_common()),
                   replaced_functions_running_native_replacements_by_feature=
                   {str(k): v for k, v in running.most_common()},
                   copies_with_uneven_records={table: sum(1 for row in uneven if row['table'] == table)
                                               for table in sorted({row['table'] for row in uneven})},
                   duplicated_global_definitions=len(duplicated) if args.object else None,
                   duplicated_examples=duplicated[:20])
    print(json.dumps(summary, indent=2))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out/'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        with (args.out/'entries.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=['function', 'entry', 'missing', 'extra',
                                                        'native_alternatives', 'aot_alternatives'],
                                    lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        with (args.out/'uneven-records.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=['function', 'table', 'native', 'counts'],
                                    lineterminator='\n')
            writer.writeheader()
            writer.writerows(uneven)
        with (args.out/'bpf-exception-records.csv').open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['function', 'entry', 'native_bpf_exception_records',
                             'aot_bpf_exception_records'])
            for function, names in sorted(entries.items()):
                for name in sorted(names):
                    writer.writerow([function, name, native.bpf_exception_records[function],
                                     aot.bpf_exception_records[name]])


if __name__ == '__main__':
    main()
