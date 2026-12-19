from collections import defaultdict

# In-memory per-user navigation stack; cleared when the process restarts.
_user_paths: dict[int, list[dict]] = defaultdict(list)

def push_path(user_id: int, node: dict) -> None:
    _user_paths[user_id].append(node)

def replace_path(user_id: int, node: dict) -> None:
    if _user_paths[user_id]:
        _user_paths[user_id][-1] = node
    else:
        _user_paths[user_id].append(node)

def pop_path(user_id: int) -> dict | None:
    if _user_paths[user_id]:
        _user_paths[user_id].pop()
    return _user_paths[user_id][-1] if _user_paths[user_id] else None

def current_path(user_id: int) -> dict | None:
    return _user_paths[user_id][-1] if _user_paths[user_id] else None

def clear_path(user_id: int) -> None:
    _user_paths.pop(user_id, None)
