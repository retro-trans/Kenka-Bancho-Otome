"""Assemble the English name entry functions for PCSG00829.

The game compiles its menus to Squirrel bytecode. The ten functions here
handle the player name. Each one gets a new version built in the guest from
the player's own copy, plus the instructions below. No original bytecode or
script text is written to the language file, only instruction ranges to copy.

The save format holds four characters per name. Longer names continue in two
text fields that the retail scripts declare but never use, so the layout of
existing saves does not change.
"""
import argparse
import json
from pathlib import Path
from struct import pack, unpack_from
from loaded_script import store
from story_source import WORK, folder

SOURCE = store/'name_functions.json'
LIMIT = 12
FIELDS = ('name', 'dummy01', 'dummy02')
DEFAULT, FAMILY = [r['en'] for r in json.loads((folder/'defaults.en.json').read_text('utf8'))['rows']]
# The speaker plate and the save list each have one line of fixed width.
SLOT = ((6, '%56;', ' '+FAMILY), (9, '%80;', ''), (LIMIT, '%60;', ''))
ORIGINAL = '\u3072\u306a\u3053'         # default given name in older saves
COLUMNS, ROWS = 14, 5
# Thirteen columns on the sheet and a narrow box beside the last three rows.
# A blank is an empty cell that the cursor cannot reach.
KEYS = ('ABCDEFGHIJKLM\0' 'NOPQRSTUVWXYZ\0' 'abcdefghijklm-' "nopqrstuvwxyz'" '1234567890.!? ')
OP = dict(LOAD=1, LOADINT=2, LOADFLOAT=3, CALL=6, PREPCALL=7, PREPCALLK=8, GETK=9, MOVE=10,
          SET=13, GET=14, EQ=15, ARITH=17, RETURN=19, LOADBOOL=22, JMP=24, JNZ=25, JZ=26,
          COMPARITH=34, CMP=40, NOT=46)


class Code:
    def __init__(self, f):
        self.f = f
        self.literals = []
        self.out = []           # instructions, or (start, count) to copy
        self.labels = {}
        self.top = f['stack']

    def op(self, name, a0=0, a1=0, a2=0, a3=0):
        # An assignment also copies its value to a0, unless both are the same.
        if name == 'SET' and a0 != a3: raise ValueError(('Stray result', a0))
        for r in (a0, a2, a3):
            if not 0 <= r < 256: raise ValueError((name, r))
        self.out.append([OP[name], a0, a1, a2, a3])

    def key(self, text):
        """Index of a literal the original function already holds."""
        return self.f['literals'].index(text)

    def lit(self, text):
        if text not in self.literals: self.literals.append(text)
        return len(self.f['literals'])+self.literals.index(text)

    def text(self, r, value):
        """Load a new string. Joining it makes the VM intern the result."""
        self.op('LOAD', r, self.lit(value))
        self.op('LOAD', r+1, self.lit(''))
        self.op('ARITH', r, r+1, r, ord('+'))

    def method(self, r, obj, name):
        """r = obj.name, r+1 = obj."""
        if name in self.f['literals']:
            self.op('PREPCALLK', r, self.key(name), obj, r+1)
        else:
            self.text(r+2, name)
            self.op('PREPCALL', r, r+2, obj, r+1)

    def call(self, r, count, dest=None):
        self.op('CALL', r if dest is None else dest, r, r+1, count+1)

    def jump(self, name, label, r=0):
        self.op(name, r, label)

    def label(self, name):
        self.labels[name] = len(self.out)

    def slice(self, dest, name, start, r):
        """dest = up to four characters of name. The native substring call
        rejects a range that passes the end, so count what is left first."""
        tag = f'{len(self.out)}'
        self.op('LOAD', dest, self.lit(''))
        self.method(r, name, 'mblen'); self.call(r, 0)
        self.op('LOADINT', r+1, start); self.op('ARITH', r, r+1, r, ord('-'))
        self.op('LOADINT', r+1, 1); self.op('CMP', r+1, r+1, r, 3)
        self.jump('JNZ', 'end'+tag, r+1)
        self.op('LOADINT', r+1, 5); self.op('CMP', r+1, r+1, r, 3)
        self.jump('JNZ', 'rest'+tag, r+1)
        self.op('LOADINT', r, 4)
        self.label('rest'+tag)
        self.method(r+1, name, 'mbsubstr')
        self.op('LOADINT', r+3, start); self.op('MOVE', r+4, r)
        self.call(r+1, 2, dest)
        self.label('end'+tag)

    def compose(self, dest, getter, r):
        """dest = the whole name read through this.getter."""
        tag = f'{len(self.out)}'
        for i, field in enumerate(FIELDS):
            self.method(r, 0, getter)
            if field in self.f['literals']: self.op('LOAD', r+2, self.key(field))
            else: self.text(r+2, field)
            self.call(r, 1)
            skip = f'skip{tag}.{i}'
            if not i:
                self.op('LOAD', dest, self.lit(''))
                self.jump('JZ', skip, r)
                self.op('MOVE', dest, r)
            else:
                self.jump('JZ', skip, r)
                self.op('ARITH', dest, r, dest, ord('+'))
            self.label(skip)
        self.text(r, ORIGINAL)
        self.op('EQ', r, r, dest, 0)
        self.jump('JZ', 'kept'+tag, r)
        self.text(dest, DEFAULT) if dest+1 >= r else self.default(dest, r)
        self.label('kept'+tag)

    def default(self, dest, r):
        self.text(r, DEFAULT)
        self.op('MOVE', dest, r)

    def divide(self, setter, name, r):
        """Store name through this.setter, four characters per field."""
        for i, field in enumerate(FIELDS):
            self.method(r, 0, setter)
            if field in self.f['literals']: self.op('LOAD', r+2, self.key(field))
            else: self.text(r+2, field)
            self.slice(r+3, name, 4*i, r+4)
            self.call(r, 2)

    def finish(self):
        at = [0]                # copied ranges count as all their instructions
        for row in self.out: at.append(at[-1]+(row[1] if isinstance(row, tuple) else 1))
        for i, row in enumerate(self.out):
            if isinstance(row, list) and isinstance(row[2], str):
                row[2] = at[self.labels[row[2]]]-at[i]-1
        # Highest register each instruction can touch, including call arguments.
        used = 0
        for r in self.out:
            if isinstance(r, list):
                used = max(used, r[1] if r[0] != OP['RETURN'] else 0, r[3]+(r[4] if r[0] == OP['CALL'] else 0))
        self.top = max(self.top, used+2)
        return self


