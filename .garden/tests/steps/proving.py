"""Robot keywords for what proves a ticket's criteria: .garden/core/proof.blood. A shop with real runs of Robot, the real
`garden mcp`, the Garden that is installed here as an older one, and both apps."""
import json, os, re, shutil, subprocess

from robot.api import logger
from robot.api.deco import keyword, library
from robot.libraries.BuiltIn import BuiltIn

from asking import OLDER
import dots, servers
from measuring import measuring
from origins import Session
from posting import mark_of

DECIDE = 93  # garden/app/screens.blood
PAY, LIST = 'shop/buy/pay', 'shop/buy/list'
PAYS = 'Somebody pays\n    [Tags]    case:%s    AC-1\n    Log    paid\n\n' % PAY
RECEIPT = 'A receipt is printed\n    [Tags]    case:%s    AC-2\n    %%s\n\n' % PAY
# Another ticket's test, which has the same tag as every ticket's first criterion.
SHELF = 'The shelf is listed\n    [Tags]    case:%s    AC-1\n    Log    listed\n\n' % LIST
CRITERIA = ['Somebody can pay', 'They get a receipt']


class Older(Session):
    """A session with the Garden that is installed on this machine."""
    def __init__(self, folder, database, machine):
        self.env = dict({k: v for k, v in os.environ.items() if k != 'GARDEN_TURN'}, GARDEN_DB=database, GARDEN_MACHINE=machine, GARDEN_PLACES='/nonexistent.toml')
        self.folder, self.asked = folder, 0
        self.p = subprocess.Popen([OLDER, 'mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=folder, env=self.env)
        self._say('initialize', id=0, params={'protocolVersion': '2025-11-25', 'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}})
        self._say('notifications/initialized')


def gates(said):
    """Each gate of a ticket, and whether it passed."""
    return re.findall(r'^\s+(passed|not passed): (.+?) \(', said, re.M)


@library(scope='SUITE')
class proving(measuring):
    @keyword
    def make_a_shop_to_prove(self, work):
        shutil.rmtree(work, ignore_errors=True)
        self.work, self.shop, self.db = work, os.path.join(work, 'shop'), os.path.join(work, 'data', 'garden.db')
        os.makedirs(os.path.join(self.shop, 'tests')), os.makedirs(os.path.join(os.path.dirname(self.db), 'files'))
        self._git('init', '-q', '-b', 'main', '.')
        self._tests(PAYS, SHELF, words='The shop opens')
        a = self._as('joes-mac')
        a.call('save_app', id='shop', name='Shop', tests={'folder': 'tests'})
        a.call('save_scenario', app='shop', id='buy', name='Buy', cases=[{'id': 'pay', 'name': 'Somebody pays'}, {'id': 'list', 'name': 'The shelf is listed'}])
        a.end()
        self._keep('bare')
        self.start = self._git_says('rev-parse', 'HEAD')

    @keyword
    def begin_afresh(self):
        self.begin_with('bare')
        self._git('reset', '-q', '--hard', self.start)

    def _git_says(self, *args):
        return subprocess.run(['git', *args], cwd=self.shop, capture_output=True, text=True, check=True).stdout.strip()

    def _tests(self, *tests, words='Other tests'):
        with open(os.path.join(self.shop, 'tests', 'shop.robot'), 'w') as f:
            f.write('*** Test Cases ***\n' + ''.join(tests))
        self._git('add', '.'), self._git('commit', '-qm', words)

    def _ticket(self, older=False, **more):
        a = Older(self.shop, self.db, 'joes-mac') if older else self._as('joes-mac')
        said = a.call('save_ticket', **dict(dict(id='card', name='Pay by card', app='shop', criteria=CRITERIA, cases=[PAY], branch='main'), **more))
        a.end()
        self.ticket = re.search(r'Saved (\S+)', said)[1]
        # Once the installed Garden has this too, it makes no tickets like those from before.
        if older and self._count("select id from recordings where id like 'proof-%'"):
            BuiltIn().skip('The Garden that is installed here asks for a test of each criterion already.')
        return said

    def _run(self):
        """Every test of the shop, in a turn of its own."""
        a = self._as('joes-mac')
        command, env, out = a.turn('Claude')
        subprocess.run(command + ['tests'], cwd=self.shop, env=env, capture_output=True, timeout=120)
        a.call('add_evidence', output=os.path.join(out, 'output.xml')), a.call('end_run'), a.end()

    def _asks(self, tool, older=False):
        a = Older(self.shop, self.db, 'joes-mac') if older else self._as('joes-mac')
        said = a.call(tool, ticket=self.ticket)
        a.end()
        logger.info(said)
        return said

    def _page(self, kind, name, *words, never=(), press=None, down=0):
        """The ticket in an app, after a button was pressed there, or the page went down."""
        d = self._shop_on(kind)
        deeds = ['%d %d %d' % (d.least + 2000, DECIDE, press)] if press is not None else []
        deeds += ['%d %s %d' % (2500, 'scroll' if kind == 'phone' else '0', y) for y in range(300, down + 1, 300)]
        d.start('track/' + self.ticket, ', '.join(deeds))
        if press is not None:
            d.wait_for(1)
        self._shot(d, name, *words)
        voice = self._voice_of(d, kind)
        for w in never:
            assert w not in voice, '%s says %r: %s' % (name, w, voice)
        for w in words:
            assert w in voice, '%s lacks %r: %s' % (name, w, voice)
        self._bring_back(d)
        return voice

    def _voice_of(self, d, kind):
        """What VoiceOver says of everything on the page, also of what is further down."""
        lib = BuiltIn().get_library_instance('dots')
        lib.reach_into_app(d.pid if kind == 'phone' else d.process.pid)
        try:
            cls, where = ('UIView', dots.PHONE) if kind == 'phone' else ('NSView', dots.MAC)
            said = lib._tell(dots.FIND % (where, '(bool)[v isKindOfClass:(Class)objc_getClass("%s")] && (unsigned long)[(id)[v accessibilityLabel] length] > 0' % cls) + dots.LABELS, dots.JOINED)
        finally:
            lib.leave_app()
        logger.info('VoiceOver: ' + said)
        return said

    # --- what is under a criterion

    @keyword
    def nothing_proves_a_ticket_without_use_cases(self, kind):
        """The shelf's test passed and has AC-1, as every ticket does. It isn't this ticket's."""
        self._ticket(cases=[])
        self._run()
        said = self._asks('show_ticket')
        assert said.count("the ticket has no use cases, so nothing proves it yet") == 2 and 'The shelf' not in said and 'Somebody pays' not in said, said
        self._page(kind, 'proof-%s-no-cases' % kind, 'Without a Test', 'The ticket has no use cases yet', never=('The shelf is listed', 'Somebody pays', 'No Test Can Prove'))

    @keyword
    def only_its_own_tests_are_shown(self, kind):
        self._ticket()
        self._run()
        said = self._asks('show_ticket')
        one, two = said[said.index('AC-1: '):].split('AC-2: ', 1)
        assert 'Somebody pays' in one and "no test of the ticket's use cases proves it yet" in two and 'The shelf' not in said, said
        self._page(kind, 'proof-%s-own' % kind, 'Without a Test', 'No test of its use cases proves it yet', never=('The shelf is listed',))

    # --- tickets from before

    @keyword
    def older_garden_is_here_to_compare(self):
        return os.path.exists(OLDER)

    @keyword
    def gates_from_before_stay(self):
        """Three tickets that an older Garden made: with use cases, without, and with a criterion that no test has. Both say the same of
        each gate. Only what has no test is said as well."""
        for n, more in enumerate((dict(criteria=CRITERIA[:1]), dict(cases=[]), {})):
            self.begin_afresh()
            self._ticket(older=True, **more)
            self._run()
            before, after = self._asks('check_gates', older=True), self._asks('check_gates')
            assert gates(before) and gates(before) == gates(after), '%s\n\n%s' % (before, after)
            assert ('passed', 'Scenario passed') in gates(after) or n == 1, after
        assert "no test of the ticket's use cases proves it yet" in after[after.index('AC-2: '):], after
        servers.picture('A ticket from an older Garden', [('Checked there', before[:before.index('acceptance criteria')]), ('Checked here', after[:after.index('use cases: ')])], 'proof-same')

    @keyword
    def an_older_ticket_says_what_it_lacks(self, kind):
        self._ticket(older=True)
        self._run()
        assert ('passed', 'Scenario passed') in gates(self._asks('check_gates'))
        self._page(kind, 'proof-%s-older' % kind, 'Without a Test', 'AC-2: They get a receipt', 'No test of its use cases proves it yet')

    # --- new ones

    @keyword
    def each_criterion_needs_a_passed_test(self):
        """Without one, with one that fails, and with one that passed."""
        self._ticket()
        self._run()
        said = self._asks('check_gates')
        assert ('not passed', 'Scenario passed') in gates(said) and 'no test of its use cases is tagged AC-2' in said, said
        assert re.search(r'^next: .*AC-2', said, re.M), said
        self._tests(PAYS, SHELF, RECEIPT % 'Fail    out of paper')
        self._run()
        said = self._asks('check_gates')
        assert ('not passed', 'Scenario passed') in gates(said) and 'no test of AC-2 has passed' in said and 'is tagged' not in said, said
        self._tests(PAYS, SHELF, RECEIPT % 'Log    printed')
        self._run()
        said = self._asks('check_gates')
        assert ('passed', 'Scenario passed') in gates(said), said

    @keyword
    def the_gate_names_it_in_the_app(self, kind):
        self._ticket()
        self._run(), self._asks('check_gates')
        self._page(kind, 'proof-%s-each' % kind, 'no test of its use cases is tagged AC-2', 'Without a Test')

    # --- a person decides

    @keyword
    def a_person_decides(self, kind):
        """Presses that no test can prove AC-2, sees it, and takes it back. An agent is told both, and can't do it itself."""
        self._ticket(criteria=['Somebody can pay', 'It looks friendly'])
        self._run(), self._asks('check_gates')
        arg = lambda yes: mark_of('%s\n%s\nIt looks friendly' % (self.ticket, yes))
        self._page(kind, 'proof-%s-decided' % kind, 'AC-2: It looks friendly', 'Decided by', press=arg('decided'), never=('No Test Can Prove',))
        said = self._asks('show_ticket')
        assert 'decided by a person, not by a test, 20' in said and ('passed', 'Scenario passed') in gates(said), said
        assert ('passed', 'Scenario passed') in gates(self._asks('check_gates'))
        self._page(kind, 'proof-%s-taken-back' % kind, 'No Test Can Prove AC-2', press=arg(''), never=('Decided by',))
        said = self._asks('check_gates')
        assert 'decided by' not in said and ('not passed', 'Scenario passed') in gates(said), said
        kinds = [json.loads(v)['event'] for (v,) in self._count("select recording from recordings where id like 'event-criterion-%' order by at")]
        assert sorted(kinds) == ['criterion-decided', 'criterion-undecided'], kinds

    @keyword
    def no_agent_decides(self):
        """No tool has a word for it, and one that is made up is refused."""
        self._ticket()
        a = self._as('joes-mac')
        a._say('tools/list', id='tools')
        for line in a.p.stdout:
            if json.loads(line).get('id') == 'tools':
                break
        named = {p for t in json.loads(line)['result']['tools'] for p in t['inputSchema']['properties']}
        assert 'criteria' in named and not [n for n in named if 'decid' in n or n == 'each' or 'proof' in n], named
        try:
            said = a.call('save_ticket', id=self.ticket, decided=[{'text': CRITERIA[0]}])
        except AssertionError as e:
            said = 'refused: %s' % e
        a.end()
        assert 'refused' in said and not self._count("select id from recordings where id like 'proof-%' and recording like '%receipt%'"), said

    # --- what was changed or is gone

    @keyword
    def what_was_changed_stays_visible(self, kind):
        self._ticket(criteria=CRITERIA + ['They hear a bell'])
        self._ticket(criteria=['Somebody can pay', 'They get a receipt within a minute'])
        said = self._asks('show_ticket')
        assert re.search(r'AC-2 was changed by .+, 20\d\d-.+\. Before: They get a receipt$', said, re.M), said
        assert re.search(r'AC-3 was taken out by .+, 20\d\d-.+: They hear a bell$', said, re.M), said
        self._page(kind, 'proof-%s-changed' % kind, 'Changed or Gone', 'AC-2 was changed', 'Before: They get a receipt', 'AC-3 was taken out', 'They hear a bell')

    @keyword
    def a_test_that_is_gone_is_named(self, kind):
        """It failed, and somebody took it out of the files. Once it is back, nothing is said of it."""
        fails = RECEIPT % 'Fail    out of paper'
        self._tests(PAYS, SHELF, fails)
        self._ticket(criteria=CRITERIA[:1])
        self._run(), self._asks('check_gates')
        self._tests(PAYS, SHELF, words='Without it')
        said = self._asks('check_gates')
        assert re.search('“A receipt is printed” is gone since %s, 20' % self._git_says('rev-parse', '--short=7', 'HEAD'), said), said
        self._page(kind, 'proof-%s-gone' % kind, 'Changed or Gone', 'A receipt is printed', 'is gone since')
        self._tests(PAYS, SHELF, fails, words='It is back')
        assert 'is gone since' not in self._asks('check_gates')
