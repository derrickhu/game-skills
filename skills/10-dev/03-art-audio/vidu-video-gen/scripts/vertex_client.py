"""Keep legacy Veo/TTS CLI flags while sharing vertex-media's proxy and client."""
from pathlib import Path
import sys


def connect(model, location):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vertex-media" / "scripts"))
    import generate as vertex

    cfg = vertex.load_config()
    if location:
        cfg["location"] = location
    session = vertex.session_for(cfg["proxy"])
    token = vertex.access_token(session, cfg["credentials_file"])

    def post(method, body, timeout):
        url = vertex.publisher_url(cfg, model, method)
        return vertex.post_json(session, url, token, body, timeout)

    return post
