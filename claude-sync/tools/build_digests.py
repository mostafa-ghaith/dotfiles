#!/usr/bin/env python3
"""Build compact per-session digests from Claude Code transcripts. Read-only on sources.

usage: build_digests.py --since YYYY-MM-DD --out DIR

Writes DIR/<project>/<date>_<sid8>.md, DIR/INDEX.md, DIR/SHARDS.md and DIR/results.json.
Reads every ~/.claude*/projects tree once (account dirs that symlink to ~/.claude/projects are deduplicated).
"""
import argparse, json, os, re, sys, glob, collections, shutil
from multiprocessing import Pool

HOME = os.path.expanduser('~')
HOME_SLUG = HOME.replace('/', '-').lstrip('-')            # e.g. Users-Mostafa
KEPLON_LOCAL_SLUG = HOME_SLUG + '-edecs-ai-keplon-local'
OUT = None    # set by main() from --out
SINCE = None  # set by main() from --since (YYYY-MM-DD; sessions starting earlier are skipped)


def transcript_roots():
    roots, seen = [], set()
    for d in sorted(glob.glob(os.path.join(HOME, '.claude*', 'projects'))):
        real = os.path.realpath(d)
        if os.path.isdir(real) and real not in seen:
            seen.add(real); roots.append(real)
    return roots
HUMAN_CAP, PASTE_CAP, A_CAP = 1500, 300, 400

SKIP_TYPES = {'api-request', 'api-request-blob', 'api-request-shape', 'file-history-delta',
              'file-history-snapshot', 'bridge-session', 'cost-state'}
TYPE_RE = re.compile(r'^\{"type":\s*"([a-z-]+)"')
AUTO_PREFIXES = ('Generate a short git branch name', 'Reply with only the word OK',
                 '<task-notification>', '[Request interrupted', 'This session is being continued',
                 '[Cross-session delivery notice]', 'Another Claude session sent a message',
                 'Base directory for this skill', 'Permission granted for these exact calls')
INBOX_RE = re.compile(r'^\W*Firstmate operational input waiting')
TAG_RE = re.compile(r'<(system-reminder|local-command-stdout|local-command-stderr|local-command-caveat|'
                    r'user-prompt-submit-hook|command-stdout|bash-stdout|bash-stderr|bash-input|'
                    r'tools-used-before-summary|task-notification)>.*?</\1>', re.S)
CMD_NAME = re.compile(r'<command-name>\s*(.*?)\s*</command-name>', re.S)
CMD_ARGS = re.compile(r'<command-args>(.*?)</command-args>', re.S)


def one_line(s, n):
    s = re.sub(r'\s+', ' ', s).strip()
    return s if len(s) <= n else s[:n] + '...'


def shrink_paste(text):
    """Truncate pasted-looking blocks (fenced code, or >=15 consecutive lines) to 300 chars."""
    def fence(m):
        b = m.group(0)
        return b if len(b) <= 600 else b[:PASTE_CAP] + f'...[pasted block cut, {len(b)} chars]'
    text = re.sub(r'```.*?```', fence, text, flags=re.S)
    lines = text.split('\n'); out = []; i = 0
    while i < len(lines):
        j = i
        while j < len(lines) and lines[j].strip(): j += 1
        if j - i >= 15:
            blk = '\n'.join(lines[i:j])
            out.append(blk[:PASTE_CAP] + f'...[pasted block cut, {len(blk)} chars]')
            i = j
        else:
            out.append(lines[i]); i += 1
    return '\n'.join(out)


def cap(text, n):
    return text if len(text) <= n else text[:n] + f'...[cut, total {len(text)} chars]'


def classify_user(d):
    """Return (kind, text). kind in human|inbox|slash|skip."""
    if d.get('isMeta') or d.get('isSidechain') or 'toolUseResult' in d:
        return 'skip', ''
    m = d.get('message') or {}
    ct = m.get('content')
    parts = []; has_img = False
    if isinstance(ct, str):
        parts = [ct]
    elif isinstance(ct, list):
        for b in ct:
            if not isinstance(b, dict): continue
            t = b.get('type')
            if t == 'tool_result': return 'skip', ''
            if t == 'text': parts.append(b.get('text', ''))
            elif t == 'image': has_img = True
            elif t == 'document': parts.append('[document]')
    else:
        return 'skip', ''
    text = '\n'.join(parts)
    cm = CMD_NAME.search(text)
    if cm:
        a = CMD_ARGS.search(text)
        args = (a.group(1) if a else '').strip()
        return 'slash', cm.group(1) + (' ' + one_line(args, 300) if args else '')
    text = TAG_RE.sub('', text).strip()
    if has_img: text = ('[image attached] ' + text).strip()
    if not text: return 'skip', ''
    src = d.get('promptSource'); ok = (d.get('origin') or {}).get('kind')
    if ok in ('task-notification', 'peer', 'auto-continuation', 'system'): return 'skip', ''
    if text.lstrip('[image attached] ').startswith(AUTO_PREFIXES) or text.startswith(AUTO_PREFIXES): return 'skip', ''
    if text.startswith('[{"type"') or text.startswith('Caveat:'): return 'skip', ''
    if INBOX_RE.search(text): return 'inbox', text
    tag = src or ok or 'untagged'
    return 'human:' + tag, text


