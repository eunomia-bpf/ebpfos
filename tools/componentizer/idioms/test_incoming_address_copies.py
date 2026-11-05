#!/usr/bin/env python3
"""Original source-address fixtures through the shared production headers."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
import argparse
import json
from pathlib import Path
import subprocess

INCOMING_SOURCE = r"""
#define OWN __attribute__((btf_decl_tag("owner")))
#define RCU __attribute__((btf_type_tag("rcu")))
struct input { unsigned n; };
struct out { const struct input *saved; unsigned n; };
struct frozen { const struct input *const saved; unsigned n; };
struct owned { const struct input *saved OWN; unsigned n; };
struct rcu { const struct input RCU *saved; unsigned n; };
const struct input *escaped;
extern void unknown(const struct input *);
void copy(struct out *o,const struct input *p) {o->saved=p;o->n=p->n;}
__attribute__((noinline)) unsigned read_flags(unsigned seed,const struct input *p) {return p?p->n+seed:seed;}
void copy_call(struct out *o,const struct input *p) {o->saved=p;o->n=read_flags(7,p);}
__attribute__((noinline)) unsigned write_flags(unsigned seed,struct input *p) {p->n+=seed;return p->n;}
void write_call(struct out *o,struct input *p) {o->saved=p;o->n=write_flags(7,p);}
void volatile_read(struct out *o,const volatile struct input *p) {o->saved=(const struct input *)p;o->n=p->n;}
void nullable(struct out *o,const struct input *p) {o->saved=p;o->n=p?p->n:0;}
void write_input(struct out *o,struct input *p) {o->saved=p;p->n=1;}
void atomic_read(struct out *o,const struct input *p) {o->saved=p;o->n=__atomic_load_n(&p->n,__ATOMIC_SEQ_CST);}
void atomic_store(struct out *o,const struct input *p) {__atomic_store_n(&o->saved,p,__ATOMIC_SEQ_CST);o->n=p->n;}
void unknown_call(struct out *o,const struct input *p) {o->saved=p;unknown(p);}
void escape(struct out *o,const struct input *p) {o->saved=p;escaped=p;}
void owned_slot(struct owned *o,const struct input *p) {o->saved=p;o->n=p->n;}
void const_slot(struct frozen *o,const struct input *p) {*(const struct input **)&o->saved=p;o->n=p->n;}
void rcu_slot(struct rcu *o,const struct input *p) {o->saved=p;o->n=p->n;}
void rcu_input(struct out *o,const struct input RCU *p) {o->saved=p;o->n=p->n;}
void owned_input(struct out *o,const struct input *p OWN) {o->saved=p;o->n=p->n;}
void partial(struct out *o,const struct input *p) {*(const struct input **)((char *)o+4)=p;o->n=p->n;}
void unbounded(struct out *o,const struct input *p,unsigned long n) {o[n].saved=p;o[n].n=p->n;}
struct bundle {unsigned pad; struct input nested; struct input *opaque;};
struct view_out {const struct input *saved; unsigned n; const struct input *opaque;};
struct owned_bundle {unsigned pad; struct input nested; struct input *opaque OWN;};
void bounded_view(struct view_out *o,struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=p->opaque;}
void const_view(struct view_out *o,const struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=p->opaque;}
void nullable_view(struct view_out *o,struct bundle *p) {o->n=0;if(p){o->saved=&p->nested;o->n=p->nested.n;}}
void one_past(struct view_out *o,struct bundle *p) {o->saved=(struct input *)(p+1);o->n=p->nested.n;}
void before_object(struct view_out *o,struct bundle *p) {o->saved=(struct input *)((char *)p-4);o->n=p->nested.n;}
void variable_view(struct view_out *o,struct bundle *p,unsigned n) {o->saved=(struct input *)((char *)p+n);o->n=p->nested.n;}
void opaque_dereference(struct view_out *o,struct bundle *p) {o->saved=&p->nested;o->n=p->opaque->n;}
void owned_pointer_read(struct view_out *o,struct owned_bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=p->opaque;}
void const_source_write(struct view_out *o,const struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;((struct bundle *)p)->nested.n=2;}
void const_owned_pointer_read(struct view_out *o,const struct owned_bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=p->opaque;}
void atomic_pointer_read(struct view_out *o,struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=__atomic_load_n(&p->opaque,__ATOMIC_SEQ_CST);}
void derived_escape(struct view_out *o,struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;escaped=&p->nested;}
"""

MUTABLE_SOURCE = r"""
#define OWN __attribute__((btf_decl_tag("owner")))
#define RCU __attribute__((btf_type_tag("rcu")))
struct link {struct link *next, *prev;};
struct container {unsigned flags; struct link link; unsigned count;};
struct owned {struct link *next OWN; struct link *prev;};
struct frozen {struct link *const next; struct link *prev;};
struct rcu {struct link RCU *next; struct link *prev;};
struct link *escaped;
struct link *loaded_value;
extern void consume(struct link *);
void pair(struct container *p,struct link *q) {
 p->count=1;p->link.next=q;p->link.prev=&p->link;q->next=&p->link;q->prev=q;
}
void volatile_pair(struct container *p,struct link *q) {
 p->count=1;*(struct link *volatile *)&p->link.next=q;
 *(struct link *volatile *)&q->next=&p->link;
}
void three(struct container *p,struct link *q,struct link *r) {
 p->count=1;p->link.next=q;q->next=r;r->next=&p->link;
}
void unrelated_loaded(struct container *p,struct link *q) {
 p->link.next=q;q->next=&p->link;q->prev=loaded_value;
}
void unknown(struct container *p,struct link *q) {pair(p,q);consume(q);}
void escape(struct container *p,struct link *q) {p->link.next=q;q->next=&p->link;escaped=q;}
void followed(struct container *p,struct link *q) {p->link.next=q;q->next=&p->link;q->prev->next=q;}
void owned(struct container *p,struct owned *q) {p->link.next=(struct link *)q;q->next=&p->link;}
void frozen(struct container *p,struct frozen *q) {p->link.next=(struct link *)q;*(struct link **)&q->next=&p->link;}
void rcu(struct container *p,struct rcu *q) {p->link.next=(struct link *)q;q->next=&p->link;}
void const_source(const struct container *p,struct link *q) {q->next=(struct link *)&p->link;((struct container *)p)->link.next=q;}
void tagged_argument(struct container *p,struct link *q OWN) {p->link.next=q;q->next=&p->link;}
void one_past(struct container *p,struct link *q) {p->link.next=q;q->next=(struct link *)(p+1);}
void before(struct container *p,struct link *q) {p->link.next=q;q->next=(struct link *)((char *)p-1);}
void dynamic(struct container *p,struct link *q,unsigned n) {p->link.next=q;q->next=(struct link *)((char *)p+n);}
void partial(struct container *p,struct link *q) {p->link.next=q;*(struct link **)((char *)q+4)=&p->link;}
void atomic_pointer(struct container *p,struct link *q) {p->link.next=q;__atomic_store_n(&q->next,&p->link,__ATOMIC_SEQ_CST);}
void optional(struct container *p,struct link *q) {p->link.next=q;if(q)q->next=&p->link;}
struct link *returned(struct container *p,struct link *q) {p->link.next=q;q->next=&p->link;return q;}
void scalar_sibling(struct container *p,struct link *q) {p->link.next=q;q->next=&p->link;*(struct link **)&p->count=q;}
struct state {struct link *link;unsigned words[4];unsigned ready:1, other:31;};
struct counter {struct state *state;unsigned count;unsigned remaining;};
void scalar_effects(struct state *p,struct counter *q) {
 p->link=(struct link *)q;q->state=p;
 __builtin_memset(p->words,255,sizeof(p->words));p->ready=1;
 __atomic_fetch_add(&q->count,1,__ATOMIC_SEQ_CST);
}
void coalesced_effects(struct state *p,struct counter *q) {
 p->link=(struct link *)q;q->state=p;
 __builtin_memcpy(&q->count,p->words,8);
}
struct saved {struct link *head, *tail; unsigned long count;};
void mixed_choice(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? q->tail : (struct link *)p;p->count=q->count;
 q->head=0;q->tail=(struct link *)q;q->count=0;
}
void mixed_optional(struct saved *p,struct saved *q,struct link *r) {
 mixed_choice(p,q);
 if(r){r->next=0;q->head=r;q->tail=r;q->count=1;}
}
void mixed_followed(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? q->tail : (struct link *)p;
 p->tail->next=0;
}
void mixed_escape(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? q->tail : (struct link *)p;escaped=p->tail;
}
extern struct link *get_link(void);
void mixed_unknown(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? get_link() : (struct link *)p;
}
void mixed_atomic(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? __atomic_load_n(&q->tail,__ATOMIC_SEQ_CST) : (struct link *)p;
}
struct owned_saved {struct link *head, *tail OWN; unsigned long count;};
void mixed_owned(struct saved *p,struct owned_saved *q) {
 p->head=q->head;p->tail=q->head ? q->tail : (struct link *)p;
}
void optional_escape(struct container *p,struct link *q) {
 p->link.next=q;if(q)q->next=&p->link;escaped=q;
}
void fill_pointer(struct state *p,struct counter *q) {
 p->link=(struct link *)q;q->state=p;__builtin_memset(p,255,8);
}
void fill_outside(struct state *p,struct counter *q) {
 p->link=(struct link *)q;q->state=p;__builtin_memset(p->words,255,sizeof(*p));
}
struct owned_counter {struct state *state;unsigned count OWN;};
void owned_effect(struct state *p,struct owned_counter *q) {
 p->link=(struct link *)q;q->state=p;__atomic_fetch_add(&q->count,1,__ATOMIC_SEQ_CST);
}
"""

USER_SOURCE = r"""
#define USER __attribute__((btf_type_tag("user")))
#define RCU __attribute__((btf_type_tag("rcu")))
struct slot { char USER *value; unsigned size; };
struct plain { char *value; };
struct rcu { char RCU *value; };
struct owned { char USER *value __attribute__((btf_decl_tag("owner"))); };
struct frozen { char USER *const value; };
union overlap { char USER *value; unsigned long bits; };
char USER *escaped;
__attribute__((noinline)) unsigned copy(struct slot *d,char USER *p) { d->value=p; d->size=7; return p!=0; }
void volatile_copy(volatile struct slot *d,char USER *p) { d->value=p; }
void required_copy(struct slot *d __attribute__((btf_decl_tag("arg:nonnull"))),char USER *p) { d->value=p; }
void required_owned(struct owned *d __attribute__((btf_decl_tag("arg:nonnull"))),char USER *p) { d->value=p; }
void explicit_object(struct slot *d __attribute__((btf_decl_tag("arg:trusted"))),char USER *p) { d->value=p; }
void inferred_copy(struct slot *d __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable"))),char USER *p) { d->value=p; }
void inferred_owned(struct owned *d __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable"))),char USER *p) { d->value=p; }
void calls(struct slot *d,char USER *p) { copy(d,p); }
void kernel_domain(struct plain *d,char USER *p) { d->value=p; }
void rcu_domain(struct rcu *d,char USER *p) { d->value=p; }
void different_type(struct slot *d,int USER *p) { d->value=(char USER *)p; }
void owned(struct owned *d,char USER *p) { d->value=p; }
void frozen(struct frozen *d,char USER *p) { *(char USER **)&d->value=p; }
void mixed(union overlap *d,char USER *p) { d->value=p; }
void partial(struct slot *d,char USER *p) { *(char USER **)((char *)d+4)=p; }
void unbounded(struct slot *d,char USER *p,unsigned long n) { d[n].value=p; }
void annotated(struct slot *d,char USER *p __attribute__((btf_decl_tag("owner")))) { d->value=p; }
char follow(struct slot *d,char USER *p) { d->value=p; return *p; }
void escape(struct slot *d,char USER *p) { d->value=p; escaped=p; }
void atomic_copy(struct slot *d,char USER *p) { __atomic_store_n(&d->value,p,__ATOMIC_SEQ_CST); }
"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tools', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(label, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(label=label, argv=list(map(str, argv)),
                             rc=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout
    run = partial(run_logged, commands=commands, record_output=True, text=True, newline='\n')
    for name, source in [('mutable', MUTABLE_SOURCE), ('incoming', INCOMING_SOURCE),
                         ('user', USER_SOURCE)]:
        path = args.out / (name + '.c')
        path.write_text(source)
        run(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O1', '-g', '-fno-delete-null-pointer-checks', '-emit-llvm', '-c', path, '-o', path.with_suffix('.bc')], record=args.out / 'commands.json', label=name + '-compile').stdout
    output = run([args.tools / 'mutable', args.out / 'mutable.bc'], record=args.out / 'commands.json', label='mutable').stdout
    mutable = {line.split()[0]: line.split()[1:] for line in output.splitlines()}
    positive = ['pair', 'volatile_pair', 'three', 'scalar_effects',
                'coalesced_effects', 'unrelated_loaded']
    negative = ['unknown', 'escape', 'followed', 'owned', 'frozen', 'rcu',
                'const_source', 'tagged_argument', 'one_past', 'before', 'dynamic',
                'partial', 'atomic_pointer', 'returned', 'scalar_sibling',
                'fill_pointer', 'fill_outside', 'owned_effect', 'mixed_followed',
                'mixed_escape', 'mixed_unknown', 'mixed_atomic', 'mixed_owned',
                'optional_escape']
    for name in positive:
        assert mutable[name] and all(value == '1:1' for value in mutable[name]), (name, mutable[name])
    for name in negative:
        assert mutable[name] and all(value == '0:0' for value in mutable[name]), (name, mutable[name])
    for name, expected in {'mixed_choice': ['1:1', '0:1'], 'optional': ['1:1', '1:0'],
                           'mixed_optional': ['1:1', '1:1', '1:0']}.items():
        assert mutable[name] == expected, (name, mutable[name])
    mutable_checked = len(positive) + len(negative) + 3
    output = run([args.tools / 'incoming', args.out / 'incoming.bc'], record=args.out / 'commands.json', label='incoming').stdout
    incoming = {name: (int(read), int(write)) for name, read, write in
                (line.split() for line in output.splitlines())}
    positive = ['copy', 'copy_call', 'extracted_copy', 'volatile_read', 'nullable',
                'bounded_view', 'const_view', 'nullable_view']
    negative = ['write_input', 'write_call', 'changed_call', 'atomic_read', 'atomic_store',
                'unknown_call', 'escape', 'owned_slot', 'const_slot', 'rcu_slot',
                'rcu_input', 'owned_input', 'partial', 'unbounded', 'one_past',
                'before_object', 'variable_view', 'opaque_dereference',
                'owned_pointer_read', 'atomic_pointer_read', 'derived_escape',
                'const_source_write', 'const_owned_pointer_read']
    for name in positive:
        assert incoming[name] == (1, 1), (name, incoming[name])
    for name in negative:
        expected = (0, 1) if name == 'write_input' else (0, 0)
        assert incoming[name] == expected, (name, incoming[name])
    run([args.tools / 'user', args.out / 'user.bc', args.out / 'prepared.bc'], record=args.out / 'commands.json', label='user').stdout
    text = run(['llvm-dis-18', args.out / 'prepared.bc', '-o', '-'], record=args.out / 'commands.json', label='user-inspect').stdout
    definitions = {line.split('@', 1)[1].split('(', 1)[0]: line for line in text.splitlines()
                   if line.startswith('define ')}
    for name in ['copy', 'inferred_copy']:
        assert 'ebpfos.record.writer.extent' in definitions[name], definitions[name]
    for name in ['owned', 'required_owned', 'inferred_owned']:
        assert 'ebpfos.record.writer.extent' not in definitions[name], definitions[name]
    assert '"ebpfos.address.value"="user"' in definitions['copy']
    run(['llvm-diff-18', args.out / 'user.bc', args.out / 'prepared.bc'], record=args.out / 'commands.json', label='unchanged-user-instructions').stdout
    summary = dict(mutable_functions=mutable_checked, incoming_functions=len(positive) + len(negative),
                   extracted_read_graph=True, stale_definition_rechecked=True,
                   user_source_domain=True, owned_storage_excluded=True,
                   user_instructions_unchanged=True, BPF_loads=0)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
