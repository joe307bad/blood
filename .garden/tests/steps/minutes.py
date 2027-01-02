"""Robot keywords for where a run's minutes went: real runs of a shop's tests, handed in by real agents' sessions."""
import os, re, shutil, subprocess, time

from robot.api import logger
from robot.api.deco import keyword, library

from origins import Session

TESTS = """*** Settings ***
Suite Setup    Sleep    %d
*** Test Cases ***
It sells
    [Tags]    case:shop/sell/it    AC-1
    Sleep    %d
"""
WAIT, BUILD, SETUP, TEST = 6, 5, 4, 3


def seconds(text):
    """`1 min 5 s` in seconds."""
    return sum(int(n) * {'h': 3600, 'min': 60, 's': 1}[u] for n, u in re.findall(r'(\d+) (h|min|s)\b', text))


def about(said, least, what):
    """A computer that is busy makes everything longer, never shorter."""
    assert least - 1 <= said <= least + 30, '%s: %d s, and it was at least %d' % (what, said, least)


@library(scope='SUITE')
class minutes:
    @keyword
    def run_a_test_that_waits_builds_and_sets_up(self, folder):
        """One agent has the turn while another asks for it, who then builds, and whose tests set something up. Gives what the second reads."""
        shutil.rmtree(folder, ignore_errors=True)
        shop, database = os.path.join(folder, 'shop'), os.path.join(folder, 'garden.db')
        os.makedirs(os.path.join(shop, 'tests'))
        git = lambda *a: subprocess.run(['git', '-c', 'user.email=test@example.com', '-c', 'user.name=test', *a], cwd=shop, check=True, capture_output=True)
        with open(os.path.join(shop, 'tests', 'sell.robot'), 'w') as f:
            f.write(TESTS % (SETUP, TEST))
        git('init', '-q', '-b', 'main', '.'), git('add', '.'), git('commit', '-qm', 'one')
        first, second = Session(shop, database, 'joes-mac'), Session(shop, database, 'joes-mac')
        first.call('save_app', id='shop', name='Shop', tests={'folder': 'tests'})
        first.call('save_scenario', app='shop', id='sell', name='Sell', cases=[{'id': 'it', 'name': 'It sells'}])
        for t, name in (('quick', 'People can pay'), ('never', 'Nobody tested this')):
            first.call('save_ticket', id=t, name=name, app='shop', criteria=['It sells'], cases=['shop/sell/it'], branch='main')
        first.turn('The first', ticket='never')
        said = second.call('start_run', app='shop', agent='The second', ticket='quick')
        assert 'Not your turn' in said, said
        time.sleep(WAIT)
        first.call('end_run')
        command, env, out = second.turn('The second', ticket='quick')
        time.sleep(BUILD)
        r = subprocess.run(command + [os.path.join(shop, 'tests')], cwd=shop, env=env, capture_output=True, text=True, timeout=120)
        handed = second.call('add_evidence', output=os.path.join(out, 'output.xml'))
        assert '1 passed, 0 failed' in handed, r.stdout + handed
        second.call('end_run')
        reads = second.call('show_ticket', ticket='quick')
        none = second.call('show_ticket', ticket='never')
        first.end(), second.end()
        subprocess.run(['sqlite3', database, 'pragma wal_checkpoint(truncate)'], check=True, capture_output=True)
        logger.info(handed + '\n\n' + reads)
        m = re.search(r'its last run took (.+)', reads)
        assert m and 'It took ' + m[1] + '.' in handed, 'the ticket and the answer to handing in say other things:\n' + handed + reads
        assert 'last run took' not in none, none
        return m[1]

    @keyword
    def a_ticket_is_tested_while_a_full_run_goes_on(self, folder):
        """A full run has a file of two tests, a file of two that share a setup, and a last one. An agent asks for a ticket's turn
        during the first test, and again in the middle of the file with the setup. While the ticket is tested the first time, the full
        run's agent starts one more file. Each test and setup writes when it began and ended. Gives what people could read meanwhile."""
        shutil.rmtree(folder, ignore_errors=True)
        shop, database, log = os.path.join(folder, 'shop'), os.path.join(folder, 'garden.db'), os.path.join(folder, 'when.txt')
        os.makedirs(os.path.join(shop, 'tests'))
        git = lambda *a: subprocess.run(['git', '-c', 'user.email=test@example.com', '-c', 'user.name=test', *a], cwd=shop, check=True, capture_output=True)
        write = lambda way, name: '    Evaluate    open($LOG, "a").write("%s %s " + str(time.time()) + chr(10))    modules=time\n' % (way, name)
        one = lambda name, case, long: '%s\n    [Tags]    case:shop/sell/%s\n%s    Sleep    %d\n%s' % (name, case, write('from', name), long, write('to', name))
        files = {'a_apart': (False, [('One', 'all', 5), ('Two', 'all', 5)]), 'b_shared': (True, [('Three', 'all', 5), ('Four', 'all', 5)]), 'c_last': (False, [('Five', 'all', 3)]),
                 'late': (True, [('Six', 'all', 2)]), 'pay': (False, [('Pay', 'pay', 5)])}
        for name, (setup, tests) in files.items():
            with open(os.path.join(shop, 'tests', name + '.robot'), 'w') as f:
                f.write('*** Settings ***\nSuite Setup    Set Up\n' * setup + '*** Test Cases ***\n' + ''.join(one(*t) for t in tests))
                f.write(('*** Keywords ***\nSet Up\n' + write('from', 'setup-' + name) + '    Sleep    1\n' + write('to', 'setup-' + name)) * setup)
        git('init', '-q', '-b', 'main', '.'), git('add', '.'), git('commit', '-qm', 'one')
        full, short = Session(shop, database, 'joes-mac'), Session(shop, database, 'joes-mac')
        full.call('save_app', id='shop', name='Shop', tests={'folder': 'tests'})
        full.call('save_scenario', app='shop', id='sell', name='Sell', cases=[{'id': c, 'name': c} for c in ('all', 'pay')])
        full.call('save_ticket', id='paying', name='People can pay', app='shop', criteria=['They pay'], cases=['shop/sell/pay'], branch='main')
        path = lambda name: os.path.join(shop, 'tests', name + '.robot')

        def noted():
            with open(log) as f:
                return [(way, name, float(at)) for way, name, at in (l.split() for l in f)]

        def until(way, name, times=1):
            end = time.time() + 90
            while not os.path.exists(log) or sum((w, n) == (way, name) for w, n, _ in noted()) < times:
                assert time.time() < end, '%s %s never came' % (way, name)
                time.sleep(0.2)

        def asks():
            """The ticket's agent asks until it has its turn. Gives how long that took."""
            asked, said = time.time(), ''
            while 'It is your turn' not in said:
                assert time.time() - asked < 60, said
                said = short.call('start_run', app='shop', agent='The short one', ticket='paying')
                assert 'It is your turn' in said or 'lets a ticket\'s run in between two of its tests' in said, said
                time.sleep(1)
            return time.time() - asked

        def pays():
            command, env, mine = short.turn('The short one', ticket='paying')
            return subprocess.Popen(command + ['--variable', 'LOG:' + log, path('pay')], cwd=shop, env=env, stdout=subprocess.PIPE, text=True), mine

        def hands_in(run, mine):
            text = run.communicate(timeout=60)[0]
            handed = short.call('add_evidence', output=os.path.join(mine, 'output.xml'))
            assert '1 passed, 0 failed' in handed, text + handed
            short.call('end_run')

        command, env, out = full.turn('The full one')
        begins = lambda *more: subprocess.Popen(command + ['--variable', 'LOG:' + log, *more], cwd=shop, env=env, stdout=subprocess.PIPE, text=True)
        run = begins(path('a_apart'), path('b_shared'), path('c_last'))
        until('from', 'One')
        waited = asks()
        status = subprocess.run(['garden', 'status'], env=short.env, cwd=shop, capture_output=True, text=True).stdout
        paying = pays()
        until('from', 'Pay')
        late = begins('--outputdir', os.path.join(folder, 'late'), path('late'))
        hands_in(*paying)
        until('from', 'Three')
        again = asks()
        hands_in(*pays())
        run.communicate(timeout=90), late.communicate(timeout=90)
        whole = full.call('add_evidence', output=os.path.join(out, 'output.xml'))
        full.call('end_run')
        full.end(), short.end()
        when = noted()
        logger.info('waited %.1f s, then %.1f s\n%s\n%s\n%s' % (waited, again, when, status, whole))
        # Every test once, and nothing of the full run, not even a setup, while the ticket is tested.
        assert sorted(n for w, n, _ in when if w == 'from') == sorted(['One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Pay', 'Pay', 'setup-b_shared', 'setup-late']), when
        inside = False
        for way, name, _ in when:
            assert name == 'Pay' or not inside, when
            inside = way == 'from' if name == 'Pay' else inside
        order = [n for w, n, _ in when if w == 'from' and n not in ('Six', 'setup-late')]
        assert order == ['One', 'Pay', 'Two', 'setup-b_shared', 'Three', 'Four', 'Pay', 'Five'], order
        assert '5 passed, 0 failed' in whole and 'stands still between two tests' in status and re.search(r"stood still \d+ .*for tickets' runs", whole), status + whole
        return 'asked during the first of five tests, and had its turn %d s later\n\n%s\n\nin this order: %s\n\n%s' % (waited, re.split(r"\nAn agent's session", status[status.index('Queues:'):])[0].strip(), ', '.join(order), whole)

    @keyword
    def every_part_is_as_long_as_it_was(self, said):
        whole, rest = said.split(': ', 1)
        waited, before, setup, tests = rest.split(', ')
        assert waited.startswith('waited') and before.endswith('until the tests started') and setup.endswith('of setup') and tests.endswith('of tests'), said
        for part, least in ((waited, WAIT), (before, BUILD), (setup, SETUP), (tests, TEST)):
            about(seconds(part), least, part)
        assert seconds(whole) == sum(seconds(p) for p in (waited, before, setup, tests)), said
