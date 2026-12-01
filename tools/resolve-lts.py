#!/usr/bin/env python3
"""resolve-lts.py <tree> <patch-name>: resolve the known 6.12.38 -> 6.12.119 conflicts
of our patch series by CONTENT (each conflict block must match exactly one rule)."""
import re, sys

tree, patch = sys.argv[1:3]
BLOCK = re.compile(r'<<<<<<< ours\n(.*?)=======\n(.*?)>>>>>>> theirs\n', re.S)


def resolve(path, rules):
    p = f'{tree}/{path}'
    s = open(p).read()
    blocks = BLOCK.findall(s)
    done = 0
    for ours, theirs in blocks:
        hits = [r for r in rules if r[0](ours, theirs)]
        if len(hits) != 1:
            raise SystemExit(f'{path}: {len(hits)} rules match a block:\nOURS:\n{ours}\nTHEIRS:\n{theirs}')
        new = hits[0][1](ours, theirs)
        s = s.replace(f'<<<<<<< ours\n{ours}=======\n{theirs}>>>>>>> theirs\n', new, 1)
        done += 1
    if '<<<<<<<' in s or '>>>>>>>' in s:
        raise SystemExit(f'{path}: markers left')
    open(p, 'w').write(s)
    print(f'  resolved {done} block(s) in {path}')


KABI_BORE = """\tANDROID_KABI_USE(3, struct {
\t\t/* Save user-dumpable when mm goes away */
\t\tunsigned\tuser_dumpable:1;
\t\t});

#ifdef CONFIG_SCHED_BORE
\t/* BORE: one 8-byte member per reserve; slot 3 is 6.12.119's user_dumpable. */
\tANDROID_KABI_USE(4, u64 bore_burst_time);
\tANDROID_KABI_USE(5, u64 bore_credit_sleep);
\tANDROID_KABI_USE(6, struct bore_ctx bore);
\tANDROID_KABI_USE(7, struct bore_bc bore_subtree);
\tANDROID_KABI_USE(8, struct bore_bc bore_group);
#else
"""

PICK = """\tif (curr && protect && protect_slice(curr)) {
#ifdef CONFIG_SCHED_BORE
\t\tif (static_branch_likely(&sched_bore_key)) {
\t\t\tif ((static_branch_likely(&sched_burst_protect_slice_cond_key) ||
\t\t\t     static_branch_unlikely(&sched_burst_protect_slice_prefer_key)) &&
\t\t\t    (!entity_is_task(curr) || !task_of(curr)->bore.futex_waiting))
\t\t\t\treturn curr;
\t\t} else
#endif /* CONFIG_SCHED_BORE */
\t\t\treturn curr;
\t}
"""

if patch.startswith('10-bore'):
    resolve('include/linux/sched.h', [
        (lambda o, t: 'enum blocked_on_type' in o and 'struct bore_bc' in t, lambda o, t: o + '\n' + t),
        (lambda o, t: 'user_dumpable' in o and 'bore_burst_time' in t, lambda o, t: KABI_BORE),
    ])
    # the reserves 4..7 + #endif that followed the block now belong to the #else; add 8 there
    p = f'{tree}/include/linux/sched.h'
    s = open(p).read()
    old = '#else\n\tANDROID_KABI_RESERVE(4);\n\tANDROID_KABI_RESERVE(5);\n\tANDROID_KABI_RESERVE(6);\n\tANDROID_KABI_RESERVE(7);\n#endif\n\tANDROID_KABI_RESERVE(8);\n'
    new = '#else\n\tANDROID_KABI_RESERVE(4);\n\tANDROID_KABI_RESERVE(5);\n\tANDROID_KABI_RESERVE(6);\n\tANDROID_KABI_RESERVE(7);\n\tANDROID_KABI_RESERVE(8);\n#endif\n'
    assert s.count(old) == 1, 'sched.h reserve tail not as expected'
    open(p, 'w').write(s.replace(old, new))
    resolve('kernel/sched/fair.c', [
        (lambda o, t: 'protect && protect_slice(curr)' in o and 'sched_bore_key' in t, lambda o, t: PICK),
        # 6.12.119 removed did_/do_preempt_short (protect_slice redesign); keep only BORE's helper
        (lambda o, t: o.strip() == '' and 'do_preempt_weight' in t,
         lambda o, t: t[t.index('#ifdef CONFIG_SCHED_BORE'):]),
    ])
elif patch.startswith('70-le9uo'):
    resolve('mm/vmscan.c', [
        (lambda o, t: 'mem_cgroup_calculate_protection_path' in o and 'prepare_workingset_protection' in t,
         lambda o, t: t.replace('\t/* lru_gen_age_node() called mem_cgroup_calculate_protection() */\n', '') + o),
    ])
else:
    raise SystemExit(f'no resolver for {patch}')
