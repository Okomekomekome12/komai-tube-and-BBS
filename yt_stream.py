import requests
from dataclasses import dataclass
from typing import Optional

INVIDIOUS_SERVERS = [
    "https://yewtu.be",
    "https://invidious.nerdvpn.de",
    "https://invidious.jing.rocks",
    "https://invidious.privacydev.net",
    "https://iv.ggtyler.dev",
    "https://invidious.tiekoetter.com",
    "https://invidious.protokolla.fi",
    "https://invidious.private.coffee",
]

PIPED_SERVERS = [
    "https://pipedapi.kavin.rocks",
    "https://api-piped.mha.fi",
    "https://pipedapi.adminforge.de",
    "https://api.piped.projectsegfau.lt",
]


@dataclass
class StreamInfo:
    title: str
    url: str
    format_id: str
    ext: str
    resolution: Optional[str]
    has_audio: bool


def _try_invidious(video_id: str) -> Optional[StreamInfo]:
    for server in INVIDIOUS_SERVERS:
        try:
            res = requests.get(f"{server}/api/v1/videos/{video_id}", timeout=6)
            if res.status_code != 200:
                continue
            data = res.json()
            streams = data.get("formatStreams", [])
            if not streams:
                continue
            best = streams[-1]
            return StreamInfo(
                title=data.get("title", "Unknown"),
                url=best["url"],
                format_id=str(best.get("itag", "")),
                ext=best.get("container", "mp4"),
                resolution=best.get("resolution"),
                has_audio=True,
            )
        except requests.RequestException:
            continue
    return None


def _try_piped(video_id: str) -> Optional[StreamInfo]:
    for server in PIPED_SERVERS:
        try:
            res = requests.get(f"{server}/streams/{video_id}", timeout=6)
            if res.status_code != 200:
                continue
            data = res.json()
            streams = data.get("videoStreams", [])
            # 音声付き(videoOnly=False)を優先
            merged = [s for s in streams if not s.get("videoOnly", True)]
            chosen = merged[0] if merged else (streams[0] if streams else None)
            if not chosen:
                continue
            return StreamInfo(
                title=data.get("title", "Unknown"),
                url=chosen["url"],
                format_id=chosen.get("format", ""),
                ext="mp4",
                resolution=chosen.get("quality"),
                has_audio=not chosen.get("videoOnly", True),
            )
        except requests.RequestException:
            continue
    return None


def get_stream_links(url: str, **kwargs) -> StreamInfo:
    video_id = url.split("v=")[-1].split("&")[0] if "v=" in url else url

    info = _try_invidious(video_id)
    if info:
        return info

    info = _try_piped(video_id)
    if info:
        return info

    raise ValueError("Invidious・Pipedのどちらからも取得できませんでした。")