"""The School of Management with its inside, for test pictures until it is part of the campus: shot.py --mods ground,management_open."""
import b_management


def build(K, D):
    b_management.OPEN = True; b_management.build(K, D); b_management.OPEN = False
