# The word-field rule dereferenced a register it had just cleared

Census 953 (`raw/verified-census-20261118T111530Z`) reported all 31,693 rows
`incomplete`. It is not a measurement: every one of its 17 batches lost its
load worker to the same kernel oops.

## The oops

`guests/batch-000/failed-load-1795000555581966445/run-serial.log.gz`, first
fault, on `object-0_99.o`:

```
BUG: kernel NULL pointer dereference, address: 00000000000000a8
CPU: 3 UID: 0 PID: 67 Comm: image_export Not tainted 7.1.8+ #1 PREEMPTLAZY
RIP: 0010:btf_type_skip_modifiers+0x0/0xa0
CR2: 00000000000000a8
Call Trace:
 __btf_int_word_field+0x26/0x280
 check_ptr_to_btf_access+0x13af/0x1440
 check_mem_access+0xc5f/0xf90
 check_load_mem+0xc9/0x130
 do_check_common+0x17fb/0x1b90
```

The same trace repeats on the retry (`PID 68`, `Oops: [#2]`, `Tainted: [D]`),
and the worker is gone: `AOT load stopped object-0_99.o: load worker ended
during this load (signal 9)`.

Scale: **all 17 batches** have a `failed-load-*` directory, and across them
the fault appears **199 times**. The first crashing object differs in every
batch (`object-0_99.o`, `object-0_4092.o`, `object-0_6141.o`, ...), so the
rule is not tripped by one unlucky function: it is tripped wherever a
`rN = *(u64 *)(rN + 0)` load lands on a struct field. Once the worker dies the
objects after it in that guest get no verdict, which is why every batch
returned zero verdicts and `entries.csv` is 31,693 `incomplete`.

## Where the NULL came from

Two instructions into the image:

```
ffffffff813b48f0 <btf_type_skip_modifiers>:
ffffffff813b48f0:  mov  0xa8(%rdi),%ecx
```

`0xa8` is the offset of `btf->start_id`, and `%rdi` is the first argument
(`btf`). CR2 = 0xa8 with RDI = 0 in the oops register dump: the argument
itself was NULL, so the crash is at the argument, not inside the type table.

`check_ptr_to_btf_access+0x13af` is the call the positive path makes:

```
ffffffff813809f3:  mov  0x30(%rsp),%rax     ; reg
ffffffff813809f8:  mov  (%rax),%rdi         ; reg->btf
ffffffff813809fb:  mov  0x8(%rax),%esi      ; reg->btf_id
ffffffff81380a0a:  call __btf_int_word_field
```

`reg` there is `regs + regno`, the pointer the access reads through. Three
lines earlier the same function called

```c
ret = mark_btf_ld_reg(env, regs, value_regno, ret, reg->btf, btf_id, flag);
```

and for `SCALAR_VALUE` that is `mark_reg_unknown(env, regs, value_regno)`,
which runs `bpf_mark_reg_unknown_imprecise()`:

```c
memset(reg, 0, offsetof(struct bpf_reg_state, var_off));
```

`btf` and `btf_id` sit in the union that precedes `var_off` in
`struct bpf_reg_state`, so the memset clears them. When the load's
destination is the register it reads through - `r1 = *(u64 *)(r1 + 0)`, which
is the shape `list_for_each_entry` and similar walks lower to - `value_regno ==
regno` and the memset clears the very register the next statement reads
`reg->btf` from. The btf pointer becomes NULL and the word-field test
dereferences it.

## Why census 950 never saw it

The rule entered the image at 09:13 (`b29602c77`), was extended at 09:39
(`eb4b678bc`), and the only full census after that is 953, the one that died.
950 ran at 04:02, four hours before the rule existed. So the rule's "950
measurement" - 555 of 1,435 scalar rows read a pointer-width integer - is a
measurement of the *family*, made against the old image; the rule itself had
never been through a full census.

## The fix

Two changes, both in the same commit (`874866b96`):

1. `check_ptr_to_btf_access` reads the entry snapshot for the word-field test:

   ```c
   struct bpf_reg_state source = *reg;   /* declared at function entry */
   ...
   btf_int_word_field(source.btf, source.btf_id, off, size)
   ```

   `source` is taken before any marking, and it is already the source of the
   neighbouring `source.type & PTR_UNTRUSTED` test in the same expression, so
   the two now agree about which register state the access was checked
   against. Both call sites (negative branch 9398, positive path 9628) use it.

2. `__btf_int_word_field()` refuses before its first dereference:

   ```c
   if (!btf || !id)
           return false;
   ```

   `btf_type_by_id()` walks `btf->base_btf` while `type_id < btf->start_id`,
   so id 0 and a NULL `btf` both chase a NULL. `reg->btf` is legitimately
   NULL for `PTR_TO_MEM`, which is one of the two base types this function
   accepts, so the guard belongs in the helper and not only at the call site.

## Replay on the rebuilt image

Job 954 rebuilt Native from `520ef44cd` (image 5,018,624 B, 11:58:42). Each
replay loads the retained object in one guest with that image.

| object | function | census 950 | census 953 | rebuilt image |
|---|---|---|---|---|
| object-0_99.o | vmscape_update_mitigation | verified | worker died | **verified** |
| object-0_6141.o | flush_all_cpus_locked | verified | worker died | **verified** |
| object-0_1317.o | rb_erase | rejected (`mem access 'scalar'`) | worker died | rejected, 232 `trusted_ptr_or_null_` |

No guest returned an oops, and every replay's `loader_rc` was 0. `rb_erase`
now walks past the read the rule marks and stops at the nullable family
(`_or_null_`, 1,116 rows in census 950), which is a different mechanism.

## What the fix does not change

The rule still marks exactly the reads it marked before: a full-word read
whose byte range is exactly one pointer-width integer member of the accessed
type. It changes which register state supplies the type (`source`, the entry
state) and stops a NULL walk. No admission is widened, and no new check exists
on any call path.