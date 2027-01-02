"""Robot keywords for what Garden asks GitHub by itself, and for the history of tickets: a pretended GitHub on this machine, a
shop with tickets whose pull requests are there, and real sessions of `garden mcp`, which ask although no agent calls a tool."""
import http.server, json, os, re, shutil, sqlite3, subprocess, threading, time

from robot.api import logger
from robot.api.deco import keyword, library

import servers
from origins import Session

REPO = 'example/shop'
PR = 'https://github.com/' + REPO + '/pull/%d'
# Each ticket and its pull request.
TICKETS = {'pay': 1, 'shelf': 2, 'till': 3}
# The Garden that is installed here, if it is one: older than what is tested.
OLDER = '/Applications/Garden.app/Contents/Helpers/Garden Updater.app/Contents/MacOS/garden'


class GitHub:
    """What of GitHub Garden asks for, as its own documentation says it answers."""
    def __init__(self):
        # Each pull request has a comment with a picture, which has its number, until a test says otherwise.
        self.comments, self.private, self.wrote, self.commits = {}, False, [], lambda sha: False
        self.pulls, self.main, self.asked, self.refuses, self.behind, self.old = {}, 'f' * 40, [], 0, set(), set()
        me = self

        class Answers(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))['body']
                me.wrote.append((self.command, self.path, self.headers.get('Authorization', '')))
                n = int(self.path.rsplit('/', 2)[1]) if self.command == 'POST' else None
                id = max([900, *me.comments]) + 1 if n else int(self.path.rsplit('/', 1)[1])
                if n:
                    me.comment(id, n, body)
                else:
                    me.comments[id].update(body=body, updated_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
                said = json.dumps(me.comments[id]).encode()
                self.send_response(201 if n else 200), self.send_header('Content-Length', str(len(said))), self.end_headers(), self.wfile.write(said)
            do_PATCH = do_POST

            def do_GET(self):
                me.asked.append((time.time(), self.path, self.headers.get('If-None-Match', '')))
                status, body, tag = me.answer(self.path.split('?')[0], self.headers.get('If-None-Match', ''), self.headers.get('Accept', ''))
                body = body.encode() if isinstance(body, str) else json.dumps(body).encode()
                self.send_response(status)
                if tag:
                    self.send_header('ETag', tag)
                self.send_header('Content-Length', str(0 if status == 304 else len(body)))
                self.end_headers()
                if status != 304:
                    self.wfile.write(body)
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Answers)
        self.url = 'http://127.0.0.1:%d' % self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def answer(self, path, tag, accept):
        at = '/repos/' + REPO
        if self.refuses:
            return self.refuses, {'message': 'not now'}, ''
        if path == at + '/pulls':
            all_ = sorted((p for n, p in self.pulls.items() if n not in self.old), key=lambda p: p['updated_at'], reverse=True)
            mark = '"%x"' % abs(hash(json.dumps(all_)))
            return (304, '', mark) if tag == mark else (200, all_[:30], mark)
        if path.startswith(at + '/pulls/'):
            p = self.pulls.get(int(path.rsplit('/', 1)[1]))
            return (200, dict(p, merged=p['merged_at'] is not None), '') if p else (404, {}, '')
        if path == at + '/commits/HEAD':
            return 200, self.main if accept.endswith('.sha') else {'sha': self.main}, ''
        if path == at:
            return 200, {'full_name': REPO, 'private': self.private}, ''
        if path.startswith(at + '/issues/comments/'):
            id = int(path.rsplit('/', 1)[1])
            c = self.comments.get(id) or (self.comment(id, id, '![The till](https://example.com/till.png)') if id in self.pulls else None)
            return (200, c, '') if c else (404, {}, '')
        if path.startswith(at + '/issues/') and path.endswith('/comments'):
            return 200, [c for c in self.comments.values() if c['issue_url'].endswith('/' + path.split('/')[-2])], ''
        if path.startswith(at + '/commits/') and self.commits(path.rsplit('/', 1)[1]):
            return 200, {'sha': path.rsplit('/', 1)[1]}, ''
        if path.startswith(at + '/compare/'):
            head = path.rsplit('...', 1)[1]
            return 200, {'base_commit': {'sha': self.main}, 'behind_by': 1 if head in self.behind else 0}, ''
        return 404, {}, ''

    def comment(self, id, n, body, at=None):
        self.comments[id] = {'id': id, 'html_url': PR % n + '#issuecomment-%d' % id, 'issue_url': 'https://api.github.com/repos/%s/issues/%d' % (REPO, n), 'author_association': 'OWNER', 'body': body, 'updated_at': at or time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
        return self.comments[id]

    def pull(self, n, **more):
        now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        p = self.pulls.setdefault(n, {'html_url': PR % n, 'number': n, 'head': {'sha': ''}, 'base': {'ref': 'main', 'repo': {'default_branch': 'main'}}, 'merged_at': None, 'merge_commit_sha': 'd' * 40, 'updated_at': now})
        p.update(more, updated_at=now)


@library(scope='SUITE')
class asking:
    def __init__(self):
        self.work = self.hub = self.server = self.keycloak = None
        self.sessions = []

    def _git(self, *a):
        return subprocess.run(['git', '-c', 'user.email=test@example.com', '-c', 'user.name=test', *a], cwd=self.shop, check=True, capture_output=True, text=True).stdout.strip()

    @keyword
    def make_a_shop_on_github(self, work):
        """Three tickets through every gate, each with its pull request at the commit that was tested. No session is open."""
        shutil.rmtree(work, ignore_errors=True)
        self.work, self.shop, self.db = work, os.path.join(work, 'shop'), os.path.join(work, 'garden.db')
        os.makedirs(os.path.join(self.shop, 'tests'))
        self.hub = GitHub()
        os.environ['GARDEN_GITHUB'] = self.hub.url
        # Without a token, as on a computer where nobody set one.
        os.environ.pop('GITHUB_TOKEN', None)
        shot = servers.picture('The till', [('Drawer', 'open')], 'till', work)
        with open(os.path.join(self.shop, 'tests', 'shop.robot'), 'w') as f:
            f.write('*** Test Cases ***\nIt sells\n    [Tags]    case:shop/sell/all    AC-1\n    Log    <img src="%s">    html=yes\n' % shot)
        self._git('init', '-q', '-b', 'main', '.'), self._git('add', '.'), self._git('commit', '-qm', 'one')
        self.head = self._git('rev-parse', 'HEAD')
        for n in TICKETS.values():
            self.hub.pull(n, head={'sha': self.head})
        s = self._session()
        s.call('save_app', id='shop', name='Shop', tests={'folder': 'tests'})
        s.call('save_scenario', app='shop', id='sell', name='Sell', cases=[{'id': 'all', 'name': 'Everything is sold'}])
        for t, n in TICKETS.items():
            s.call('save_ticket', id=t, name='The ' + t, app='shop', criteria=['It works'], cases=['shop/sell/all'], pr=PR % n)
        self._test(s)
        for t in TICKETS:
            s.call('add_evidence', ticket=t, gate='shots', link=PR % TICKETS[t] + '#issuecomment-%d' % TICKETS[t])
            said = s.call('check_gates', ticket=t)
            assert 'not through every gate' not in said, said
        self._close(s)
        # As it is before Garden ever asked by itself.
        self._write("DELETE FROM recordings WHERE id LIKE 'asked-%' OR id LIKE 'github-%'")
        shutil.copy(self.db, self.db + '.first')

    @keyword
    def everything_is_as_at_first(self):
        for s in list(self.sessions):
            self._close(s)
        for e in ('-wal', '-shm', '-journal'):
            if os.path.exists(self.db + e):
                os.remove(self.db + e)
        shutil.copy(self.db + '.first', self.db)
        h = self.hub
        h.comments.clear(), h.pulls.clear(), h.behind.clear(), h.old.clear()
        h.main, h.refuses, h.asked[:] = 'f' * 40, 0, []
        for n in TICKETS.values():
            h.pull(n, head={'sha': self.head})

    def _session(self, db=None, machine='workbench'):
        s = Session(self.shop, db or self.db, machine)
        self.sessions.append(s)
        return s

    def _close(self, s):
        if s.p.poll() is None:
            s.end()
        self.sessions.remove(s)

    def _test(self, s, ticket=None):
        command, env, out = s.turn('Claude', **({'ticket': ticket} if ticket else {}))
        subprocess.run(command + ['tests'], cwd=self.shop, env=env, check=True, capture_output=True, timeout=120)
        s.call('add_evidence', output=os.path.join(out, 'output.xml')), s.call('end_run')

    def _read(self, sql, db=None):
        c = sqlite3.connect(db or self.db, timeout=20)
        try:
            return c.execute(sql).fetchall()
        finally:
            c.close()

    def _write(self, sql, *values, db=None):
        c = sqlite3.connect(db or self.db, timeout=20)
        try:
            c.execute(sql, values), c.commit()
        finally:
            c.close()

    def _ticket(self, t):
        return next(json.loads(x) for (x,) in self._read('SELECT ticket FROM tickets') if json.loads(x)['id'].endswith('-' + t))

    def _said(self, t):
        return subprocess.run(['garden', 'ticket', t], cwd=self.shop, env=dict(os.environ, GARDEN_DB=self.db, GARDEN_MACHINE='workbench'), capture_output=True, text=True).stdout

    def _rounds(self):
        """How often Garden has begun to ask."""
        return len([p for _, p, _ in self.hub.asked if p.split('?')[0].endswith('/pulls') and 'page=1' in p])

    def _asks_again(self):
        """As if the minutes until it is time again had gone by: what it remembers of the last time is from before."""
        n = self._rounds()
        self._long_ago()
        servers.until('GitHub to be asked', lambda: self._rounds() > n, 60)
        time.sleep(1.5)

    def _long_ago(self, db=None):
        rows = self._read("SELECT id, recording FROM recordings WHERE id LIKE 'asked-%'", db)
        for id, text in rows:
            a = json.loads(text)
            for k in ('at', 'tried', 'looked'):
                if a.get(k):
                    a[k] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 1000))
            self._write('UPDATE recordings SET recording = ? WHERE id = ?', json.dumps(a), id, db=db)

    def _first_time(self):
        servers.until('GitHub to be asked', lambda: self._rounds() > 0, 60)
        servers.until('the answer to be kept', lambda: self._read("SELECT id FROM recordings WHERE id LIKE 'github-%'"), 20)

    # --- GitHub

    @keyword
    def a_session_is_open_and_silent(self):
        """Its agent calls nothing."""
        self.quiet = self._session()
        self._first_time()
        assert all(self._ticket(t)['green'] and not self._ticket(t)['merged'] for t in TICKETS)

    @keyword
    def somebody_pushes_and_somebody_merges(self):
        """A new commit for one ticket, and the pull request of another is merged, as it was an hour ago on GitHub's clock."""
        self.at = time.time()
        self.merged = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(self.at - 3600))
        self.hub.pull(1, head={'sha': 'b' * 40})
        self.hub.pull(2, merged_at=self.merged, merge_commit_sha='c' * 40)

    @keyword
    def within_five_minutes_garden_knows(self):
        """Real minutes, and no call."""
        servers.until('the new commit and the merge', lambda: self._ticket('pay')['head'] == 'b' * 40 and self._ticket('shelf')['merged'], 300, every=1)
        took = time.time() - self.at
        pay, shelf = self._ticket('pay'), self._ticket('shelf')
        assert pay['green'] == '' and not all(s['passed'] for s in pay['standings']), pay['standings']
        assert shelf['merged'] == self.merged, shelf['merged']
        assert self._ticket('till')['green'] and not self._ticket('till')['merged']
        logger.info('after %.0f seconds' % took)
        servers.picture('After %.0f seconds, without any agent' % took, [('The pay has a new commit', self._said('pay')[:900]), ('The shelf was merged', self._said('shelf')[:500])], 'github-minutes')

    @keyword
    def github_says_it_was_merged(self):
        self.hub.pull(2, merged_at='2027-01-01T09:00:00Z', merge_commit_sha='c' * 40)
        self._asks_again()
        servers.until('the merge', lambda: self._ticket('shelf')['merged'] == '2027-01-01T09:00:00Z', 20)

    @keyword
    def older_merges_get_their_time(self):
        """Somebody marked two of them by hand before Garden ever asked GitHub, which knows when one was merged. It is asked about
        each of them once, and never again."""
        for t, at in (('shelf', '2026-12-20T10:00:00Z'), ('till', '2026-12-21T10:00:00Z')):
            row = next((id, json.loads(x)) for id, x in self._read('SELECT id, ticket FROM tickets') if json.loads(x)['id'].endswith('-' + t))
            row[1]['merged'] = at
            self._write('UPDATE tickets SET ticket = ? WHERE id = ?', json.dumps(row[1]), row[0])
        self.hub.pull(TICKETS['shelf'], merged_at='2026-12-19T08:30:00Z', merge_commit_sha='c' * 40)
        # Long ago, so no list of what changed lately has them.
        for t in ('shelf', 'till'):
            self.hub.old.add(TICKETS[t])
        self._session()
        said = lambda t: [json.loads(x) for (x,) in self._read("SELECT recording FROM recordings WHERE id LIKE 'github-%'") if json.loads(x)['github'].endswith('-' + t)]
        for _ in range(4):
            if said('shelf') and said('till'):
                break
            self._asks_again()
        assert said('shelf')[0]['merged'] == '2026-12-19T08:30:00Z', said('shelf')
        assert said('till')[0]['merged'] == '', said('till')
        alone = lambda: [p for _, p, _ in self.hub.asked if '/pulls/' in p]
        n = len(alone())
        self._asks_again(), self._asks_again()
        assert len(alone()) == n and len(set(alone())) == n, alone()
        servers.picture('When two older tickets were merged', [('What GitHub said of the shelf', said('shelf')[0]['merged']), ('And of the till', 'nothing: somebody marked it by hand'), ('Asked about them', '\n'.join(alone()))], 'monitor-older')

    @keyword
    def it_stays_taken_back(self):
        servers.until('it to be taken back', lambda: self._ticket('shelf')['merged'] == '', 20)
        self.hub.pull(1, head={'sha': 'a' * 40})
        self._asks_again()
        servers.until('the other news', lambda: self._ticket('pay')['head'] == 'a' * 40, 20)
        assert self._ticket('shelf')['merged'] == ''
        assert 'somebody took that back here' in self._said('shelf')

    @keyword
    def a_pull_request_goes_into_another_branch(self):
        self.hub.pull(3, merged_at='2027-01-01T09:00:00Z', merge_commit_sha='e' * 40, base={'ref': 'next-version', 'repo': {'default_branch': 'main'}})
        self._asks_again()
        servers.until('the ticket to say it', lambda: 'merged into next-version, which isn\'t the main branch' in self._said('till'), 20)
        assert self._ticket('till')['merged'] == ''
        servers.picture('Merged, but not into main', [('The ticket', self._said('till')[:700])], 'github-elsewhere')

    @keyword
    def main_moves(self):
        """Somebody pushes to main, and no pull request changes."""
        self.hub.main = '9' * 40
        self._asks_again()
        servers.until('the tickets to say it', lambda: 'Main has moved to 9999999' in self._said('pay'), 20)
        servers.picture('Main has moved', [('The ticket', self._said('pay')[:700])], 'github-main')

    @keyword
    def many_sessions_ask_once(self, sessions):
        """Also those of a second computer of the team, which has the same rows: here it is the same database."""
        for i in range(int(sessions)):
            self._session(machine='workbench' if i % 2 else 'laptop')
        self._first_time()
        time.sleep(25)
        assert self._rounds() == 1, self.hub.asked
        first = len(self.hub.asked)
        # All three tickets are in one list, and then there is one look at main.
        assert first == 2, self.hub.asked
        self._asks_again()
        assert self._rounds() == 2 and len(self.hub.asked) <= first + 2, self.hub.asked
        # It says what it has already, so an answer without news is empty.
        again = [tag for _, p, tag in self.hub.asked if 'page=1' in p][1]
        assert again, self.hub.asked
        each = 3600 / 200.0
        logger.info('%d questions at first, %d in all after the second time' % (first, len(self.hub.asked)))
        servers.picture('%s sessions, one that asks' % sessions, [('What GitHub was asked', '\n'.join(p + ('   with the mark of the last answer' if t else '') for _, p, t in self.hub.asked)), ('In an hour', 'at most %d times' % each)], 'github-few')

    @keyword
    def nothing_is_asked_while_nothing_is_open(self):
        for t, n in TICKETS.items():
            self.hub.pull(n, merged_at='2027-01-01T09:00:00Z', merge_commit_sha='c' * 40)
        self._asks_again()
        servers.until('all to be merged', lambda: all(self._ticket(t)['merged'] for t in TICKETS), 20)
        n = len(self.hub.asked)
        for id, text in self._read("SELECT id, recording FROM recordings WHERE id LIKE 'asked-%'"):
            self._write('UPDATE recordings SET recording = ? WHERE id = ?', json.dumps(dict(json.loads(text), at='2020-01-01T00:00:00Z', tried='')), id)
        time.sleep(45)
        assert len(self.hub.asked) == n, self.hub.asked[n:]

    @keyword
    def github_answers_no_more(self, how):
        """`refuses`, or `away`. Everything stays, and the ticket says it."""
        before = [self._ticket(t) for t in TICKETS]
        if how == 'refuses':
            self.hub.refuses = 403
            self._asks_again()
        else:
            # Nobody is at this address any more.
            port = self.hub.server.server_port
            self.hub.server.shutdown(), self.hub.server.server_close()
            self._long_ago()
        words = 'GitHub was last asked 1[67] minutes ago: ' + (r'it refused for now, and allows more with \$GITHUB_TOKEN\.' if how == 'refuses' else r"it can't be reached\.")
        servers.until('the ticket to say it', lambda: re.search(words, self._said('pay')), 60, every=1)
        assert [self._ticket(t) for t in TICKETS] == before
        said = self._said('pay')
        assert 'through every gate' in said and 'not through every gate' not in said, said
        servers.picture('GitHub doesn\'t answer', [('The ticket', said[:700])], 'github-' + how)

    @keyword
    def github_answers_again(self):
        self.hub.refuses = 0
        self._asks_again()
        servers.until('the ticket to say it', lambda: 'GitHub was asked just now.' in self._said('pay'), 20)

    # --- the history

    def _events(self, db=None):
        return [json.loads(x) for (x,) in self._read("SELECT recording FROM recordings WHERE id LIKE 'event-%' ORDER BY at, id", db)]

    @keyword
    def a_ticket_goes_its_way(self):
        """From added to taken out, with real calls. Gives the agent's session."""
        s = self._session()
        self.agent = s
        self._first_time()
        s.call('save_ticket', id='drawer', name='The drawer', app='shop', criteria=['It opens'], cases=['shop/sell/all'])
        id = self._ticket('drawer')['id']
        s.call('start_work', ticket='drawer', gate='scenario', agent='Claude'), s.call('start_work', ticket='drawer', gate='passed', agent='Claude')
        self.hub.pull(4, head={'sha': self.head})
        s.call('save_ticket', id='drawer', pr=PR % 4)
        self._test(s, 'drawer')
        s.call('end_work', agent='Claude')
        s.call('add_evidence', ticket='drawer', gate='shots', link=PR % 4 + '#issuecomment-4')
        assert 'not through every gate' not in s.call('check_gates', ticket='drawer')
        self.hub.pull(4, head={'sha': 'b' * 40})
        self._asks_again()
        servers.until('the new commit', lambda: self._ticket('drawer')['head'] == 'b' * 40, 20)
        self.hub.pull(4, merged_at='2027-01-01T09:00:00Z', merge_commit_sha='c' * 40)
        self._asks_again()
        servers.until('the merge', lambda: self._ticket('drawer')['merged'], 20)
        s.call('remove', ticket='drawer')
        self.id = id

    @keyword
    def all_of_it_is_in_the_history(self):
        all_ = [e for e in self._events() if e['ticket'] == self.id]
        kinds = [e['event'] for e in all_]
        logger.info('\n'.join(json.dumps({k: v for k, v in e.items() if v}) for e in all_))
        wants = {'ticket-created': 1, 'work-began': 2, 'work-ended': 2, 'pull-request': 1, 'new-commit': 2, 'run-waited': 1, 'run-began': 1, 'run-ended': 1, 'gate-passed': 4, 'ticket-green': 1, 'gate-failed': 2, 'ticket-not-green': 1, 'merged': 1, 'ticket-removed': 1}
        have = {k: kinds.count(k) for k in set(kinds)}
        assert have == wants, have
        by = {e['event']: e for e in all_}
        assert by['merged']['at'] == '2027-01-01T09:00:00Z' and by['merged']['by'] == 'GitHub' and by['merged']['commit'] == 'c' * 40
        assert by['run-began']['by'] == 'Claude' and by['work-began']['by'] == 'Claude' and by['ticket-created']['by'] == 'an agent'
        assert all(e['machine'] == 'workbench' and e['noted'] and e['at'] and e['app'] == 'shop' for e in all_)
        assert all(e['commit'] and e['gate'] for e in all_ if e['event'].startswith('gate-'))
        # Nothing of it goes away, whatever happens to the ticket: it is gone by now.
        assert self.id not in str(self._read('SELECT id FROM tickets'))
        servers.picture('What happened to one ticket', [('The history', '\n'.join('%s  %-16s %s' % (e['at'][:19], e['event'], ' '.join(x for x in (e['gate'], e['commit'][:7], e['by']) if x)) for e in sorted(all_, key=lambda e: e['noted'])))], 'history-kept')

    @keyword
    def an_agent_reads_it_in_parts(self):
        s, got, more, parts = self.agent, [], {}, 0
        while True:
            said = s.call('show_history', app='shop', most=7, **more)
            parts += 1
            lines = said.split('\n')
            got += [json.loads(l) for l in lines if l.startswith('{')]
            assert ('  ticket-green: ' in said) == (not more), said[:500]
            if 'That is all.' in said:
                break
            more = {'from': next(l[6:] for l in lines if l.startswith('next: '))}
        want = self._events()
        assert parts > 3 and len(got) == len(want) and [e['at'] for e in got] == sorted(e['at'] for e in want), (parts, len(got), len(want))
        green = s.call('show_history', event='ticket-green', ticket=self.id)
        assert green.count('\n{') == 1 and 'Kept since 20' in green, green

    @keyword
    def a_person_saves_it_as_a_file(self):
        import csv
        file = os.path.join(self.work, 'history.csv')
        run = lambda *a: subprocess.run(['garden', 'history', *a], cwd=self.shop, env=dict(os.environ, GARDEN_DB=self.db), capture_output=True, text=True, check=True).stdout
        said = run('--file', file)
        with open(file, newline='') as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == len(self._events()) and '%d events' % len(rows) in said, said
        about = run('--about')
        for name in rows[0]:
            assert '\n%s: ' % name in '\n' + about, name
        assert all('\n%s: ' % r['event'] in about for r in rows) and 'Kept since 20' in about
        with open(file) as f:
            servers.picture('The history as a file', [('garden history --about', about), ('history.csv', f.read()[:1500])], 'history-file')

    @keyword
    def a_made_up_year_has_known_answers(self):
        """Forty tickets whose course is known, as rows of the history alone: the tickets themselves aren't there."""
        want, day = {}, lambda n, h=0: '2026-%02d-%02dT%02d:00:00Z' % (1 + n // 28, 1 + n % 28, h)
        c = sqlite3.connect(self.db, timeout=20)
        for i in range(40):
            t, back = 'made-%d' % i, i % 4
            events = [('ticket-created', day(i), ''), ('work-began', day(i, 2), ''), ('ticket-green', day(i, 3), '')]
            for b in range(back):
                events += [('ticket-not-green', day(i + 1, 2 * b), ''), ('ticket-green', day(i + 1, 2 * b + 1), '')]
            # A third are still open, and of some somebody said by hand, later, what GitHub knew.
            if i % 3:
                events += [('merged', day(i + 2), 'c' * 40)] + ([('merged', day(i + 3), '')] if i % 2 else [])
            want[t] = {'created': day(i), 'begun': day(i, 2), 'green': day(i, 3), 'merged': day(i + 2) if i % 3 else '', 'turned_back': back}
            for n, (event, at, commit) in enumerate(events):
                e = {'event': event, 'at': at, 'ticket': t, 'app': 'shop', 'commit': commit, 'noted': at, 'nth': n}
                c.execute('INSERT INTO recordings VALUES (?, ?, ?)', ('event-%s-%s-%d' % (t, event, n), at, json.dumps(e)))
        c.commit(), c.close()
        said = self._session().call('show_history', app='shop', courses=True, most=1000, until='2026-12-01T00:00:00Z')
        got = {x['ticket']: x for x in (json.loads(l) for l in said.split('\n') if l.startswith('{'))}
        for t, w in want.items():
            assert {k: got[t][k] for k in w} == w, (t, got[t], w)
        servers.picture('How each ticket went, from the history alone', [('Forty made-up tickets', '\n'.join(l for l in said.split('\n') if l.startswith('{'))[:2600])], 'history-courses')

    @keyword
    def two_computers_share_it(self):
        """In one team, on a server of its own. Both find out the same merge at the same time."""
        self.keycloak = servers.Keycloak(self.work)
        self.keycloak.ready(), self.keycloak.person('ann', 'home')
        self.server = servers.Server(os.path.join(self.work, 'server'), self.keycloak.issuer, None, '--listen', '127.0.0.1', '--plain').start()
        self.one, self.two = servers.Machine(self.work, 'one', GARDEN_GITHUB=self.hub.url), servers.Machine(self.work, 'two', GARDEN_GITHUB=self.hub.url)
        self.one.env['GARDEN_DB'] = self.one.db = self.db
        self.one.login(self.server.url, 'ann'), self.two.login(self.server.url, 'ann')
        assert 'The pay' in self.two.garden('tickets')
        # Without the team's server nothing is noted of what GitHub says: a ticket here may be older than the one there.
        self.server.stop()
        self.hub.pull(1, merged_at='2027-01-01T09:00:00Z', merge_commit_sha='c' * 40)
        for m in (self.one, self.two):
            s = Session(m.shop, m.db, m.name)
            self.sessions.append(s)
        servers.until('the ticket to say why', lambda: "the team's server can't be reached" in self._said('pay'), 60)
        assert not [e for m in (self.one, self.two) for e in self._events(m.db) if e['event'] == 'merged']
        self.server.start()
        # Both ask at the same moment, as neither knows of the other's last time.
        for m in (self.one, self.two):
            self._long_ago(m.db)
        for m in (self.one, self.two):
            servers.until('the merge on ' + m.name, lambda: [e for e in self._events(m.db) if e['event'] == 'merged'], 60)
        for s in list(self.sessions):
            self._close(s)
        for m in (self.one, self.two, self.one):
            m.garden('sync')
        ids = [sorted(i for (i,) in self._read("SELECT id FROM recordings WHERE id LIKE 'event-%'", m.db)) for m in (self.one, self.two)]
        assert ids[0] == ids[1] and len([i for i in ids[0] if '-merged-' in i]) == 1, ids
        self.ids = ids[0]

    @keyword
    def older_garden_is_here(self):
        return os.path.exists(OLDER)

    @keyword
    def an_older_garden_keeps_it(self):
        """The one that is installed here works in the same team and the same database, changes a ticket, and takes nothing away."""
        env = dict(self.two.env)
        said = subprocess.run([OLDER, 'tickets'], cwd=self.two.shop, env=env, capture_output=True, text=True)
        assert said.returncode == 0 and 'The pay' in said.stdout, said
        p = subprocess.Popen([OLDER, 'mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=self.two.shop, env=env)
        s = Session.__new__(Session)
        s.env, s.folder, s.asked, s.p = env, self.two.shop, 0, p
        s._say('initialize', id=0, params={'protocolVersion': '2025-11-25', 'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}}), s._say('notifications/initialized')
        s.call('save_ticket', id='till', goal='Written by an older Garden')
        s.end()
        for m in (self.two, self.one):
            m.garden('sync')
        for m in (self.one, self.two):
            now = {i for (i,) in self._read("SELECT id FROM recordings WHERE id LIKE 'event-%'", m.db)}
            assert set(self.ids) <= now, set(self.ids) - now
        assert self._ticket('till')['plan']['goal'] == 'Written by an older Garden'
        servers.picture('Two computers, a server and an older Garden', [('Events on both', '\n'.join(self.ids)), ('The older Garden', subprocess.run([OLDER, 'version'], capture_output=True, text=True).stdout)], 'history-shared')

    @keyword
    def put_github_away(self):
        for s in list(self.sessions):
            self._close(s)
        for x in (self.server, self.keycloak):
            if x is not None:
                x.stop()
        if self.hub:
            self.hub.server.shutdown()
        os.environ.pop('GARDEN_GITHUB', None)
