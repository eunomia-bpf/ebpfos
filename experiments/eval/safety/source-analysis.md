# Full-source admission, refusal and retained application state

The successful recipe admits both complete-source memory bodies at220/279
processed instructions, under the unchanged million-instruction limit.
Both have zero field-write rows. Six successful KVM guests pass1659
entry-byte checks and matching transaction/checksum/COW observations.
6 faulty admissions while a healthy memory version is active refuse
with EACCES for invalid scalar access. State and entry bytes remain matched.
The faulty object is the prior retained injected real body, not a newly
compiled C fault. [Admissions](source-admissions.csv), [refusals](source-refusals.csv),
[recovery](source-recovery.csv), [completions](source-completions.csv).

An earlier KVM recipe omitted the existing nullable-use pass. Both new memory
bodies rejected after13 processed instructions, before publication, for
arithmetic on mem_or_null. Only271 entries installed; the controller's
residency check failed with two errors. That run supplies no memory-policy
benefit. Raw: `results/ev-eval-20261016-16-refused/`. Earlier host preparation
failures are also retained. [Unsuccessful recipes](source-recipe-refusals.csv).
The repair restores existing generic passes; no verifier semantics/budget,
field authority or JIT is changed.

After active refusal, a later healthy publication precedes resuming the
client, so no after-refusal old-version execution is inferred. Both native
and compiled controls show5 VMAs while a middle page is writable; native
commit restores matching permissions and3 VMAs. Code rollback is not a
state inverse. Earlier late-limit ENOMEM after rollback remains an observed
limitation; arbitrary faulty-but-admitted code and general recovery are open.
Raw: `results/ev-eval-20261016-16/`. The borrowed Linux7.1.8 #6 image, four vCPUs/2GiB and actual TSC readbacks are retained. This is partial native Linux with the inherited2,048-subprogram cap, versus upstream256, and unchanged million-instruction limit.
