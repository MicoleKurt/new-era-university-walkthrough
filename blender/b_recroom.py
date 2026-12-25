"""Test module: the recreation centre alone with its rooms (NEU_REC=in), for renders before the rooms go into the campus."""
import os


def build(K, D):
    import b_sports
    old = os.environ.get("NEU_REC"); os.environ["NEU_REC"] = "in"
    try: b_sports.define_pictures(); b_sports.recreation(K)
    finally: os.environ.pop("NEU_REC") if old is None else os.environ.update(NEU_REC=old)
