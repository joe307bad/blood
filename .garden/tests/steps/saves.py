"""Saving while many sessions are open: the real `garden mcp`, each in a checkout of its own, with one database for all."""
import json, os, re, shutil, signal, sqlite3, subprocess, sys, tempfile, threading, time
from robot.api import logger
from robot.api.deco import keyword, library

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import many

# The Garden that is installed here, if it is one: older than what is tested.
OLDER = '/Applications/Garden.app/Contents/Helpers/Garden Updater.app/Contents/MacOS/garden'


class Refused(Exception):
    pass


class Session:
    def __init__(self, folder, db, garden='garden'):
        env = {k: v for k, v in os.environ.items() if k != 'GARDEN_HUB'}
        self.folder, self.asked, self.lock = folder, 0, threading.Lock()
        self.process = subprocess.Popen([garden, 'mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, cwd=folder,
                                        env={**env, 'GARDEN_DB': db, 'GARDEN_MACHINE': 'workbench'})
        self._say('initialize', id=0, params={'protocolVersion': '2025-11-25', 'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}})
        self._say('notifications/initialized')

    def _say(self, method, **more):
        self.process.stdin.write(json.dumps({'jsonrpc': '2.0', 'method': method, **more}) + '\n')
        self.process.stdin.flush()

    def call(self, tool, /, **arguments):
        """What Garden said, and how many seconds it took."""
        with self.lock:
            self.asked += 1
            n, from_ = self.asked, time.monotonic()
            self._say('tools/call', id=n, params={"name": tool, "arguments": arguments})
            for line in self.process.stdout:
                said = json.loads(line)
                if said.get('id') != n:
                    continue
                if 'error' in said:
                    raise Refused(json.dumps(said['error']))
                text = '\n'.join(c.get('text', '') for c in said['result']['content'])
                if said['result'].get('isError'):
                    raise Refused(text)
                return text, time.monotonic() - from_
        raise AssertionError(f"{tool}: garden mcp ended")

    def helpers(self):
        """Its `garden plans --beside`."""
        out = subprocess.run(['ps', '-axo', 'pid=,ppid=,command='], capture_output=True, text=True).stdout
        return [int(l.split()[0]) for l in out.splitlines() if int(l.split()[1]) == self.process.pid and 'plans --beside' in l]

    def close(self):
        if self.process.poll() is None:
            self.process.stdin.close()
            try:
                self.process.wait(30)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()


def until(what, met, seconds=20):
    end = time.monotonic() + seconds
    while not met():
        assert time.monotonic() < end, f'no {what} within {seconds} seconds'
        time.sleep(0.2)


def seconds_used(pid):
    """The processor time of a process so far."""
    t = subprocess.run(['ps', '-o', 'time=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
    days, _, rest = t.rpartition('-')
    total = 0.0
    for part in rest.split(':'):
        total = total * 60 + float(part)
    return total + 86400 * int(days or 0)


@library(scope='GLOBAL')
class saves:
    def __init__(self):
        self.sessions, self.folder, self.readers, self.stop = [], '', [], threading.Event()

    @keyword
    def sessions_are_open(self, n, older=0):
        """`n` sessions with this Garden, and `older` with the one that is installed here. Each has a checkout with a plan."""
        self.everything_is_closed()
        self.folder = tempfile.mkdtemp(prefix='garden-saves-')
        self.db = os.path.join(self.folder, 'garden.db')
        many.fill(self.db)
        for i in range(int(n) + int(older)):
            at = os.path.join(self.folder, f'checkout-{i}')
            os.makedirs(os.path.join(at, '.garden', 'plans'))
            subprocess.run(['git', 'init', '-q', at], check=True)
            self.sessions.append(Session(at, self.db, 'garden' if i < int(n) else OLDER))
        self.app = self._one("SELECT id FROM apps LIMIT 1")
        # A new ticket's ID gets a code from Garden, which says it.
        self.plans = [re.search(r'Saved (\S+)\.', s.call('save_ticket', id=f'of-session-{i}', name=f'Plan of session {i}', app=self.app, plan='As it was')[0]).group(1)
                      for i, s in enumerate(self.sessions)]

    @keyword
    def older_garden_is_here(self):
        return os.access(OLDER, os.X_OK)

    @keyword
    def everything_is_closed(self):
        self.stop.set()
        for r in self.readers:
            r.join(30)
        for s in self.sessions:
            s.close()
        if self.folder:
            shutil.rmtree(self.folder, ignore_errors=True)
        self.sessions, self.readers, self.folder, self.stop = [], [], '', threading.Event()

    def _one(self, sql, *row):
        for _ in range(100):
            try:
                with sqlite3.connect(f'file:{self.db}?mode=ro', uri=True, timeout=10) as db:
                    r = db.execute(sql, row).fetchone()
                return r[0] if r else ''
            except sqlite3.OperationalError:
                time.sleep(0.1)
        raise AssertionError('the database was in use all the time')

    def _plan(self, i):
        return self._one("SELECT json_extract(ticket, '$.plan.text') FROM tickets WHERE id = ?", self.plans[i]) or ''

    def _write_plan(self, i, text):
        with open(os.path.join(self.sessions[i].folder, '.garden', 'plans', self.plans[i] + '.md'), 'w') as f:
            f.write(text + '\n')

    @keyword
    def others_read_without_a_pause(self, n):
        """Each reads everything again and again, so that somebody always does."""
        def read():
            while not self.stop.is_set():
                subprocess.run(['garden', 'tickets', '--db', self.db], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(int(n)):
            self.readers.append(threading.Thread(target=read, daemon=True))
            self.readers[-1].start()

    @keyword
    def every_save_gets_through(self, each, within=2):
        """All sessions save at the same time, one ticket after another."""
        took, wrong = [], []

        def save(i, s):
            for k in range(int(each)):
                try:
                    took.append(s.call('save_ticket', id=f'save-{i}-{k}-at-once', name=f'Saved {i} {k}', app=self.app)[1])
                except Refused as e:
                    wrong.append(str(e))
                time.sleep(0.5)
        all_ = [threading.Thread(target=save, args=x) for x in enumerate(self.sessions)]
        for t in all_:
            t.start()
        for t in all_:
            t.join()
        took.sort()
        told = f'{len(took)} saves: half within {took[len(took) // 2]:.2f} s, the slowest {took[-1]:.2f} s'
        logger.info(told, also_console=True)
        assert not wrong, wrong
        there = self._one("SELECT count(*) FROM tickets WHERE id LIKE '%-at-once'")
        assert there == len(self.sessions) * int(each), there
        assert took[-1] <= float(within), took[-5:]
        return told

    def _watchers(self):
        return [p for s in self.sessions for p in s.helpers()]

    @keyword
    def nothing_is_read_while_nothing_changes(self, seconds=20):
        """No helper uses a hundredth of a processor, and none is seen with the database open."""
        helpers = self._watchers()
        assert len(helpers) == len(self.sessions), helpers
        time.sleep(5)
        before, seen = {p: seconds_used(p) for p in helpers}, 0
        end = time.monotonic() + float(seconds)
        while time.monotonic() < end:
            out = subprocess.run(['lsof', '-t', self.db], capture_output=True, text=True).stdout.split()
            seen += len([p for p in out if int(p) in helpers])
        used = {p: (seconds_used(p) - before[p]) / float(seconds) * 100 for p in helpers}
        logger.info(f'the busiest helper used {max(used.values()):.2f} percent, all {sum(used.values()):.2f}', also_console=True)
        assert seen == 0, f'{seen} looks found the database open'
        assert max(used.values()) < 1, used

    @keyword
    def every_plan_reaches_its_ticket(self, text, within=10):
        for i in range(len(self.sessions)):
            self._write_plan(i, f'{text} {i}')
        for i in range(len(self.sessions)):
            until(f'plan of session {i}', lambda: self._plan(i).strip() == f'{text} {i}', float(within))

    @keyword
    def one_helper_watches_for_all(self):
        """Who has the lock. The others don't have it."""
        out = subprocess.run(['lsof', '-t', os.path.join(self.folder, '.garden.db.watcher.lock')], capture_output=True, text=True).stdout.split()
        with open(os.path.join(self.folder, '.garden.db.watcher.lock'), 'rb'):
            pass
        holders = [int(p) for p in out if int(p) in self._watchers()]
        assert len(holders) == 1, f'{holders} of {self._watchers()}'
        return holders[0]

    @keyword
    def the_watcher_is_killed(self):
        """It is this test's own process: the helper of a session that the test opened."""
        first = self.one_helper_watches_for_all()
        os.kill(first, signal.SIGKILL)
        self.sessions = [s for s in self.sessions if first not in s.helpers()] + [s for s in self.sessions if first in s.helpers()]
        time.sleep(3)
        holders = subprocess.run(['lsof', '-t', os.path.join(self.folder, '.garden.db.watcher.lock')], capture_output=True, text=True).stdout.split()
        assert holders and str(first) not in holders, holders

    @keyword
    def somebody_holds_the_data(self):
        """As long as `it_is_free_again` isn't called, nobody can read or write."""
        self.held = sqlite3.connect(self.db, timeout=30, isolation_level=None, check_same_thread=False)
        self.held.execute('BEGIN EXCLUSIVE')

    @keyword
    def it_is_free_again(self):
        self.held.execute('ROLLBACK')
        self.held.close()

    @keyword
    def a_save_is_refused_plainly_and_kept(self):
        for tool, given in (('save_ticket', dict(id='than-now', name='Saved later', app=self.app)),):
            try:
                said, _ = self.sessions[0].call(tool, **given)
                raise AssertionError(f'it said that it was saved: {said}')
            except Refused as e:
                said = str(e)
            logger.info(said)
            for w in ('NOT SAVED', f'Call {tool} again', 'is kept in'):
                assert w in said, (w, said)
            file = re.search(r'is kept in (\S+\.json)', said).group(1)
            assert json.load(open(file)) == given
        self.given = given
        return said.replace(os.path.dirname(self.db), '~/.garden')

    @keyword
    def the_same_works_later(self):
        self.sessions[0].call('save_ticket', **self.given)
        assert self._one("SELECT count(*) FROM tickets WHERE id LIKE '%-than-now'") == 1
