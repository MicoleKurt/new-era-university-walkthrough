"""The School of Management with its inside, whatever b_management.OPEN says, for test pictures: shot.py --mods ground,management_open."""
import b_management


def build(K, D):
    was, b_management.OPEN = b_management.OPEN, True; b_management.build(K, D); b_management.OPEN = was
