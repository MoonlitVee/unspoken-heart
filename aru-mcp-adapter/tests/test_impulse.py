from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from aru_affect_mcp.impulse import evaluate, plan

def snapshot(mood="yearning", intensity=72, focus="closeness"):
    return {"affect": {"mood": mood, "moodIntensity": intensity, "desireFocus": focus}}

def test_plan_is_deterministic_and_one_shot():
    now=datetime(2030,1,1,2,0,tzinfo=timezone.utc)
    first=plan(snapshot(),"c",4,now=now)
    second=plan(snapshot(),"c",4,now=now)
    assert first==second
    assert first["eligible"] is True
    assert first["expectedRevision"]==4

def test_negative_or_calm_state_does_not_schedule():
    assert plan(snapshot("hurt",90),"c",1)["eligible"] is False
    assert plan(snapshot("calm",40),"c",1)["eligible"] is False

def test_quiet_hours_shift_to_morning():
    now=datetime(2030,1,1,15,30,tzinfo=timezone.utc)
    result=plan(snapshot("obsessed",80),"c",2,now=now)
    local=datetime.fromisoformat(result["at"]).astimezone(ZoneInfo("Asia/Shanghai"))
    assert local.hour==8
    assert 20 <= local.minute <= 50

def test_wake_is_suppressed_when_state_revision_changed():
    now=datetime(2030,1,1,3,0,tzinfo=timezone.utc)
    result=evaluate(snapshot(),5,4,"2030-01-01T03:00:00+00:00",now=now)
    assert result=={"eligible":False,"reason":"state_changed","revision":5}

def test_wake_is_approved_inside_window():
    now=datetime(2030,1,1,3,0,tzinfo=timezone.utc)
    result=evaluate(snapshot(),4,4,"2030-01-01T03:00:00+00:00",now=now)
    assert result["eligible"] is True
