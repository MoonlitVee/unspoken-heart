from affect_desire_engine import (
    AffectStore, InlineAffect, LABELS, VALID_MOODS,
    background, initial, parse, protocol, tick, transition, wrap,
)


def test_twenty_moods_are_complete():
    assert len(VALID_MOODS) == 20
    assert VALID_MOODS == set(LABELS)
    for mood in VALID_MOODS:
        assert parse(f"⟦AD:e={mood}⟧") == {"e": mood}
        state = transition(initial(0), {"e": mood}, 0)
        snapshot = wrap(state)
        assert snapshot["mood_tag"] == LABELS[mood]
        assert "情绪说话方式：" in background(
            {**snapshot, "affect": {**state, "moodIntensity": 80, "turnsSinceLastEvent": 0}},
            0,
        )


def test_streaming_parser_hides_only_valid_trailing_tag():
    parser = InlineAffect()
    output = parser.feed("正文⟦AD:e=warm;", final=False)
    output += parser.feed("w=想继续聊⟧", final=True)
    assert output == "正文"
    assert parser.event == {"e": "warm", "w": "想继续聊"}
    bad = InlineAffect()
    assert bad.feed("正文⟦AD:e=unknown⟧", final=True) == "正文⟦AD:e=unknown⟧"
    assert bad.event is None


def test_calm_settles_instead_of_activating():
    state = initial(0)
    state.update(mood="irritated", moodIntensity=82.0, restraint=20.0)
    settled = transition(state, {"e": "calm"}, 0)
    assert settled["mood"] == "calm"
    assert settled["moodIntensity"] == 74.0
    assert settled["restraint"] == 30.0


def test_round_relaxation_and_focus_reset():
    state = initial(0)
    state.update(moodIntensity=75.0, desire=95.9, restraint=1.7, desireFocus="closeness")
    for _ in range(8):
        state = transition(state, {}, 0, interaction=True)
    assert state["desire"] < 45
    assert state["restraint"] > 1.7
    assert state["desireFocus"] == "none"


def test_autonomous_wake_does_not_count_as_user_turn():
    state = initial(0)
    state.update(moodIntensity=75.0, desire=90.0, restraint=5.0)
    before = dict(state)
    after = transition(state, {}, 0, interaction=False)
    for key in ("moodIntensity", "desire", "restraint", "turnsSinceLastEvent"):
        assert after[key] == before[key]


def test_time_decay_is_partition_invariant():
    state = initial(0)
    state = transition(state, {"f": "intimacy", "a": "1"}, 0)
    once = tick(state, 72 * 3_600_000)
    split = state
    for hour in range(1, 73):
        split = tick(split, hour * 3_600_000)
    for key in ("moodIntensity", "desire", "restraint"):
        assert once[key] == split[key]


def test_negative_tension_rules():
    base = initial(0)
    base.update(moodIntensity=80.0, desire=90.0, restraint=5.0,
                desireFocus="intimacy", turnsSinceLastEvent=0)
    hurt = background(wrap({**base, "mood": "hurt"}), 0)
    jealous = background(wrap({**base, "mood": "jealous"}), 0)
    assert "主动拉近距离" not in hurt
    assert "主动拉近距离" in jealous


def test_protocol_explicit_language_is_opt_in():
    assert "允许直白表达" not in protocol()
    assert "允许直白表达" in protocol(explicit_desire_language=True)


def test_sqlite_adapter_round_trip(tmp_path):
    path = tmp_path / "affect.sqlite3"
    with AffectStore(path) as store:
        saved = store.apply("demo", {"e": "yearning", "f": "closeness"}, now_ms=0)
        assert saved["affect"]["mood"] == "yearning"
        assert store.get("demo")["affect"]["desireFocus"] == "closeness"
        assert store.db.execute("SELECT count(*) FROM affect_events").fetchone()[0] == 1

