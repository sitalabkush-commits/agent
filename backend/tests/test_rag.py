import pytest
import rag


def test_chunk_text_basic():
    text = "a " * 1000
    chunks = rag.chunk_text(text)
    assert len(chunks) > 1
    # Each chunk should be within size + overlap
    for c in chunks:
        assert len(c) <= rag._CHUNK_SIZE + 5


def test_chunk_text_empty():
    assert rag.chunk_text("") == []
    assert rag.chunk_text("   ") == []


def test_cosine_similarity():
    assert rag._cosine([1, 0, 0], [1, 0, 0]) == pytest.approx(1.0)
    assert rag._cosine([1, 0, 0], [0, 1, 0]) == pytest.approx(0.0)
    assert rag._cosine([], []) == 0.0


def test_search_is_scoped_to_user(ddb, monkeypatch):
    # Patch embed to a deterministic vector
    monkeypatch.setattr(rag, "embed", lambda text: [1.0, 0.0, 0.0])

    from common import db
    db.put_rag_chunk("u1", "doc1", 0, "hello from u1", [1.0, 0.0, 0.0], "u1.txt")
    db.put_rag_chunk("u2", "doc2", 0, "hello from u2", [1.0, 0.0, 0.0], "u2.txt")

    hits = rag.search("u1", "anything", top_k=5)
    assert len(hits) == 1
    assert hits[0]["doc_id"] == "doc1"
    assert hits[0]["source"] == "u1.txt"
