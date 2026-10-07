#!/usr/bin/env python3
"""Run/report C++ analysis partition; trace parsing is report input only."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import re
import shlex
import subprocess
from canonical import digest, selection

ROOT = Path(__file__).resolve().parents[2]


def access_inputs(manifest):
    """Use saved source BTF: a replaced vmlinux changed declaration identities."""
    paths={key:Path(manifest[key]) for key in ('ir','btf')}
    for key,path in paths.items():
        if digest(path)!=manifest[key+'_sha256']:
            raise SystemExit(f'canonical {key} changed; cannot assign source layout users')
    return paths


def edges(trace):
    found = Counter(); malformed = []
    for line in trace.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        m = re.search(r': (\S+) <[0-9a-f]+> <-(\S+) <[0-9a-f]+>$', line)
        if not m:
            malformed.append(line)
            continue
        callee, caller = m.groups()
        found[caller, callee] += 1
    return found, malformed


def field_writers(census,components):
    """Join declared BTF member identities, never authorize writes or infer aliases."""
    owners={name:component['id'] for component in components for name in component['functions']}
    declarations={}; writers=defaultdict(set); groups=defaultdict(set)
    unmapped=set()
    for function in census['functions']:
        name=function['function']
        if name not in owners:
            unmapped.add(name)
            continue
        for field in function['fields']:
            identity=field['identity']
            declarations[identity]=field
            writers[identity].add(name)
            groups[identity].add(owners[name])
    shared=[{**declarations[key],'functions':sorted(writers[key]),'components':sorted(groups[key])}
            for key in sorted(groups) if len(groups[key])>1]
    co_writes=Counter(pair for row in shared for pair in combinations(row['components'],2))
    return {'declared_fields':len(declarations),'shared_fields':shared,
            'co_write_edges':[{'first':a,'second':b,'shared_declarations':count}
                              for (a,b),count in sorted(co_writes.items())],
            'unmapped_functions':sorted(unmapped),
            **{key:census[key] for key in ['write_sites','mapped_sites','stack_sites','unresolved_sites','scope']}}


def layout_users(census,components):
    """Known access users only; unknown accesses prevent a complete migration set."""
    owners={name:component['id'] for component in components for name in component['functions']}
    users={}; declarations={}; readers=defaultdict(set); writers=defaultdict(set)
    for function in census['functions']:
        name=function['function']
        if name not in owners:continue
        for mode,key in [('readers','read_layouts'),('writers','write_layouts'),('addresses','address_layouts')]:
            for layout in function.get(key,[]):
                record=layout['btf_record']
                users.setdefault(record,{'btf_record':record,'name':layout['name'],
                                         'readers':set(),'writers':set(),'addresses':set()})[mode].add(name)
        for field in function.get('read_fields',[]):
            declarations[field['identity']]=field; readers[field['identity']].add(name)
        for field in function['fields']:
            declarations[field['identity']]=field; writers[field['identity']].add(name)
    layouts=[]
    for record,row in sorted(users.items()):
        reads=sorted({owners[name] for name in row['readers']})
        writes=sorted({owners[name] for name in row['writers']})
        addresses=sorted({owners[name] for name in row['addresses']})
        address_only=sorted(row['addresses']-row['readers']-row['writers'])
        layouts.append({**row,'readers':sorted(row['readers']),'writers':sorted(row['writers']),
                        'addresses':sorted(row['addresses']),'address_only_users':address_only,
                        'reader_components':reads,'writer_components':writes,'address_components':addresses})
    fields=[]
    for key,field in sorted(declarations.items()):
        fields.append({**field,'readers':sorted(readers[key]),'writers':sorted(writers[key]),
            'reader_components':sorted({owners[name] for name in readers[key]}),
            'writer_components':sorted({owners[name] for name in writers[key]})})
    return {'layouts':layouts,'fields':fields,
            'access_layout_count':sum(bool(r['readers'] or r['writers']) for r in layouts),
            'layouts_with_address_only_users':sum(bool(r['address_only_users']) for r in layouts),
            'address_only_function_layout_pairs':sum(len(r['address_only_users']) for r in layouts),
            'address_only_function_count':len({n for r in layouts for n in r['address_only_users']}),
            **{key:census[key] for key in ['address_sites','mapped_address_sites','stack_address_sites',
                                         'unresolved_address_sites'] if key in census},
            **{key:census[key] for key in ['read_sites','mapped_read_sites','stack_read_sites','unresolved_read_sites']}}


def embedding_updates(declarations,users,components):
    """Report potential type-epoch users of transitive by-value containers.

    This is graph reporting over C++ BTF records, never source/IR text analysis
    or a runtime migration plan. Known users remain a partial nominal census.
    """
    records={r['btf_record']:r for r in declarations['records']}
    parents=defaultdict(set)
    for edge in declarations['edges']:
        parents[edge['contained']].add(edge['container'])
    observed={row['btf_record']:set(row['readers'])|set(row['writers'])|set(row['addresses'])
              for row in users['layouts']}
    owners={name:group['id'] for group in components for name in group['functions']}
    rows=[]
    for record,declared in sorted(records.items()):
        affected={record}; pending=[record]
        while pending:
            for parent in parents[pending.pop()]-affected:
                affected.add(parent);pending.append(parent)
        direct=observed.get(record,set())
        required=set().union(*(observed.get(r,set()) for r in affected))
        additional=required-direct
        rows.append({**declared,'containing_layouts':sorted(affected-{record}),
                     'direct_known_users':sorted(direct),'required_known_users':sorted(required),
                     'additional_known_users':sorted(additional),
                     'required_source_groups':sorted({owners[n] for n in required})})
    return {'records':rows,'embedding_edges':declarations['edges'],
            'unresolved_members':declarations['unresolved_members'],
            'layouts_with_containers':sum(bool(r['containing_layouts']) for r in rows),
            'layouts_with_additional_known_users':sum(bool(r['additional_known_users']) for r in rows),
            'additional_function_layout_pairs':sum(len(r['additional_known_users']) for r in rows),
            'additional_function_count':len({n for r in rows for n in r['additional_known_users']}),
            'scope':declarations['scope']}


def code_references(census,components):
    """Report potential holders of code addresses, never infer registration or liveness."""
    code=census['code_references']
    slots=[row for row in code['initializer_slots'] if not row['compiler_metadata']]
    sites=code['instruction_sites']
    transfers=code.get('memory_transfers',[])
    owners={name:group['id'] for group in components for name in group['functions']}
    targets={}
    for rows,kind in [(slots,'initializer_slots'),(sites,'instruction_sites')]:
        for index,row in enumerate(rows):
            for name in row['known_targets']:
                item=targets.setdefault(name,{'target':name,'initializer_slots':[],
                    'instruction_sites':[],'copied_initializer_sites':[],
                    'holder_functions':set(),'holder_groups':set(),
                    'target_group':owners.get(name)})
                item[kind].append(index)
                if 'function' in row:
                    item['holder_functions'].add(row['function'])
                    if row['function'] in owners:item['holder_groups'].add(owners[row['function']])
    for index,row in enumerate(transfers):
        names={name for slot in row['initializer_intersections'] for name in slot['known_initializer_targets']}
        for name in sorted(names):
            item=targets.setdefault(name,{'target':name,'initializer_slots':[],
                'instruction_sites':[],'copied_initializer_sites':[],
                'holder_functions':set(),'holder_groups':set(),'target_group':owners.get(name)})
            item['copied_initializer_sites'].append(index)
            item['holder_functions'].add(row['function'])
            if row['function'] in owners:item['holder_groups'].add(owners[row['function']])
    for row in targets.values():
        for key in ('holder_functions','holder_groups'):row[key]=sorted(row[key])
    writes=[row for row in sites if row['kind'] in ('store','atomic_store','cmpxchg_new_value')]
    intersections=[slot for row in transfers for slot in row['initializer_intersections']]
    return {'initializer_slots':slots,'instruction_sites':sites,'memory_transfers':transfers,
        'memory_transfer_kinds':dict(sorted(Counter(r['kind'] for r in transfers).items())),
        'dynamic_or_oversized_transfer_sites':sum(not r['constant_length'] for r in transfers),
        'transfer_sites_with_initializer_intersections':sum(bool(r['initializer_intersections']) for r in transfers),
        'initializer_copy_intersections':len(intersections),
        'partial_initializer_copy_intersections':sum(not r['fully_copied'] for r in intersections),
        'copy_callback_destinations':sum(r.get('destination',{}).get('declared_function_pointer',False) for r in intersections),
        'transfer_source_callback_sites':sum(r['source_declared_callback'] for r in transfers),
        'transfer_destination_callback_sites':sum(r['destination_declared_callback'] for r in transfers),
        'transfer_unknown_source_bases':sum('reason' in r['source'] for r in transfers),
        'transfer_unknown_destination_bases':sum('reason' in r['destination'] for r in transfers),
        'compiler_metadata_slots':sum(row['compiler_metadata'] for row in code['initializer_slots']),
        'initializer_globals':len({r['global'] for r in slots}),
        'instruction_kinds':dict(sorted(Counter(r['kind'] for r in sites).items())),
        'unknown_declared_callback_sites':sum(r['declared_function_pointer'] and
            not r['complete_targets'] and not r['known_targets'] for r in sites),
        'partial_known_target_sites':sum(not r['complete_targets'] and bool(r['known_targets']) for r in sites),
        'encoded_sites':sum(r['encoded'] for r in sites),
        'store_sites':len(writes),
        'store_btf_fields':len({r['location']['btf_identity'] for r in writes
                               if r['location'].get('declared_function_pointer') and 'btf_identity' in r['location']}),
        'store_unknown_residences':sum('reason' in r['location'] for r in writes),
        'store_alloca_residences':sum(r['location'].get('alloca',False) for r in writes),
        'targets':list(targets.values()),'scope':code['scope']}


def markdown(data, manifest, raw):
    base, final = data['initial'], data['refined']
    lengths = sorted(len(c['functions']) for c in final['components'])
    sizes = sorted(final['components'], key=lambda c: (-len(c['functions']), c['id']))
    lines = ['# Minimal BusyBox: partition diagnostic', '',
        f"Pin `{manifest['cohort']}`; 20,965 original LLVM bodies. **Analysis grouping, not a verified component package.** No native binding or code generation.", '',
        '## Grouping and scope', '',
        'The C++ structure pass recovers each function’s original debug compilation unit, the callback tables and their declared members, stores/atomic stores/assembly outputs and IR instruction size. Each configured source compilation unit seeds a group. Only objects present in the matching LTO configuration participate. The C++ partitioner merges two groups when their measured mutual edge exceeds half of **both** groups’ incident calls, including internal calls. This is a locality heuristic. It does not merge merely to eliminate field-sharing counts, which are function/type obligations.', '',
        'This is a source-object and measured-call partition baseline. Ops-table membership is recorded across groups, including generic/shared helpers. Exact Kbuild object-to-Kconfig expression attribution and syscall/export annotations remain open. The BTF field census below adds known co-write edges; the current grouping heuristic still uses calls alone. Configured-unit presence establishes feature selection, not which Kconfig declaration owns every body. These omissions prevent calling this the final functional-unit partition.', '',
        '## Observed call rate and size', '',
        '| Mode | Groups | Traced mapped calls | Cross-group calls | Cross-group share | Multi-group IR write paths | Multi-group known global objects |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for label, row in [('source objects', base), ('mutual-hot-edge refinement', final)]:
        n = row['mapped_calls']
        lines.append(f"| {label} | {len(row['components'])} | {n} | {row['cross_calls']} | {row['cross_calls']/n:.2%} | {len(row['shared_ir_paths'])} | {len(row['shared_global_objects'])} |")
    lines += ['', f"Unmapped trace calls: {data['unmapped_calls']}; parse failures: {data['trace_parse_failures']}. Merges: {len(data['merges'])}. This is the share of ftrace-visible calls on the recorded BusyBox workload, not all calls: inlined bodies, notrace code and unrecorded callers are outside it. It is not an end-state performance result.", '',
        f"Group sizes: minimum {lengths[0]}, median {lengths[len(lengths)//2]}, maximum {lengths[-1]} source functions. Size below is source functions and original LLVM instructions, not BPF instructions or JIT bytes. Full memberships, all table associations and all write intersections are in the raw JSON.", '',
        '| Largest group (representative function) | Source functions | LLVM instructions | Source compilation units |',
        '| --- | ---: | ---: | --- |']
    for component in sizes[:15]:
        lines.append(f"| {component['id']} | {len(component['functions'])} | {component['ir_instructions']} | {', '.join(component['units'])} |")
    lines += ['', '## Writes shared between groups', '',
        f"{final['unresolved_write_sites']} store/atomic/assembly-output sites cannot be assigned a known object/field path. IR struct types can be folded across unrelated C structures (observed in the console/pipe inventory), so the {len(final['shared_ir_paths'])} shared IR paths are **candidates**, not a BTF ownership proof. Array indices can be dynamic and offsets can overlap without identical paths. The global-object count identifies known GlobalVariable bases, not disjoint byte-range writes; different fields of one global may have different owners. No zero-conflict claim is made.", '',
        '| Known global object (first 20) | Writer groups |', '| --- | --- |']
    for item in final['shared_global_objects'][:20]:
        lines.append(f"| {item['global']} | {', '.join(item['components'][:8])}{' …' if len(item['components']) > 8 else ''} ({len(item['components'])} groups) |")
    if 'btf_fields' in data:
        fields=data['btf_fields']
        lines += ['', '## Source-BTF field declarations', '',
            f"Read-only LLVM/libbpf census: **{fields['mapped_sites']:,}/{fields['write_sites']:,} recognized IR write sites map to exact declared BTF field spans**, {fields['stack_sites']:,} have alloca bases, and {fields['unresolved_sites']:,} remain unresolved. Across the mapped sites, {fields['declared_fields']:,} member declarations are written; **{len(fields['shared_fields']):,} are written by more than one source group**. The known co-write graph has {len(fields['co_write_edges']):,} group-pair edges; {len(fields['unmapped_functions'])} functions lack a group.", '',
            'Identity is the declaring BTF struct ID and member index in this pinned image, not the folded LLVM struct spelling. Nested/global views of the same member join; unrelated source structs with identical LLVM layouts stay separate. Counts describe writes to field declarations across possible object instances, not concurrent writes to the same object or a permission/ownership proof. Array-of-struct elements share their declared member identity; scalar-array writes remain unresolved.', '',
            'The census handles stores, atomics and constant-length memory intrinsics through unique BTF function-argument prototypes, directly named BTF globals, exact pointer-typed field loads and direct pointer-returning callees with matching source declarations, with unanimous zero-offset acyclic PHI/select merges, at constant nonnegative offsets and exact member widths. Loaded/returned/merged pointers retain only their nominal BTF target layout; this establishes neither actual object type nor bounds, lifetime or verifier trust. Whole/spanning writes, partial fields, unions, bitfields, dynamic offsets, erased/ambiguous prototypes, integer-to-pointer conversions, conflicting/cyclic/interior-pointer merges, indirect call results and void-pointer payloads remain unresolved. Assembly-output writes are outside this census. Alloca classification is not an escape/lifetime proof. This partial set cannot establish exclusive ownership, all layout users, complete migration roots or a zero-conflict partition.', '',
            '| Known shared member (first 20) | Writer source groups | Source functions |',
            '| --- | ---: | ---: |']
        for row in sorted(fields['shared_fields'],key=lambda r:(-len(r['components']),r['identity']))[:20]:
            lines.append(f"| {row['name']} (BTF {row['identity']}) | {len(row['components'])} | {len(row['functions'])} |")
    if 'btf_layout_users' in data:
        users=data['btf_layout_users']
        crossing=[row for row in users['fields'] if row['writers'] and
                  set(row['reader_components'])-set(row['writer_components'])]
        lines += ['', '## Known readers and containing layouts', '',
            f"**{users['mapped_read_sites']:,}/{users['read_sites']:,} recognized IR read sites map to exact BTF member spans**; {users['stack_read_sites']:,} have alloca bases and {users['unresolved_read_sites']:,} remain unresolved. The known read/write users cover {users['access_layout_count']:,} struct layouts, including enclosing structs for nested fields. **{len(crossing):,} written member declarations have readers in a group with no known writer of that member.** Switching only writer groups would omit those known readers.", '',
            'Reads include loads, atomic read-modify-write/compare-and-exchange and memory-transfer sources; writes use the same nominal field mapping. This is a partial access-user inventory, not the complete layout-user set required for switching: unresolved address uses, escaped-reference residence, ambiguous pointer loads, integer conversions, PHIs, indirect/ABI-erased call results, void-pointer payloads, unions, bitfields, dynamic offsets and assembly remain outside the resolved subset. Stack accesses lack a source-BTF root. Absence from the lists never permits excluding a function from migration/drain. The full field and containing-layout user lists are in the raw JSON.', '']
        if 'address_sites' in users:
            lines += ['## Nominal address-reference obligations', '',
                f"**{users['mapped_address_sites']:,}/{users['address_sites']:,} recognized address-reference sites retain nominal containing struct declarations**; {users['stack_address_sites']:,} have alloca bases, {users['unresolved_address_sites']:,} remain unresolved. Combined read/write/address lists cover {len(users['layouts']):,} layouts. {users['layouts_with_address_only_users']:,} layouts have additional address-only functions: {users['address_only_function_layout_pairs']:,} function/layout pairs across {users['address_only_function_count']:,} distinct functions would be omitted by the read/write lists alone.", '',
                'Sites include GEP results, non-intrinsic call pointer arguments, returned/stored pointer values and pointer-to-integer inputs. A single instruction can contribute multiple sites; repeated sites do not multiply the function sets. Declared roots are potential update obligations even for negative/out-of-range constant offsets, without bounds or inference of an enclosing object. Nested byte positions add only known containing structs. Passing a pointer is not proof of layout-sensitive machine code or an actual escape; this conservative superset is not an exact migration-user set. It does not track every residence of a code/data address, stack layouts, sizeof-only constants or hidden assembly. No address record becomes a field write permission or source admission.', '']
        lines += ['| Milestone layout | BTF ID | Known reader / writer functions | Nominal address / additional address-only functions | Reader / writer / address source groups |',
                  '| --- | ---: | ---: | ---: | ---: |']
        candidates={'struct pipe_inode_info','struct pipe_buffer','struct inode','struct file',
                    'struct super_block','struct shmem_inode_info','struct tty_struct','struct tty_ldisc'}
        for row in users['layouts']:
            if row['name'] in candidates:
                lines.append(f"| {row['name']} | {row['btf_record']} | {len(row['readers'])} / {len(row['writers'])} | {len(row['addresses'])} / {len(row['address_only_users'])} | {len(row['reader_components'])} / {len(row['writer_components'])} / {len(row['address_components'])} |")
    if 'btf_embedding_updates' in data:
        embedding=data['btf_embedding_updates']
        lines += ['', '## By-value containment and potential type-update sets', '',
            f"The source-BTF declaration graph has {len(embedding['records']):,} struct/union records and {len(embedding['embedding_edges']):,} embedding member edges. {embedding['layouts_with_containers']:,} records have a transitive by-value container. Expanding nominal access/address users to those containers adds {embedding['additional_function_layout_pairs']:,} potential function/layout obligations across {embedding['additional_function_count']:,} functions; {embedding['layouts_with_additional_known_users']:,} changed-layout candidates gain known users. Unresolved member declarations: {len(embedding['unresolved_members'])}.", '',
            'Edges follow declared members through typedefs, qualifiers and nested arrays, including flexible-array element layouts. Unions are included as type dependencies without choosing an active arm or asserting that union migration is supported. Pointer members and arrays of pointers do not embed their referents. Identity is the pinned BTF ID, never the record name or folded LLVM type.', '',
            'A change to an embedded layout can change containing offsets, stride, size or layout versions even for a function touching a different member. The report conservatively includes every known reader/writer/address user of every by-value container. It does not assert that every concrete edit changes every container, that those users are all layout-sensitive, or that the list is complete. Unresolved access sites, stack layouts, sizeof-only constants, assembly, live roots and escaped references remain open. Absence of a nominal user is never permission to publish mixed layouts; these sets grant no field authority or source admission.', '',
            '| Milestone changed-layout candidate | BTF ID | Transitive containing records | Direct known / expanded known users | Additional users / required source groups |',
            '| --- | ---: | ---: | ---: | ---: |']
        for row in embedding['records']:
            if row['name'] in candidates:
                lines.append(f"| {row['name']} | {row['btf_record']} | {len(row['containing_layouts'])} | {len(row['direct_known_users'])} / {len(row['required_known_users'])} | {len(row['additional_known_users'])} / {len(row['required_source_groups'])} |")
        lines += ['', '| Most additional known users | BTF ID | Containing records | Direct known / expanded known users |',
                  '| --- | ---: | ---: | ---: |']
        for row in sorted(embedding['records'],key=lambda r:(-len(r['additional_known_users']),r['btf_record']))[:10]:
            lines.append(f"| {row['name']} | {row['btf_record']} | {len(row['containing_layouts'])} | {len(row['direct_known_users'])} / {len(row['required_known_users'])} |")
    if 'code_references' in data:
        code=data['code_references']
        lines += ['', '## Potential code-address holders for switching', '',
            f"Read-only C++ census: {len(code['initializer_slots']):,} non-metadata initializer slots in {code['initializer_globals']:,} globals, plus {len(code['instruction_sites']):,} instruction operand sites; {len(code['targets']):,} distinct known target names. Compiler metadata slots reported separately: {code['compiler_metadata_slots']:,}.", '',
            f"Instruction sites include {code['store_sites']:,} store/atomic/cmpxchg new-value sites, touching {code['store_btf_fields']:,} known BTF callback member declarations. {code['store_unknown_residences']:,} store bases remain unresolved; {code['store_alloca_residences']:,} are alloca bases. {code['unknown_declared_callback_sites']:,} declared callback operand sites have no known target and an incomplete target set; {code['partial_known_target_sites']:,} sites retain a known target seed but are incomplete. {code['encoded_sites']:,} sites involve encodings/arithmetic/aggregate forms. These are overlapping diagnostics, not a disjoint failure split.", '',
            'Initializer leaf byte offsets follow LLVM struct/array layouts. Direct function aliases and acyclic PHI/select alternatives retain named targets, but unknown/cyclic alternatives never become complete. NULL assignments to nominal callback members remain visible. Code addresses passed as helper arguments or returned are potential escape sites, not proofs that a registration retains them. Integer/address arithmetic is recorded as an incomplete encoded reference. A single instruction may have several operands; the target reverse index lists all observed holders, not all runtime references.', '',
            'No registered-entry or inverse-effect claim follows: assembly, unresolved copy flows, indirect loads, erased BTF callbacks, live instances and reference lifetimes remain unresolved. Const initializer slots are source declarations, not proof that runtime storage retains the initializer. Compiler metadata is excluded from runtime-holder counts. Alloca holders must be covered by call drain, not guessed as persistent bindings. The switch must still establish the full residence/lifetime and paired-registration obligations in [the switching design](../../docs/idioms/component-switching.md#registered-entries-and-effect-ledger).', '',
            '| Instruction operand kind | Recorded sites |', '| --- | ---: |']
        for kind,count in code['instruction_kinds'].items():lines.append(f'| {kind} | {count:,} |')
        if code['memory_transfers']:
            lines += ['', '### Memory-copy declaration intersections', '',
                f"The LLVM intrinsic census records {len(code['memory_transfers']):,} transfers ({code['memory_transfer_kinds'].get('memcpy',0):,} memcpy / {code['memory_transfer_kinds'].get('memmove',0):,} memmove). {code['dynamic_or_oversized_transfer_sites']:,} lengths are dynamic or exceed signed offset accounting. {code['transfer_sites_with_initializer_intersections']:,} sites intersect {code['initializer_copy_intersections']:,} declared code-address leaf spans; {code['partial_initializer_copy_intersections']:,} are partial leaf copies. {code['copy_callback_destinations']:,} intersections have a nominal BTF callback destination. These are byte-span observations, not executed copies or runtime target sets.", '',
                f"{code['transfer_unknown_source_bases']:,} source bases and {code['transfer_unknown_destination_bases']:,} destination bases are unresolved. All runtime copy target sets stay incomplete, even for full copies from constant globals. Dynamic lengths never inherit initializer names. Each raw row retains source/destination bases and offsets, length, volatility, overlap span and full/partial status. The reverse index adds copied declaration seeds separately from direct instruction operands; it does not invent ordinary-load targets, persistent bindings or registration inverses. Scalar callback-span recognition does not enumerate arbitrary callback regions.", '',
                '| Copy holder | Source declaration | Bytes | Intersected address slots |',
                '| --- | --- | ---: | ---: |']
            for row in sorted((r for r in code['memory_transfers'] if r['initializer_intersections']),
                              key=lambda r:(-len(r['initializer_intersections']),r['function'],r['instruction'])):
                lines.append(f"| `{row['function']}` | `{row['source'].get('global','unknown')}` | {row['bytes']} | {len(row['initializer_intersections'])} |")
        lines += ['', '| Most referenced known target | Initializer slots | Instruction operand sites | Copy seed sites | Holder functions / source groups |',
                  '| --- | ---: | ---: | ---: | ---: |']
        for row in sorted(code['targets'],key=lambda r:(-len(r['initializer_slots'])-len(r['instruction_sites']),r['target']))[:15]:
            lines.append(f"| `{row['target']}` | {len(row['initializer_slots'])} | {len(row['instruction_sites'])} | {len(row['copied_initializer_sites'])} | {len(row['holder_functions'])} / {len(row['holder_groups'])} |")
    lines += ['', f"Raw: `results/{raw.name}.tar.gz`; original structure inventory in `results/m2-switching-design-20261006.tar.gz`; matching IR/config/trace in [canonical inputs](canonical.json). Product-path partition analysis is C++; Python only parses the recorded trace, invokes tools and reports. This diagnostic supplies no admission evidence; the current closure headline is in [STATUS.md](STATUS.md).", '']
    return '\n'.join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--publish', action='store_true')
    p.add_argument('--reuse-fields',action='store_true',help='reuse this run’s source-BTF census')
    args = p.parse_args(); raw = args.out.resolve(); raw.mkdir(parents=True, exist_ok=True)
    manifest, _ = selection()
    counts, malformed = edges(Path(manifest['trace']).read_text())
    (raw/'edges.tsv').write_text(''.join(f'{a}\t{b}\t{n}\n' for (a,b),n in sorted(counts.items())))
    (raw/'unparsed-trace.txt').write_text('\n'.join(malformed))
    binary = ROOT/'.build/m2-idiom-census/partition'
    flags = shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','support'],text=True))
    commands = [['clang++-18',str(ROOT/'tools/componentizer/idioms/partition.cpp'),'-o',str(binary),*flags],
                [str(binary),str(raw/'structure.json'),str(raw/'edges.tsv'),str(raw/'partition.json')]]
    (raw/'partition-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    for command in commands:
        with (raw/('partition-build.log' if command[0]=='clang++-18' else 'partition.log')).open('w') as log:
            subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
    if not args.reuse_fields:
        inputs=access_inputs(manifest)
        (raw/'access-inputs.json').write_text(json.dumps({
            key:{'path':str(path),'sha256':manifest[key+'_sha256']} for key,path in inputs.items()
        },indent=2)+'\n')
        binary=ROOT/'.build/m2-idiom-census/field-census'
        flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs',
                                                  '--libs','core','irreader','analysis','support'],text=True))
        commands=[['clang++-18',ROOT/'tools/componentizer/idioms/field_census.cpp',*flags,
                   '-std=c++17','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',manifest['libbpf_static'],
                   '-lelf','-lz','-lzstd','-o',binary],
                  [binary,inputs['ir'],inputs['btf'],raw/'fields.json']]
        (raw/'field-commands.json').write_text(json.dumps(commands,default=str,indent=2)+'\n')
        for command in commands:
            with (raw/('field-build.log' if command[0]=='clang++-18' else 'field-census.log')).open('w') as log:
                subprocess.run(list(map(str,command)),stdout=log,stderr=subprocess.STDOUT,check=True)
    data=json.loads((raw/'partition.json').read_text())
    data['trace_parse_failures']=len(malformed)
    data['trace_events']=sum(counts.values())
    census=json.loads((raw/'fields.json').read_text())
    data['btf_fields']=field_writers(census,data['refined']['components'])
    if 'read_sites' in census:
        data['btf_layout_users']=layout_users(census,data['refined']['components'])
    if 'layout_dependencies' in census:
        data['btf_embedding_updates']=embedding_updates(census['layout_dependencies'],
            data['btf_layout_users'],data['refined']['components'])
    if 'code_references' in census:
        data['code_references']=code_references(census,data['refined']['components'])
    (raw/'canonical.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (raw/'partition.json').write_text(json.dumps(data,indent=2)+'\n')
    report=markdown(data,manifest,raw)
    (raw/'PARTITION.md').write_text(report)
    if args.publish: Path(__file__).with_name('PARTITION.md').write_text(report)
    print(json.dumps({label:{'groups':len(data[label]['components']), 'calls':data[label]['mapped_calls'],
          'cross':data[label]['cross_calls'], 'shared_paths':len(data[label]['shared_ir_paths']),
          'shared_globals':len(data[label]['shared_global_objects'])} for label in ['initial','refined']}))


if __name__ == '__main__': main()
