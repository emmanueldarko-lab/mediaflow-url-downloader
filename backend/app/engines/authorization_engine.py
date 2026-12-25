def authorize_uploaded_media(*, user_id: str, operation: str, source_type: str, user_has_rights: bool) -> dict:
    if source_type != "user_upload":
        return {"authorized": False, "reason": "Only user-uploaded media is enabled in this release."}
    if not user_has_rights:
        return {"authorized": False, "reason": "The user must have the necessary rights to process this media."}
    if operation not in {"convert", "extract_audio"}:
        return {"authorized": False, "reason": "Requested operation is not supported."}
    return {"authorized": True, "reason": "User-uploaded media accepted for processing; user remains responsible for rights."}
