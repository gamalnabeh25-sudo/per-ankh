"""The baseline ladder the shelf gates share.

A gate with a backlog has three choices: fail on everything and get switched off, pass
everything and hide new defects, or write the backlog down and fail only on what is new.
This is the third one, and the same shape as check_tag_closure, check_brackets and
check_contrast:

    [POLICY] <key part 1> | <key part 2>
    [DEBT]   <key part 1> | <key part 2> | owner: <id> | by: YYYY-MM-DD | note: <text>

One line covers one occurrence, so two identical defects need two lines. A line past its
date is BASELINE EXPIRED and dropped, so the defect counts as new and the gate fails. A
line with no owner or by is BASELINE UNOWNED, and with --strict-baseline it is dropped too.
"""
import os
import re
import time


def load(path, strict):
    known = []
    expired = []
    today = time.strftime('%Y-%m-%d')
    if not path or not os.path.exists(path):
        return known, expired
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        m = re.match(r'\[(POLICY|DEBT)\]\s+(.+)$', line)
        if not m:
            print('BASELINE UNREADABLE line %d: %s' % (n, line[:70]))
            continue
        kind, rest = m.group(1), m.group(2)
        parts = [p.strip() for p in rest.split('|')]
        if len(parts) < 2:
            print('BASELINE UNREADABLE line %d: %s' % (n, line[:70]))
            continue
        key = (parts[0], parts[1])
        fields = dict((k, v.strip()) for k, v in re.findall(r'(owner|by)\s*:\s*([^|]+)', rest))
        if kind == 'DEBT':
            by, owner = fields.get('by', ''), fields.get('owner', '')
            if by and by < today:
                print('BASELINE EXPIRED %-26s %-30s by: %s  owner: %s'
                      % (key[0], key[1][:30], by, owner or '(none)'))
                expired.append(key)
                continue
            if not by or not owner:
                print('BASELINE UNOWNED %-26s %-30s no owner/by' % (key[0], key[1][:30]))
                if strict:
                    continue
        known.append(key)
    return known, expired


def take(known, used, key):
    """Spend one line on one occurrence. A line already spent does not cover a second."""
    for j, k in enumerate(known):
        if not used[j] and k == key:
            used[j] = 1
            return True
    return False


def report(known, used, found, expired, label, strict, fmt):
    """Print what is new, what is stale, and one guard line. Returns the exit status."""
    new = []
    for key in found:
        if not take(known, used, key):
            new.append(key)
    stale = [k for j, k in enumerate(known) if not used[j]]
    for key in new:
        print('FAIL ' + fmt % key)
    for key in stale:
        print('STALE %-26s %-30s no longer found: drop the line' % (key[0], key[1][:30]))
    print('%s guard: %d found | %d on the list (%d policy, %d debt) | %d new | %d stale%s%s'
          % (label, len(found), len(known),
             sum(1 for k in known if k in expired), len(known) - sum(1 for k in known if k in expired),
             len(new), len(stale), ' (stale fails)' if strict else '',
             ' | %d expired' % len(expired) if expired else ''))
    if new or expired:
        return 1
    if strict and stale:
        return 1
    return 0