def dialog(f):
    c = Code(f)
    # Settings the original keeps as class fields. Coordinates count from
    # the center of the screen.
    for name, value in dict(MAX_NAME_LEN=LIMIT, NAME_FONT_SIZE=32, NAME_SPACE_X=0,
                            NAME_OFFSET_X=-95, NAME_OFFSET_Y=-151, LETTER_COL_NUM=COLUMNS,
                            LETTER_ROW_NUM=ROWS, LETTER_COL_LEN=1, LETTER_COL_SPLIT=COLUMNS-1,
                            LETTER_SPACE_SPLIT_X=9, LETTER_SPACE_X=12, LETTER_OFFSET_X=-370).items():
        c.op('LOAD', 3, c.key(name)); c.op('LOADINT', 4, value); c.op('SET', 4, 0, 3, 4)
    c.text(4, DEFAULT)
    c.op('LOAD', 3, c.key('DEFAULT_NAME')); c.op('SET', 4, 0, 3, 4)
    shift = len(c.out)
    code = bytes.fromhex(f['code'])
    c.out.append((0, 216))
    # Type the key itself. The original opens a second panel of characters.
    at = len(c.out)
    c.op('LOAD', 8, c.lit(KEYS.replace('\0', ' ')))
    c.op('PREPCALLK', 8, c.key('mbsubstr'), 8, 9)
    c.op('MOVE', 10, 7); c.op('LOADINT', 11, 1)
    c.op('CALL', 8, 8, 9, 3)
    # A name cannot begin with a space.
    c.text(9, ' ')
    c.op('EQ', 9, 9, 8, 0)
    c.jump('JZ', 'add', 9)
    c.op('GETK', 9, c.key('name'), 0, 0)
    c.op('PREPCALLK', 9, c.key('mblen'), 9, 10)
    c.op('CALL', 9, 9, 10, 1)
    c.jump('JZ', 'done', 9)
    c.label('add')
    c.op('GETK', 9, c.key('sysse'), 0, 0)
    c.op('PREPCALLK', 9, c.key('play'), 9, 10)
    c.op('LOAD', 11, c.key('ok')); c.op('CALL', 9, 9, 10, 2)
    c.op('LOAD', 9, c.key('name')); c.op('COMPARITH', 9, 8, 9, ord('+'))
    c.op('PREPCALLK', 9, c.key('invalidateName'), 0, 10)
    c.op('CALL', 9, 9, 10, 1)
    c.label('done')
    size = len(c.out)-at
    if size > 30: raise ValueError(('Key handler too long', size))
    # Instruction 250 goes on to the shared end of the input loop.
    c.op('JMP', 0, 250-(216+size)-1)
    for _ in range(30-size-1): c.op('JMP', 0, 0)
    c.out.append((246, 98))
    row = list(unpack_from('<iBBBB', code, 344*8))
    c.out.append([row[1], row[2], c.lit('%CUse "'), row[3], row[4]])
    c.out.append((345, 2))
    row = list(unpack_from('<iBBBB', code, 347*8))
    c.out.append([row[1], row[2], c.lit('" as your name?'), row[3], row[4]])
    c.out.append((348, len(code)//8-348))
    assert shift+216 == sum(r[1] if isinstance(r, tuple) else 1 for r in c.out[:at])
    return c


def redraw(f):
    """Print the name in one piece so the font's own widths apply."""
    c = Code(f)
    c.op('GETK', 1, c.key('nameIndicatorList'), 0, 0)
    c.op('LOADINT', 2, 0); c.op('GET', 1, 1, 2, 0)
    c.op('GETK', 2, c.key('name'), 0, 0)
    c.op('PREPCALLK', 3, c.key('mblen'), 2, 4); c.op('CALL', 3, 3, 4, 1)
    # Make room for a long name inside the box.
    c.op('LOADFLOAT', 5, 1.0)
    c.op('LOADINT', 4, 9); c.op('CMP', 4, 4, 3, 3)
    c.jump('JNZ', 'size', 4)
    c.op('LOADFLOAT', 5, 0.75)
    c.label('size')
    c.text(6, 'fontScale'); c.op('SET', 5, 1, 6, 5)
    # Show where the next letter goes.
    c.op('LOADINT', 4, LIMIT); c.op('CMP', 4, 4, 3, 3)
    c.jump('JZ', 'print', 4)
    c.op('LOAD', 4, c.lit('_')); c.op('ARITH', 2, 4, 2, ord('+'))
    c.label('print')
    c.op('PREPCALLK', 3, c.key('print'), 1, 4)
    c.op('MOVE', 5, 2); c.op('CALL', 3, 3, 4, 2)
    c.op('RETURN', 255)
    return c


def plate(mark):
    # No size code here. It clears the bold style for every later speaker.
    return ((6, '', ' '+FAMILY+mark), (LIMIT, '', mark))


def display(f, sizes, replay=True, getter='getFlag'):
    """Return the given name. Each entry of sizes is (letters, code, ending) for
    names up to that length: a text size code to put first and what to add."""
    c = Code(f)
    if replay:
        c.op('PREPCALLK', 1, c.key('isNormalPlay'), 0, 2); c.op('CALL', 1, 1, 2, 1)
        c.jump('JNZ', 'story', 1)
        c.compose(1, 'getConfig', 2)
        c.jump('JMP', 'join')
        c.label('story')
    else:
        # Empty save slots have no name at all.
        c.op('PREPCALLK', 1, c.key(getter), 0, 2)
        c.op('LOAD', 3, c.key('name')); c.op('CALL', 1, 1, 2, 2)
        c.jump('JNZ', 'story', 1)
        c.op('LOAD', 1, c.key('')); c.op('RETURN', 1, 1)
        c.label('story')
    c.compose(1, getter, 2)
    c.label('join')
    if sizes:
        c.method(2, 1, 'mblen'); c.call(2, 0)
    for letters, code, ending in sizes:
        c.op('LOAD', 4, c.lit(code)); c.op('LOAD', 5, c.lit(ending))
        if letters < LIMIT:
            c.op('LOADINT', 3, letters+1); c.op('CMP', 3, 3, 2, 3)
            c.jump('JNZ', 'sized', 3)
    if sizes:
        c.label('sized')
        c.op('ARITH', 1, 5, 1, ord('+'))
    if replay:
        c.op('LOAD', 2, c.key('_myname')); c.op('SET', 1, 0, 2, 1)
    if sizes: c.op('ARITH', 1, 1, 4, ord('+'))
    c.op('RETURN', 1, 1)
    return c


def history(f):
    """Shrink a long speaker name to the width of its tag."""
    c = Code(f)
    c.out.append((0, 5))
    c.jump('JZ', 'none', 3)
    c.out.append((6, 4))
    c.jump('JZ', 'fits', 3)
    # The log keeps speaker keys. Resolve them now to measure the shown name.
    c.method(4, 0, 'getAliasName'); c.op('MOVE', 6, 3); c.call(4, 1, 3)
    c.method(4, 3, 'mblen'); c.call(4, 0)
    c.op('LOADINT', 5, 10); c.op('CMP', 5, 5, 4, 3)
    c.jump('JNZ', 'fits', 5)
    c.op('LOAD', 6, c.lit('%80;'))
    c.op('LOADINT', 5, 13); c.op('CMP', 5, 5, 4, 3)
    c.jump('JNZ', 'sized', 5)
    c.op('LOAD', 6, c.lit('%60;'))
    c.label('sized')
    c.op('ARITH', 3, 3, 6, ord('+'))
    c.label('fits')
    c.out.append((10, 18))
    c.label('none')
    c.out.append((28, 1))
    return c


def flag(c, name, r):
    """isDefaultName selects the lines where the cast says the name aloud."""
    c.text(r+3, DEFAULT); c.op('EQ', r+3, r+3, name, 0)
    c.op('PREPCALLK', r, c.key('setFlag'), 0, r+1)
    c.op('LOAD', r+2, c.key('isDefaultName'))
    c.call(r, 2)


def start(f):
    c = Code(f)
    c.op('PREPCALLK', 1, c.key('getFlag'), 0, 2)
    c.op('LOAD', 3, c.key('name')); c.op('CALL', 1, 1, 2, 2)
    c.jump('JNZ', 'saved', 1)
    c.compose(1, 'getConfig', 2)
    c.divide('setFlag', 1, 2)
    c.jump('JMP', 'check')
    c.label('saved')
    c.compose(1, 'getFlag', 2)
    c.label('check')
    flag(c, 1, 2)
    c.op('RETURN', 255)
    return c


def entry(f):
    c = Code(f)
    c.compose(1, 'getConfig', 2)
    c.op('PREPCALLK', 2, c.key('NameDialog'), 0, 3); c.op('CALL', 2, 2, 3, 1)
    c.op('PREPCALLK', 3, c.key('open'), 2, 4)
    c.op('MOVE', 5, 1)
    c.op('PREPCALLK', 6, c.key('getConfig'), 0, 7)
    c.op('LOAD', 8, c.key('sysVoice')); c.op('CALL', 6, 6, 7, 2)
    c.op('CALL', 1, 3, 4, 3)
    c.op('LOAD', 3, c.key('title')); c.op('EQ', 3, 3, 1, 0)
    c.jump('JZ', 'keep', 3)
    c.op('RETURN', 1, 1)
    c.label('keep')
    c.divide('setConfig', 1, 3)
    c.op('RETURN', 255)
    return c


def tag(f):
    c = Code(f)
    c.op('PREPCALLK', 2, c.key('NameDialog'), 0, 3); c.op('CALL', 2, 2, 3, 1)
    c.compose(3, 'getConfig', 4)
    c.op('MOVE', 6, 3)
    c.op('PREPCALLK', 4, c.key('open'), 2, 5)
    c.op('LOADINT', 7, 0)
    c.op('CALL', 3, 4, 5, 3)
    c.divide('setFlag', 3, 4)
    c.divide('setConfig', 3, 4)
    flag(c, 3, 4)
    c.op('RETURN', 255)
    return c


def functions():
    data = {f['name']: f for f in json.loads(SOURCE.read_text('utf8'))}
    yield data['open'], dialog(data['open'])
    yield data['invalidateName'], redraw(data['invalidateName'])
    yield data['myname'], display(data['myname'], plate(''))
    yield data['myname2'], display(data['myname2'], ())
    yield data['myname_hatena'], display(data['myname_hatena'], plate('?'))
    yield data['getFileMyName'], display(data['getFileMyName'], SLOT, False, 'fileGetFlag')
    yield data['startnameset'], start(data['startnameset'])
    yield data['entryName'], entry(data['entryName'])
    yield data['tag_entryname'], tag(data['tag_entryname'])
    yield data['historyGetName'], history(data['historyGetName'])


def fnv(data):
    h = 14695981039346656037
    for v in data: h = (h ^ v)*1099511628211 & (1 << 64)-1
    return h


def stage(path):
    out = bytearray(b'KBO829N1')
    items = list(functions())
    out += pack('<I', len(items))
    for f, c in items:
        c.finish()
        raw = bytes.fromhex(f['code'])
        source = f['source'].rsplit('/', 1)[-1].encode()
        name = f['name'].encode()
        strings = [s.encode('utf8') for s in c.literals]
        out += pack('<7IQ', len(source), len(name), len(raw)//8, len(f['literals']), c.top,
                    len(strings), len(c.out), fnv(raw))
        out += source+name
        for s in strings: out += pack('<I', len(s))+s
        for row in c.out:
            if isinstance(row, tuple): out += pack('<iI', row[0], row[1]) + b'\1'
            else:
                op, a0, a1, a2, a3 = row
                out += (pack('<f', a1) if isinstance(a1, float) else pack('<i', a1))+bytes([op, a0, a2, a3])+b'\0'
    path.write_bytes(out)
    return items


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write', action='store_true', help='Stage KboNames.dat beside the local build')
    args = p.parse_args()
    if args.write: stage(WORK/'emulator/english-build/KboNames.dat')
    for f, c in functions():
        c.finish()
        print(f['name'], 'stack', f['stack'], '->', c.top, 'instructions', len(f['code'])//16, '->',
              sum(r[1] if isinstance(r, tuple) else 1 for r in c.out), 'new strings', len(c.literals))
