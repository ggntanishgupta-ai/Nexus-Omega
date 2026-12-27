import sqlite3

from app.memory_store import delete_memory, list_memories, save_memory


def make_db(path):
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE memories(id TEXT PRIMARY KEY, project_id TEXT, "
            "kind TEXT, content TEXT, created_at TEXT)"
        )


def test_memory_round_trip_is_project_scoped(tmp_path):
    db = tmp_path / "memory.db"
    make_db(db)
    saved = save_memory("project-a", "note", "Remember this", db)
    assert saved["content"] == "Remember this"
    assert len(list_memories("project-a", db)) == 1
    assert list_memories("project-b", db) == []


def test_memory_limit_is_bounded(tmp_path):
    db = tmp_path / "memory.db"
    make_db(db)
    for index in range(4):
        save_memory("project-a", "note", str(index), db)
    assert len(list_memories("project-a", db, 2)) == 2
    assert len(list_memories("project-a", db, 0)) == 1


def test_delete_memory_cannot_cross_projects(tmp_path):
    db = tmp_path / "memory.db"
    make_db(db)
    saved = save_memory("project-a", "note", "Private project note", db)
    assert not delete_memory(saved["id"], "project-b", db)
    assert delete_memory(saved["id"], "project-a", db)
    assert list_memories("project-a", db) == []
