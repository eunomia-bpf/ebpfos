#!/usr/bin/env python3
"""Compare field walks and challenge every removed ambient-RCU assumption."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def block(text, start):
    opening = text.index('{', start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[start:end]


def program(text):
    functions = []
    for name in ['rcu_cs_available', 'in_rcu_cs']:
        signature = 'static bool '+name+'(struct bpf_verifier_env *env)\n'
        if signature in text:
            functions.append(block(text, text.index(signature)))
    begin = text.index('} else if (', text.index('if (type_is_trusted(env, reg,'))
    # Skip the trusted-or-null branch, whose behavior is unchanged.
    begin = text.index('} else if (', begin + 1) + 2
    branch = block(text, begin)
    rest = text.index('else {', begin + len(branch))
    branch += ' '+block(text, rest)
    clear = block(text, text.index('static void clear_trusted_flags('))
    return '\n'.join(functions)+ '\n'+clear+'''
unsigned evaluate(unsigned flags, unsigned nullable, unsigned kind,
                  unsigned rcu, unsigned lock, unsigned sleep, unsigned *duty) {
    struct state state = {rcu, lock};
    struct info info = {0};
    struct bpf_verifier_env context = {&state, &info, sleep, kind};
    struct bpf_verifier_env *env = &context;
    struct reg input = {nullable}, *reg = &input;
    enum bpf_type_flag flag = flags;
    const char *field_name = "field"; unsigned btf_id = 1;
    if (0) {}
'''+branch+'''
    *duty = info.requires_rcu;
    return flag;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel', type=Path, default=Path('kernel'))
    parser.add_argument('--before', required=True)
    parser.add_argument('--after', help='Candidate kernel revision; default: working source')
    parser.add_argument('--unsafe-unflagged-control', action='store_true',
                        help='negative control: discard duties lacking a MEM_RCU flag')
    args = parser.parse_args()
    old = subprocess.check_output(['git', '-C', args.kernel, 'show',
        args.before+':kernel/bpf/verifier.c'], text=True)
    new = subprocess.check_output(['git', '-C', args.kernel, 'show',
        args.after+':kernel/bpf/verifier.c'], text=True) if args.after else (
            args.kernel/'kernel/bpf/verifier.c').read_text()
    prelude = '''
#include <stdbool.h>
enum bpf_type_flag { MEM_RCU=1, MEM_USER=2, MEM_PERCPU=4,
    PTR_UNTRUSTED=8, PTR_MAYBE_NULL=16, PTR_TRUSTED=32,
    MEM_ALLOC=64, NON_OWN_REF=128 };
struct state { unsigned active_rcu_locks, active_locks; };
struct info { bool requires_rcu; unsigned subprogno; };
struct bpf_verifier_env { struct state *cur_state; struct info *subprog_info;
    unsigned sleep, kind; };
struct reg { unsigned type; };
static struct info *cur_func(struct bpf_verifier_env *env) { return env->subprog_info; }
static bool in_sleepable(struct bpf_verifier_env *env) { return env->sleep; }
static bool type_may_be_null(unsigned type) { return type; }
static bool type_is_rcu(struct bpf_verifier_env *env, struct reg *reg,
                       const char *name, unsigned id) { return env->kind & 1; }
static bool type_is_rcu_or_null(struct bpf_verifier_env *env, struct reg *reg,
                       const char *name, unsigned id) { return env->kind & 2; }
'''
    modifiers = next(line for line in (args.kernel/'include/linux/bpf_verifier.h').read_text().splitlines()
                     if line.startswith('#define BPF_REG_TRUSTED_MODIFIERS '))
    prelude += '\n'+modifiers+'\n'
    with tempfile.TemporaryDirectory(prefix='rcu-query-duty-') as scratch:
        work = Path(scratch)
        for name, text in [('before', old), ('after', new)]:
            body = program(text)
            if name == 'after' and args.unsafe_unflagged_control:
                body = body.replace('*duty = info.requires_rcu;',
                                    '*duty = info.requires_rcu && (flag & MEM_RCU);')
            (work/(name+'.c')).write_text(prelude+body.replace(
                'unsigned evaluate(', 'unsigned '+name+'('))
            subprocess.run(['clang-18', '-O1', '-c', work/(name+'.c'),
                            '-o', work/(name+'.o')], check=True)
        (work/'main.c').write_text('''
#include <assert.h>
#include <stdio.h>
unsigned before(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned*);
unsigned after(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned*);
int main(void) {
 unsigned pairs=0, removed=0, retained=0, unsafe=0;
 for(unsigned f=0;f<256;f++)for(unsigned n=0;n<2;n++)
 for(unsigned k=0;k<4;k++)for(unsigned r=0;r<3;r++)
 for(unsigned l=0;l<3;l++)for(unsigned s=0;s<2;s++) {
  unsigned a,b,x=before(f,n,k,r,l,s,&a),y=after(f,n,k,r,l,s,&b);
  assert(x==y); assert(!b || a);
  if(a && !b) {
   unsigned outside_duty;
   unsigned outside=after(f,n,k,0,0,1,&outside_duty);
   /* An unflagged legacy BTF pointer can carry more permission than an
    * untrusted pointer. No MEM_RCU bit does not discharge the assumption. */
   if(!unsafe && y!=outside)
    fprintf(stderr,"RCU_DUTY_COUNTEREXAMPLE flags=%u nullable=%u field_kind=%u "
           "explicit_rcu=%u lock=%u sleepable=%u inside=%u outside=%u\\n",
           f,n,k,r,l,s,y,outside);
   unsafe+=y!=outside; ++removed;
  }
  retained+=b; ++pairs;
 }
 assert(retained);
 printf("{\\"pointer_state_pairs\\":%u,\\"duties_removed\\":%u,"
        "\\"duties_retained\\":%u,\\"unsafe_duties_removed\\":%u,"
        "\\"differences\\":0}\\n",pairs,removed,retained,unsafe);
 return unsafe ? 1 : 0;
}
''')
        subprocess.run(['clang-18', '-O1', work/'main.c', work/'before.o',
                        work/'after.o', '-o', work/'compare'], check=True)
        result = subprocess.run([work/'compare'], capture_output=True, text=True)
        print(json.dumps(json.loads(result.stdout), sort_keys=True), flush=True)
        if result.stderr:
            print(result.stderr, end='', file=sys.stderr)
        raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
