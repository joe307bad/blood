"""Robot keywords for a machine's queue, ticket he473-shared-queue. Two applications, agents whose sessions stay
open while they wait, and both apps, which show everybody the same line."""
import json, os, re, shutil, subprocess, tempfile

from robot.api import logger
from robot.api.deco import keyword, library

from measuring import measuring

HELLO = {'jsonrpc': '2.0', 'id': 0, 'method': 'initialize', 'params': {'protocolVersion': '2025-11-25', 'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}}}


def about(program, tool):
    """A tool as a Garden describes it to its agents, with what it takes. The database is one that is never made."""
    asked = [HELLO, {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'}]
    env = {k: v for k, v in os.environ.items() if k != 'GARDEN_TURN'}
    env['GARDEN_DB'] = os.path.join(tempfile.mkdtemp(), 'garden.db')
    r = subprocess.run([program, 'mcp'], input='\n'.join(map(json.dumps, asked)) + '\n', env=env, cwd=os.path.dirname(env['GARDEN_DB']), capture_output=True, text=True, timeout=60)
    shutil.rmtree(os.path.dirname(env['GARDEN_DB']))
    said = [json.loads(l) for l in r.stdout.splitlines() if l.startswith('{')]
    found = next(m for m in said if m.get('id') == 1)['result']['tools']
    return json.dumps(next(t for t in found if t['name'] == tool), ensure_ascii=False)


@library(scope='SUITE')
class queueing(measuring):
    agents = ()

    @keyword
    def make_two_shops(self, work):
        shutil.rmtree(work, ignore_errors=True)
        self.work, self.shop, self.db = work, os.path.join(work, 'shop'), os.path.join(work, 'data', 'garden.db')
        os.makedirs(os.path.join(self.shop, 'tests')), os.makedirs(os.path.join(os.path.dirname(self.db), 'files'))
        with open(os.path.join(self.shop, 'tests', 'shop.robot'), 'w') as f:
            f.write('*** Test Cases ***\nSomebody pays\n    [Tags]    case:shop/buy/pay\n    Log    paid\n')
        self._git('init', '-q', '-b', 'main', '.'), self._git('add', '.'), self._git('commit', '-qm', 'The shop opens')
        a = self._as('joes-mac')
        for id in ('shop', 'blog'):
            a.call('save_app', id=id, name=id.title(), tests={'folder': 'tests'})
        a.end()
        self._keep('empty')

    @keyword
    def the_agents_go(self):
        for a in self.agents:
            a.end()
        self.agents = []

    @keyword
    def an_older_garden(self):
        """One from before the shared queue: $GARDEN_OLDER, or the installed one for as long as that is older. Empty if none is here."""
        for p in (os.environ.get('GARDEN_OLDER', ''), os.path.expanduser('~/.local/bin/garden'), '/Applications/Garden.app/Contents/Helpers/Garden Updater.app/Contents/MacOS/garden'):
            if p and os.access(p, os.X_OK) and '"alone"' not in about(p, 'start_run'):
                return p
        return ''

    @keyword
    def one_line_shows(self, kind, name, *words, build=''):
        """Ada has the turn, Ben waits for it with another application, and Cleo after Ben. `garden status` says the same."""
        self.the_agents_go()
        self.begin_with('empty')
        asked = [('Ada', 'shop', {'build': True} if build else {}), ('Ben', 'blog', {})] + ([] if build else [('Cleo', 'shop', {'branch': 'two'})])
        for who, app, more in asked:
            a = self._as('joes-mac')
            self.agents.append(a)
            told = a.call('start_run', app=app, agent=who, **more)
            assert ('It is your turn' in told) == (who == 'Ada'), told
        said = subprocess.run(['garden', 'status'], cwd=self.shop, env=dict(a.env), capture_output=True, text=True, check=True).stdout
        line = [l for l in said[said.index('Queues'):].splitlines() if re.search(r'\b(running|waiting)\b', l)]
        logger.info(said)
        assert [next(w for w in ('Ada', 'Ben', 'Cleo') if w in l) for l in line] == [w for w, _, _ in asked], line
        d = self._shop_on(kind)
        d.start('queues')
        rows = ['Ada, Shop', 'Ben, Blog', '1 in line'] + (['Building'] if build else ['Cleo, Shop', '2 in line'])
        self._shot(d, name, *words, *rows)
        d.stop()

    @keyword
    def what_is_written_about_turns(self, root):
        """People and agents read the same: one line for a machine, how to let it have more, and how to build in it."""
        tool = about('garden', 'start_run')
        out = []
        for where, text in (('garden/README.md', open(os.path.join(root, 'garden/README.md')).read()),
                            ('site/docs/garden/agents.mdx', open(os.path.join(root, 'site/docs/garden/agents.mdx')).read()), ('start_run', tool)):
            if '# A queue on each machine' in text:
                text = re.split(r'\n#+ ', text.split('# A queue on each machine', 1)[1])[0]
            flat = ' '.join(text.split())
            for w in ('alone', 'build') + (() if where == 'start_run' else ('garden machine --at-once', 'garden build')):
                assert w in flat, '%s says nothing of %r' % (where, w)
            assert not re.search(r'[Aa]pplications (on one machine )?(never|don.t) wait|Only runs of different', flat), '%s still says how it was' % where
            found = [s for s in re.split(r'(?<=[.:])\s', flat) if re.search(r'one (turn|line|queue)|to itself|garden build|whichever|same line', s)]
            assert found, '%s does not say that a machine has one line' % where
            out.append('== %s\n%s' % (where, '\n'.join(found[:6])))
        return '\n\n'.join(out)
