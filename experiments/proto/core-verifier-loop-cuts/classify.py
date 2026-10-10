#!/usr/bin/env python3
"""Manual source-family tags beside LLVM's measured natural-loop counts.

These are report labels from source inspection, not inferred safety facts.
"""
import argparse,csv
from pathlib import Path
HERE=Path(__file__).resolve().parent
GROUPS={
 'park':{'panic_smp_self_stop'},
 'external_retry':{'data_push_tail','prb_next_reserve_seq','hrtimer_active','ktime_get_coarse_real_ts64_mg','ring_buffer_record_off','trace_pid_list_is_set','irq_work_claim','inode_maybe_inc_iversion'},
 'pointer_walk':{'trace_array_find','bpf_ksym_find','perf_event_groups_first','perf_event_groups_next','vma_interval_tree_iter_first','vma_interval_tree_iter_next','anon_vma_interval_tree_iter_first','anon_vma_interval_tree_iter_next','__radix_tree_lookup','xas_load','xas_find_marked','xas_find_conflict','xas_find'},
 'bitmask_reduction':{'hrtimer_bases_first'},
 'array_or_bitmap_range':{'pgdat_balanced','folio_pte_batch','pcpu_chunk_refresh_hint','pcpu_next_md_free_region','__zone_watermark_ok','_find_next_bit','_find_next_zero_bit','_find_first_and_bit'},
 'string_sentinel':{'strcspn','strcmp','strchr','rtc_str'},
 'caller_length':{'memcmp','memchr'},
 'callee_work':{'time64_str'},
}
QUESTIONS={
 'park':'Source intentionally does not return; a finite work step must retain parked state.',
 'external_retry':'Source has no numeric retry bound; retain exact retry state and OS context at re-entry.',
 'pointer_walk':'Recover structural progress and source capacity or retain the walk state across complete steps.',
 'bitmask_reduction':'Expose the finite number of source bits; prior U population-count/bit-scan variants still rejected.',
 'array_or_bitmap_range':'Recover source index/capacity bounds and signed-width relations; a machine-width bound alone may be huge.',
 'string_sentinel':'Termination uses contents; retain complete scan semantics and source storage bounds.',
 'caller_length':'Capture the source length relation; do not invent a length cap.',
 'callee_work':'The root has no natural IR loop; retain real callees and attribute their checks separately.',
}

def classify(folder):
    result=[]
    for r in csv.DictReader(open(folder/'canonical-core-boundaries.csv')):
        matching=[g for g,names in GROUPS.items() if r['function'] in names]
        if len(matching)!=1:raise ValueError('source family needs review: '+r['function'])
        result.append(dict(function=r['function'],source_family=matching[0],source_file=r['source_file'],source_line=r['source_line'],natural_ir_loops=r['loops'],constant_max_trip_loops=r['constant_max_trip_loops'],largest_constant_max_trip=r['largest_constant_max_trip'],next_question=QUESTIONS[matching[0]]))
    with (folder/'source-shapes.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]));w.writeheader();w.writerows(result)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--csv-dir',type=Path,default=HERE);a=p.parse_args();classify(a.csv_dir)