def process(path):
    sid = os.path.basename(path)[:-6]
    projdir = os.path.basename(os.path.dirname(path))
    subdir = os.path.join(os.path.dirname(path), sid, 'subagents')
    nsub = len(glob.glob(subdir + '/*.jsonl')) if os.path.isdir(subdir) else 0
    cwd = None; ts_min = ts_max = None
    turns = []  # each: dict(kind,text,tools Counter, final str, finallen)
    cur = None; pre_tools = collections.Counter()
    asst_ids = set(); first_texts = []
    last_final = None  # (msgid, text)
    try:
        fh = open(path, errors='replace')
    except Exception as e:
        return None
    with fh:
        for line in fh:
            mt = TYPE_RE.match(line)
            if mt and mt.group(1) in SKIP_TYPES: continue
            head = line[:300]
            if '"attachment":' in head and '"type":"attachment"' in line[:2000].replace('": "', '":"'): continue
            try: d = json.loads(line)
            except Exception: continue
            t = d.get('type')
            if t not in ('user', 'assistant'): continue
            ts = d.get('timestamp')
            if ts:
                if ts_min is None or ts < ts_min: ts_min = ts
                if ts_max is None or ts > ts_max: ts_max = ts
            if cwd is None and d.get('cwd'): cwd = d['cwd']
            if d.get('isSidechain'): continue
            if t == 'user':
                kind, text = classify_user(d)
                if len(first_texts) < 3 and kind != 'skip': first_texts.append(text[:3000])
                if kind == 'skip': continue
                cur = {'kind': kind, 'text': text, 'tools': collections.Counter(), 'final': None, 'ts': ts}
                turns.append(cur)
                last_final = None
            else:
                m = d.get('message') or {}
                mid = m.get('id'); ct = m.get('content')
                if mid: asst_ids.add(mid)
                else: asst_ids.add(d.get('uuid'))
                tgt = cur['tools'] if cur else pre_tools
                if isinstance(ct, str):
                    blocks = [{'type': 'text', 'text': ct}]
                else:
                    blocks = [b for b in (ct or []) if isinstance(b, dict)]
                has_tool = any(b.get('type') == 'tool_use' for b in blocks)
                for b in blocks:
                    if b.get('type') == 'tool_use': tgt[b.get('name', '?')] += 1
                txt = '\n'.join(b.get('text', '') for b in blocks if b.get('type') == 'text').strip()
                if cur is not None and txt and not has_tool:
                    if last_final and last_final[0] == mid and mid:
                        cur['final'] = last_final[1] + '\n' + txt
                    else:
                        cur['final'] = txt
                    last_final = (mid, cur['final'])
    if SINCE and (ts_min or '0000') < SINCE:
        return None
    humans = [x for x in turns if x['kind'].startswith('human') or x['kind'] == 'slash']
    if not humans:
        return {'skipped': True, 'sid': sid, 'proj': projdir, 'inbox': sum(1 for x in turns if x['kind'] == 'inbox')}
    fm_text = ' '.join(first_texts).lower()
    fm = bool((cwd and 'firstmate' in cwd.lower()) or 'firstmate' in projdir.lower() or 'fm-' in projdir.lower()
              or 'firstmate' in fm_text)
    nh = sum(1 for x in turns if x['kind'].startswith('human') or x['kind'] == 'slash')
    ninbox = sum(1 for x in turns if x['kind'] == 'inbox')
    projpath = cwd or ('/' + projdir.lstrip('-').replace('-', '/') + '  (decoded, approximate)')
    # automated flag
    auto = ''
    if len(humans) == 1:
        h = humans[0]['text']
        if len(h) < 400 and (humans[0]['kind'] in ('human:sdk',) or len(h) < 120 or ':' in h[:3]):
            auto = ' | FLAG: single short message (likely automated/headless)'
    if ninbox and not humans: auto = ' | FLAG: inbox-only'
    start = ts_min or '?'; end = ts_max or '?'
    L = []
    L.append(f'# Session {sid}')
    L.append(f'- project_dir: {projpath}')
    L.append(f'- project_slug: {projdir}')
    L.append(f'- start: {start}  end: {end}')
    L.append(f'- human_msgs: {nh}  firstmate_inbox_msgs: {ninbox}  assistant_msgs: {len(asst_ids)}  subagents: {nsub}')
    L.append(f'- firstmate_session: {"yes" if fm else "no"}{auto}')
    L.append('- legend: [H src] human msg (src=typed|sdk|suggestion_accepted|...); [INBOX] firstmate inbox ping; [A len=N] final assistant text of turn')
    L.append('')
    if pre_tools:
        L.append('(tools before first msg: ' + ', '.join(f'{k} x{v}' for k, v in pre_tools.most_common()) + ')')
    for x in turns:
        k = x['kind']
        if k == 'inbox':
            L.append(f'[INBOX] {one_line(x["text"], 140)}')
        elif k == 'slash':
            L.append(f'[H slash] {x["text"]}')
        else:
            body = cap(shrink_paste(x['text']), HUMAN_CAP)
            L.append(f'[H {k.split(":",1)[1]}] {x["ts"] or ""}')
            L.append(body)
        if x['tools']:
            L.append('(tools: ' + ', '.join(f'{a} x{b}' for a, b in x['tools'].most_common()) + ')')
        if x['final']:
            f = x['final']
            L.append(f'[A len={len(f)}] ' + one_line(f, A_CAP))
        L.append('')
    md = '\n'.join(L)
    date = (start[:10] if start != '?' else '0000-00-00')
    pdir = os.path.join(OUT, projdir[:100].lstrip('-'))
    os.makedirs(pdir, exist_ok=True)
    fp = os.path.join(pdir, f'{date}_{sid[:8]}.md')
    with open(fp, 'w') as o: o.write(md)
    return {'skipped': False, 'sid': sid, 'proj': projdir, 'slug': projdir[:100].lstrip('-'), 'file': fp,
            'bytes': len(md.encode()), 'humans': nh, 'inbox': ninbox, 'fm': fm, 'start': start, 'end': end,
            'subs': nsub, 'auto': bool(auto), 'date': date}


