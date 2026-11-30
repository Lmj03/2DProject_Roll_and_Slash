from math import isfinite
from pathlib import Path
import pickle
from pickletools import genops
from tempfile import NamedTemporaryFile


SAVE_PATH = Path(__file__).resolve().parent / 'saves' / 'slot_1.pkl'
SAVE_VERSION = 1
MAX_SAVE_BYTES = 1024 * 1024
# Only the opcodes used by the scalar, tuple, list and dict records written below.
DATA_OPCODES = frozenset("""
    PROTO FRAME STOP MARK NONE NEWTRUE NEWFALSE BININT BININT1 BININT2 LONG1 LONG4 BINFLOAT
    SHORT_BINUNICODE BINUNICODE BINUNICODE8 EMPTY_DICT SETITEM SETITEMS EMPTY_LIST APPEND APPENDS
    EMPTY_TUPLE TUPLE TUPLE1 TUPLE2 TUPLE3 MEMOIZE BINGET LONG_BINGET
""".split())


class SaveError(Exception):
    pass


def has_save():
    return SAVE_PATH.is_file()


def save_game(state):
    temporary = None
    try:
        SAVE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=SAVE_PATH.parent, suffix='.tmp', delete=False) as file:
            temporary = Path(file.name)
            pickle.dump({'version': SAVE_VERSION, 'state': state}, file, protocol=pickle.HIGHEST_PROTOCOL)
        temporary.replace(SAVE_PATH)
    except (OSError, pickle.PickleError) as error:
        raise SaveError('Could not write the save file.') from error
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def load_game():
    try:
        with SAVE_PATH.open('rb') as file:
            data = file.read(MAX_SAVE_BYTES + 1)
        if len(data) > MAX_SAVE_BYTES:
            raise SaveError('Save file is too large.')
        for opcode, _, offset in genops(data):
            if opcode.name not in DATA_OPCODES:
                raise SaveError('Save file contains unsupported object data.')
        if offset != len(data) - 1:
            raise SaveError('Unexpected data after the save record.')
        packet = pickle.loads(data)
    except (OSError, pickle.PickleError, EOFError, ValueError, OverflowError) as error:
        raise SaveError('Could not read the save file.') from error
    if (type(packet) is not dict or type(packet.get('version')) is not int
            or packet['version'] != SAVE_VERSION or type(packet.get('state')) is not dict):
        raise SaveError('Save file has an unsupported format.')
    return packet['state']


def saved_number(value, minimum=float('-inf'), maximum=float('inf')):
    if type(value) not in (int, float) or not isfinite(value) or not minimum <= value <= maximum:
        raise ValueError('Invalid number in save state.')
    return value


def saved_int(value, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError('Invalid integer in save state.')
    return value
