/* SPDX-License-Identifier: GPL-2.0 */
/* BPF-side adapters for the generic, scoped L1 effect kfuncs. */
#ifndef E1_L1_EFFECTS_H
#define E1_L1_EFFECTS_H
#ifndef __ksym
#define __ksym __attribute__((section(".ksyms")))
#endif

extern int bpf_ebpfos_effect_lock(unsigned long) __ksym;
extern int bpf_ebpfos_effect_unlock(unsigned long) __ksym;
extern long bpf_ebpfos_effect_sequence(unsigned long, unsigned int) __ksym;
extern int bpf_ebpfos_effect_wait(unsigned long, unsigned int, unsigned long) __ksym;
extern int bpf_ebpfos_effect_wake(unsigned long, unsigned int, unsigned int) __ksym;
extern int bpf_ebpfos_effect_poll(unsigned long, unsigned int) __ksym;
extern long bpf_ebpfos_effect_copy_from_iter(unsigned long, void *, unsigned int) __ksym;
extern long bpf_ebpfos_effect_copy_to_iter(unsigned long, const void *, unsigned int) __ksym;
extern int bpf_ebpfos_effect_signal_pending(unsigned long) __ksym;
extern int bpf_ebpfos_effect_signal(unsigned long, int) __ksym;
extern int bpf_ebpfos_effect_fasync(unsigned long, int, int) __ksym;
extern int bpf_ebpfos_effect_ref_get(unsigned long) __ksym;
extern int bpf_ebpfos_effect_ref_put(unsigned long) __ksym;
extern unsigned int bpf_ebpfos_effect_file_flags(unsigned long) __ksym;
static __attribute__((always_inline)) inline void e1_effect_void(int result)
{
  /* The native route supplies a valid scope; source void calls lack errors. */
  (void)result;
}

noinline void e1_mutex_lock(unsigned long __arena __arg_arena *p)
{
  E1_CAST_KERN(p);
  e1_effect_void(bpf_ebpfos_effect_lock(*p));
}
noinline void e1_mutex_unlock(unsigned long __arena __arg_arena *p)
{
  E1_CAST_KERN(p);
  e1_effect_void(bpf_ebpfos_effect_unlock(*p));
}
noinline void e1_spin_lock(unsigned long __arena __arg_arena *p)
{
  e1_mutex_lock(p);
}
noinline void e1_spin_unlock(unsigned long __arena __arg_arena *p)
{
  e1_mutex_unlock(p);
}
static __attribute__((always_inline)) inline void e1_poll_wait(struct file __arena __arg_arena *f,
                           unsigned long __arena __arg_arena *p, poll_table *t)
{
  struct e1_wait __arena *w = (void __arena *)p;
  E1_CAST_KERN(w);
  e1_effect_void(bpf_ebpfos_effect_poll(w->lock, w->slot));
}
noinline void e1_wake(unsigned long __arena __arg_arena *p, unsigned int mask)
{
  struct e1_wait __arena *w = (void __arena *)p;
  E1_CAST_KERN(w);
  e1_effect_void(bpf_ebpfos_effect_wake(w->lock, w->slot, mask));
}
noinline void e1_fasync(unsigned long __arena __arg_arena *p,
                        int signal, int band)
{
  E1_CAST_KERN(p);
  e1_effect_void(bpf_ebpfos_effect_fasync(*p, signal, band));
}
noinline int e1_signal_pending(unsigned long task)
{
  return bpf_ebpfos_effect_signal_pending(task);
}
static __attribute__((always_inline)) inline void e1_send_sig(int signal, unsigned long task, int priv)
{
  e1_effect_void(bpf_ebpfos_effect_signal(task, signal));
}

/* Linux's wait macro rechecks its condition after each wake. */
#undef wait_event_interruptible_exclusive
#define wait_event_interruptible_exclusive(w, condition) ({                  \
  struct e1_wait __arena *e1_w = &(w);                                      \
  E1_CAST_KERN(e1_w);                                                       \
  int e1_error = 0;                                                         \
  for (;;) { E1_COND_BREAK();                                               \
    if (condition) break;                                                   \
    long e1_seen = bpf_ebpfos_effect_sequence(e1_w->lock, e1_w->slot);      \
    if (e1_seen < 0) { e1_error = (int)e1_seen; break; }                     \
    if (condition) break;                                                   \
    e1_error = bpf_ebpfos_effect_wait(e1_w->lock, e1_w->slot, e1_seen);      \
    if (e1_error) break;                                                    \
  }                                                                         \
  e1_error;                                                                 \
})

/* At most eight bytes cross per call; the BPF stack word is fully initialized. */
noinline int e1_copy_to_iter(struct page __arena __arg_arena *p,
                             unsigned int off, size_t len,
                             struct iov_iter __arena __arg_arena *it)
{
  E1_CAST_KERN(p); E1_CAST_KERN(it);
  if (off > PAGE_SIZE || len > PAGE_SIZE - off) return 0;
  size_t done = 0;
  for (; done < len;) { E1_COND_BREAK();
    unsigned int n = len - done < 8 ? len - done : 8;
    unsigned char word[8] = {};
#pragma clang loop unroll(full)
    for (int i = 0; i < 8; i++)
      if (i < n) word[i] = p->data[off + done + i];
    long copied = bpf_ebpfos_effect_copy_to_iter(it->handle, word, n);
    if (copied <= 0) break;
    done += copied;
    if (copied < n) break;
  }
  it->count -= done;
  return done;
}
noinline int e1_copy_from_iter(struct page __arena __arg_arena *p,
                               unsigned int off, size_t len,
                               struct iov_iter __arena __arg_arena *it)
{
  E1_CAST_KERN(p); E1_CAST_KERN(it);
  if (off > PAGE_SIZE || len > PAGE_SIZE - off) return 0;
  size_t done = 0;
  for (; done < len;) { E1_COND_BREAK();
    unsigned int n = len - done < 8 ? len - done : 8;
    unsigned char word[8] = {};
    long copied = bpf_ebpfos_effect_copy_from_iter(it->handle, word, n);
    if (copied <= 0) break;
#pragma clang loop unroll(full)
    for (int i = 0; i < 8; i++)
      if (i < copied) p->data[off + done + i] = word[i];
    done += copied;
    if (copied < n) break;
  }
  it->count -= done;
  return done;
}

#endif
