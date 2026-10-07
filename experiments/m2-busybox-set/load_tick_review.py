"""Independent reported-word checks for the private source load-tick fixture."""
from collections import Counter
from closure_evidence import cases

MASK = (1 << 64)-1
LOAD_FREQ = 1251  # Recorded canonical HZ=250, source 5*HZ+1.


def signed(value):
    return value-(1 << 64) if value & (1 << 63) else value


def expected(selection, seed, exports=False):
    now = (MASK-(seed & 31)) if seed & 128 else seed & 31
    ticks = ((seed >> 5) & 3)*625
    total = ((seed & 15)+((seed >> 4) & 15)-8) & MASK
    active = total if seed & 256 else (((seed >> 7) & 3)-1) & MASK
    tasks = ((seed & 15)-7) & MASK
    initial_active, initial_tasks = active, tasks
    update = (now+(seed & 31)-16) & MASK
    adjust = ((seed >> 4) & 15)-8
    fold_first = (total-adjust-active) & MASK
    fold_second = (2*adjust) & MASK
    if exports:
        active = (total+adjust) & MASK

    def tick(clock, active, tasks, update):
        due = signed((clock-update) & MASK) >= 0
        delta = (total-active) & MASK if due else 0
        return (total if due else active, (tasks+delta) & MASK,
                (update+LOAD_FREQ) & MASK if due else update, due, delta)

    first = tick(now, active, tasks, update)
    second_clock = (now+ticks) & MASK if selection == 0 else now
    final = tick(second_clock, *first[:3])
    # Indices are the archived fixture's sixteen observation words. Global
    # averages and their deadline remain separate native/BPF comparisons.
    values = {4: (now+ticks) & MASK, 5: final[1], 6: first[0], 7: first[1],
              8: first[2], 9: final[0], 10: final[2], 11: seed & 15,
              12: (((seed >> 4) & 15)-8) & MASK, 13: initial_active,
              14: initial_tasks, 15: 0xa5934c7bdef01268 ^ seed}
    if exports:
        values.update({19: fold_first, 20: fold_second})
    return values, {'first_due': first[3], 'second_due': final[3],
                    'first_nonzero_delta': first[4] != 0,
                    'first_negative_delta': signed(first[4]) < 0,
                    'clock_wrap': now+ticks > MASK,
                    **({'first_fold_nonzero': fold_first != 0,
                        'second_fold_nonzero': fold_second != 0} if exports else {})}


def power(exponent, repetitions):
    """Source unsigned-word rounding: wrap before each fixed-point shift."""
    result = 2048
    while repetitions:
        if repetitions & 1:
            result = ((result*exponent+1024) & MASK) >> 11
        repetitions >>= 1
        if repetitions:
            exponent = ((exponent*exponent+1024) & MASK) >> 11
    return result


def export_values(seed, tasks, averages):
    repetitions = 1 << (seed & 31) if seed & 128 else seed >> 4
    offset = MASK if seed & 256 else (seed & 127)*2048
    values = {16+i: ((average+offset) << (seed & 63)) & MASK
              for i, average in enumerate(averages)}
    exponent = power(1884, repetitions)
    active = (tasks*2048) & MASK if signed(tasks) > 0 else 0
    load = averages[0]
    result = (load*exponent+active*(2048-exponent)) & MASK
    if active >= load:
        result = (result+2047) & MASK
    values.update({21: result >> 11, 22: repetitions, 23: offset})
    return values


def review(native_log, bpf_log, exports=False):
    native, bpf = cases(native_log), cases(bpf_log)
    if set(native) != {(selection, seed) for selection in range(2) for seed in range(512)} or native != bpf:
        raise ValueError('missing, repeated or different source tick cases')
    counts = {str(selection): Counter() for selection in range(2)}
    observation_words = 24 if exports else 16
    shifts, repetitions = set(), set()
    for (selection, seed), words in native.items():
        if len(words) != observation_words+2 or words[:2] != (0, 0) or any(v < 0 or v > MASK for v in words[2:]):
            raise ValueError('invalid result, untouched flag or reported-word shape')
        observed, flags = expected(selection, seed, exports)
        if exports:
            # Relational checks use the reported global averages, whose values
            # themselves are checked only by the separate native/BPF oracle.
            observed.update(export_values(seed, observed[5], words[2:5]))
            shifts.add(seed & 63)
            repetitions.add(observed[22])
            flags['power_32_iterations'] = observed[22].bit_length() == 32
        for index, value in observed.items():
            if words[2+index] != value:
                raise ValueError(f'input {(selection, seed)} word {index} disagrees with source accounting')
        counts[str(selection)].update(key for key, present in flags.items() if present)
    return {'paired_cases': len(native), 'differences': 0, 'observation_words_per_case': observation_words,
            'independently_checked_words_per_case': 20 if exports else 12,
            'due_delta_wrap_counts': {key: dict(value) for key, value in counts.items()},
            **({'distinct_defined_shifts': len(shifts), 'distinct_repetition_values': len(repetitions),
                'export_checks_use_reported_averages': True} if exports else {}),
            'scope': 'Archived private fixture reported words and zero untouched flags only; no raw queue snapshot, shared authority or guest SMP atomic proof.'}
