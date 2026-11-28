"""One untimed first-arm replay with the published page-lifecycle component."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from experiments.perf.realtime.run import collect_ros2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree', type=Path, required=True)
    p.add_argument('--applications', type=Path, required=True)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--prepare-only', action='store_true')
    a = p.parse_args()
    config = json.loads(a.config.read_text())
    config.update(loop_mode='workloads', bootstrap_package=str(a.package),
                  page_lifecycle_ring=True)
    a.out.mkdir(parents=True, exist_ok=True)
    record = dict(untimed=True, image_build=False, original_first_arm=True,
                  question='Which retained ptview page is returned before the PCP unlink fails?',
                  sequence='existing printk ring sequence from /dev/kmsg', config=config)
    (a.out/'diagnostic.json').write_text(json.dumps(record, indent=2)+'\n')
    collect_ros2(a.tree, a.applications, a.out/'00-native-workloads', 'native',
                 config, interference=True, keep_failed=True, prepare_only=a.prepare_only)


if __name__ == '__main__':
    main()


def lifecycle_report(out):
    """Retain ring/register correspondence without printing guest error text."""
    import gzip
    import re
    from collections import Counter
    arm = Path(out)/'00-native-workloads'
    path = arm/'run-serial.log.gz'
    text = gzip.decompress(path.read_bytes()).decode(errors='replace')
    lines = text.splitlines()
    events = {}
    pattern = re.compile(r'\d+,(\d+),\d+,[^;]*;PTVIEW ([\w.]+) pfn=([0-9a-f]+) page=([0-9a-f]+) cpu=(\d+) owner=([0-9a-f]+)')
    for line in lines:
        m = pattern.search(line)
        if m:
            seq, function, pfn, page, cpu, owner = m.groups()
            events[int(seq)] = dict(sequence=int(seq), function=function,
                pfn=int(pfn,16), page=int(page,16), cpu=int(cpu), owner=int(owner,16))
    pcp_snapshots, node_snapshots = [], []
    prefix_pattern = re.compile(r'\d+,(\d+),\d+,[^;]*;')
    pcp_pattern = re.compile(r'PTVIEW_PCP ([\w.]+) owner=([0-9a-f]+) cpu=(\d+) index=(\d+) head=([0-9a-f]+) first=([0-9a-f]+)')
    node_pattern = re.compile(r'PTVIEW_NODE ([\w.]+) owner=([0-9a-f]+) page=([0-9a-f]+) next=([0-9a-f]+) prev=([0-9a-f]+)')
    for line in lines:
        prefix = prefix_pattern.search(line)
        if not prefix:
            continue
        sequence = int(prefix[1])
        m = pcp_pattern.search(line)
        if m:
            phase, owner, cpu, index, head, first = m.groups()
            owner = int(owner,16)
            roots = [e for e in events.values() if e['function']=='ebpfos_ptview_bind.root'
                     and e['owner']==owner and e['sequence']<sequence]
            root = max(roots,key=lambda e:e['sequence']) if roots else None
            pcp_snapshots.append(dict(sequence=sequence,phase=phase,owner=owner,
                cpu=int(cpu),index=int(index),head=int(head,16),first=int(first,16),
                root_sequence=root['sequence'] if root else None,
                root_at_head=(int(first,16)==root['page']+8) if root else None))
        m = node_pattern.search(line)
        if m:
            phase, owner, page, next_page, prev_page = m.groups()
            node_snapshots.append(dict(sequence=sequence,phase=phase,owner=int(owner,16),
                page=int(page,16),next=int(next_page,16),prev=int(prev_page,16)))
    frames = []
    for index, line in enumerate(lines):
        m = re.search(r'RIP:.*\b(__rmqueue_pcplist)\+0x([0-9a-f]+)',line)
        if not m:
            continue
        prefix = re.search(r'\d+,(\d+),\d+,[^;]*;',line)
        sequence = int(prefix[1]) if prefix else None
        registers = {}
        for following in lines[index+1:index+17]:
            if 'Call Trace:' in following:
                break
            registers.update((n,int(v,16)) for n,v in re.findall(
                r'\b(RAX|RBX|RCX|RDX|RSI|RDI|RBP|R0[89]|R1[0-5]): ([0-9a-f]{16})',following))
        matches = []
        for event in events.values():
            if sequence is not None and event['sequence'] >= sequence:
                continue
            for register, value in registers.items():
                # page->pcp_list shares the first union after flags. Include
                # adjacent descriptor words as candidates, never as proof.
                delta = value-event['page']
                if delta in (0,8,16):
                    matches.append(dict(register=register, descriptor_offset=delta,
                                        event=event))
        frames.append(dict(function=m[1], offset=m[2], ring_sequence=sequence,
                           registers=registers, page_correspondences=matches))
    result = dict(serial_lines=len(lines), ring_records=len(events),
        functions=dict(Counter(e['function'] for e in events.values())),
        completion_markers=text.count('RT_COMPONENT_COMPLETE'),
        events=list(events.values()), allocator_frames=frames,
        pcp_snapshots=pcp_snapshots, node_snapshots=node_snapshots,
        boundary='Address correspondence is a candidate; instruction/register and owner lifetime establish the writer.')
    (Path(out)/'lifecycle.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(ring_records=len(events), allocator_frames=len(frames),
                          matched_addresses=sum(len(x['page_correspondences']) for x in frames),
                          pcp_snapshots=len(pcp_snapshots), node_snapshots=len(node_snapshots),
                          root_at_head=sum(x['root_at_head'] is True for x in pcp_snapshots))))
    return result
