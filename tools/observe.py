"""Record unchanged Vita3K screenshots during Auto. Does not send any gameplay input."""
from argparse import ArgumentParser
from datetime import datetime
from io import BytesIO
import json
from pathlib import Path
import sys
import time

from PIL import Image
from kbo import WORK, TITLE, require

sys.path.insert(0, str(WORK / "emulator/vita3k"))
from vita3k_headless import Vita3K


def observe(run, seconds):
    lines = (run / 'session.jsonl').read_text(encoding='utf-8').splitlines()
    ready = next(x for x in map(json.loads, lines) if x.get('ready'))
    client = Vita3K(ready['port'])
    dest = run / ('auto-' + datetime.now().strftime('%H%M%S%f'))
    start = time.monotonic()
    last = -1
    count = 0
    while True:
        status = client.status()
        require(status['pid'] == ready['status']['pid'] and status['title_id'] == TITLE,
                "Unexpected Vita3K session")
        if not seconds or (not status['paused'] and status['frame'] >= last + 12):
            data = client.screenshot()
            shape = Image.open(BytesIO(data)).size
            require(shape == (960, 544), "Check frame scale")
            last = status['frame']
            if not seconds:
                print('Dry run', TITLE, shape, 'frame', last, 'paused', status['paused'], '->', dest)
                return
            if not count:
                dest.mkdir()
            (dest / f'{last:07}.png').write_bytes(data)
            count += 1
        if time.monotonic() - start >= seconds:
            print(dest, count)
            return
        time.sleep(0.12)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('run', type=Path)
    p.add_argument('--seconds', type=int, default=0)
    args = p.parse_args()
    observe(args.run, args.seconds)
