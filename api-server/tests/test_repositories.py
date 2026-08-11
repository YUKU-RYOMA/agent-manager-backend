from app.core.repositories import MemoryRepository


def test_memory_repository_supports_crud_collection_operations():
    repo = MemoryRepository()
    item = {"id": "task-1", "title": "Repository task"}

    assert repo.create("tasks", item) is item
    assert repo.get("tasks", "task-1") == item
    assert list(repo.list("tasks")) == [item]
