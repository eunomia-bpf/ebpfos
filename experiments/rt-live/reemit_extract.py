#!/usr/bin/env python3
"""Extract full scheduler admission without claiming entry activation."""
import argparse,csv,gzip,hashlib,json,re
from pathlib import Path

def read(path):return gzip.decompress(path.read_bytes()).decode()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['raw','out']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);raw=a.raw
    def table(name,rows):
        with(a.out/name).open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(rows)
    rows=json.loads(read(raw/'preparation/selection.json.gz'));names={r['function']for r in rows}
    loaded=json.loads(read(raw/'kvm-01/preflight/component.json.gz'))
    log=read(raw/'kvm-01/preflight/component.verifier.gz')
    safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe",log))
    assert loaded['rc']==0 and names<=safe and not loaded['verifier_log_full']
    assert read(raw/'kvm-01/preflight/loader.rc.gz').strip()=='0'
    audit=json.loads(read(raw/'preparation/bindings.log.gz').split('\n',1)[1]);calls={r['function']:r for r in audit['functions']}
    coordinates=[];instructions=geps=descriptors=0
    for row in rows:
        report=json.loads(read(raw/'preparation'/('image-'+str(row['id'])+'.log.gz')).split('\n',1)[1])
        instructions+=report['instructions'];geps+=report['changed_geps'];descriptors+=report['changed_descriptors']
        coordinates+=report['coordinates']
    # Repeated annotations of one operation are one storage-coordinate row.
    unique={tuple(sorted(row.items()))for row in coordinates}
    table('coordinates.csv',[dict(row)for row in sorted(unique)])
    controls=[]
    for suite in ['test-image-link','test-field-relocate']:
        for row in csv.DictReader(read(raw/(suite+'.csv.gz')).splitlines()):
            assert row['passed']=='1'
            controls.append(dict(suite=suite,control=row['control'],expected=row.get('expected_success',row.get('expected_match')),
                observed=row.get('observed_success',row.get('observed_match')),
                source_structure_equal=row.get('source_structure_equal',''),passed=row['passed']))
    table('controls.csv',controls)
    fields=list(csv.DictReader(read(raw/'preparation/fields.tsv.gz').splitlines(),delimiter='\t'))
    table('write-authority.csv',fields)
    native=raw/'native/native';assert read(native/'workload.rc.gz').strip()=='0'
    clocks=[]
    for arm,folder in [('native',native),('load_only',raw/'kvm-01/preflight')]:
        before=read(folder/'clock-before.gz').strip();after=read(folder/'clock-after.gz').strip()
        assert before==after=='tsc'
        assert 'Oops:' not in read(folder/'kernel.log.gz') and 'Kernel panic' not in read(folder/'kernel.log.gz')
        clocks.append(dict(arm=arm,clock_before=before,clock_after=after,workload_rc=0 if arm=='native' else '',
            loader_rc=loaded['rc']if arm=='load_only' else '',source_execution=0))
    table('guests.csv',clocks)
    table('functions.csv',[dict(function=row['function'],source_id=row['id'],linked=1,
        independently_checked=int(row['function']in safe),whole_component_loaded=1,
        functions_active_together=0,differential='not_run',native_tsc_median='',compiled_tsc_median='',
        native_tsc_p99='',compiled_tsc_p99='',cost_established=0,
        **{key:calls[row['function']][key]for key in ['internal_direct_calls','native_direct_calls','machine_calls','helper_calls','unresolved_calls']})for row in rows])
    counts=dict(selected_originals=len(rows),originals_checked=len(names&safe),support_checked=len(safe-names),
        linked_library_bodies=len(calls),existing_instruction_sites=audit['descriptor_calls'],
        internal_direct_sites=sum(r['internal_direct_calls']for r in calls.values()),
        native_direct_sites=sum(r['native_direct_calls']for r in calls.values()),
        unresolved_sites=sum(r['unresolved_calls']for r in calls.values()),
        descriptor_binding_failures=len(audit['binding_failures']),source_instructions=instructions,
        changed_geps_in_input_units=geps,changed_descriptors_in_input_units=descriptors,
        source_write_records=len(fields),wait_bit_init_records=sum(r['function']=='wait_bit_init'for r in fields),
        host_controls=len(controls),component_load_rc=loaded['rc'],load_instructions=loaded['load_instructions'],
        verifier_processed_instructions=int(re.search(r'processed (\d+) insns',log)[1]),
        whole_component_loaded=1,functions_active_together=0,differentials_run=0,
        differential_failures_observed=0,functions_with_per_call_cost=0,native_busybox_rc=0)
    assert counts['source_write_records']==842 and counts['wait_bit_init_records']==768
    table('counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
    table('preparation-repeat.csv',json.loads(read(raw/'preparation-repeat.json.gz')))
    print(json.dumps(counts))
if __name__=='__main__':main()
