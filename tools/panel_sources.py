"""Collect original menu artwork and text in the disposable Japanese profile."""
import argparse
import os
from source_jp import app, profile, store, v, TITLE, require, stop, extract
from collect_story import move, collect

# Open only the gallery lists. Do not start tracks, movies or scene replays.
routes = {
    'gallery': 'DOWN 30 DOWN 30 CIRCLE 95 CIRCLE 85 CROSS 70 DOWN 35 CIRCLE 85 CROSS 70 '
               'DOWN 35 CIRCLE 85 CROSS 70 DOWN 35 CIRCLE 85',
    'title': 'DOWN 35 CIRCLE 100 CROSS 100 UP 35 UP 35 CIRCLE 95 CROSS 115 CIRCLE 90',
    'entry': 'CIRCLE 145',
    'history': 'CIRCLE 145 START 65 LEFT 40 CIRCLE 860 UP 100 CROSS 75 TRIANGLE 100',
    'tutorial': None,
    'glare': None,
    'sheets': None,
    'expressions': None,
    'cards': None,
    'prompts': None,
    'remaining': None,
    'reference': None,
    'last': None,
    'meter': None,
}


def acquire(mode):
    cfg = (profile / 'portable/config.yml').read_text('utf8')
    require('audio-volume: 0' in cfg.splitlines() and str(profile / 'portable/fs') in cfg, 'Wrong profile')
    require(profile.name == 'source-jp' and (profile / 'KboText.dll').read_bytes() ==
            (store / 'KboText.dll').read_bytes(), 'Source collector missing')
    extract((app / 'sce_sys/param.sfo').read_bytes())
    flag = store / 'panels.request'
    with flag.open('x') as request:
        request.write(mode)
    try:
        if mode in ('tutorial','glare','sheets','expressions','cards','prompts','remaining','reference','last','meter'):
            collect(['1_04_04_08.ks', '@' + mode])
            return
        (store / 'route.txt').write_text('')
        os.environ['SDL_JOYSTICK_DIRECTINPUT'] = '0'
        p = v.start(TITLE, profile / 'KboEnglish.exe')
        try:
            (store / 'pid').write_text(str(p.pid))
            v.wait_frames(1150, timeout=130)
            move('START 171 START 112 ' + routes[mode])
        finally:
            stop(v, p)
    finally:
        flag.unlink()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=routes)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    print('Source folder', store, 'menu', a.mode, flush=True)
    if a.write:
        acquire(a.mode)
        print([f.name for f in store.glob('panel_*.psb')])
