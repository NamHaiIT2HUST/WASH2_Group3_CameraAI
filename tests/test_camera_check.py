def test_camera_outages():
    from src.safesight.camera_check import outages

    ev = [(0.0, "ok", 0.04), (0.04, "ok", 0.04), (5.1, "lost", 5.0), (5.2, "lost", 0.0), (8.0, "lost", 1.2),
          (9.3, "ok", 1.0), (9.34, "ok", 0.04), (12.0, "lost", 2.0)]
    o = outages(ev)
    assert o[0] == {"detect_s": 5.06, "longest_read_s": 5.0, "recover_s": 9.26}
    assert o[1]["recover_s"] is None and len(o) == 2
