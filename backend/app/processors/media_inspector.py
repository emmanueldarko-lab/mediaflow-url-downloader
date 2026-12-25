import subprocess
def inspect_media(path: str) -> dict:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size,format_name", "-of", "json", path], capture_output=True, text=True, timeout=30)
    if result.returncode: raise ValueError("Unable to inspect media.")
    import json
    return json.loads(result.stdout)
