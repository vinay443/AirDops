from airdops.ble.advert import parse_proximity
from airdops.ble.casecache import FRESH_S, SAVE_EVERY_S, CaseCache, CaseReading, age_text

from test_advert import BOTH_IN_EARS, LEFT_IN_CASE, RIGHT_IN_EAR


class Clock:
    def __init__(self, t=1_800_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


def make(stored=None):
    saved = []
    clock = Clock()
    cache = CaseCache(lambda: stored or {}, saved.append, clock)
    return cache, saved, clock


def test_keeps_last_level_through_unknown_adverts():
    cache, saved, clock = make()
    assert cache.update(parse_proximity(LEFT_IN_CASE))
    clock.t += 1
    assert not cache.update(parse_proximity(RIGHT_IN_EAR))  # "unknown" never erases it
    r = cache.for_model(0x2420)
    assert r is not None and r.level == 80 and not r.charging
    assert cache.is_fresh(r)
    assert len(saved) == 1 and saved[0]["level"] == 80


def test_becomes_last_seen_after_buds_come_out():
    cache, _, clock = make()
    cache.update(parse_proximity(LEFT_IN_CASE))
    clock.t += 12 * 60
    cache.update(parse_proximity(BOTH_IN_EARS))
    r = cache.for_model(0x2420)
    assert not cache.is_fresh(r)
    assert age_text(cache.age(r)) == "12 min ago"


def test_new_valid_reading_replaces_and_refreshes():
    cache, saved, clock = make()
    cache.update(parse_proximity(LEFT_IN_CASE))
    clock.t += FRESH_S + 5
    assert cache.update(parse_proximity(LEFT_IN_CASE))  # stale -> live again is a UI change
    assert cache.is_fresh(cache.reading)
    lower = bytearray(LEFT_IN_CASE)
    lower[7] = 0xD7  # case 70%; flags: left + case charging
    assert cache.update(parse_proximity(bytes(lower)))
    assert (cache.reading.level, cache.reading.charging) == (70, True)
    assert saved[-1]["level"] == 70 and saved[-1]["charging"] is True


def test_file_writes_are_throttled():
    cache, saved, clock = make()
    for _ in range(50):
        cache.update(parse_proximity(LEFT_IN_CASE))
        clock.t += 1
    assert len(saved) == 1
    clock.t += SAVE_EVERY_S
    cache.update(parse_proximity(LEFT_IN_CASE))
    assert len(saved) == 2


def test_loads_from_file_and_ignores_garbage():
    stored = CaseReading(60, True, 1_799_999_000.0, 0x2420).to_dict()
    cache, _, _ = make(stored)
    assert cache.for_model(0x2420).level == 60
    assert cache.for_model(0x1420) is None  # other AirPods: don't show it
    for bad in ({"level": "60", "seen": 1.0, "model_id": 1}, {"level": 300, "seen": 1.0, "model_id": 1}, {"x": 1}):
        assert make(bad)[0].reading is None


def test_age_text():
    assert age_text(5) == "just now"
    assert age_text(61) == "1 min ago"
    assert age_text(3 * 3600 + 5) == "3 h ago"
    assert age_text(2 * 86400) == "2 d ago"
