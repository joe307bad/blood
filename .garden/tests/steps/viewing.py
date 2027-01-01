"""Robot keywords for what a test recorded, as Results show it: its screenshots side by side, one of them as large as the
window, and its video in the page, in the window and on the whole screen. Real keys on a Mac, in the app's own queue; the
window as large as the screen opens behind all others. On an iPhone, in a simulator."""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile, time

from robot.api import logger
from robot.api.deco import keyword, library
from robot.libraries.BuiltIn import BuiltIn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finding
from finding import until

PLACE = 'shop/buy/pay#results'
STEPS = ['Open The Shop', 'Choose    a cake', 'Press    Pay', 'Type The Card', 'Press    Pay Now', 'It Should Say    Thank you', 'Print The Receipt']
VIDEO = 'A video of “It pays”'
SECONDS = 60
GIFS = [('The card is typed, and Pay turns green', 3), ('The receipt slides in', 20)]


def after(n):
    return 'After “%s”' % STEPS[n - 1]


class OnMac(finding.OnMac):
    def __init__(self, app, db, motion='as usual'):
        self.db = db
        self.log = tempfile.NamedTemporaryFile(prefix='garden-viewing-', delete=False).name
        root = BuiltIn().get_variable_value('${ROOT}')
        self.p = subprocess.Popen([os.path.join(app, 'Contents', 'MacOS', 'Garden'), '--show', PLACE], stdin=subprocess.PIPE, stderr=open(self.log, 'wb'),
                                  env=dict(os.environ, GARDEN_DB=db, PLASMA_BEHIND='1', PLASMA_MOTION=motion, DYLD_INSERT_LIBRARIES=os.path.join(root, 'target', 'voice.dylib')))
        until('the pictures', lambda: self.box(after(1)), 40)

    def box(self, name):
        return next((at for _, n, _, at, _ in self.tree() if n == name), None)

    def corner(self, picture):
        """Where the picture's corner is in what `box` counts from, and how many of its dots are one point."""
        at = next(at for kind, _, _, at, _ in self.tree() if kind == 'Window')
        return at[0], at[1], dots(picture) / at[2]

    def film(self, what='now'):
        said = re.findall(r'^FILM (.*)$', self.ask('film ' + what), re.M)
        assert said, 'there is no video'
        return [float(n) for n in said[0].split()]

    def size(self, wide, high):
        assert self.ask('size %s %s' % (wide, high)).rstrip().endswith('yes')


class OnIPhone(finding.OnIPhone):
    def __init__(self, db, files):
        self.rows, self.screen = (BuiltIn().get_library_instance(n) for n in ('rows', 'screen'))
        self.db = self.screen.iphone_uses(db)
        to = os.path.join(os.path.dirname(self.db), 'files')
        shutil.rmtree(to, ignore_errors=True)
        shutil.copytree(files, to)
        self.rows.look_into_the_iphone_at(PLACE)
        until('the pictures', lambda: self.box(after(1)), 40)

    def box(self, name):
        # A picture large, the words below it or a small one's button.
        return next(((o.x, o.y, o.w, o.h) for o in self.rows._all() if o.text == name), None)

    def corner(self, picture):
        # Every iPhone that Garden runs on has three dots to a point.
        return 0, 0, 3


def dots(picture):
    return int(re.search(r'pixelWidth: (\d+)', subprocess.run(['sips', '-g', 'pixelWidth', picture], check=True, capture_output=True, text=True).stdout).group(1))


