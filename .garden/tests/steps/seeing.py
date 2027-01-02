"""Robot keywords for results that Garden saw run, and results that it didn't: real runs, handed in by a real agent's session."""
import os, shutil, subprocess, sys

from robot.api import logger
from robot.api.deco import keyword, library

from origins import Session


@library(scope='SUITE')
class seeing:
    @keyword
    def make_results_seen_and_unseen(self, folder):
        """A shop with three tickets. Each one's test passed: as it was committed, without Garden's listener, and with a changed file."""
        shutil.rmtree(folder, ignore_errors=True)
        shop, database = os.path.join(folder, 'shop'), os.path.join(folder, 'garden.db')
        os.makedirs(os.path.join(shop, 'tests'))
        git = lambda *a: subprocess.run(['git', '-c', 'user.email=test@example.com', '-c', 'user.name=test', *a], cwd=shop, check=True, capture_output=True)
        tickets = {'sound': 'Ran as it was committed', 'unseen': 'Ran without Garden', 'changed': 'Ran with a changed file'}
        for t in tickets:
            with open(os.path.join(shop, 'tests', t + '.robot'), 'w') as f:
                f.write('*** Test Cases ***\nIt sells %s\n    [Tags]    case:shop/sell/%s    AC-1\n    Log    sold\n' % (t, t))
        git('init', '-q', '-b', 'main', '.'), git('add', '.'), git('commit', '-qm', 'one')
        s = Session(shop, database, 'joes-mac')
        s.call('save_app', id='shop', name='Shop', tests={'folder': 'tests'})
        s.call('save_scenario', app='shop', id='sell', name='Sell', cases=[{'id': t, 'name': t} for t in tickets])
        for t, name in tickets.items():
            s.call('save_ticket', id=t, name=name, app='shop', criteria=['It sells'], cases=['shop/sell/' + t], branch='main')
        for t in tickets:
            command, env, out = s.turn('Claude')
            if t == 'unseen':
                command = [sys.executable, '-m', 'robot', '--outputdir', out]
            path = os.path.join(shop, 'tests', t + '.robot')
            if t == 'changed':
                with open(path, 'a') as f:
                    f.write('# not committed\n')
            r = subprocess.run(command + [path], cwd=shop, env=env, capture_output=True, text=True, timeout=120)
            logger.info(r.stdout)
            said = s.call('add_evidence', output=os.path.join(out, 'output.xml'))
            assert '1 passed, 0 failed' in said and ('NO GATE' in said) == (t != 'sound'), said
            s.call('end_run')
            git('checkout', '-q', '.')
            s.call('check_gates', ticket=t)
        s.end()
        subprocess.run(['sqlite3', database, 'pragma wal_checkpoint(truncate)'], check=True, capture_output=True)
