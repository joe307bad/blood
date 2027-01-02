"""Robot keywords for GIFs of parts of a test's video: a real run of a small window is recorded by Garden's listener, and an
agent has parts of its video cut out. And the same GIFs in the app, which play until somebody pauses them."""
import hashlib, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, time

from robot.api import logger
from robot.api.deco import keyword, library
from robot.libraries.BuiltIn import BuiltIn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from finding import until
from origins import Session
from session import ask_garden

TEST = """*** Settings ***
Library    OperatingSystem
Library    Process
Test Teardown    Terminate All Processes

*** Test Cases ***
The light changes
    [Tags]    case:shop/light/changes
    Start Process    %(light)s    %(file)s
    Sleep    7s
    Create File    %(file)s    green
    Sleep    2s
    Create File    %(file)s    red
    Sleep    2s

Nothing is seen
    [Tags]    case:shop/light/changes
    Should Be Equal    1    1
"""
NAME = 'The light changes'


def run(*args, **more):
    done = subprocess.run(args, capture_output=True, text=True, **more)
    assert done.returncode == 0, '%s: %s' % (' '.join(args)[:300], (done.stdout + done.stderr)[-1500:])
    return done.stdout


def colours(path):
    """Which of the light's colours each picture of a GIF or video has, in order."""
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-vf', "crop=iw/4:ih/8:iw/2:ih*3/4,scale=1:1,format=rgb24", '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    out = []
    for i in range(0, len(raw), 3):
        r, g, b = raw[i:i + 3]
        out.append('green' if g > r + 60 and g > b + 60 else 'red' if r > g + 60 and r > b + 60 else 'off')
    return out


