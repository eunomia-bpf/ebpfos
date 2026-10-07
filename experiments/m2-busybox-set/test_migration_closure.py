"""Host checks that incomplete or mismatching guest evidence is not reported."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("migration_report", Path(__file__).with_name("run-migration-closure.py"))
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def records(round_trip=False,reorder=False,nonzero_default=False):
    lines = []
    for seed in range(768):
        mode = seed % 12
        result = 0xffffffea if 1 <= mode <= 7 and (not reorder or seed>=384) else 0
        state = [0] * 40
        state[30 if round_trip else 24], state[35 if round_trip else 29] = mode, result
        if reorder:
            original=lambda byte: ((seed*37+byte*13)^(seed>>3))&255
            current=lambda byte: original(16+(byte^4))^((0x5a+seed+byte*3)&255)
            target={5:96,6:97,7:95,8:104,9:88,10:105,11:87}.get(mode,16)
            data=bytearray(original(byte) for byte in range(240))
            phase=seed//384
            if phase:
                data[96:104]=bytes(current(byte) for byte in range(8))
                if not result:data[target:target+8]=bytes(current(byte^4) for byte in range(8))
            else:data[96:104]=bytes(original(16+(byte^4)) for byte in range(8))
            state[:30]=[int.from_bytes(data[i:i+8],'little') for i in range(0,240,8)]
            state[31:35]=[96,target,7 if mode==1 else 8,7 if mode==2 else 8] if phase else [16,96,8,8]
            state[39]=phase
        else:
            original=lambda byte: ((seed*37+byte*13)^(seed>>3))&255
            count=240 if round_trip else 192
            data=bytearray(original(byte) for byte in range(count))
            if round_trip:
                current=lambda byte: original(16+byte)^((0x5a+seed+byte*3)&255)
                target={5:96,6:104,7:88,8:168,9:32,10:169,11:31}.get(mode,16)
                data[96:160]=bytes(current(byte) for byte in range(64))
                data[160:168]=bytes((0xa7+seed+byte*7)&255 for byte in range(160,168))
                if not result:data[target:target+64]=bytes(current(byte) for byte in range(64))
                state[31:35]=[96,target,71 if mode==1 else 72,63 if mode==2 else 64]
            else:
                target={5:16,6:24,7:8,8:80,9:16,10:81,11:16}.get(mode,96)
                source={9:88,11:89}.get(mode,16)
                if not result:
                    data[target:target+64]=bytes(original(source+byte) for byte in range(64))
                    default=0xfedcba9876543210 if nonzero_default else 0
                    data[target+64:target+72]=default.to_bytes(8,'little')
                state[25:29]=[source,target,63 if mode==1 else 64,71 if mode==2 else 72]
            state[:count//8]=[int.from_bytes(data[i:i+8],'little') for i in range(0,count,8)]
        lines.extend([f"CASE 0 {seed} {result}",
            f"STATE 0 {seed} " + " ".join(f"{word:016x}" for word in state)])
    return "\n".join(lines)


def widening_records():
    lines=[]
    for seed in range(768):
        mode,phase=seed%12,seed//384
        bad=bool(phase and (1<=mode<=7 or (seed//12)%4>=2))
        result=0xffffffea if bad else 0
        data=bytearray(((seed*37+i*13)^(seed>>3))&255 for i in range(240))
        t,v=(int.from_bytes(data[i:i+4],'little') for i in (16,20))
        if phase:
            t^=(0x5a000000+seed*17)&0xffffffff;v^=(0xa7000000+seed*31)&0xffffffff
            kind=(seed//12)%4
            if kind==1:t,v=0,0xffffffff
            if kind==2:t|=1<<40
            if kind==3:v|=1<<40
        data[96:112]=t.to_bytes(8,'little')+v.to_bytes(8,'little')
        target={5:96,6:97,7:95,8:112,9:88,10:113,11:87}.get(mode,16)
        if phase and not bad:data[target:target+8]=t.to_bytes(4,'little')+v.to_bytes(4,'little')
        state=[int.from_bytes(data[i:i+8],'little') for i in range(0,240,8)]+[0]*10
        state[30]=mode;state[35]=result;state[39]=phase
        state[31:35]=[96,target,15 if mode==1 else 16,7 if mode==2 else 8] if phase else [16,96,8,16]
        lines.extend([f'CASE 0 {seed} {result}',f'STATE 0 {seed} '+' '.join(f'{word:016x}' for word in state)])
    return '\n'.join(lines)


def removal_records():
    lines=[]
    for seed in range(768):
        mode,phase=seed%12,seed//384
        result=0xffffffea if phase and 1<=mode<=7 else 0
        data=bytearray(((seed*37+i*13)^(seed>>3))&255 for i in range(240))
        retained=bytes(data[16+i]^(((0x5a+seed+i*3)&255) if phase else 0) for i in range(4))
        data[96:100]=retained
        target={5:96,6:97,7:95,8:100,9:88,10:101,11:87}.get(mode,16)
        if phase and not result:data[target:target+8]=retained+b'\xd4\xc3\xb2\xa1'
        state=[int.from_bytes(data[i:i+8],'little') for i in range(0,240,8)]+[0]*10
        state[30]=mode;state[35]=result;state[39]=phase
        state[31:35]=[96,target,3 if mode==1 else 4,7 if mode==2 else 8] if phase else [16,96,8,4]
        lines.extend([f'CASE 0 {seed} {result}',f'STATE 0 {seed} '+' '.join(f'{word:016x}' for word in state)])
    return '\n'.join(lines)


class MigrationEvidence(unittest.TestCase):
    def test_removed_field_recreation_and_current_retained_values(self):
        data=removal_records();summary=report.compare(data,data,True,remove=True)
        self.assertEqual(summary['full_forward_remove_checks'],384)
        self.assertEqual(summary['successful_projections'],160)
        self.assertEqual(summary['declared_reverse_field_defaults'],{'v':'2712847316'})

    def test_removed_field_common_mode_snapshot_default_and_guard_corruption(self):
        data=removal_records()
        for seed,word in [(0,12),(0,29),(384,2),(384,12),(385,2),(392,13),(767,32)]:
            changed=data.splitlines();line=2*seed+1;words=changed[line].split()
            words[3+word]=f'{int(words[3+word],16)^1:016x}';changed[line]=' '.join(words)
            with self.assertRaisesRegex(ValueError,'independent'):
                report.compare('\n'.join(changed),'\n'.join(changed),True,remove=True)
    def test_widen_full_width_and_current_state_range(self):
        evidence=widening_records()
        summary=report.compare(evidence,evidence,True,widen=True)
        self.assertEqual(summary['full_forward_widen_checks'],384)
        self.assertEqual(summary['successful_projections'],80)
        self.assertEqual(summary['nonrepresentable_current_value_cases_without_target_writes'],80)

    def test_widen_common_mode_corruption_and_partial_write(self):
        evidence=widening_records()
        # Widened upper bits, guard byte, current-state high bits, rejected
        # target's first member, success's last member, and metadata.
        for seed,position in [(0,12),(0,29),(384,13),(408,2),(384,2),(767,32)]:
            changed=evidence.splitlines();words=changed[2*seed+1].split()
            words[3+position]=f'{int(words[3+position],16)^1:016x}'
            changed[2*seed+1]=' '.join(words)
            with self.assertRaisesRegex(ValueError,'independent'):
                report.compare('\n'.join(changed),'\n'.join(changed),True,widen=True)

    def test_complete_records(self):
        self.assertEqual(report.compare(records(), records())["paired_cases"], 768)

    def test_return_or_post_state_difference(self):
        for replacement in ("CASE 0 0 1", "STATE 0 0 " + "0000000000000001 " * 39 + "0000000000000000"):
            changed = records().splitlines()
            changed[0 if replacement.startswith("CASE") else 1] = replacement
            with self.assertRaises(ValueError): report.compare(records(), "\n".join(changed))

    def test_missing_or_duplicate_records_even_if_both_guests_match(self):
        for changed in ("\n".join(records().splitlines()[:-2]), records() + "\nCASE 0 0 0"):
            with self.assertRaises(ValueError): report.compare(changed, changed)

    def test_independent_specification_failure_even_if_guests_match(self):
        changed = records().splitlines()
        words = changed[1].split()
        words[3 + 30] = "0000000000000001"
        changed[1] = " ".join(words)
        with self.assertRaises(ValueError): report.compare("\n".join(changed), "\n".join(changed))

    def test_reverse_projection_checks_current_state_and_forward_result(self):
        self.assertEqual(report.compare(records(True), records(True), True)["successful_projections"],320)
        for position in (36,37,38):
            changed=records(True).splitlines()
            words=changed[1].split()
            words[3+position]="0000000000000001"
            changed[1]=" ".join(words)
            with self.assertRaises(ValueError): report.compare("\n".join(changed),"\n".join(changed),True)
    def test_nonzero_default_and_independent_byte_checks(self):
        evidence=records(nonzero_default=True)
        self.assertEqual(report.compare(evidence,evidence,nonzero_default=True)
            ['declared_integer_default'],'18364758544493064720')
        # Common-mode corruption or ignored default must still be caught.
        for seed,position in [(0,20),(8,18),(9,0),(11,23),(3,0)]:
            changed=evidence.splitlines()
            words=changed[2*seed+1].split()
            words[3+position]=f'{int(words[3+position],16)^1:016x}'
            changed[2*seed+1]=' '.join(words)
            with self.assertRaisesRegex(ValueError,'independent'):
                report.compare('\n'.join(changed),'\n'.join(changed),nonzero_default=True)
        with self.assertRaisesRegex(ValueError,'independent'):
            report.compare(records(),records(),nonzero_default=True)
    def test_pure_reorder_requires_independent_forward_check(self):
        self.assertEqual(report.compare(records(True,True),records(True,True),True,True)
                         ['pure_reorder_full_forward_checks'],384)
        for seed in (0,384,767):
            for position in (0,11,29,31):
                changed=records(True,True).splitlines()
                row=2*seed+1
                words=changed[row].split()
                words[3+position]=f'{int(words[3+position],16)^1:016x}'
                changed[row]=' '.join(words)
                with self.assertRaisesRegex(ValueError,'independent'):
                    report.compare('\n'.join(changed),'\n'.join(changed),True,True)



if __name__ == "__main__": unittest.main()
