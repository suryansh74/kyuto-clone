"""Pick how many plies to show so the Short lands in the 15–35s band and the drop still fits."""

from modules.video.scene import MAX_AFTER, MAX_BEFORE, timeline


def choose_window(n_plies: int, climax_ply: int, bpm: float, drop, *, target: float = 20.0,
                  min_s: float = 15.0, max_s: float = 42.0) -> dict:
    """Search pace / before / after / tail. Prefer a length near `target` whose climax is not after `drop`."""
    max_before = min(MAX_BEFORE, max(0, climax_ply - 1))
    max_after = min(MAX_AFTER, max(0, n_plies - climax_ply))

    def search(drop_limit):
        found, key_best = None, None
        for pace in (1, 2):
            for before in range(0, max_before + 1):
                for after in range(0, max_after + 1):
                    for tail in range(3, 21):
                        tl = timeline(before, after, pace, bpm, tail)
                        dur = tl["duration"]
                        ct = tl["climax_beat"] * tl["beat"]
                        if dur > max_s + 0.05:
                            continue
                        if drop_limit is not None and ct > float(drop_limit) + 1e-6:
                            continue
                        in_range = min_s - 0.05 <= dur <= max_s + 0.05
                        hook_ok = ct > 0.9 or before == 0
                        span = before + after + 1
                        # 8–20 plies reads as a tactic, not a recap. Pace 1 keeps the setup moving.
                        span_pen = 0 if 8 <= span <= 20 else min(12, abs(span - 12))
                        key = (
                            0 if in_range else 1,
                            0 if hook_ok else 1,
                            0 if dur <= 35 else 1,
                            span_pen,
                            round(abs(dur - target), 1),
                            0 if pace == 1 else 1,
                            tail if tail <= 12 else 12 + (tail - 12) * 2,
                            -min(after, 4),
                        )
                        if key_best is None or key < key_best:
                            key_best = key
                            found = {
                                "before": before, "after": after, "pace": pace, "tail_beats": tail,
                                "duration": round(dur, 3), "climax_t": round(ct, 3),
                                "in_range": bool(in_range),
                                "relaxed_drop": drop_limit is None and drop is not None,
                            }
        return found

    constrained = search(drop)
    if constrained and constrained["in_range"]:
        return constrained
    free = search(None) if drop is not None else None
    if free and free["in_range"]:
        free["relaxed_drop"] = True
        return free
    if constrained or free:
        return constrained or free
    tl = timeline(min(3, max_before), min(2, max_after), 1, bpm, 3)
    return {"before": min(3, max_before), "after": min(2, max_after), "pace": 1, "tail_beats": 3,
            "duration": round(tl["duration"], 3), "climax_t": round(tl["climax_beat"] * tl["beat"], 3),
            "in_range": False, "relaxed_drop": drop is not None}