@library(scope='GLOBAL')
class gifs:
    def __init__(self):
        self.at, self.made = None, {}

    def _ask(self, tool, **arguments):
        return ask_garden(self.shop, '%s %s' % (tool, json.dumps(arguments)))

    @keyword
    def a_run_is_recorded(self):
        """A repository of its own, with a test that opens a window, in a turn of a Garden of its own."""
        if not self.at:
            self.at = os.path.realpath(tempfile.mkdtemp(prefix='garden-gifs-'))
            self.shop, self.db = os.path.join(self.at, 'shop'), os.path.join(self.at, 'garden.db')
            os.makedirs(os.path.join(self.shop, 'tests'))
            run('swiftc', os.path.join(HERE, 'light.swift'), '-o', os.path.join(self.at, 'light'))
            with open(os.path.join(self.shop, 'tests', 'light.robot'), 'w') as f:
                f.write(TEST % {'light': os.path.join(self.at, 'light'), 'file': os.path.join(self.at, 'colour')})
            for a in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-q', '-m', 'A light']):
                run('git', *a, cwd=self.shop)
            self.before = os.environ.get('GARDEN_DB')
            os.environ['GARDEN_DB'] = self.db
            self._ask('save_app', id='shop', name='Shop', tests={'folder': 'tests'})
            self._ask('save_scenario', app='shop', id='light', name='Light', cases=[{'id': 'changes', 'name': 'It changes'}])
        else:
            run('git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-q', '--allow-empty', '-m', 'Another version', cwd=self.shop)
        if os.path.exists(os.path.join(self.at, 'colour')):
            os.remove(os.path.join(self.at, 'colour'))
        # One session from the turn to its end: a turn ends with the session that has it.
        agent = Session(self.shop, self.db, 'workbench')
        try:
            (robot, *args), env, out = agent.turn('gifs')
            r = subprocess.run([sys.executable, '-m', robot, *args, 'tests'], cwd=self.shop, env=env, capture_output=True, text=True)
            assert r.returncode == 0, r.stdout[-2000:]
            said = agent.call('add_evidence', app='shop', output=os.path.join(out, 'output.xml'))
            logger.info(said)
            assert 'Recorded 2 tests' in said, said
            agent.call('end_run')
        finally:
            agent.end()

    def _last(self):
        b = sqlite3.connect(self.db)
        try:
            return next(t['last'] for t, in ((json.loads(x), ) for x, in b.execute('select test from tests')) if t['name'] == NAME)
        finally:
            b.close()

    def _runs(self):
        b = sqlite3.connect(self.db)
        try:
            return [json.loads(x) for x, in b.execute('select recording from recordings order by at')]
        finally:
            b.close()

    def _file(self, f):
        return os.path.join(self.at, 'files', f['name'])

    @keyword
    def the_agent_is_told_when_each_step_was(self):
        """And it is true: the video is as long as the steps, and the light is green from the third on."""
        said = self._ask('make_gif', test=NAME)
        logger.info(said)
        steps = [(float(a), float(b), what) for a, b, what in re.findall(r'^ +\d+\. ([\d.]+) to ([\d.]+) s: (.*)$', said, re.M)]
        # A video begins with the window, which comes of the first step.
        assert re.search(r'^ +1\. not in the video: Start Process', said, re.M), said
        assert [s[2].split()[0] for s in steps] == ['Sleep', 'Create', 'Sleep', 'Create', 'Sleep', 'Teardown:'], steps
        assert all(a[1] <= b[0] + 0.11 for a, b in zip(steps, steps[1:])), steps
        last = self._last()
        assert not last['gifs'], 'a GIF was made, unasked'
        seen = colours(self._file(last['video']))
        long = float(run('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', self._file(last['video'])))
        for n, colour in ((1, 'green'), (3, 'red')):
            first = long * seen.index(colour) / len(seen)
            assert abs(first - steps[n][0]) < 0.7, 'the light is %s at %.1f s, and its step is said to begin at %.1f: %s' % (colour, first, steps[n][0], said)

    @keyword
    def a_gif_of(self, says, *parts):
        """Asks for the part, such as `first_step=3`. Answers the GIF's path."""
        part = {k: json.loads(v) for k, v in (p.split('=') for p in parts)}
        before = self._last()['video']
        with open(self._file(before), 'rb') as f: was = hashlib.sha256(f.read()).hexdigest()
        said = self._ask('make_gif', test=NAME, says=says, **part)
        logger.info(said)
        path = re.search(r'^The file: (.*)$', said, re.M)
        assert path, said
        path = path.group(1)
        with open(path, 'rb') as f: assert f.read(6) == b'GIF89a'
        assert os.path.getsize(path) <= 5_000_000
        assert '![%s]' % says in said
        with open(self._file(before), 'rb') as f: assert hashlib.sha256(f.read()).hexdigest() == was == before['name'].split('.')[0]
        assert self._last()['video'] == before
        logger.info('<img src="%s" width="400">' % path, html=True)
        return path

    @keyword
    def it_shows(self, path, *all):
        seen, order = colours(path), []
        for c in seen:
            if not order or order[-1] != c: order.append(c)
        assert len(seen) > 4, 'it has %d pictures' % len(seen)
        assert order == list(all), 'it shows %s' % order

    @keyword
    def its_words_can_be_read(self, path, word):
        """By the Mac's own reader of text, in the GIF's last picture."""
        still = os.path.join(self.at, 'still.png')
        run('ffmpeg', '-loglevel', 'error', '-y', '-i', path, '-update', '1', still)
        said = run('swift', os.path.join(HERE, 'words.swift'), still)
        assert word.lower() in said.lower(), said

    @keyword
    def the_last_run_has_gifs(self, *says):
        for where in (self._last(), next(t for t in self._runs()[-1]['tests'] if t['name'] == NAME)):
            got = [g['says'] for g in where.get('gifs', [])]
            assert got == list(says), 'it has %s' % got

    @keyword
    def a_ticket_is_about_this_run(self):
        """Garden keeps the runs that tickets need, and throws the others away when a newer one comes."""
        run('git', 'branch', 'green', cwd=self.shop)
        self._ask('save_ticket', id='light', name='The light changes', app='shop', cases=['shop/light/changes'], criteria=['It turns green'], branch='green')
        said = self._ask('check_gates', ticket='light')
        logger.info(said)
        assert ' passed: Scenario passed' in said and 'not passed: Scenario passed' not in said, said

    @keyword
    def the_run_before_has_gifs(self, *says):
        got = [g['says'] for t in self._runs()[-2]['tests'] if t['name'] == NAME for g in t.get('gifs', [])]
        assert got == list(says), 'it has %s' % got
        for t in self._runs()[-2]['tests']:
            for g in t.get('gifs', []): assert os.path.exists(self._file(g['file']))

    @keyword
    def is_refused(self, reason, *parts, test=NAME):
        before = self._last()['gifs']
        part = {k: json.loads(v) if k != 'says' else v for k, v in (p.split('=') for p in parts)}
        said = self._ask('make_gif', test=test, **part)
        assert 'Made a GIF' not in said and reason in said, said
        assert self._last()['gifs'] == before

    @keyword
    def agents_are_told_when_to_make_one(self):
        lines = [{'jsonrpc': '2.0', 'id': 0, 'method': 'initialize', 'params': {'protocolVersion': '2025-11-25', 'capabilities': {}, 'clientInfo': {'name': 't', 'version': '1'}}},
                 {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'}]
        said = run('garden', 'mcp', cwd=self.shop, input=''.join(json.dumps(l) + '\n' for l in lines))
        got = {a['id']: a['result'] for a in map(json.loads, said.splitlines()) if 'id' in a}
        about = next(t for t in got[1]['tools'] if t['name'] == 'make_gif')['description']
        for text in (got[0]['instructions'], about):
            assert 'not for every test' in text and 'moves' in text, text

    @keyword
    def forget_the_run(self):
        if self.at:
            if self.before is None: os.environ.pop('GARDEN_DB', None)
            else: os.environ['GARDEN_DB'] = self.before
            shutil.rmtree(self.at, ignore_errors=True)
            self.at = None
