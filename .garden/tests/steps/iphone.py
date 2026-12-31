#!/usr/bin/env python3
"""The simulated iPhone that tests use. Starting a new one takes most of a minute, so a whole run shares one: the first
test that needs it makes it, and each later one finds it as if it were new. A test on its own makes one and deletes it.

  iphone.py take          prints the id of an iPhone that is on and has nothing of an earlier test
  iphone.py give ID       the test is done with it
  iphone.py end           deletes the shared one, when the run is over

GARDEN_TEST_IPHONE names the file that holds the shared one's id; without it nothing is shared. Tests that run at the
same time each need a file of their own."""
import json
import os
import shutil
import subprocess
import sys

KIND = 'iPhone 17 Pro'
APPS = ['com.joebad.garden']  # what tests install
SAFARI = 'com.apple.mobilesafari'


def simctl(*args, ok=True, timeout=120):
    r = subprocess.run(['xcrun', 'simctl', *args], capture_output=True, text=True, timeout=timeout)
    if ok and r.returncode:
        raise AssertionError(f'simctl {" ".join(args)}: {(r.stderr or r.stdout)[-600:]}')
    return r.stdout.strip()


def kept():
    """The shared iPhone's id, if there is one yet."""
    path = os.environ.get('GARDEN_TEST_IPHONE')
    if not path or not os.path.exists(path):
        return None
    with open(path) as f:
        return f.read().strip() or None


def state(phone):
    for devices in json.loads(simctl('list', 'devices', '-j'))['devices'].values():
        for d in devices:
            if d['udid'] == phone:
                return d['state']
    return None


def boot(phone):
    simctl('boot', phone, ok=False)  # it may be on already
    simctl('bootstatus', phone, '-b', timeout=300)


def make():
    runtimes = [r['identifier'] for r in json.loads(simctl('list', 'runtimes', 'ios', '-j'))['runtimes']
                if r['isAvailable'] and int(r['version'].split('.')[0]) >= 26]
    if not runtimes:
        raise AssertionError('there is no simulator with iOS 26 or newer')
    phone = simctl('create', f'Garden tests {os.getpid()}', KIND, runtimes[-1])
    # Written down before it starts, so that `end` finds it also when it doesn't.
    if os.environ.get('GARDEN_TEST_IPHONE'):
        with open(os.environ['GARDEN_TEST_IPHONE'], 'w') as f:
            f.write(phone)
    try:
        boot(phone)
    except BaseException:
        simctl('delete', phone, ok=False)
        raise
    return phone


def container(phone, app):
    """Where an app keeps its data, or None if it isn't installed."""
    where = simctl('get_app_container', phone, app, 'data', ok=False)
    return where if f'/{phone}/' in where and os.path.isdir(where) else None


def clean(phone):
    """Takes away everything that a test could have left: the app with its data and permissions, what it put in the
    keychain, the settings that tests change, and what Safari remembers of the pages the app opened."""
    for app in APPS:
        simctl('terminate', phone, app, ok=False)
        simctl('uninstall', phone, app, ok=False)
        if container(phone, app):
            raise AssertionError(f'{app} is still on the iPhone')
    simctl('keychain', phone, 'reset')
    simctl('privacy', phone, 'reset', 'all')
    simctl('ui', phone, 'content_size', 'large')
    simctl('ui', phone, 'appearance', 'light')
    # Not there unless a test wrote it.
    simctl('spawn', phone, 'defaults', 'delete', 'com.apple.Accessibility', 'ReduceMotionEnabled', ok=False)
    simctl('spawn', phone, 'defaults', 'delete', 'com.apple.launchservices.schemeapproval', ok=False)
    simctl('terminate', phone, SAFARI, ok=False)
    safari = container(phone, SAFARI)
    if safari:
        for part in ('Library/Safari', 'Library/WebKit', 'Library/Cookies', 'Library/Caches'):
            shutil.rmtree(os.path.join(safari, part), ignore_errors=True)


def take():
    phone = kept()
    if phone is None or state(phone) is None:
        return make()
    if state(phone) != 'Booted':
        boot(phone)
    clean(phone)
    return phone


def give(phone):
    if phone == kept():
        for app in APPS:  # nothing of it goes on while other tests run
            simctl('terminate', phone, app, ok=False)
    else:
        simctl('delete', phone, ok=False)


def end():
    phone = kept()
    if phone:
        simctl('delete', phone, ok=False)
        os.remove(os.environ['GARDEN_TEST_IPHONE'])


if __name__ == '__main__':
    if sys.argv[1:] == ['take']:
        print(take())
    elif sys.argv[1:2] == ['give'] and len(sys.argv) == 3:
        give(sys.argv[2])
    elif sys.argv[1:] == ['end']:
        end()
    else:
        sys.exit(__doc__)
