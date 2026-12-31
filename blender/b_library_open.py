"""The library with open doors and its hall, whatever b_library.OPEN says, for test pictures: shot.py --mods ground,library_open."""
import b_library


def build(K, D):
    was, b_library.OPEN = b_library.OPEN, True; b_library.build(K, D); b_library.OPEN = was
