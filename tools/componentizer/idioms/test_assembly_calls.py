#!/usr/bin/env python3
"""Host checks: MC calls versus data, unknown operands and partial decoding."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census', type=Path, required=True)
    args = parser.parse_args()
    fixture = Path(__file__).with_name('assembly_calls_fixture.ll')
    digest = hashlib.sha256(fixture.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory)/'calls.json'
        subprocess.run(['opt-18', '-passes=verify', '-disable-output', fixture], check=True)
        subprocess.run([args.census.resolve(), fixture, output], check=True)
        first = output.read_bytes()
        subprocess.run([args.census.resolve(), fixture, output], check=True)
        assert first == output.read_bytes(), 'nondeterministic census'
        records = json.loads(first)
        sites = {s['function']:s for s in records['inline_sites']}
        for name, symbol in [('direct','preempt_schedule_thunk'), ('plt_call','external_target'),
                             ('alternative','rep_movs_alternative'), ('intel','intel_target')]:
            assert not sites[name]['mc_parse_failed'], (name, sites[name])
            assert [c['symbol'] for c in sites[name]['calls']] == [symbol], (name, sites[name])
            assert not sites[name]['calls'][0]['local_label']
            assert sites[name]['calls'][0]['opcode'].startswith('CALL')
        for name in ['register_call','memory_call','literal_address','arithmetic_target']:
            assert len(sites[name]['calls'])==1 and sites[name]['calls'][0]['symbol']=='', (name,sites[name])
        assert sites['local_label']['calls'][0]['local_label']
        assert sites['data_only']['calls']==[] and sites['data_only']['data_emissions']>0
        assert sites['not_a_call']['calls']==[]
        assert sites['not_a_call']['branches'][0]['symbol']=='jump_target'
        assert sites['not_a_call']['branches'][0]['kind']=='unconditional_branch'
        assert sites['conditional_jump']['branches'][0]['symbol']=='condition_target'
        assert sites['conditional_jump']['branches'][0]['kind']=='conditional_branch'
        assert sites['indirect_jump']['branches'][0]['symbol']==''
        assert sites['unknown_instruction']['mc_parse_failed']
        assert [c['symbol'] for c in sites['unknown_instruction']['calls']]==['retained_target']
        assert sites['unexpanded']['unexpanded_template']
        assert not any(c['symbol'] for c in sites['unexpanded']['calls'])
        assert sites['mixed_template']['unexpanded_template']
        assert [c['symbol'] for c in sites['mixed_template']['calls']]==['literal_target']
        assert [c['symbol'] for c in records['module_assembly']['calls']]==['module_target']
    assert hashlib.sha256(fixture.read_bytes()).hexdigest()==digest, 'source IR changed'
    print('16 inline cases + module call, unknown/partial/data controls, deterministic output and unchanged input: pass')


if __name__ == '__main__':
    main()
