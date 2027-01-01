import pytest
import memory


def test_remember_and_list(ddb):
    r = memory.remember("u1", "Rahim's rent is due every Monday")
    assert r["memory_id"]
    items = memory.list_all("u1")
    assert len(items) == 1
    assert "Rahim" in items[0]["text"]


def test_forget(ddb):
    r = memory.remember("u1", "test memory")
    memory.forget("u1", r["memory_id"])
    assert memory.list_all("u1") == []


def test_recall_block(ddb):
    memory.remember("u1", "Rahim's rent is due every Monday")
    block = memory.recall_block("u1")
    assert "Rahim" in block


def test_empty_text_rejected(ddb):
    with pytest.raises(ValueError):
        memory.remember("u1", "   ")


def test_memory_is_per_user(ddb):
    memory.remember("u1", "user one fact")
    memory.remember("u2", "user two fact")
    assert len(memory.list_all("u1")) == 1
    assert len(memory.list_all("u2")) == 1
    assert "user one" in memory.list_all("u1")[0]["text"]