@library(scope='GLOBAL')
class viewing:
    def __init__(self):
        self.d, self.made, self.moving, self.work, self.last, self.was = None, None, None, None, 0, None

    def _made(self):
        """A shop with a test that passed with a video and seven screenshots, each with its number on it."""
        if self.made:
            return self.made
        import AppKit
        at = tempfile.mkdtemp(prefix='garden-viewing-')
        db, files = os.path.join(at, 'garden.db'), os.path.join(at, 'files')
        os.makedirs(files)
        subprocess.run(['sh', os.path.join(HERE, 'demo.sh'), db], check=True, capture_output=True)
        names = ['%064x.png' % (n + 1) for n in range(7)]
        for n, name in enumerate(names):
            # As an iPhone's screenshot is, and a window's: high and wide.
            wide, high = (390, 844) if n == 3 else (900, 600)
            image = AppKit.NSImage.alloc().initWithSize_((wide, high))
            image.lockFocus()
            AppKit.NSColor.colorWithHue_saturation_brightness_alpha_(n / 7, 0.35, 1, 1).set()
            AppKit.NSRectFill(((0, 0), (wide, high)))
            AppKit.NSString.stringWithString_('PICTURE %d' % (n + 1)).drawAtPoint_withAttributes_((40, high / 2), {AppKit.NSFontAttributeName: AppKit.NSFont.boldSystemFontOfSize_(64)})
            image.unlockFocus()
            rep = AppKit.NSBitmapImageRep.imageRepWithData_(image.TIFFRepresentation())
            with open(os.path.join(files, name), 'wb') as f:
                f.write(bytes(rep.representationUsingType_properties_(AppKit.NSBitmapImageFileTypePNG, {})))
        video = '%064x.mp4' % 99
        subprocess.run(['swift', os.path.join(HERE, 'movie.swift'), os.path.join(files, video), str(SECONDS), '640'], check=True, capture_output=True)
        size = lambda name: os.path.getsize(os.path.join(files, name))
        b = sqlite3.connect(db)
        id, test = b.execute("select id, test from tests where json_extract(test, '$.name') = 'It pays'").fetchone()
        test = json.loads(test)
        test['last'].update(no_video='', video={'name': video, 'size': size(video)},
                            shots=[{'file': {'name': name, 'size': size(name)}, 'step': STEPS[n], 'at_ms': 1000 * n} for n, name in enumerate(names)])
        b.execute('update tests set test = ? where id = ?', (json.dumps(test), id))
        b.commit()
        b.execute("vacuum into '%s'" % (db + '.new'))
        b.close()
        os.replace(db + '.new', db)
        self.made = at
        return at

    def _with_gifs(self):
        """The same, with GIFs of two parts of the video."""
        if self.moving:
            return self.moving
        at = os.path.join(tempfile.mkdtemp(prefix='garden-viewing-'), 'g')
        shutil.copytree(self._made(), at)
        b = sqlite3.connect(os.path.join(at, 'garden.db'))
        id, test = b.execute("select id, test from tests where json_extract(test, '$.name') = 'It pays'").fetchone()
        test, made = json.loads(test), []
        for n, (says, start) in enumerate(GIFS):
            name = '%064x.gif' % (200 + n)
            path = os.path.join(at, 'files', name)
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', str(start), '-t', '4', '-i', os.path.join(at, 'files', '%064x.mp4' % 99), '-vf', 'fps=10', path], check=True, capture_output=True)
            made.append({'file': {'name': name, 'size': os.path.getsize(path)}, 'says': says, 'from_ms': start * 1000, 'to_ms': start * 1000 + 4000})
        test['last']['gifs'] = made
        b.execute('update tests set test = ? where id = ?', (json.dumps(test), id))
        b.commit()
        b.close()
        self.moving = at
        return at

    def _frames(self, name):
        """How many different pictures of it there are within two seconds."""
        whole, part = (os.path.join(tempfile.gettempdir(), 'garden-moves-%d%s' % (os.getpid(), x)) for x in ('.png', '.bmp'))
        at, seen = until(name, lambda: self.d.box(name), 20), set()
        for _ in range(7):
            self.d.picture(whole)
            left, top, n = self.d.corner(whole)
            x, y, w, h = at
            subprocess.run(['sips', '--cropToHeightWidth', str(int(h * n) - 4), str(int(w * n) - 4), '--cropOffset', str(int((y - top) * n) + 2), str(int((x - left) * n) + 2), '-s', 'format', 'bmp', whole, '--out', part], check=True, capture_output=True)
            with open(part, 'rb') as f: seen.add(f.read())
            time.sleep(0.3)
        for x in (whole, part): os.remove(x)
        return len(seen)

    @keyword
    def look_at_gifs(self, where, app='', motion='as usual'):
        """Opens the results of a test whose video has two GIFs, as somebody does who asked for less motion, or didn't."""
        self.close_the_results()
        made = self._with_gifs()
        if where == 'mac':
            self.work = os.path.join(tempfile.mkdtemp(prefix='garden-viewing-'), 'g')
            shutil.copytree(made, self.work)
            self.d = OnMac(app, os.path.join(self.work, 'garden.db'), motion)
        else:
            phone = BuiltIn().get_library_instance('screen').phone
            subprocess.run(['xcrun', 'simctl', 'spawn', phone, 'defaults', 'write', 'com.apple.Accessibility', 'ReduceMotionEnabled', '-bool', 'YES' if motion == 'less' else 'NO'], check=True)
            self.d = OnIPhone(os.path.join(made, 'garden.db'), os.path.join(made, 'files'))

    @keyword
    def gif_moves(self, n):
        until('%s that moves' % GIFS[int(n) - 1][0], lambda: self._frames(GIFS[int(n) - 1][0]) > 2, 30)

    @keyword
    def gif_stands_still(self, n):
        until('%s that stands still' % GIFS[int(n) - 1][0], lambda: self._frames(GIFS[int(n) - 1][0]) == 1, 30)

    @keyword
    def press_gif(self, does, n):
        """Its button: Play or Pause."""
        self.d.presses('%s %s' % (does, GIFS[int(n) - 1][0]))

    @keyword
    def each_gif_says_what_it_shows(self):
        """To VoiceOver as its name, and under it for everybody to read."""
        said = self.d.words()
        for says, _ in GIFS: assert said.count(says) >= 2, said

    @keyword
    def make_the_recordings(self):
        return os.path.join(self._made(), 'garden.db')

    @keyword
    def look_at_results(self, where, app=''):
        """Opens the results of a test that has a video and seven screenshots."""
        self.close_the_results()
        made = self._made()
        if where == 'mac':
            self.work = os.path.join(tempfile.mkdtemp(prefix='garden-viewing-'), 'g')
            shutil.copytree(made, self.work)
            self.d = OnMac(app, os.path.join(self.work, 'garden.db'))
        else:
            self.d = OnIPhone(os.path.join(made, 'garden.db'), os.path.join(made, 'files'))
        self.last = 0

    @keyword
    def close_the_results(self):
        if self.d:
            self.d.close()
            self.d = None
        if self.work:
            shutil.rmtree(os.path.dirname(self.work), ignore_errors=True)
            self.work = None

    @keyword
    def forget_the_recordings(self):
        if self.made:
            shutil.rmtree(self.made, ignore_errors=True)
            self.made = None
        if self.moving:
            shutil.rmtree(os.path.dirname(self.moving), ignore_errors=True)
            self.moving = None

    def _lines(self):
        """How many pictures stand side by side on each line, from the top, in the order they were taken."""
        at = [self.d.box(after(n + 1)) for n in range(7)]
        assert all(at), 'only these are there: %s' % [n + 1 for n, a in enumerate(at) if a]
        assert at == sorted(at, key=lambda a: (round(a[1]), a[0])), 'they are out of order: %s' % at
        top = [round(a[1]) for a in at]
        return [top.count(y) for y in sorted(set(top))]

    @keyword
    def pictures_stand_in_lines_of(self, *counts, wide=''):
        if wide:
            self.d.size(wide, 620)
        want = [int(c) for c in counts]
        until('lines of %s, not %s' % (want, self._lines()), lambda: self._lines() == want, 10)

    @keyword
    def press_picture(self, n):
        self.d.presses(after(int(n)))

    @keyword
    def picture_shows_large(self, n, where):
        """Whole and as large as there is room for, with the step it was taken after and which one it is."""
        n = int(n)
        name = '%s, %d of 7' % (after(n), n)
        at = until(name, lambda: self.d.box(name), 10)
        assert at[2] >= (700 if where == 'mac' else 340), '%s takes only %s' % (name, at)
        assert not [w for w in self.d.words() if w == 'Passed'], 'the page still shows'

    @keyword
    def keys(self, *keys):
        for k in keys:
            self.d.types(k)

    @keyword
    def press_button(self, name):
        self.d.presses(name)

    @keyword
    def swipe_to(self, n):
        """Puts the next page in sight, as a swipe does. Plasma's own tests swipe with a finger."""
        self.d.rows._ask('page', int(n) - 1)

    @keyword
    def scroll_down_a_bit(self):
        self.d.scrolls()
        time.sleep(0.5)

    @keyword
    def remember_where_picture_is(self, n):
        self.was = until('picture ' + n, lambda: self.d.box(after(int(n))))

    @keyword
    def picture_is_where_it_was(self, n):
        until('picture %s where it was, %s' % (n, self.was), lambda: self.d.box(after(int(n))) == self.was, 10)

    @keyword
    def it_was_told(self, *all):
        said = re.findall(r'^ANNOUNCED\t[\d.]+\t(.*)$', self.d.said(), re.M)
        want = ['%s, %s of 7' % (after(int(n)), n) for n in all]
        assert not set(want) - set(said), 'VoiceOver was told %s' % said

    @keyword
    def start_the_video(self):
        self.d.film('play')
        until('a video that plays', lambda: self.d.film()[0] > 1, 20)

    @keyword
    def pause_the_video(self):
        self.d.film('pause')
        self.last = self.d.film()[0]

    @keyword
    def the_video_is(self, where, state='playing'):
        """In the page, in the window or on the screen, from the same moment on."""
        at, rate, wide, high, window, tall, screen, screens = self.d.film()
        if state == 'playing':
            assert rate == 1 and self.last <= at <= self.last + 30, 'at %s seconds and rate %s, after %s' % (at, rate, self.last)
        else:
            assert rate == 0 and abs(at - self.last) < 0.05, 'at %s seconds and rate %s, paused at %s' % (at, rate, self.last)
        fits = {'in the page': wide < window - 100, 'in the window': abs(wide - window) < 2 and high > tall * 0.75, 'on the screen': wide == window == screen and tall == screens and high > tall * 0.9}
        assert fits[where], '%s: the video is %s by %s, its window %s by %s and the screen %s by %s' % (where, wide, high, window, tall, screen, screens)
        self.last = at

    @keyword
    def the_page_is_covered(self, yes='yes'):
        until('the page covered: ' + yes, lambda: ('Passed' not in self.d.words()) == (yes == 'yes'), 15)

    @keyword
    def keep_what_is_seen(self, name):
        folder = os.path.join(BuiltIn().get_variable_value('${OUTPUT DIR}'), 'shots')
        os.makedirs(folder, exist_ok=True)
        time.sleep(0.6)
        self.d.picture(os.path.join(folder, name + '.png'))
        logger.info('<img src="shots/%s.png" width="600">' % name, html=True)
