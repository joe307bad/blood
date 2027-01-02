"""Robot keywords for the screenshots that Garden puts into a pull request: garden/core/screenshots.blood. GitHub is a
pretended one on this machine, and the repository that the pictures are pushed to is a folder."""
import os, re, shutil, subprocess, time

from robot.api import logger
from robot.api.deco import keyword, library
from robot.libraries.BuiltIn import BuiltIn

import servers
from asking import GitHub, OLDER, PR, asking
from posting import words_in

TICKET, NUMBER = 'card', 7
CASES = {'pay': 'Somebody pays', 'list': 'The shelf is listed'}
# What is in a picture: nobody's address, for documents only, and a made-up key.
ADDRESS, KEY = '198.51.100.23', 'ghp_A1b2C3d4E5A1b2C3d4E5A1b2C3d4E5F6g7H8'


@library(scope='SUITE')
class showing(asking):
    @keyword
    def make_a_shop_with_a_pull_request(self, work):
        """A ticket with two use cases, its tests with a picture each, its branch and its pull request."""
        shutil.rmtree(work, ignore_errors=True)
        self.work, self.shop, self.db = work, os.path.join(work, 'shop'), os.path.join(work, 'garden.db')
        self.far = os.path.join(work, 'example', 'shop.git')
        os.makedirs(os.path.join(self.shop, 'tests')), os.makedirs(self.far)
        subprocess.run(['git', 'init', '-q', '--bare', self.far], check=True)
        self.hub = GitHub()
        self.hub.commits = lambda sha: subprocess.run(['git', 'cat-file', '-e', sha], cwd=self.far, capture_output=True).returncode == 0
        os.environ['GARDEN_GITHUB'], os.environ['GITHUB_TOKEN'] = self.hub.url, 'pretended'
        self.pictures = {c: servers.picture(CASES[c], [('Drawer', 'open')], c, work) for c in CASES}
        self.secret = servers.picture('The till', [('Server', ADDRESS), ('Key', KEY), ('Takes', 'cash and cards')], 'secret', work)
        self._git('init', '-q', '-b', 'main', '.')
        self._tests(), self._git('remote', 'add', 'origin', self.far)
        s = self._session()
        s.call('save_app', id='shop', name='Shop', tests={'folder': 'tests'})
        s.call('save_scenario', app='shop', id='sell', name='Sell', cases=[{'id': c, 'name': n} for c, n in CASES.items()])
        s.call('save_ticket', id=TICKET, name='Pay by card', app='shop', criteria=['It pays'], cases=['shop/sell/' + c for c in CASES], pr=PR % NUMBER)
        self._close(s)
        shutil.copy(self.db, self.db + '.first')
        self.first = self.head

    def _tests(self, names=None, **pictures):
        """A test for each use case, with its own picture, another one, or with None none."""
        with open(os.path.join(self.shop, 'tests', 'shop.robot'), 'w') as f:
            f.write('*** Test Cases ***\n')
            for c, n in (names or CASES).items():
                shot = pictures.get(c, self.pictures[c])
                f.write('%s\n    [Tags]    case:shop/sell/%s    AC-1\n    Log    %s\n\n' % (n, c, '<img src="%s">    html=yes' % shot if shot else 'nothing to see'))
        self._git('add', '.'), self._git('commit', '-q', '--allow-empty', '-m', 'work')
        self.head = self._git('rev-parse', 'HEAD')
        self.hub.pull(NUMBER, head={'sha': self.head})

    @keyword
    def the_shop_is_as_at_first(self):
        for s in list(self.sessions):
            self._close(s)
        for e in ('-wal', '-shm', '-journal'):
            if os.path.exists(self.db + e):
                os.remove(self.db + e)
        shutil.copy(self.db + '.first', self.db)
        h = self.hub
        h.comments.clear(), h.wrote.clear()
        h.private = False
        self._git('reset', '-q', '--hard', self.first)
        self.head = self.first
        h.pull(NUMBER, head={'sha': self.head})
        subprocess.run(['git', 'update-ref', '-d', 'refs/heads/pictures-%d' % NUMBER], cwd=self.far, check=True)

    def _ran(self, s):
        self._test(s, TICKET)
        return s

    def _gate(self, s):
        said = s.call('check_gates', ticket=TICKET)
        return re.search(r'^\s+((?:not )?passed): Screenshots in the PR \(shots\), ?(.*)$', said, re.M).groups()

    def _ours(self):
        return [c for c in self.hub.comments.values() if c['body'].startswith('<!-- garden: screenshots of')]

    def _shown(self, c):
        """Each picture of the comment as it is in the repository, by the name of the test it stands under."""
        out = {}
        for part in c['body'].split('\n## ')[1:]:
            for sha, name in re.findall(r'<img src="https://[a-z.]+/example/shop/(?:raw/)?([0-9a-f]{40})/([^"]+)"', part):
                to = os.path.join(self.work, 'shown-' + name)
                with open(to, 'wb') as f:
                    f.write(subprocess.run(['git', 'show', '%s:%s' % (sha, name)], cwd=self.far, check=True, capture_output=True).stdout)
                out.setdefault(part.split('\n')[0], []).append(to)
        return out

    def _told(self, said):
        """What an agent heard, for a picture that people see: without this machine's folders, and with a key that nobody takes
        for a real one."""
        said = re.sub(r"^.*?'text': '(.*)'}\], 'isError'.*$", r'\1', said, flags=re.S)
        return said.replace(self.work, '~/work').replace(os.path.realpath(self.work), '~/work').replace(KEY, KEY[:8] + '... (made up)')

    @keyword
    def garden_writes_the_comment(self):
        """A part for each test, with the picture that it took, as people would see it."""
        s = self._ran(self._session())
        said = s.call('post_screenshots', ticket=TICKET)
        assert 'Posted: 2 screenshots of 2 tests' in said and 'is green' in said, said
        ours = self._ours()
        assert len(ours) == 1 and ours[0]['html_url'] in said, ours
        shown = self._shown(ours[0])
        assert {n: len(p) for n, p in shown.items()} == {n: 1 for n in CASES.values()}, shown
        for n, (p,) in shown.items():
            assert n in ' '.join(words_in(p).split()), '%s shows another picture' % n
        assert self._gate(s) == ('passed', ours[0]['html_url'])
        servers.picture('Garden writes the comment', [('The agent hears', said), ('The comment', ours[0]['body'])], 'shots-posted')

    @keyword
    def posting_again_changes_the_same_comment(self):
        """Other people's comments stay as they are, and so do the pictures from before."""
        other = self.hub.comment(77, NUMBER, 'Looks good')
        s = self._ran(self._session())
        s.call('post_screenshots', ticket=TICKET)
        one = self._ours()[0]
        before, address = one['body'], one['html_url']
        old = re.search('[0-9a-f]{40}', before)[0]
        self._tests(pay=self.pictures['list'])
        time.sleep(1.1)
        self._ran(s)
        gate = self._gate(s)
        assert gate[0] == 'not passed' and 'newer screenshots' in gate[1], gate
        said = s.call('post_screenshots', ticket=TICKET)
        assert "Changed Garden's comment" in said and self._gate(s) == ('passed', address), said
        # Another session, later, finds the same comment.
        self._close(s)
        s = self._session()
        s.call('post_screenshots', ticket=TICKET)
        now = self._ours()
        assert len(now) == 1 and now[0]['html_url'] == address and now[0]['body'] != before and self.hub.comments[77] == other, self.hub.comments
        assert [w[0] for w in self.hub.wrote] == ['POST', 'PATCH', 'PATCH'], self.hub.wrote
        assert CASES['list'] in ' '.join(words_in(self._shown(now[0])[CASES['pay']][0]).split())
        tip = subprocess.run(['git', 'merge-base', '--is-ancestor', old, 'refs/heads/pictures-%d' % NUMBER], cwd=self.far)
        assert tip.returncode == 0, 'the pictures from before are gone'
        servers.picture('The second time', [('With newer pictures', gate[1]), ('After posting again', said), ('What GitHub was sent', '\n'.join(' '.join(w[:2]) for w in self.hub.wrote))], 'shots-again')

    @keyword
    def a_use_case_without_a_picture_is_named(self):
        self._tests(list=None)
        s = self._ran(self._session())
        said = s.call('post_screenshots', ticket=TICKET)
        gate = self._gate(s)
        assert gate[0] == 'not passed' and 'shop/sell/list' in gate[1] and 'shop/sell/pay' not in gate[1], gate
        servers.picture('A use case without a picture', [('The agent hears', said), ('The gate', ' '.join(gate))], 'shots-lacking')

    @keyword
    def only_its_own_comment_with_new_pictures_counts(self):
        """Handed in by hand: each that isn't one is refused with why, and the gate stays as it was."""
        s = self._ran(self._session())
        said = []
        picture = '![It pays](https://example.com/pays.png)'
        self.hub.pull(8, head={'sha': self.head})
        self.hub.comment(21, 8, picture), self.hub.comment(22, NUMBER, 'Here they are'), self.hub.comment(23, NUMBER, picture, '2020-01-01T00:00:00Z'), self.hub.comment(24, NUMBER, picture)
        for link, why in (('https://example.com/nothing-here', "isn't a comment in the ticket's own pull request"), (PR % 8 + '#issuecomment-21', "isn't a comment in the ticket's own pull request"),
                          (PR % NUMBER + '#issuecomment-21', "isn't in " + PR % NUMBER), (PR % NUMBER, "isn't a comment"), (PR % NUMBER + '#issuecomment-99', "couldn't"),
                          (PR % NUMBER + '#issuecomment-22', 'has no picture'), (PR % NUMBER + '#issuecomment-23', 'before the newest results')):
            try:
                answer = s.call('add_evidence', ticket=TICKET, gate='shots', link=link)
            except AssertionError as e:
                answer = str(e)
            assert why in answer, '%s: %s' % (link, answer)
            assert self._gate(s)[0] == 'not passed', link
            said.append((link, why))
        s.call('add_evidence', ticket=TICKET, gate='shots', link=PR % NUMBER + '#issuecomment-24')
        assert self._gate(s) == ('passed', PR % NUMBER + '#issuecomment-24')
        servers.picture('Comments that were handed in by hand', said + [(PR % NUMBER + '#issuecomment-24', 'counts')], 'shots-by-hand')

    @keyword
    def nothing_private_is_posted_undecided(self):
        """An address and a key are in a picture. Nothing leaves this machine until both are decided, and what is covered is
        gone from the picture that is posted. The next run with the same words isn't asked about again."""
        self._tests(pay=self.secret)
        s = self._ran(self._session())
        first = s.call('post_screenshots', ticket=TICKET)
        asked = dict(re.findall(r'^  (\w+): (.+?), in picture', first, re.M))
        assert 'Nothing was posted' in first and sorted(asked.values()) == ['IP address ' + ADDRESS, 'Token or key ' + KEY], first
        ids = {v: k for k, v in asked.items()}
        nothing = lambda: not self.hub.wrote and not subprocess.run(['git', 'for-each-ref'], cwd=self.far, capture_output=True, text=True).stdout
        assert nothing()
        second = s.call('post_screenshots', ticket=TICKET, fine=[ids['IP address ' + ADDRESS]])
        assert 'Nothing was posted' in second and ADDRESS not in second and KEY in second and nothing(), second
        said = s.call('post_screenshots', ticket=TICKET, cover=[ids['Token or key ' + KEY]])
        assert 'Posted' in said, said
        shown = self._shown(self._ours()[0])[CASES['pay']][0]
        words = ' '.join(words_in(shown).split())
        assert ADDRESS in words and 'ghp' not in words and 'cash and cards' in words, words
        shutil.copy(shown, os.path.join(BuiltIn().get_variable_value('${OUTPUT DIR}'), 'shots-covered.png'))
        logger.info('<img src="shots-covered.png" width="700">', html=True)
        time.sleep(1.1)
        self._ran(s)
        again = s.call('post_screenshots', ticket=TICKET)
        assert "Changed Garden's comment" in again and 'ghp' not in ' '.join(words_in(self._shown(self._ours()[0])[CASES['pay']][0]).split()), again
        servers.picture('What may be private', [(t, self._told(x)) for t, x in (('Asked', first), ('One is fine', second), ('The other is covered', said))], 'shots-private')

    @keyword
    def the_same_address_in_two_names_is_covered_in_both(self):
        """Two tests are called after one address, which is also in a longer text of one of them."""
        self._tests(names={'pay': 'Somebody pays at %s' % ADDRESS, 'list': 'A shelf at %s is listed by till@%s' % (ADDRESS, ADDRESS)})
        s = self._ran(self._session())
        first = s.call('post_screenshots', ticket=TICKET)
        ids = re.findall(r'^  (\w+): ', first, re.M)
        said = s.call('post_screenshots', ticket=TICKET, cover=ids)
        assert 'Posted' in said, said
        body = self._ours()[0]['body']
        assert ADDRESS not in body and 'Somebody pays at' in body and 'is listed by' in body, body
        servers.picture('An address in the names of two tests', [('Asked', first), ('The comment', body)], 'shots-names')

    @keyword
    def nothing_else_is_touched(self):
        """A stranger wrote a comment that begins as Garden's does, and the project has a hook that refuses every push. Neither
        gets in the way, and neither the comment nor the checkout changes."""
        s = self._session()
        code = self._ticket(TICKET)['id'].split('-')[0]
        self.hub.comment(41, NUMBER, '<!-- garden: screenshots of %s -->\nLook here' % code)
        self.hub.comments[41]['author_association'] = 'NONE'
        stranger = dict(self.hub.comments[41])
        hook = os.path.join(self.shop, '.git', 'hooks', 'pre-push')
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, 'w') as f:
            f.write('#!/bin/sh\ntouch "%s/hooked"\nexit 1\n' % self.work)
        os.chmod(hook, 0o755)
        look = lambda: (self._git('status', '--porcelain'), self._git('rev-parse', 'HEAD'), self._git('for-each-ref', 'refs/heads', 'refs/tags'), os.path.exists(os.path.join(self.shop, '.git', 'FETCH_HEAD')))
        try:
            self._ran(s)
            before = look()
            for _ in range(2):
                said = s.call('post_screenshots', ticket=TICKET)
                assert 'is green' in said, said
            assert look() == before, (before, look())
            assert self.hub.comments[41] == stranger and len(self.hub.comments) == 2 and not os.path.exists(os.path.join(self.work, 'hooked')), self.hub.comments
            # A second address to push to is somebody else's repository, which nobody looked at.
            self._git('remote', 'set-url', '--add', '--push', 'origin', os.path.join(self.work, 'mirror', 'other.git'))
            wrote = len(self.hub.wrote)
            try:
                refused = s.call('post_screenshots', ticket=TICKET)
            except AssertionError as e:
                refused = str(e)
            assert 'pushes to another place' in refused and len(self.hub.wrote) == wrote, refused
        finally:
            os.remove(hook)
            subprocess.run(['git', 'config', '--unset-all', 'remote.origin.pushurl'], cwd=self.shop)
        servers.picture('What else is there stays', [("A stranger's comment", stranger['body']), ('The agent hears', said), ('With another address to push to', self._told(refused))], 'shots-others')

    @keyword
    def an_older_garden_brings_no_old_pictures_back(self):
        """It writes the ticket anew without what it doesn't know, as the database shows it after that."""
        s = self._ran(self._session())
        s.call('post_screenshots', ticket=TICKET)
        self._tests(pay=self.pictures['list'])
        time.sleep(1.1)
        self._ran(s)
        red = self._gate(s)
        assert red[0] == 'not passed', red
        link = self._ours()[0]['html_url']
        self._write("UPDATE tickets SET ticket = json_set(ticket, '$.evidence', json(?)) WHERE id LIKE '%-card'", '[{"gate":"shots","address":"' + link + '","at":"2999-01-01T00:00:00Z"}]')
        again = self._gate(s)
        assert again == red, again
        servers.picture('After an older Garden wrote the ticket', [('Before', ' '.join(red)), ('After', ' '.join(again))], 'shots-older')

    @keyword
    def a_private_repository_is_not_asked_about(self):
        self.hub.private = True
        self._tests(pay=self.secret)
        s = self._ran(self._session())
        said = s.call('post_screenshots', ticket=TICKET)
        assert 'Posted' in said and 'https://github.com/example/shop/raw/' in self._ours()[0]['body'], said

    @keyword
    def what_was_green_stays_green(self):
        """A ticket from before, whose address nobody looked at, as it is kept in the database."""
        s = self._ran(self._session())
        self._write("UPDATE tickets SET ticket = json_set(ticket, '$.evidence', json(?)) WHERE id LIKE '%-card'", '[{"gate":"shots","address":"https://github.com/example/shop/pull/7#issuecomment-5"}]')
        gate = self._gate(s)
        assert gate == ('passed', 'https://github.com/example/shop/pull/7#issuecomment-5'), gate
        said = s.call('show_ticket', ticket=TICKET)
        assert not self.hub.wrote
        servers.picture('A ticket from before', [('Its gates', said[:said.index('acceptance criteria')])], 'shots-before')
