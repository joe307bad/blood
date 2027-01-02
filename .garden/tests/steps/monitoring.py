"""Robot keywords for the Monitor page: .garden/plans/yv4x3-monitor-page.md. A shop whose tickets came in and were merged at
known times, both apps, and the same numbers counted here, in another way, from the rows as they are kept."""
import csv, datetime, io, json, os, random, shutil, sqlite3, statistics, subprocess, sys, tempfile, time

from robot.api import logger
from robot.api.deco import keyword, library
from robot.libraries.BuiltIn import BuiltIn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import device, dots, pages, screen, servers
from speed import calm

MONITOR, FLOW_APP, FLOW_DAYS = 90, 91, 92  # garden/app/monitor.blood
VIEW, TICKET = pages.VIEW, pages.TICKET
DAY = datetime.timedelta(days=1)
LIMIT = pages.LIMIT
YEARS = 5000


def text(t):
    return t.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def said(d):
    return d.strftime('%A, %B ') + str(d.day)


def short(d):
    return d.strftime('%b ') + str(d.day)


class Shop:
    """Tickets of two applications. `began` days ago the first came in; on one day in between nothing happened."""

    def __init__(self, now, began=20, zone=None):
        self.now, self.zone, self.rows, self.unclear, self.quiet = now, zone, [], [], now.astimezone(zone).date() - 5 * DAY
        dice, n = random.Random(5), 0
        for back in range(began, -1, -1):
            for k in range(0 if back == 5 else 1 + dice.randrange(4)):
                # Near midnight as well, where a day's end is the reader's own.
                made = now - back * DAY + datetime.timedelta(hours=dice.choice((-11, -7, -3, 0, 3, 7, 11)), minutes=dice.randrange(50))
                made = min(made, now - datetime.timedelta(minutes=3 + k))
                if self.day(made) == self.quiet:
                    made -= DAY
                merged = made + datetime.timedelta(hours=dice.randrange(1, 90))
                if merged >= now or self.day(merged) == self.quiet or n % 4 == 3:
                    merged = None
                self.rows.append({'id': 'r%03d' % n, 'name': 'Work %03d' % n, 'app': ('shop', 'site')[n % 3 == 2], 'created': made, 'merged': merged})
                n += 1
        # Two that somebody marked by hand, and of which GitHub never said anything.
        for k in range(2):
            self.unclear.append({'id': 'h%d' % k, 'name': 'Marked by hand %d' % k, 'app': 'shop', 'created': now - 9 * DAY, 'merged': now - (k + 2) * DAY})

    def day(self, t):
        return t.astimezone(self.zone).date()

    def keep(self, db):
        put = lambda table, id, at, what: c.execute(f'INSERT OR REPLACE INTO {table} VALUES (?,?,?)', (id, at, json.dumps(what, separators=(',', ':'))))
        with sqlite3.connect(db) as c:
            for table in ('apps', 'tickets', 'tests', 'recordings', 'ps_crud'):
                c.execute('DELETE FROM ' + table)
            for a in ('shop', 'site'):
                put('apps', a, text(self.now), {'id': a, 'name': a.capitalize(), 'about': '', 'scenarios': []})
            for n, r in enumerate(self.rows + self.unclear):
                made, merged, pr = text(r['created']), text(r['merged']) if r['merged'] else '', 'https://github.com/shop/till/pull/%d' % (n + 1)
                put('tickets', r['id'], made, {'id': r['id'], 'name': r['name'], 'app': r['app'], 'branch': '', 'cases': [], 'plan': {'goal': '', 'users_see': '', 'text': '', 'criteria': []}, 'gates': [], 'evidence': [],
                                               'pr': pr, 'head': '', 'created': made, 'merged': merged})
                if r in self.rows and merged:
                    put('recordings', 'github-' + r['id'], merged, {'github': r['id'], 'pr': pr, 'merged': merged, 'merge': '%040x' % n, 'into': 'main', 'home': True})

    def rows_of(self, days, app=''):
        """What the page lists, the newest day first, as people read it."""
        today, out = self.day(self.now), []
        first = min(self.day(r['created']) for r in self.rows + self.unclear)
        for n in range(days):
            d = today - n * DAY
            if d < first:
                out.append('Before %s nothing was kept' % short(first))
                break
            came, merged = self.on(d, app)
            out.append((('Today, So Far' if n == 0 else said(d)), '%d came in, %d merged' % (len(came), len(merged))))
        return out

    def on(self, d, app=''):
        return [r for r in self.rows + self.unclear if self.day(r['created']) == d and app in ('', r['app'])], [r for r in self.rows if r['merged'] and self.day(r['merged']) == d and app in ('', r['app'])]

    def sums(self, days, app=''):
        """Merged and come in within those days, how many are open, and how many more or fewer than when they began."""
        today = self.day(self.now)
        first = max(today - (days - 1) * DAY, min(self.day(r['created']) for r in self.rows + self.unclear))
        own = [r for r in self.rows + self.unclear if app in ('', r['app'])]
        came = sum(self.day(r['created']) >= first for r in own)
        merged = sum(bool(r['merged']) and self.day(r['merged']) >= first for r in own if r in self.rows)
        opened = sum(not r['merged'] for r in own)
        before = sum(self.day(r['created']) < first and not (r['merged'] and self.day(r['merged']) < first) for r in own if r in self.rows)
        a_day = self.now - DAY
        last = (sum(bool(r['merged']) and r['merged'] > a_day for r in own if r in self.rows), sum(r['created'] > a_day for r in own))
        return came, merged, opened, before, last


