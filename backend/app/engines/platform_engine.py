from app.engines.url_engine import validate_and_classify
def identify_platform(url: str) -> dict:
    result = validate_and_classify(url)
    return {k: result[k] for k in ("platform", "content_type", "supported")}
