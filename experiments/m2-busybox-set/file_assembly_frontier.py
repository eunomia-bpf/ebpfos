#!/usr/bin/env python3
"""Join structured LLVM candidate closures with the read-only file-assembly census."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
from canonical import selection
from switching_closures import archived_json


def attribution(row):
    if row['function'].startswith('__SCT__'):
        return 'mutable_static_call_entry'
    if row.get('ir_alias_target_has_body'):
        return 'ir_alias_with_body'
    if row.get('module_asm_alias_target_has_body') and row.get('module_asm_alias_matches_image_extent'):
        return 'module_alias_with_body'
    if any(c['nonrelocated_bytes_match'] for c in row['source_candidates']):
        return 'matching_object_source'
    if row.get('decoded_bytes') == row.get('size') and row.get('size', 0) > 0:
        return 'decoded_unattributed_extent'
    return 'no_complete_extent'


def measure(census, assembly, candidates):
    definitions = {r['function'] for r in census['call_graph'] if not r['declaration']}
    image_missing = set(census['image_functions']) - definitions
    asm_rows = {r['function']: r for r in assembly['functions']}
    if set(asm_rows) != image_missing:
        raise ValueError('assembly records do not match original image missing-IR set')
    categories = Counter(attribution(r) for r in asm_rows.values())
    rows = []
    for candidate in candidates:
        if not candidate['configured']:
            rows.append({'candidate':candidate['name'], 'configured':False})
            continue
        members = set((candidate.get('assembly_dependency_expansion') or {}).get('members', candidate['members']))
        unavailable = members - definitions
        image_rows = [asm_rows[n] for n in sorted(unavailable & image_missing)]
        counts = Counter(attribution(r) for r in image_rows)
        # Categories partition the original image names, not all unmeasured
        # members and not the remaining compilation/admission work.
        assert sum(counts.values()) == len(image_rows)
        rows.append({'candidate':candidate['name'], 'configured':True,
                     'known_envelope_names':len(members),
                     'unavailable_names':sorted(unavailable),
                     'image_missing_ir_names':sorted(unavailable & image_missing),
                     'unavailable_outside_original_image_set':sorted(unavailable - image_missing),
                     'attribution_counts':dict(counts),
                     'matched_object_sources':{r['function']:sorted({c['source'] for c in r['source_candidates'] if c['nonrelocated_bytes_match']}) for r in image_rows if attribution(r)=='matching_object_source'},
                     'ir_aliases':{r['function']:r['ir_alias_target'] for r in image_rows if attribution(r)=='ir_alias_with_body'},
                     'module_aliases':{r['function']:r['module_asm_alias_target'] for r in image_rows if attribution(r)=='module_alias_with_body'},
                     'mutable_static_call_names':[r['function'] for r in image_rows if attribution(r)=='mutable_static_call_entry'],
                     'no_complete_extent':[r['function'] for r in image_rows if attribution(r)=='no_complete_extent']})
    ranked = sorted(asm_rows.values(), key=lambda r:(-r['closures_blocked'],r['function']))
    return {'image_functions':len(census['image_functions']), 'image_missing_ir_names':len(image_missing),
            'attribution_counts':dict(categories), 'candidates':rows,
            'top_missing_bodies':[{'function':r['function'],'original_direct_closures_reaching':r['closures_blocked'],
                                   'attribution':attribution(r)} for r in ranked[:12]]}


def candidate_table(rows):
    lines = ['| Candidate | MC envelope names | Unavailable | Static-call entries | Matched object sources | IR aliases | Module aliases | Decoded, source unresolved | No extent | Outside image set |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in rows:
        if not row['configured']:
            lines.append('| '+row['candidate']+' | N/A: disabled | — | — | — | — | — | — | — | — |')
            continue
        counts = row['attribution_counts']
        values = [row['known_envelope_names'],len(row['unavailable_names']),
                  *[counts.get(k,0) for k in ['mutable_static_call_entry','matching_object_source','ir_alias_with_body','module_alias_with_body','decoded_unattributed_extent','no_complete_extent']],
                  len(row['unavailable_outside_original_image_set'])]
        lines.append('| '+row['candidate']+' | '+' | '.join(map(str,values))+' |')
    return '\n'.join(lines)


def markdown(data, confirmed, raw):
    lines = ['# File-assembly obligations in subsystem closures — 2026-10-07', '',
             f'**Headline unchanged: {confirmed}/21,462 confirmed closure-complete.** No new compiler/admission/execution result is inferred. Complete subsystem admissions / concurrent KVM switches remain **0/0**.', '',
             'This joins the original read-only LLVM census and the candidate MC dependency envelopes with P-ASM\'s structured original-image file-assembly census. The sets have exactly the same 497 image names without IR definitions; source aliases and names reached only in inline assembly are retained separately. The current persistent ELF discrepancy remains. P-ASM extracts the ELF from the pinned image and uses its saved linker-map extents; this report does not replace the ELF or denominator.', '',
             '## Candidate unavailable-body attribution', '', candidate_table(data['candidates']), '',
             'Columns partition each candidate\'s unavailable names. They do not remove an unavailable-body barrier: an assembled source match, IR alias or decoded extent still requires complete semantic compilation, typed entry/callee links and stock admission in the actual caller context. Names outside the original image set remain obligations too. Rows overlap; static callback/assembly expansion is conservative and incomplete, not an exact dynamic call closure.', '',
             '## Original image-wide attribution', '', '| Attribution | Missing image bodies |', '| --- | ---: |']
    for k,v in data['attribution_counts'].items():lines.append(f'| {k} | {v} |')
    lines += ['', 'Module-assembly aliases have an existing C IR target and a recorded equal address/size in the saved image. They are additional names, not additional implementations or admissions; configured alias linking and entry ABI remain open. [Module-store review](MODULE-STORE-REVIEW.md) qualifies only the original plain store helper in a private buffer context. Exception entry, no-op body retention and existing callers retain their own obligations. This attribution table retains the original missing-IR set; the compiled-body overlay is measured separately in IDIOMS.md.', '']
    lines += ['', 'The 374 `__SCT__` names are Linux module-assembly static-call entries, not 374 ordinary `.S` implementations. Their macro-family attribution comes from the P-ASM source census; a display name does not identify the originating translation unit. Decoding the initial jump does not exhaust its runtime-selected target set. Source candidates compare exact sizes and every non-relocation byte; relocation targets and runtime alternative selection remain separate obligations.', '',
              '| Missing image name | Original direct closures reaching it | Attribution |', '| --- | ---: | --- |']
    for r in data['top_missing_bodies']:lines.append(f"| `{r['function']}` | {r['original_direct_closures_reaching']} | {r['attribution']} |")
    lines += ['', 'These are overlapping structural reach counts, not measured workload call rates or the number of callers a compiler fix would admit. Every caller still needs its full closure and entry context checked. Original direct counts omit calls hidden in assembly.', '',
              '## Consequences for switching', '',
              'A mutable Linux static-call binding is part of the code-reference/publication set. Its permitted compiled targets, all callers and source update operations must be discovered; a source register/unregister-pair catalog alone cannot supply that set. Rebinding a shared call target while an old task can later call it would tear a whole-call epoch. Direct-patch publication therefore follows closure of affected entries and complete drain; rollback restores bindings from the drained checkpoint. Hardware/task contexts, references held by suspended frames, and alternatives/fault metadata cannot be excluded using the boot-time jump bytes.', '',
              'The pipe envelope includes matching source candidates for both preemption scheduler thunks and the user-copy alternative. The thunks\' scheduler callees and the copy\'s fault/alternative contracts remain open, as the actual RCU/user-memory compiler diagnostics show. No native dispatcher, per-call version lookup or counter, synthetic switch or wrapper is proposed. Components the switch uses need the same complete compiled closures and independent handover.', '',
              'Pipes remain the smallest measured construction/lifecycle envelope (3,066 known names); exact complete size remains unresolved. Eventfd stays disabled. Candidate sizes, original idiom coverage and admission evidence are unchanged. [MILESTONE.md](MILESTONE.md), [P-ASM census](../p-asm-files/CENSUS.md), [switching design](../../docs/idioms/component-switching.md).', '',
              f'Raw: `{raw}.tar.gz`, containing the frozen structured source censuses, exact candidate member sets, source-attribution join and report script. Python reports structured C++ LLVM/MC output only; no source/IR text parsing or generation. No new KVM execution is claimed. Own compressed payloads are individually read back before expanded output removal.', '']
    return '\n'.join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--assembly',type=Path,default=Path('results/p-asm-files-20261007/census.json'))
    parser.add_argument('--census-archive',type=Path,default=Path('results/m2-closure-census-20261006.tar.gz'))
    parser.add_argument('--milestone-archive',type=Path,default=Path('results/m2-bitmap-arrays-round-20261007.tar.gz'))
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args();raw=args.out;raw.mkdir(parents=True,exist_ok=True)
    assembly_bytes=args.assembly.read_bytes();assembly=json.loads(assembly_bytes)
    census=archived_json(args.census_archive,'census.json');candidates=archived_json(args.milestone_archive,'milestone.json')
    data=measure(census,assembly,candidates)
    manifest,_=selection()
    ledger=json.loads(Path(__file__).with_name('closure-outcomes.json').read_text())
    confirmed=len({n for r in ledger['results'] for n in r['admitted_source_functions']} & set(census['image_functions']))
    (raw/'assembly-census.json').write_bytes(assembly_bytes)
    (raw/'milestone.json').write_text(json.dumps(candidates,indent=2)+'\n')
    (raw/'file-assembly-frontier.json').write_text(json.dumps(data,indent=2)+'\n')
    (raw/'input.json').write_text(json.dumps({'cohort':manifest['cohort'],'assembly_census_sha256':hashlib.sha256(assembly_bytes).hexdigest(),'census_archive':str(args.census_archive),'milestone_archive':str(args.milestone_archive),'headline_functions':confirmed},indent=2)+'\n')
    document=markdown(data,confirmed,raw)
    (raw/'FILE-ASSEMBLY.md').write_text(document);shutil.copy2(Path(__file__),raw/Path(__file__).name)
    if args.publish:Path(__file__).with_name('FILE-ASSEMBLY.md').write_text(document)
    print(json.dumps({'image_attribution':data['attribution_counts'],'candidates':[{'name':r['candidate'],'attribution':r.get('attribution_counts',{})} for r in data['candidates']]}))


if __name__=='__main__':main()
