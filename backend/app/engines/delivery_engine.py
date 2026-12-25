def validate_delivery(*, is_owner: bool, completed: bool, exists: bool) -> dict:
    if not is_owner: return {"allowed": False, "reason": "File not found."}
    if not completed: return {"allowed": False, "reason": "The processed file is not ready."}
    if not exists: return {"allowed": False, "reason": "The processed file is unavailable."}
    return {"allowed": True, "reason": "Owner and file state verified."}
