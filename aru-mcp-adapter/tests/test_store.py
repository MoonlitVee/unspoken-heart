from aru_affect_mcp.server import _event
from aru_affect_mcp.store import PersistentAffectStore

def test_store_persists_and_increments_revision(tmp_path):
    store=PersistentAffectStore(tmp_path/"affect.sqlite3")
    first=store.get("conversation-1",now_ms=1000)
    assert first["revision"]==0
    assert first["snapshot"]["affect"]["mood"]=="calm"
    second=store.apply("conversation-1",{"e":"warm","f":"closeness","w":"想继续陪她聊"},now_ms=2000)
    assert second["revision"]==1
    assert second["snapshot"]["affect"]["mood"]=="warm"
    third=store.get("conversation-1",now_ms=3000)
    assert third["revision"]==1
    assert third["snapshot"]["affect"]["want"]=="想继续陪她聊"

def test_resolve_clears_open_loop(tmp_path):
    store=PersistentAffectStore(tmp_path/"affect.sqlite3")
    store.apply("c",{"e":"hurt","o":"那句话还没有说清"},now_ms=1000)
    result=store.apply("c",{"e":"resolved","o":"-"},now_ms=2000)
    assert result["snapshot"]["affect"]["mood"]=="warm"
    assert result["snapshot"]["affect"]["openLoop"] is None

def test_event_builder_keeps_only_changes():
    assert _event("jealous",None,None,None,None)=={"e":"jealous"}
    assert _event(None,None,None,None,None) is None
