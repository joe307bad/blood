"""Robot keywords for the filter in Track: typed in with real keys on a Mac, in the app's own queue, and on a simulated
iPhone as its keyboard types. Nobody's keyboard or screen is taken: voice.m and rows.m are inside the apps."""
import json, os, re, shutil, sqlite3, statistics, subprocess, sys, tempfile, time

from robot.api import logger
from robot.api.deco import keyword, library
from robot.libraries.BuiltIn import BuiltIn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import many
from screen import window_picture

FIELD = 'Filter by Name or ID'
SHOP = [('pay-ux', 'Pay with a card'), ('till-cards', 'Élan with a till')] + [('errand-%02d' % i, 'Errand %02d' % i) for i in range(1, 31)]
BLOG = [('write', 'Write a post with care'), ('old', 'Cards of old')]
NAMES = [n for _, n in SHOP + BLOG]


def until(what, have, seconds=25):
    end = time.time() + seconds
    while True:
        got = have()
        if got:
            return got
        assert time.time() < end, '%s: not within %d seconds' % (what, seconds)
        time.sleep(0.15)


def tools(db, *calls):
    """Each of these an agent asks of `garden mcp`, as it does while the app is open."""
    ask = [{'jsonrpc': '2.0', 'id': 0, 'method': 'initialize', 'params': {'protocolVersion': '2025-11-25', 'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}}},
           {'jsonrpc': '2.0', 'method': 'notifications/initialized'}]
    ask += [{'jsonrpc': '2.0', 'id': i + 1, 'method': 'tools/call', 'params': {'name': t, 'arguments': a}} for i, (t, a) in enumerate(calls)]
    r = subprocess.run(['garden', 'mcp'], input='\n'.join(json.dumps(a) for a in ask) + '\n', capture_output=True, text=True,
                       env=dict(os.environ, GARDEN_DB=db, GARDEN_MACHINE='workbench', GARDEN_PLACES='/nonexistent.toml'), cwd=os.path.dirname(db))
    assert '"isError":true' not in r.stdout and '"id":%d' % len(calls) in r.stdout, r.stdout[-800:] + r.stderr[-300:]


class OnMac:
    def __init__(self, app, db):
        self.db = db
        self.log = tempfile.NamedTemporaryFile(prefix='garden-finding-', delete=False).name
        root = BuiltIn().get_variable_value('${ROOT}')
        self.p = subprocess.Popen([os.path.join(app, 'Contents', 'MacOS', 'Garden'), '--show', 'track'], stdin=subprocess.PIPE, stderr=open(self.log, 'wb'),
                                  env=dict(os.environ, GARDEN_DB=db, PLASMA_BEHIND='1', DYLD_INSERT_LIBRARIES=os.path.join(root, 'target', 'voice.dylib')))
        until('the window', lambda: self.field(), 40)

    def said(self):
        with open(self.log, errors='replace') as f:
            return f.read()

    def ask(self, what):
        n = len(re.findall('^END ', self.said(), re.M))
        self.p.stdin.write((what + '\n').encode())
        self.p.stdin.flush()
        until('an answer to ' + what, lambda: len(re.findall('^END ', self.said(), re.M)) > n, 40)
        said = self.said()
        # Without what the app says by itself right after it.
        return re.match(r'(?s).*?\nEND \w+', said[said.rindex('BEGIN '):]).group(0)

    def tree(self):
        """(kind, name, value, box, subrole) of everything VoiceOver finds."""
        out = []
        for l in self.ask('tree').split('\n'):
            if l.startswith('AX\t'):
                _, _, role, title, about, value, _, at, _, sub = l.split('\t')
                out.append((role[2:], about or title or (value if role in ('AXStaticText', 'AXHeading') else ''), value, tuple(float(n) for n in at.split()), sub))
        return out

    def field(self):
        return next(((name, value, at) for kind, name, value, at, _ in self.tree() if name == FIELD and kind == 'TextField'), None)

    def words(self):
        return [name for _, name, _, _, _ in self.tree()]

    def places(self):
        return {name: at[1] for kind, name, _, at, _ in self.tree() if name in NAMES}

    def line(self):
        return [at for kind, name, _, at, _ in self.tree() if re.match(r'(Tickets: )?(Added|Name|Progress|Merged|Not All Green)\b', name)]

    def types(self, text):
        assert self.ask('key ' + text).rstrip().endswith('yes')

    def presses(self, name):
        # `Blog,` is the application's own line, which says more after that.
        if name.endswith(','):
            name = until(name, lambda: next((w for w in self.words() if w.startswith(name)), None))
        until('a way to press ' + name, lambda: self.ask('press ' + name).rstrip().endswith('yes'))

    opens = presses

    def clears(self):
        self.types('escape')

    def scrolls(self):
        assert self.ask('scroll').rstrip().endswith('yes')

    def back(self):
        self.presses('Back')

    def news(self):
        """The app looks by itself every few seconds."""

    def picture(self, path):
        window_picture(self.p.pid, path)

    def close(self):
        self.p.kill()
        self.p.wait()
        os.remove(self.log)


class OnIPhone:
    def __init__(self, db):
        self.rows, self.screen = (BuiltIn().get_library_instance(n) for n in ('rows', 'screen'))
        self.db = self.screen.iphone_uses(db)
        self.rows.look_into_the_iphone_at('track')
        until('the page', self.field, 40)

    def field(self):
        said = self.rows._ask('field')
        if not said:
            return None
        name, value, _, at = said.split('\t')
        return name, value, tuple(float(n) for n in at.split())

    def words(self):
        return [o.text for o in self.rows._all()]

    def places(self):
        return {o.text: o.y for o in self.rows._all() if o.kind == 'text' and o.text in NAMES}

    def line(self):
        return [(o.x, o.y, o.w, o.h) for o in self.rows._all() if o.kind == 'button' and re.match('Tickets: (Added|Name|Progress)', o.text)]

    def types(self, text):
        # `left` is a tap between two letters, one place before the last.
        if text == 'left':
            at = int(self.rows._ask('field').split('\t')[2])
            self.rows._ask('cursor', at - 1)
            return
        for c in text:
            assert self.rows._ask('type', c) == 'typed'

    def presses(self, name):
        find = lambda: next((o for o in self.rows._all() if o.kind == 'button' and re.match(('' if name.endswith(',') else '(Tickets: )?') + re.escape(name), o.text) and o.w > 20), None)
        for left in (2, 1, 0):
            b = self.rows.into_sight(until(name, find))
            said = self.rows._ask('press', *b.middle)
            if said != 'nothing' or not left:
                break
            # The line can still have been on its way to where somebody types. A person looks for it again.
            logger.warn('%r was at %s, and is at %s' % (b.text, b.middle, (find() or b).middle))
            time.sleep(0.5)
        assert said.split(',')[0] == b.text.split(',')[0], 'a finger on %r at %s presses %r' % (b.text, b.middle, said)

    def opens(self, name):
        self.presses(name)

    def clears(self):
        assert self.rows._ask('clear') == 'cleared'

    def scrolls(self):
        self.rows._ask('scroll', 420)
        time.sleep(0.4)

    def back(self):
        until('the way back', lambda: self.rows._ask('back') == 'back')

    def news(self):
        until('Refresh in the bar', lambda: self.rows._ask('bar', 'Refresh') == 'pressed')

    def picture(self, path):
        subprocess.run(['xcrun', 'simctl', 'io', self.screen.phone, 'screenshot', path], check=True, capture_output=True)

    def close(self):
        self.rows.stop_looking_in()


@library(scope='GLOBAL')
class finding:
    def __init__(self):
        self.d = None

    @keyword
    def make_tickets_to_find(self, db):
        """A shop with 32 tickets and a blog with two, of which one is merged."""
        os.makedirs(os.path.dirname(db), exist_ok=True)
        work = tempfile.mkdtemp(prefix='garden-find-')
        own = os.path.join(work, 'garden.db')
        tools(own, *[('save_app', dict(id=a, name=a.title())) for a in ('shop', 'blog')],
              *[('save_ticket', dict(id=i, name=n, app=a, criteria=['It works'])) for a, all in (('shop', SHOP), ('blog', BLOG)) for i, n in all])
        b = sqlite3.connect(own)
        # One after another, the first in the list last: those that were added last stand first, and only what is near shows on a Mac.
        for n, (id, name) in enumerate(SHOP + BLOG):
            b.execute("update tickets set ticket = json_set(ticket, '$.created', ?) where json_extract(ticket, '$.name') = ?", ('2026-12-30T10:%02d:00.000000Z' % (59 - n), name))
        b.execute("update tickets set ticket = json_set(ticket, '$.merged', '2026-12-30T10:00:00Z') where id like '%-old'")
        b.commit()
        b.execute("vacuum into '%s'" % (db + '.new'))
        b.close()
        os.replace(db + '.new', db)
        shutil.rmtree(work)

    @keyword
    def make_a_thousand_tickets(self, db):
        os.makedirs(os.path.dirname(db), exist_ok=True)
        before, many.TICKETS = many.TICKETS, 200
        try:
            many.fill(db)
        finally:
            many.TICKETS = before
        n = sqlite3.connect(db).execute('select count(*) from tickets').fetchone()[0]
        assert n == 1000, '%d tickets' % n

    @keyword
    def look_for_tickets(self, where, db, app=''):
        """Opens Track, with a database of its own."""
        self.close_it()
        if where == 'mac':
            self.work = tempfile.mkdtemp(prefix='garden-find-')
            shutil.copyfile(db, os.path.join(self.work, 'garden.db'))
            self.d = OnMac(app, os.path.join(self.work, 'garden.db'))
        else:
            self.work, self.d = None, OnIPhone(db)

    @keyword
    def close_it(self):
        if self.d:
            self.d.close()
            self.d = None
            if self.work:
                shutil.rmtree(self.work, ignore_errors=True)

    @keyword
    def type_it(self, *keys):
        """Letters as they are typed, `left` for the cursor, and on a Mac `command-f`."""
        for k in keys:
            self.d.types(k)

    @keyword
    def clear_it(self):
        self.d.clears()

    @keyword
    def press_it(self, name):
        self.d.presses(name)

    @keyword
    def the_filter_holds(self, text):
        until('%r in the filter' % text, lambda: (self.d.field() or ('', None))[1] == text)

    @keyword
    def tickets_show(self, *names, without=(), says=()):
        """All these do, and none of those, wherever the page is."""
        def there():
            shown = self.d.words()
            flat = '\n'.join(shown)
            self.seen = (shown, self.d.places())
            return not set(names) - set(self.seen[1]) and not set(without) & set(self.seen[1]) and all(s in flat for s in says)
        try:
            until('tickets', there)
        except AssertionError:
            raise AssertionError('there are %s, and the page says %s' % (sorted(self.seen[1]), [w for w in self.seen[0] if w][:40]))

    @keyword
    def tickets_are_in_this_order(self, *names):
        until('the order %s' % (names,), lambda: [n for n, _ in sorted(self.d.places().items(), key=lambda p: p[1])] == list(names))

    @keyword
    def the_filter_is_beside_the_sorts(self, widest):
        """On the same line, and no larger than it has to be."""
        name, _, (x, y, w, h) = self.d.field()
        line = until('the sorts', self.d.line)
        mid = lambda b: b[1] + b[3] / 2
        assert all(abs(mid(b) - (y + h / 2)) <= 4 for b in line), 'the filter is at %s, and they are at %s' % ((x, y, w, h), line)
        assert all(b[0] >= x + w - 1 or b[0] + b[2] <= x + 1 for b in line), 'it lies over them: %s and %s' % ((x, y, w, h), line)
        assert w <= float(widest) and h <= 46, 'it takes %.0f by %.0f points' % (w, h)
        return name

    @keyword
    def it_was_said(self, *all):
        """What the Mac app had VoiceOver say by itself."""
        said = re.findall(r'^ANNOUNCED\t[\d.]+\t(.*)$', self.d.said(), re.M)
        assert all and not set(all) - set(said), 'VoiceOver was told %s' % said

    @keyword
    def a_ticket_and_back_leaves_it_where_it_was(self):
        """Scrolls, opens a ticket that is in sight then, and goes back."""
        self.d.scrolls()
        before = until('tickets', self.d.places)
        # One in the middle of what shows.
        name = sorted(before, key=lambda n: abs(before[n] - 450))[0]
        self.d.opens(name)
        until('the ticket', lambda: any(w.startswith('Acceptance Criteria') for w in self.d.words()))
        self.d.back()
        until('Track', self.d.field)
        after = until('tickets', lambda: self.d.places() if name in self.d.places() else None)
        until('%s where it was, at %.0f' % (name, before[name]), lambda: abs(self.d.places().get(name, 9999) - before[name]) <= 2, 10)
        logger.info('%s was at %.0f and is at %.0f' % (name, before[name], after[name]))

    @keyword
    def a_ticket_changes_meanwhile(self, was, now):
        """An agent gives one another name, and the page shows it."""
        b = sqlite3.connect('file:%s?mode=ro' % self.d.db, uri=True)
        id = b.execute("select id from tickets where json_extract(ticket, '$.name') = ?", (was,)).fetchone()[0]
        b.close()
        NAMES.append(now)
        tools(self.d.db, ('save_ticket', dict(id=id, name=now)))
        self.d.news()
        until(now, lambda: now in self.d.places(), 40)

    @keyword
    def keep_what_shows(self, name):
        folder = os.path.join(BuiltIn().get_variable_value('${OUTPUT DIR}'), 'shots')
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name + '.png')
        time.sleep(0.5)
        self.d.picture(path)
        logger.info('<img src="shots/%s.png" width="600">' % name, html=True)

    @keyword
    def each_letter_shows_within(self, ms, text):
        """From each key to the page that is drawn for it. The first counts, and the slowest but one: one may meet something else."""
        if isinstance(self.d, OnIPhone):
            took = []
            for c in text:
                self.d.types(c)
                took.append(until('the page after %r' % c, lambda: max(0, float(self.d.rows._ask('took')))))
                time.sleep(0.1)
            logger.info('milliseconds: %s' % ', '.join('%.0f' % t for t in took), also_console=True)
            self._quick(took, ms)
            return
        from_ = len(self.d.said())
        for c in text:
            n = len(re.findall('^ANNOUNCED', self.d.said(), re.M))
            self.d.types(c)
            until('the page after %r' % c, lambda: len(re.findall('^ANNOUNCED', self.d.said(), re.M)) > n)
            time.sleep(0.1)
        took, key = [], None
        for l in self.d.said()[from_:].split('\n'):
            p = l.split('\t')
            # A key that goes down and up again is said twice.
            if p[0] == 'KEY' and key is None:
                key = float(p[1])
            elif p[0] == 'ANNOUNCED' and key is not None:
                took.append(float(p[1]) - key)
                key = None
        logger.info('milliseconds: %s' % ', '.join('%.0f' % t for t in took), also_console=True)
        assert len(took) == len(text), '%d of %d letters were measured' % (len(took), len(text))
        self._quick(took, ms)

    def _quick(self, took, ms):
        assert took[0] <= float(ms), 'the first letter took %.0f ms: %s' % (took[0], took)
        assert sorted(took)[-2] <= float(ms), 'a letter took %.0f ms: %s' % (sorted(took)[-2], took)