def init_worker(out, since):
    global OUT, SINCE
    OUT, SINCE = out, since


def main():
    global OUT, SINCE
    ap = argparse.ArgumentParser(description='Digest Claude Code transcripts for /tune-setup analyze.')
    ap.add_argument('--since', required=True, help='YYYY-MM-DD; skip sessions that started earlier')
    ap.add_argument('--out', required=True, help='output directory (created; must be empty or a previous digest dir)')
    a = ap.parse_args()
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', a.since):
        ap.error('--since must be YYYY-MM-DD')
    OUT, SINCE = os.path.abspath(os.path.expanduser(a.out)), a.since
    os.makedirs(OUT, exist_ok=True)
    if os.listdir(OUT) and not os.path.exists(os.path.join(OUT, 'INDEX.md')):
        ap.error(f'{OUT} is not empty and holds no previous digest (INDEX.md); pick an empty directory')
    for p in glob.glob(OUT + '/*'):
        if os.path.isdir(p): shutil.rmtree(p)
    since_epoch = __import__('time').mktime(__import__('time').strptime(SINCE, '%Y-%m-%d'))
    files = []
    for r in transcript_roots():
        for p in sorted(glob.glob(r + '/*/*.jsonl')):
            # A session last written before --since cannot have started after it.
            if re.fullmatch(r'[0-9a-f-]{36}\.jsonl', os.path.basename(p)) and os.path.getmtime(p) >= since_epoch:
                files.append(p)
    with Pool(8, initializer=init_worker, initargs=(OUT, SINCE)) as pool:
        res = [r for r in pool.imap_unordered(process, files, chunksize=2) if r]
    json.dump(res, open(OUT + '/results.json', 'w'))
    done = [r for r in res if not r['skipped']]
    skipped = [r for r in res if r['skipped']]
    print('files', len(files), 'digested', len(done), 'skipped(0 human)', len(skipped),
          'skipped w/ inbox only', sum(1 for r in skipped if r['inbox']),
          'bytes', sum(r['bytes'] for r in done))
    build_index(done, skipped)


