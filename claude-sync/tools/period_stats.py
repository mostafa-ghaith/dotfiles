#!/usr/bin/env python3
"""Explain-ask rate, brevity-ask rate and reply length of human messages in a digest dir.

usage: period_stats.py DIGEST_DIR [BOUNDARY ...]
BOUNDARY = ISO date or timestamp (e.g. 2026-12-03 or 2026-12-03T18:50) where a rule change landed;
one row per period between boundaries. No boundary: one row for the whole dir.
"""
import re, glob, statistics, sys

if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0 if len(sys.argv) > 1 else 2)
root = sys.argv[1]
bounds = sorted(sys.argv[2:])
seen = set(); rows = []
pat = re.compile(r"(i do not understand|i don't understand|do not get it|give me (more )?context|what is (the |a |an )?\S+\?|what does .* mean|explain (more|it to me|simply)|i am lost|i'm lost|confus)", re.I)
brief = re.compile(r"(too (long|verbose|much text)|be brief|make it brief|brief|concise|lots of (text|messages)|huge)", re.I)
for f in glob.glob(root + '/*/*.md'):
    L = open(f, errors='replace').read().split('\n')
    for i, l in enumerate(L):
        m = re.match(r'^\[H (typed|sdk)\] (\S+)', l)
        if not m: continue
        j = i + 1; b = []
        while j < len(L) and not re.match(r'^\[(H|A|INBOX)', L[j]) and not L[j].startswith('(tools'): b.append(L[j]); j += 1
        t = ' '.join(b)
        if any(x in t for x in ['MAIN DIALOG MIRROR', 'Firstmate instruction waiting', 'FIRSTMATE_OP', 'FIRSTMATE SUPERVISION', 'cross-session-message', 'Continue where you left off', '<task-notification', 'Orca restarted']): continue
        if len(t) > 3000 and ('## ' in t[:200] or 'You are' in t[:60]): continue  # agent-written briefs
        key = (m.group(2), t[:80])
        if key in seen: continue
        seen.add(key)
        alen = None
        for k in range(j, min(j + 60, len(L))):
            mm = re.match(r'^\[A len=(\d+)\]', L[k])
            if mm: alen = int(mm.group(1)); break
            if re.match(r'^\[H ', L[k]): break
        rows.append((m.group(2), t, alen))
edges = ['0'] + bounds + ['9']
for a, b in zip(edges, edges[1:]):
    name = f"{a if a != '0' else 'start'}..{b if b != '9' else 'now'}"
    R = [r for r in rows if a <= r[0] < b]
    if not R: continue
    lens = sorted(r[2] for r in R if r[2] and r[2] > 200)
    ex = sum(1 for r in R if pat.search(r[1][:600])); br = sum(1 for r in R if brief.search(r[1][:600]))
    q = lambda p: lens[int(len(lens) * p)] if lens else 0
    print(f"{name}: human msgs={len(R)} explain-asks={ex} ({100*ex/len(R):.1f}%) brevity-asks={br} ({100*br/len(R):.1f}%) "
          f"replyLen median={statistics.median(lens) if lens else 0:.0f} p75={q(.75)} p90={q(.9)}")
