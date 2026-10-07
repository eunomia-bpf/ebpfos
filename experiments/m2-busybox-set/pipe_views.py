#!/usr/bin/env python3
"""Orchestrate the read-only C++ view census and publish its structured report."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile
from canonical import selection

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def report(data, pipe, raw):
    by_name = defaultdict(list)
    for record in data['records']:
        by_name[record['name']].append(record)
    mutable_roots = defaultdict(list)
    for glob in data['referenced_globals']:
        if not glob['constant'] and glob['record']:
            mutable_roots[glob['record']].append(glob['global'])
    shared = [r for r in data['records'] if mutable_roots[r['btf_record']]]
    allocation_candidates = [r for r in data['records'] if r['allocation_spelling_size_candidates']]
    summary = {key: data[key] for key in ['selected_functions', 'definitions_scanned', 'unavailable_bodies', 'unknown_pointer_store_destinations']}
    summary.update(records=len(data['records']), referenced_globals=len(data['referenced_globals']),
                   mutable_globals=sum(not g['constant'] for g in data['referenced_globals']),
                   mutable_global_record_candidates=len(shared), allocation_sites=len(data['allocation_flow_candidates']),
                   pointer_store_sites=len(data['pointer_stores']), binding_sites=len(data['entry_binding_candidates']),
                   private_ownership_proved=0, new_admissions=0, new_kvm_runs=0)
    lines = ['# Pipe kernel views: source reachability and bindings', '',
        '**Read-only candidates, not an ownership proof.** Original Linux `2d3e88d9f`, LLVM18.1.3, saved canonical linked IR/raw BTF. No type is certified to have only view-private instances. There is no admission, runtime view or KVM gain. [P10 milestone](MILESTONE.md#per-process-part-of-the-first-milestone).', '',
        '## Scope and method', '',
        f"The measured MC-expanded pipe envelope has {data['selected_functions']:,} names: {data['definitions_scanned']:,} defined IR bodies scanned and {data['unavailable_bodies']} unavailable bodies. Its {len(pipe['indirect_functions'])} original indirect-call functions and opaque assembly remain open. This is the existing conservative envelope, not an exact complete subsystem closure. The census additionally scans the whole module for positive nominal/GEP users of these records outside that envelope; it does not resolve their complete call graphs.", '',
        f"C++ LLVM/libbpf records {len(data['records'])} BTF record candidates, {len(data['allocation_flow_candidates'])} allocator-family call sites, {len(data['pointer_stores']):,} pointer stores and {len(data['referenced_globals']):,} referenced globals ({summary['mutable_globals']:,} mutable declarations). {data['unknown_pointer_store_destinations']:,} pointer stores lack even a nominal destination type. Actual nonempty initializer slots and immediate switch-case calls give {len(data['entry_binding_candidates'])} binding candidates; they include other tables reached through the broad closure, not only pipe tables.", '',
        'BTF function/global declarations provide nominal pointer hints. Pointer-field loads require a unique constant-offset candidate; unions remain ambiguous. GEP record spellings and byte sizes are candidates, not exact source identity, object bounds or ownership. Allocation-use walks follow pointer casts/GEPs and retain mixed PHI/select uses and every observed store/return/call sink; they do not prove escape absence or interprocedural ownership. Table member candidates require matching BTF/IR offsets; literal array indices and switch constants are read from LLVM, never source/header text.', '',
        '## Level-2 candidates: instances behind creating-object operations', '',
        '| BTF record | Bytes | Users inside / positive candidates outside envelope | Allocation-use evidence | Ownership result |',
        '| --- | ---: | ---: | --- | --- |']
    for name in ['pipe_inode_info', 'pipe_buffer']:
        for r in by_name[name]:
            lines.append(f"| `{name}` / ID{r['btf_record']} | {r['bytes']} | {len(r['nominal_users'])} / {len(r['outside_selected_user_candidates'])} | {', '.join('`'+s+'`' for s in r['allocation_spelling_size_candidates'])} | Candidate for anonymous-pipe instances; private reachability unproved |")
    lines += ['',
        '`alloc_pipe_info` has allocation-use candidates for the 168-byte pipe record and its embedded mutex, plus a returned pointer and unresolved publication sinks. `create_pipe_files` stores its nominal returned pipe pointer at an inode union offset whose alternatives include `i_pipe`; the active union arm is not proven by this census. It stores `pipeanon_fops` at the inode operation union and publishes file pointers through its output argument. `pipe_resize_ring` stores a newly allocated ring in the source-declared `pipe_inode_info.bufs` field; the ring supplies the 40-byte `pipe_buffer` candidate. These are positive allocation/holder observations, not a creator-task-only reachability result.', '',
        'No directly referenced BTF global root is observed for either pipe record in the selected envelope. This absence is **not** no-escape evidence. Files and descriptors may be inherited or passed; named FIFOs share inode-associated pipe state through the filesystem namespace. `file.private_data` is an erased pointer payload, and inode union alternatives remain unresolved. The private candidate is a proved object/operation domain, not every object with the same BTF type and not the current task alone. Existing file/inode layouts are also used by other subsystems and cannot become private merely because one pipe instance refers to them.', '',
        'Positive users outside the envelope include splice/tee/buffer operations and vmsplice. They must be accounted for in the ownership interface, callback target set and layout-update drain; they cannot be excluded by choosing the fs/pipe.c seeds. A caller may reach a private domain through its opaque operations, but direct layout users in another component require an explicit compatible link and update plan. There is no source field that already proves a kernel-view owner.', '',
        '### Declared links from the candidate records', '',
        '| Record.member | BTF target / containment | Meaning for the proof |', '| --- | --- | --- |']
    for name in ['pipe_inode_info', 'pipe_buffer']:
        for r in by_name[name]:
            for member in r['members']:
                if member['pointer_target']:
                    array = ''.join(f'[{n}]' for n in member['array_dimensions'])
                    lines.append(f"| `{name}.{member['member']}{array}` | `{member['pointer_target_name']}` / ID{member['pointer_target']} | Reachable referent/code interface; no private ownership inferred |")
                elif member['embedded_record'] and member['member']:
                    lines.append(f"| `{name}.{member['member']}` | Embedded ID{member['embedded_record']} | Containing-object state; whole type can also have unrelated instances |")
    lines += ['',
        'In particular, ring cells refer to pages and buffer-operation code; pipe state refers to user accounting, temporary pages and async notifications. Page/folio ownership can change through splice/buffer operations, so per-pipe storage cannot privatize the page allocator or its layout. A user-accounting pointer is not a creator-exclusive user instance. Embedded locks/wait heads require the source synchronization and restart protocol; their BTF containment alone supplies neither lifetime nor callback retirement.', '',
        '### Other allocation-use record candidates', '',
        'These are all record spellings/sizes reached from allocator-result uses in the selected closure. Interior GEPs, merged results and shared backing objects can appear. None is certified level 2.', '',
        '| BTF record | Allocation-use functions | Mutable global root also observed? |', '| --- | --- | --- |']
    for r in sorted(allocation_candidates, key=lambda r: (r['name'], r['btf_record'])):
        lines.append(f"| `{r['name']}` / ID{r['btf_record']} | {', '.join('`'+s+'`' for s in r['allocation_spelling_size_candidates'])} | {'Yes' if mutable_roots[r['btf_record']] else 'Not observed; no absence proof'} |")
    lines += ['', '## Level 3: common global state and external referents', '',
        'Run queues (`runqueues`), allocator/node state (`contig_page_data`, cache globals), initial/current task state, common memory maps and system workqueues are positive shared-storage roots reached by the closure. Scalar pipe limits/accounting policy and `pipe_mnt` are shared source globals as well. A source global is one storage root in this image, not a per-task replica. Some roots are binding/configuration objects rather than mutable payload; the raw declaration/constant flag is retained. A record with a global instance can also have dynamically allocated instances: this table does not classify every instance of that type.', '',
        '**Default: one implementation for common global state across all views.** Concurrent differing implementations require the same layouts, common lock/synchronization protocol and a proof that arbitrary interleavings preserve common invariants and source observable behavior. Stock admission of both variants, or correctness when run separately, does not establish that obligation. No such pair is proved here.', '',
        '| BTF record with mutable global roots | Example source roots (all in raw JSON) | Nominal users inside / outside envelope |', '| --- | --- | ---: |']
    for r in sorted(shared, key=lambda r: (r['name'], r['btf_record'])):
        roots = sorted(mutable_roots[r['btf_record']])
        examples = ', '.join('`'+s+'`' for s in roots[:4]) + ('; …' if len(roots)>4 else '')
        lines.append(f"| `{r['name']}` / ID{r['btf_record']} | {examples} | {len(r['nominal_users'])} / {len(r['outside_selected_user_candidates'])} |")
    lines += ['', '## Task and object binding sites', '',
        '| Source binding | Actual slot/member | Target |', '| --- | --- | --- |']
    for b in data['entry_binding_candidates']:
        if b.get('global') == 'sys_call_table' or b.get('global') in ['pipeanon_fops', 'pipefifo_fops', 'anon_pipe_buf_ops', 'default_pipe_buf_ops']:
            lines.append(f"| `{b['global']}` | {b['slot']} / `{b.get('btf_member_candidate','')}` | {', '.join('`'+s+'`' for s in b['targets'])} |")
    lines += ['',
        'The original syscall initializer has x86-64 slots **22→`__x64_sys_pipe`** and **293→`__x64_sys_pipe2`**. This proves those declared slots, not exhaustive hardware/task-entry dispatch. The generic switch scan also finds fcntl command cases 1031/1032 calling `pipe_fcntl`; these are command cases, not syscall numbers. Object use also involves read/write/poll/ioctl/splice and VFS callers, not just creation syscalls. Their task-entry graphs and object-bound implementations must both be admitted.', '',
        '`file_init_path` stores a source-declared operation pointer in `file.f_op`; `create_pipe_files` supplies the inode operation binding above. `pipe_buffer.ops` is another code interface whose runtime target set and holders must be included. The census enumerates every nonempty callback slot in referenced tables; it does not implement their binding or resolve all dynamically supplied buffer operations. Inherited/passed descriptors retain their object implementation instead of being rebound to the receiving task. Wait/fasync and other registered effects retain the registering frame version, even when that frame operates on another view\'s object.', '',
        '## Limits and next proof obligations', '',
        'Missing bodies, indirect and assembly effects, integer/tagged addresses, memcpy/atomic publication, erased fields, union activity, dynamic registrations, all live objects and actual cross-view/taskless users remain unresolved. The allocator-family labels and nominal type-flow depth limit can miss other producers. Empty global/candidate lists cannot establish exclusive ownership. This is a partial original-IR inventory, not a complete runtime heap graph or automatic partition result. No compiler lowering or kernel code changes.', '',
        'The first pilot needs both full admitted variants plus: task entry selection, object-owned operation domains, complete cross-view/registration drain, typed abstract-state migration, rollback preserving current progress and independent compiled handover. This census adds positive update obligations; it grants no function/subsystem/view-switch coverage. Existing headline admissions retain their private-fixture scope.', '',
        '## Reproduction and raw data', '',
        f"Raw: `results/{raw.name}.tar.gz`: frozen member/entry selection and milestone, canonical input manifest, C++/BTF-helper snapshots, exact build/census commands, original structural JSON, summary and this report. All compressed payloads are individually read back and hash-compared before removing this lane's expanded output. Original linked IR/images stay canonical; the known persistent ELF discrepancy is not used for a fresh denominator.", '',
        '```sh',
        'python3 experiments/m2-busybox-set/pipe_views.py \\',
        '  --milestone-archive results/m2-byte-read-round-20261007.tar.gz \\',
        '  --out results/m2-pipe-views-recheck --publish', '```', '',
        'C++ reads LLVM objects and libbpf BTF records only; Python selects saved JSON inputs and reports results. Removed product-path Python generators remain absent. No KVM execution claim is made.']
    return summary, '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--milestone-archive', type=Path, default=ROOT/'results/m2-byte-read-round-20261007.tar.gz')
    parser.add_argument('--reuse-census', action='store_true')
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    raw=args.out; raw.mkdir(parents=True, exist_ok=True)
    manifest,_=selection()
    if not args.reuse_census:
        with tarfile.open(args.milestone_archive) as archive:
            candidates=[m for m in archive.getmembers() if m.name.endswith('/milestone.json')]
            if len(candidates)!=1: raise ValueError('one milestone snapshot required')
            (raw/'milestone.json').write_bytes(archive.extractfile(candidates[0]).read())
        pipe=next(r for r in json.loads((raw/'milestone.json').read_text()) if r['name']=='pipes')
        (raw/'selection.json').write_text(json.dumps({'members':pipe['assembly_dependency_expansion']['members'], 'entries':pipe['entries']},indent=2)+'\n')
        (raw/'canonical.json').write_text(json.dumps(manifest,indent=2)+'\n')
        flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','analysis'],text=True))
        tool=ROOT/'.build/m2-idiom-census/views'
        tool.parent.mkdir(parents=True, exist_ok=True)
        commands=[{'label':'build','argv':['clang++-18','-O2',str(ROOT/'tools/componentizer/idioms/views.cpp'),*flags,'-I',str(ROOT/'kernel/tools/lib'),'-I',str(ROOT/'kernel/tools/include'),manifest['libbpf_static'],'-lelf','-lz','-lzstd','-o',str(tool)]},
                  {'label':'census','argv':[str(tool),manifest['ir'],manifest['btf'],str(raw/'selection.json')]}]
        (raw/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        for command in commands:
            with (raw/(command['label']+'.log')).open('w') as log:
                if command['label']=='census':
                    with (raw/'views.json').open('w') as out: subprocess.run(command['argv'],stdout=out,stderr=log,check=True)
                else: subprocess.run(command['argv'],stdout=log,stderr=subprocess.STDOUT,check=True)
    pipe=next(r for r in json.loads((raw/'milestone.json').read_text()) if r['name']=='pipes')
    data=json.loads((raw/'views.json').read_text())
    summary, document=report(data,pipe,raw)
    (raw/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');(raw/'VIEWS.md').write_text(document)
    shutil.copy2(ROOT/'tools/componentizer/idioms/views.cpp',raw/'views.cpp');shutil.copy2(ROOT/'tools/componentizer/btf_image.h',raw/'btf_image.h');shutil.copy2(__file__,raw/'pipe_views.py')
    if args.publish: (HERE/'VIEWS.md').write_text(document)
    print(json.dumps(summary))


if __name__=='__main__': main()
