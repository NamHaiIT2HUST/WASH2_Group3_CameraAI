from src.safesight.rules import (
    AlarmDebouncer,
    Detection,
    Violation,
    Zone,
    assign_ppe,
    check_frame,
    group_by_person,
    foot_point,
    overlap_ratio,
    point_in_polygon,
)

SQUARE = ((0, 0), (100, 0), (100, 100), (0, 100))
PRESS = Zone("press", SQUARE, required_ppe=frozenset({"helmet", "vest"}), no_entry_when_running=True)
WORKER = Detection("Person", 0.9, (40, 20, 60, 90), track_id=1)  # chân tại (50, 90): trong vùng
HELMET = Detection("helmet", 0.8, (44, 20, 56, 28))
VEST = Detection("vest", 0.8, (42, 40, 58, 65))


def test_point_in_polygon():
    assert point_in_polygon((50, 50), SQUARE)
    assert not point_in_polygon((150, 50), SQUARE)
    triangle = ((0, 0), (10, 0), (0, 10))
    assert point_in_polygon((2, 2), triangle) and not point_in_polygon((8, 8), triangle)


def test_foot_point_and_overlap():
    assert foot_point((40, 20, 60, 90)) == (50, 90)
    assert overlap_ratio((0, 0, 10, 10), (0, 0, 20, 20)) == 1.0
    assert overlap_ratio((0, 0, 10, 10), (5, 0, 20, 20)) == 0.5
    assert overlap_ratio((0, 0, 0, 0), (0, 0, 1, 1)) == 0.0


def test_ppe_must_be_on_correct_body_part():
    assert assign_ppe(WORKER, [HELMET, VEST]) == {"helmet", "vest"}
    helmet_in_hand = Detection("helmet", 0.8, (44, 70, 56, 78))  # mũ cầm ở tay, không đội
    assert assign_ppe(WORKER, [helmet_in_hand]) == set()


def test_compliant_worker_has_no_violation():
    assert check_frame([WORKER, HELMET, VEST], [PRESS], {"press": False}) == []


def test_missing_helmet_and_intrusion():
    got = check_frame([WORKER, VEST], [PRESS], {"press": True})
    assert Violation(1, "missing:helmet", "press") in got
    assert Violation(1, "intrusion", "press") in got
    assert Violation(1, "missing:vest", "press") not in got


def test_explicit_no_class_overrides_worn():
    no_helmet = Detection("no_helmet", 0.9, (44, 20, 56, 28))
    got = check_frame([WORKER, HELMET, VEST, no_helmet], [PRESS])
    assert got == [Violation(1, "missing:helmet", "press")]


def test_person_outside_zone_is_ignored_and_low_conf_filtered():
    outside = Detection("person", 0.9, (140, 20, 160, 90), track_id=2)
    assert check_frame([outside], [PRESS], {"press": True}) == []
    weak = Detection("person", 0.2, (40, 20, 60, 90), track_id=3)
    assert check_frame([weak], [PRESS], {"press": True}) == []


def test_debouncer_alerts_once_per_episode():
    v = Violation(1, "missing:helmet", "press")
    deb = AlarmDebouncer(n=3, m=5, release=4)
    assert deb.update([v]) == []
    assert deb.update([]) == []  # một khung nhiễu không làm mất chuỗi
    assert deb.update([v]) == []
    assert deb.update([v]) == [v]  # đủ 3/5 khung → bắt đầu đợt, báo một lần
    assert deb.active == [v]
    assert all(deb.update([v]) == [] for _ in range(20))  # vi phạm kéo dài: không báo lặp
    assert deb.update([]) == [] and deb.update([]) == [] and deb.update([v]) == []  # che khuất ngắn: vẫn cùng đợt
    assert deb.active == [v]


def test_debouncer_new_episode_after_release():
    v = Violation(1, "missing:helmet", "press")
    deb = AlarmDebouncer(n=2, m=3, release=3)
    deb.update([v]); assert deb.update([v]) == [v]
    for _ in range(3):
        deb.update([])  # vắng 3 khung → đợt kết thúc
    assert deb.active == []
    deb.update([v])
    assert deb.update([v]) == [v]  # vi phạm quay lại → đợt mới, báo lại


def test_debouncer_repeat_after():
    v = Violation(1, "intrusion", "press")
    deb = AlarmDebouncer(n=1, m=1, release=10, repeat_after=5)
    alerts = [deb.update([v]) for _ in range(11)]
    assert [i for i, a in enumerate(alerts) if a] == [0, 5, 10]


def test_debouncer_ignores_single_frame_flicker():
    v = Violation(2, "intrusion", "press")
    deb = AlarmDebouncer(n=3, m=5)
    outputs = [deb.update([v] if i % 3 == 0 else []) for i in range(9)]
    assert all(o == [] for o in outputs) and deb.active == []


def test_group_by_person():
    vs = [Violation(1, "missing:vest", "a"), Violation(2, "intrusion", "a"), Violation(1, "missing:helmet", "a")]
    assert group_by_person(vs) == [(1, "a", ["missing:helmet", "missing:vest"]), (2, "a", ["intrusion"])]


def test_head_cut_off_by_frame_skips_head_ppe_only():
    cut = Detection("person", 0.9, (40, 0, 60, 90), track_id=5)  # đầu nằm ngoài mép trên khung
    got = check_frame([cut], [PRESS], {"press": True})
    assert Violation(5, "missing:helmet", "press") not in got
    assert Violation(5, "missing:vest", "press") in got and Violation(5, "intrusion", "press") in got


def test_far_person_skips_ppe_but_not_intrusion():
    from src.safesight.rules import Detection, Zone, check_frame

    zone = Zone("z", ((0, 0), (1000, 0), (1000, 1000), (0, 1000)), frozenset({"helmet"}), True)
    far = Detection("person", 0.9, (100, 100, 120, 160), track_id=1)  # cao 60 px
    kinds = lambda **kw: sorted(v.kind for v in check_frame([far], [zone], {"z": True}, **kw))
    assert kinds() == ["intrusion", "missing:helmet"]
    assert kinds(min_person_height=80) == ["intrusion"]