GROUPS = [
    ('1-firstmate', lambda s: 'firstmate' in s or s.startswith(HOME_SLUG + '-Library-Application-Support-infinitary')),
    ('4-cost-estimation', lambda s: 'cost-estimation' in s),
    ('2-agents', lambda s: 'keplon-agents' in s or 'kagents' in s),
    ('3-backend-front-local-cicd', lambda s: any(k in s for k in ('keplon-backend', 'edecs-front', 'edecs-cicd', 'keplon-local', 'keplon-docs'))),
    ('5-home-dotfiles-misc', lambda s: s == HOME_SLUG or any(k in s for k in ('Downloads', '.claude-skills', 'baby-menu', 'no-mistakes', 'private-var', 'private-tmp', 'OneDrive'))
                             or s.startswith(HOME_SLUG + '--')),
]


def group_of(slug):
    for name, fn in GROUPS:
        if fn(slug): return name
    return '6-other-projects'


def build_index(done, skipped):
    byp = collections.defaultdict(list)
    for r in done: byp[r['slug']].append(r)
    sk = collections.Counter(r['proj'][:100].lstrip('-') for r in skipped)
    rows = []
    for p, rs in sorted(byp.items()):
        rows.append(f'| {p} | {len(rs)} | {sum(r["humans"] for r in rs)} | {sum(r["bytes"] for r in rs)} | '
                    f'{min(r["date"] for r in rs)}..{max(r["date"] for r in rs)} | {sum(1 for r in rs if r["fm"])} | {sk.get(p,0)} | {group_of(p)} |')
    tot = sum(r['bytes'] for r in done)
    I = ['# Digest index', '',
         f'Sessions digested: {len(done)}; skipped (0 human msgs): {len(skipped)}; total digest bytes: {tot}; '
         f'human msgs: {sum(r["humans"] for r in done)}; firstmate sessions: {sum(1 for r in done if r["fm"])}', '',
         '| project | sessions | human_msgs | digest_bytes | date_range | firstmate_sessions | skipped_0_human | group |',
         '|---|---|---|---|---|---|---|---|'] + rows
    open(OUT + '/INDEX.md', 'w').write('\n'.join(I) + '\n')
    # shards
    sh = collections.defaultdict(list)
    main_local = sorted([r for r in done if r['slug'] == KEPLON_LOCAL_SLUG], key=lambda r: r['start'])
    rest_b = sum(r['bytes'] for r in done if group_of(r['slug']) in ('2-agents', '3-backend-front-local-cicd', '5-home-dotfiles-misc', '6-other-projects')) \
        - sum(r['bytes'] for r in main_local)
    target = (sum(r['bytes'] for r in main_local) + rest_b) / 3
    # S2 = small projects + oldest slice of keplon-local; S3/S4 = next slices (by start date)
    cum = rest_b; part = {}
    for r in main_local:
        idx = 2 if cum < target else (3 if cum < 2 * target else 4)
        part[r['sid']] = idx; cum += r['bytes']
    for r in done:
        g = group_of(r['slug'])
        if r['slug'] == KEPLON_LOCAL_SLUG:
            name = {2: 'S2-small-projects+keplon-local-oldest', 3: 'S3-keplon-local-middle', 4: 'S4-keplon-local-newest'}[part[r['sid']]]
        elif g == '1-firstmate': name = 'S1-firstmate'
        elif g == '4-cost-estimation':
            name = 'S6-cost-estimation-loggerhead' if 'loggerhead' in r['slug'] else 'S5-cost-estimation-other'
        else: name = 'S2-small-projects+keplon-local-oldest'
        sh[name].append(r)
    S = ['# Shards', '', 'Sampled = sessions with >=5 human msgs (newest first) up to ~1MB, then newest remaining up to ~1MB (only when total > 6MB).', '']
    big = tot > 6_000_000
    summary = []
    for name in sorted(sh):
        rs = sorted(sh[name], key=lambda r: r['start'], reverse=True)
        b = sum(r['bytes'] for r in rs)
        projs = sorted({r['slug'] for r in rs})
        summary.append((name, len(projs), len(rs), b))
        S.append(f'## {name}  files={len(rs)} bytes={b} projects={len(projs)}')
        S.append('projects: ' + ', '.join(projs)); S.append('')
        if big:
            budget = 1_000_000; used = 0; pick = []
            for r in [x for x in rs if x['humans'] >= 5] + [x for x in rs if x['humans'] < 5]:
                if used + r['bytes'] > budget and pick: continue
                pick.append(r); used += r['bytes']
            S.append(f'### {name} sampled files={len(pick)} bytes={used}')
            S += [r['file'] for r in pick]; S.append('')
        S.append(f'### {name} full')
        S += [r['file'] for r in rs]; S.append('')
    open(OUT + '/SHARDS.md', 'w').write('\n'.join(S) + '\n')
    for s in summary: print(s)


if __name__ == '__main__':
    main()
