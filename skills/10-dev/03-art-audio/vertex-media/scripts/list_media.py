#!/usr/bin/env python3
"""List current Vertex image, music, video, and speech models.

Compares the live Model Garden catalog with the IDs named in SKILL.md.
A row marked NEW is not in that pinned list.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate as g

# Keep in step with the tables in SKILL.md.
KNOWN = {
    "image": {
        "gemini-2.5-flash-image",
        "gemini-nano-banana-2.1",
        "gemini-3-pro-image",
        "gemini-3.1-flash-image",
        "gemini-3.1-flash-lite-image",
        "virtual-try-on-001",
    },
    "music": {
        "lyria-002",
        "lyria-3-clip-preview",
        "lyria-3-pro-preview",
    },
    "video": {
        "veo-3.1-generate-001",
        "veo-3.1-fast-generate-001",
        "veo-3.1-lite-generate-001",
        "gemini-omni-1.2-flash",
    },
    "speech": {
        "gemini-3.1-flash-tts-preview",
        "gemini-2.5-flash-tts",
    },
}
STAGE = {
    "GA": "正式",
    "PUBLIC_PREVIEW": "预览",
    "EXPERIMENTAL": "实验",
    "PRIVATE_PREVIEW": "内测",
}


def kind_of(model_id):
    if model_id.startswith("lyria"):
        return "music"
    if model_id.startswith("veo-") or model_id.startswith("gemini-omni"):
        return "video"
    if "tts" in model_id:
        return "speech"
    if model_id == "virtual-try-on-001":
        return "image"
    if model_id.startswith("gemini-") and ("-image" in model_id or "banana" in model_id):
        return "image"
    return None


def list_google_models(session, token):
    url = "https://us-central1-aiplatform.googleapis.com/v1beta1/publishers/google/models"
    out = []
    page = None
    while True:
        params = {"pageSize": 100}
        if page:
            params["pageToken"] = page
        response = session.get(url, headers={"Authorization": "Bearer " + token}, params=params, timeout=60)
        response.raise_for_status()
        data = response.json()
        out.extend(data.get("publisherModels") or [])
        page = data.get("nextPageToken")
        if not page:
            return out


def main():
    ap = argparse.ArgumentParser(description="List Vertex media models and flag new ones")
    ap.add_argument("kind", nargs="?", default="all", choices=["all", "image", "music", "video", "speech"])
    args = ap.parse_args()
    cfg = g.load_config()
    session = g.session_for(cfg["proxy"])
    token = g.access_token(session, cfg["credentials_file"])
    rows = []
    for model in list_google_models(session, token):
        model_id = model.get("name", "").split("/")[-1]
        kind = kind_of(model_id)
        if not kind:
            continue
        if args.kind != "all" and kind != args.kind:
            continue
        stage = STAGE.get(model.get("launchStage"), model.get("launchStage") or "未标")
        mark = "" if model_id in KNOWN.get(kind, ()) else "  NEW"
        rows.append((kind, stage, model_id, mark))
    rows.sort()
    if not rows:
        raise SystemExit("no media models returned")
    for kind, stage, model_id, mark in rows:
        print("{:7} {:4} {}{}".format(kind, stage, model_id, mark))


if __name__ == "__main__":
    main()