@library(scope='SUITE')
class monitoring:
    def __init__(self):
        self.apps, self.devices, self.folder = {}, {}, ''

    @keyword
    def monitor_is_in(self, kind, app):
        self.apps[kind] = app

    @keyword
    def put_monitor_away(self):
        for d in self.devices.values():
            d.close()
        self.devices = {}

    def _device(self, kind):
        if kind not in self.devices:
            d = self.devices[kind] = device.of(kind, self.apps[kind])
            subprocess.run(['sh', os.path.join(device.HERE, 'demo.sh'), d.db], check=True, capture_output=True)
        return self.devices[kind]

    def _look(self, d, name, *says, never=()):
        """A picture as soon as the page says all this."""
        end, path = time.time() + 30, BuiltIn().get_library_instance('screen')._picture(name)
        while True:
            d.picture(path)
            words = ' '.join(screen.run('swift', os.path.join(device.HERE, 'words.swift'), path).split())
            lacking = [w for w in says if w not in words]
            if not lacking or time.time() > end:
                break
            time.sleep(1)
        logger.info(f'<img src="shots/{name}.png" width="700px">', html=True)
        logger.info(words)
        assert not lacking and not [w for w in never if w in words], f'{name} lacks {lacking}: {words}'

    def _voice(self, d, kind):
        """What VoiceOver says for everything on the page, from its top to its end."""
        lib = BuiltIn().get_library_instance('dots')
        lib.reach_into_app(d.pid if kind == 'phone' else d.process.pid)
        try:
            cls, where = ('UIView', dots.PHONE) if kind == 'phone' else ('NSView', dots.MAC)
            words = lib._tell(dots.FIND % (where, '(bool)[v isKindOfClass:(Class)objc_getClass("%s")] && (unsigned long)[(id)[v accessibilityLabel] length] > 0' % cls) + dots.LABELS, dots.JOINED)
        finally:
            lib.leave_app()
        logger.info('VoiceOver: ' + words)
        return words

    def _shop(self, kind, **more):
        d = self._device(kind)
        d.stop()
        shop = Shop(datetime.datetime.now(datetime.timezone.utc), **more)
        shop.keep(d.db)
        return d, shop

    def _numbers(self, shop, days, app=''):
        came, merged, opened, before, last = shop.sums(days, app)
        change = '%d more than' % (opened - before) if opened > before else '%d fewer than' % (before - opened) if opened < before else 'as many as'
        return ['%d merged, %d came in' % last, '%d merged of %d that came in: %d%%.' % (merged, came, int(merged * 100 / came + .5)), '%d are open now, %s when these days began.' % (opened, change)]

    # --- what it shows

    @keyword
    def monitor_counts_like_the_rows(self, kind):
        """For all applications and for one, and for each length of time: the numbers above the chart, and each day under it,
        as VoiceOver says them. Counted a second time here, from the same rows."""
        d, shop = self._shop(kind)
        for days, app in ((30, ''), (7, ''), (90, 'site')):
            d.start('track.monitor', '%d %d %d, %d %d %d' % (d.least + 2500, FLOW_DAYS, days, d.least + 1200, FLOW_APP, ('', 'shop', 'site').index(app)))
            d.wait_for(2 if (days, app) != (30, '') else 0)
            time.sleep(4)
            self._look(d, 'monitor-%s-%d' % (kind, days), 'Monitor', 'Last 24 Hours', 'Left and grey: came in')
            heard = self._voice(d, kind)
            lacking = [n for n in self._numbers(shop, days, app) if n not in heard]
            at = 0
            for row in shop.rows_of(days, app):
                for part in (row if isinstance(row, tuple) else (row,)):
                    found = heard.find(part, at)
                    if found < 0:
                        lacking.append(part)
                        break
                    at = found
            assert not lacking, 'for %d days of %s it lacks %s' % (days, app or 'all', lacking)
            d.stop()
        quiet = next(r for r in shop.rows_of(30) if r[0] == said(shop.quiet))
        assert quiet[1] == '0 came in, 0 merged', quiet

    @keyword
    def another_zone_has_other_days(self):
        """The same tickets for somebody in Auckland: their day began hours ago, or ends sooner."""
        zone = __import__('zoneinfo').ZoneInfo('Pacific/Auckland')
        d, shop = self._shop('mac', zone=zone)
        here = Shop(shop.now)
        here.rows, here.unclear = shop.rows, shop.unclear
        assert here.rows_of(30) != shop.rows_of(30), 'the two zones have the same days'
        d.start('track.monitor', TZ='Pacific/Auckland')
        self._look(d, 'monitor-mac-auckland', 'Last 24 Hours')
        heard = self._voice(d, 'mac')
        lacking = [r for r in shop.rows_of(30) if isinstance(r, tuple) and not any(r[0] in h and r[1] in h for h in self._pairs(heard))]
        assert not lacking, lacking
        d.stop()

    def _pairs(self, heard):
        parts = heard.split('|')
        return parts + [a + '|' + b for a, b in zip(parts, parts[1:])] + [a + '|' + b + '|' + c for a, b, c in zip(parts, parts[1:], parts[2:])]

    @keyword
    def a_day_leads_to_its_tickets(self, kind):
        """The day is pressed, which lists the tickets of then, and one of them, which opens."""
        d, shop = self._shop(kind)
        today = shop.day(shop.now)
        day = next(x for x in (today - n * DAY for n in range(1, 20)) if all(len(y) > 0 for y in shop.on(x)))
        came, merged = shop.on(day)
        number = (day - datetime.date(1970, 1, 1)).days
        with sqlite3.connect(d.db) as c:  # a ticket is called by its place, as the board has them
            order = [id for (id,) in c.execute('SELECT id FROM tickets ORDER BY at, id')]
        d.start('track.monitor', '%d %d %d' % (d.least + 2500, MONITOR, number))
        d.wait_for(1)
        time.sleep(3)
        self._look(d, 'monitor-%s-day' % kind, said(day), '%d came in, %d merged' % (len(came), len(merged)))
        heard = self._voice(d, kind)
        lacking = [r['name'] for r in came + merged if r['name'] not in heard]
        others = [r['name'] for r in shop.rows + shop.unclear if r not in came and r not in merged and r['name'] in heard]
        assert not lacking and not others, 'lacks %s, has %s' % (lacking, others)
        one = merged[0]
        places = [int(l.split()[2]) for l in d.said() if l.startswith('place ')] or [order.index(one['id'])]
        d.start('track.monitor', '%d %d %d, %d %d %d' % (d.least + 2500, MONITOR, number, d.least + 1500, TICKET, places[0]))
        d.wait_for(2)
        time.sleep(3)
        self._look(d, 'monitor-%s-ticket' % kind, one['name'])
        d.stop()

    @keyword
    def what_isnt_known_is_said(self, kind):
        """Merged by hand: named, and on no day. Before the first ticket: not known, which isn't zero. And a garden without any."""
        d, shop = self._shop(kind)
        d.start('track.monitor/unknown')
        self._look(d, 'monitor-%s-unknown' % kind, 'Marked by hand 0', 'Marked by hand 1', 'counted on no day', never=('Work 0',))
        d.start('track.monitor/' + (shop.day(shop.now) - 40 * DAY).isoformat())
        self._look(d, 'monitor-%s-before' % kind, 'Nothing was kept on this day')
        d.start('track.monitor/' + shop.quiet.isoformat())
        self._look(d, 'monitor-%s-quiet' % kind, 'No ticket came in, and none was merged')
        with sqlite3.connect(d.db) as c:
            c.execute('DELETE FROM tickets')
        d.start('track.monitor')
        self._look(d, 'monitor-%s-empty' % kind, 'No tickets yet')
        d.stop()

    @keyword
    def track_leads_to_monitor(self, kind):
        d, _ = self._shop(kind)
        d.start('track', '%d %d 0' % (d.least + 2500, MONITOR))
        d.wait_for(1)
        self._look(d, 'monitor-%s-from-track' % kind, 'Monitor', 'Last 24 Hours')
        d.start('track')
        self._look(d, 'monitor-%s-track' % kind, 'Monitor', 'What came in and was merged')
        d.stop()

    # --- how quick it is

    @keyword
    def monitor_is_as_quick_as_other_pages(self, kind, rounds):
        """With 5,000 tickets and a year of history: 95 of 100 presses show it no later than Track, which has the same tickets."""
        d = self._device(kind)
        d.stop()
        now = datetime.datetime.now(datetime.timezone.utc)
        shop = Shop(now, began=0)
        shop.rows, shop.unclear, dice = [], [], random.Random(3)
        for n in range(YEARS):
            made = now - datetime.timedelta(minutes=dice.randrange(365 * 24 * 60))
            merged = made + datetime.timedelta(hours=dice.randrange(1, 200))
            shop.rows.append({'id': 'r%04d' % n, 'name': 'Work %04d' % n, 'app': ('shop', 'site')[n % 2], 'created': made, 'merged': merged if merged < now else None})
        shop.keep(d.db)
        with sqlite3.connect(d.db) as c:
            for r in shop.rows:
                for k, event in enumerate(('ticket-created', 'work-began', 'run-waited', 'run-began', 'gate-passed', 'gate-passed', 'gate-passed', 'run-ended', 'work-ended', 'pr-opened', 'ticket-green', 'merged')):
                    e = {'event': event, 'at': text(r['created'] + k * datetime.timedelta(minutes=9)), 'ticket': r['id'], 'app': r['app'], 'commit': 'c' * 40, 'machine': 'workbench', 'noted': text(r['created']), 'nth': k}
                    c.execute('INSERT INTO recordings VALUES (?,?,?)', ('event-%s-%s-%d' % (event, r['id'], k), e['at'], json.dumps(e, separators=(',', ':'))))
        calm()
        number, today = (now.astimezone().date() - datetime.date(1970, 1, 1)).days, []
        for n in range(int(rounds)):
            today += [('Queues', VIEW, pages.QUEUES), ('Track', VIEW, pages.TRACK), ('Monitor', MONITOR, 0), ('90 days', FLOW_DAYS, 90), ('A day', MONITOR, number - 1 - n % 30), ('30 days', MONITOR, 0), ('30 days', FLOW_DAYS, 30)]
        # The second `Monitor` shows 90 days: it is timed as that.
        presses = [('90 days' if p == '30 days' and k == MONITOR else p, k, a) for p, k, a in today]
        d.start('queues', pages.script(presses, d.least))
        found = pages.table(presses, d.wait_for(len(presses)))
        logger.info(f'<pre>{pages.report(found)}</pre>', html=True)
        logger.console(f'\n{kind}\n{pages.report(found)}')
        self._look(d, 'monitor-%s-many' % kind, 'Monitor', 'Last 24 Hours')
        d.stop()
        most = max(LIMIT, pages.share(found['Track'], .95))
        slow = {p: round(pages.share(ms, .95)) for p, ms in found.items() if p not in ('Track', 'Queues') and pages.share(ms, .95) > most}
        assert not slow, 'slower than %.0f ms: %s' % (most, slow)

    # --- another chart

    @keyword
    def another_chart_needs_nothing_new(self, db, shop):
        """How long work took from its begin to its merge, week by week, drawn from the history as a person saves it: nothing
        is asked of Garden that it doesn't keep already."""
        began, weeks = {}, {}
        file = os.path.join(tempfile.mkdtemp(prefix='garden-chart-'), 'history.csv')
        done = subprocess.run(['garden', 'history', '--file', file], cwd=shop, env=dict(os.environ, GARDEN_DB=db), capture_output=True, text=True)
        assert done.returncode == 0, done.stdout + done.stderr
        with open(file, newline='') as f:
            for e in csv.DictReader(f):
                at = datetime.datetime.fromisoformat(e['at'].replace('Z', '+00:00')) if e['at'] else None
                if e['event'] == 'work-began':
                    began.setdefault(e['ticket'], at)
                elif e['event'] == 'merged' and e['ticket'] in began:
                    weeks.setdefault(at.strftime('%G, week %V'), []).append((at - began.pop(e['ticket'])).total_seconds() / 3600)
        shutil.rmtree(os.path.dirname(file))
        assert len(weeks) > 2, weeks
        servers.picture('Hours from begun to merged', [(w, '#' * round(statistics.median(h)) + ' %.0f' % statistics.median(h)) for w, h in sorted(weeks.items())], 'monitor-another-chart')
