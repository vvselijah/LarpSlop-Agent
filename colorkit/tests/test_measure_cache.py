"""Regression tests for the per-clip ``signalstats`` cache (#1 efficiency win).

``color.py`` probes ``io_utils.ffprobe_signalstats`` ONCE for the whole clip and reuses the parsed
list across every shot, instead of letting ``representative_frame_time`` re-probe per shot. These
tests lock in the contract that makes that safe: when a ``frames`` list is supplied the function
must NOT probe, must select the same brightness-median frame, and must keep the existing fallbacks.
"""
from colorkit import measure


def _shot(start, end, index=0):
    return {"index": index, "start": start, "end": end}


def test_cached_frames_skip_the_probe(monkeypatch):
    """Supplying frames= must bypass ffprobe entirely and still pick the brightness-median frame."""
    import colorkit.io_utils as io_utils

    def _boom(*_a, **_k):  # must never run when frames= is provided
        raise AssertionError("ffprobe_signalstats must not run when frames= is supplied")

    monkeypatch.setattr(io_utils, "ffprobe_signalstats", _boom)

    frames = [
        {"pts_time": 0.0, "yavg": 30.0},
        {"pts_time": 1.0, "yavg": 90.0},   # brightest
        {"pts_time": 2.0, "yavg": 60.0},   # brightness-MEDIAN -> chosen
    ]
    t = measure.representative_frame_time(_shot(0.0, 2.0), "ignored.mp4", frames=frames)
    assert t == 2.0


def test_cached_path_equals_probe_path(monkeypatch):
    """The optimization is byte-identical: the same list, cached vs probed, selects the same pts."""
    import colorkit.io_utils as io_utils

    frames = [
        {"pts_time": 0.0, "yavg": 30.0},
        {"pts_time": 0.5, "yavg": 90.0},
        {"pts_time": 1.0, "yavg": 60.0},   # median -> pts 1.0
    ]
    monkeypatch.setattr(io_utils, "ffprobe_signalstats", lambda *_a, **_k: frames)

    shot = _shot(0.0, 1.0)
    probed = measure.representative_frame_time(shot, "x.mp4")                  # frames=None -> probes
    cached = measure.representative_frame_time(shot, "x.mp4", frames=frames)   # supplied list
    assert probed == cached == 1.0


def test_empty_cached_frames_fall_back_to_midpoint():
    """An empty supplied list degrades to the shot midpoint, same as an empty probe."""
    assert measure.representative_frame_time(_shot(2.0, 4.0), "x.mp4", frames=[]) == 3.0


def test_brightness_median_alias_forwards_frames(monkeypatch):
    """The brightness_median_time alias must forward the cached frames too."""
    import colorkit.io_utils as io_utils
    monkeypatch.setattr(io_utils, "ffprobe_signalstats",
                        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("should not probe")))
    frames = [{"pts_time": 0.0, "yavg": 10.0}, {"pts_time": 1.0, "yavg": 20.0}]
    assert measure.brightness_median_time(_shot(0.0, 1.0), "x.mp4", frames=frames) == 0.0
