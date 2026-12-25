"""The library with open doors and its hall, for test pictures until it is part of the campus: shot.py --mods ground,library_open."""
import b_library


def build(K, D):
    b_library.OPEN = True; b_library.build(K, D); b_library.OPEN = False
