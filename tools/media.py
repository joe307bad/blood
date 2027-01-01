#!/usr/bin/env python3
"""Measures what Garden keeps of pictures and videos on this Mac. Reads only: the database is opened read-only, and nothing
is written, moved or sent. usage: python3 tools/media.py [GARDEN_FOLDER]     (~/.garden if left out)"""
import collections, hashlib, json, os, re, sqlite3, statistics as st, sys, time
G = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else '~/.garden')
MEDIA = ('png', 'jpg', 'jpeg', 'gif', 'webp', 'mp4', 'mov', 'webm')
mb = lambda n: '%.1f MB' % (n / 1e6)
kind = lambda n: n.rsplit('.', 1)[-1].lower() if '.' in n else ''
db = sqlite3.connect('file:%s/garden.db?mode=ro' % G, uri=True)
tables = [r[0] for r in db.execute("select name from sqlite_master where type='table' and name not like 'ps_%'")]

def docs(table):
    cols = [c[1] for c in db.execute('pragma table_info(%s)' % table)]
    for row in db.execute('select * from %s' % table):
        for c, v in zip(cols, row):
            if isinstance(v, str) and v[:1] in '{[':
                try: yield json.loads(v)
                except ValueError: pass
files = {e.name: e.stat() for e in os.scandir(G + '/files')}
here = {n: s for n, s in files.items() if kind(n) in MEDIA}
notes = collections.Counter(kind(n) for n in files if kind(n) not in MEDIA)
print('## files:', len(here), mb(sum(s.st_size for s in here.values())), 'notes beside them:', dict(notes))
named = collections.defaultdict(set)
def walk(x, table):
    if isinstance(x, dict):
        n = x.get('name')
        if isinstance(n, str) and re.fullmatch(r'[0-9a-f]{64}\.\w+', n): named[n].add(table)
        for v in x.values(): walk(v, table)
    elif isinstance(x, list):
        for v in x: walk(v, table)
for t in tables:
    for d in docs(t): walk(d, t)
size = lambda ns: sum(here[n].st_size for n in ns if n in here)
orphans = [n for n in here if n not in named]
print('named by', dict(collections.Counter(t for v in named.values() for t in v)), '| named, not here:', sum(n not in here for n in named))
print('no record names:', len(orphans), mb(size(orphans)), dict(collections.Counter(kind(n) for n in orphans)))
days = collections.defaultdict(lambda: [0, 0])
for s in here.values():
    d = time.strftime('%m-%d', time.localtime(s.st_mtime)); days[d][0] += 1; days[d][1] += s.st_size
print('files by the day they came:', {d: (n, mb(s)) for d, (n, s) in sorted(days.items())})
recs = [d for d in docs('recordings') if isinstance(d, dict) and 'tests' in d]
print('## recordings:', len(recs), 'from', min(r['at'] for r in recs)[:16], 'to', max(r['at'] for r in recs)[:16], dict(collections.Counter(r['app'] for r in recs)))
test, pics, vids = [], [], []
by_app = collections.defaultdict(list)
for r in recs:
    for x in r['tests']:
        p = [f['file']['size'] for f in x.get('shots') or []]; v = [x['video']['size']] if x.get('video') else []
        pics += p; vids += v; test.append(sum(p) + sum(v)); by_app[r['app']].append((sum(p), sum(v), len(p), len(v), x.get('ms', 0)))
q = lambda a: 'median %s, mean %s, 90%% below %s, most %s' % tuple(mb(z) for z in (st.median(a), st.mean(a), sorted(a)[int(len(a) * .9)], max(a))) if a else '-'
print('a test:', len(test), q(test)); print('a picture:', len(pics), q(pics)); print('a video:', len(vids), q(vids))
for a, t in by_app.items():
    print(' ', a, len(t), 'tests; pictures', mb(sum(x[0] for x in t)), 'in', sum(x[2] for x in t), '; videos', mb(sum(x[1] for x in t)), 'in', sum(x[3] for x in t))
runs = collections.defaultdict(lambda: [0, 0, 0])
for r in recs:
    k = (r['app'], r['commit'][:7]); runs[k][0] += len(r['tests']); runs[k][1] += sum(f['file']['size'] for x in r['tests'] for f in x.get('shots') or []); runs[k][2] += sum(x['video']['size'] for x in r['tests'] if x.get('video'))
print('biggest sets at one commit:'); [print('  ', k, v[0], 'tests', mb(v[1]), 'pictures', mb(v[2]), 'videos') for k, v in sorted(runs.items(), key=lambda i: -i[1][0])[:8]]
top = sorted(((x['video']['size'], x['name'], r['app']) for r in recs for x in r['tests'] if x.get('video')), reverse=True)[:6]; print('biggest videos:', [(mb(s), n[:70], a) for s, n, a in top])
# Which of it tickets rely on
by_id = {r['id']: r for r in recs}; tickets = [t for t in docs('tickets') if isinstance(t, dict) and 'id' in t]
def of(r): return {f['file']['name'] for x in r['tests'] for f in x.get('shots') or []} | {x['video']['name'] for x in r['tests'] if x.get('video')}
need = lambda ts: {n for t in ts for i in t.get('relied') or [] if i in by_id for n in of(by_id[i])}
done, left, every = need([t for t in tickets if t.get('merged')]), need([t for t in tickets if not t.get('merged')]), {n for r in recs for n in of(r)}
print('## tickets:', len(tickets), '| only merged ones rely on', len(done - left), mb(size(done - left)), '| open ones on', len(left), mb(size(left)), '| none on', len(every - done - left), mb(size(every - done - left)))
# Robot's own folders
total = collections.defaultdict(lambda: [0, 0]); per = {}; twice = [0, 0]; day = collections.Counter(); inside = collections.Counter(); seen = {}
again = [0, 0]
for d in os.scandir(G + '/runs'):
    if not d.is_dir(follow_symlinks=False): per[d.name] = d.stat().st_size; continue
    for at, ds, fs in os.walk(d.path):
        for f in fs:
            p = os.path.join(at, f)
            if os.path.islink(p): continue
            s = os.stat(p); k = kind(f) if kind(f) in MEDIA or kind(f) in ('html', 'xml') else 'other'; total[k][0] += 1; total[k][1] += s.st_size; per[d.name] = per.get(d.name, 0) + s.st_size
            m = re.search(r'-(2026|2027)(\d\d)(\d\d)-', d.name)
            if m: day[m[2] + '-' + m[3]] += s.st_size
            if kind(f) in MEDIA:
                h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
                if h + '.' + kind(f) in here: twice[0] += 1; twice[1] += s.st_size
                if h in seen: again[0] += 1; again[1] += s.st_size
                seen[h] = s.st_size
print('## runs:', len(per), 'entries', mb(sum(per.values()))); [print('  ', k, v[0], mb(v[1])) for k, v in sorted(total.items(), key=lambda i: -i[1][1])]
print('media there that `files` has too:', twice[0], mb(twice[1]), '| same media more than once in runs:', again[0], mb(again[1]))
print('by day of the run:', {k: mb(v) for k, v in sorted(day.items())}); print('biggest:', [(k, mb(v)) for k, v in sorted(per.items(), key=lambda i: -i[1])[:10]])
