"""Review saved fixture states; numerical test oracles, never product code."""
import sys
from pathlib import Path
from closure_evidence import cases


def paired(native,bpf):
    left=cases(native);right=cases(bpf)
    if set(left)!={(mode,seed) for mode in range(2) for seed in range(512)} or left!=right:
        raise ValueError('missing or different paired cases')
    return left


def byte_words(words):
    return b''.join(word.to_bytes(8,'little') for word in words)


def review_masked(native,bpf):
    rows=paired(native,bpf)
    for (mode,seed),words in rows.items():
        if len(words)!=42 or words[:2]!=(0,0):
            raise ValueError('masked decoder return/layout differs')
        values=words[2:]
        initial=bytearray((seed*13+i*29+(seed>>8))&255 for i in range(40))
        initial[36]=seed&255
        packet=bytes((seed*7+i*31)&255 for i in range(8))
        guard=0xfedcba9876543210^seed
        if (byte_words(values[:5])!=initial or byte_words(values[5:6])!=packet or
                byte_words(values[16:17])!=packet or values[17:24]!=
                (guard,guard,0,0,seed&256,seed,mode) or any(values[24:])):
            raise ValueError('masked input/packet/guard/protocol differs')
        for state in [byte_words(values[6:11]),byte_words(values[11:16])]:
            if any(state[i]!=initial[i] for i in range(40) if i not in {*range(20),36}):
                raise ValueError('masked decoder changed a retained record byte')
    return {'paired_cases':len(rows),'differences':0,'reported_words_per_case':42,
            'independent_packet_cases':512,'alias_packet_cases':512,
            'record_bytes_per_snapshot':40,'snapshots_per_case':3,
            'scope':'All paired initial/intermediate/final record words and outputs agree. Independent review checks fixture inputs, returns, packet/guards, unused outputs and record bytes outside0..19/36. Decoder-written bytes use the separate original-source differential oracle; no independent full decoder theorem, ownership or concurrent packed-field proof.'}


def review_blake(native,bpf,oracle=None):
    if oracle is None:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'p-asm-files'))
        from blake_review import expected_case
        oracle=expected_case
    rows=paired(native,bpf)
    for (mode,seed),words in rows.items():
        if words!=tuple([0,0,*oracle(seed+mode*512)]):
            raise ValueError(f'Blake2s state differs from integer oracle: {mode}/{seed}')
    return {'paired_cases':len(rows),'differences':0,'reported_words_per_case':50,
            'state_bytes_per_case':128,'source_bytes_per_case':256,
            'scope':'Every state/source word under independent bounded integer Blake2s review:1..4 blocks, four increments, counter carry and both finalization flags. Private buffers only; arbitrary contexts, alignment and shared-state switching unproved.'}
