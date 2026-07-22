"""
yt_stream.py (Invidious版)
Invidious APIを使ってYouTubeのストリームリンクを取得する

使い方:
    python yt_stream.py <YouTube URL> [オプション]
"""

import os
import requests
import json
import argparse
import sys
import re
from dataclasses import dataclass, asdict
from typing import Optional


# 稼働中のInvidiousインスタンス（1つ目がダメなら順に試す）
# https://api.invidious.io/ で最新の稼働状況を確認できる
INVIDIOUS_INSTANCES = [
    "https://invidious.nerdvpn.de",
    "https://yewtu.be",
    "https://invidious.jing.rocks",
    "https://invidious.privacyredirect.com",
]


@dataclass
class StreamInfo:
    title: str
    url: str
    audio_url: Optional[str]
    format_id: str
    ext: str
    protocol: Optional[str]
    resolution: Optional[str]
    fps: Optional[float]
    vcodec: Optional[str]
    acodec: Optional[str]
    filesize: Optional[int]
    is_merged: bool


def _extract_video_id(url: str) -> str:
    """URLから動画IDを抜き出す。すでにIDだけの場合はそのまま返す"""
    patterns = [
        r"(?:v=)([\w-]{11})",
        r"youtu\.be/([\w-]{11})",
        r"shorts/([\w-]{11})",
        r"embed/([\w-]{11})",
    ]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    if re.fullmatch(r"[\w-]{11}", url):
        return url
    raise ValueError(f"動画IDを取得できませんでした: {url}")


def _fetch_video_data(video_id: str) -> dict:
    """稼働しているInvidiousインスタンスから動画情報を取得する"""
    last_error = None
    for base in INVIDIOUS_INSTANCES:
        try:
            res = requests.get(f"{base}/api/v1/videos/{video_id}", timeout=8)
            if res.status_code == 200:
                return res.json()
            last_error = f"{base} -> HTTP {res.status_code}"
        except requests.RequestException as e:
            last_error = f"{base} -> {e}"
    raise ValueError(f"どのInvidiousインスタンスからも取得できませんでした。最後のエラー: {last_error}")


def get_stream_links(url: str, quality: str = "best", audio_only: bool = False) -> StreamInfo:
    """
    映像+音声が結合されたフォーマット(formatStreams)を返す。
    Invidiousの formatStreams は itag 18/22 など、mp4の結合済みストリームのみ。
    """
    video_id = _extract_video_id(url)
    data = _fetch_video_data(video_id)

    streams = data.get("formatStreams", [])  # 結合済み(映像+音声)のみ
    if not streams:
        raise ValueError("結合ストリームが見つかりませんでした。")

    if audio_only:
        # adaptiveFormats から音声のみのものを探す
        audio_streams = [
            s for s in data.get("adaptiveFormats", [])
            if s.get("type", "").startswith("audio")
        ]
        if not audio_streams:
            raise ValueError("音声ストリームが見つかりませんでした。")
        chosen = audio_streams[0]
    elif quality == "best":
        chosen = streams[-1]  # formatStreamsは低画質→高画質の順のことが多い
    elif quality == "worst":
        chosen = streams[0]
    else:
        # 指定解像度に一番近いものを探す
        target = int(quality)
        chosen = min(
            streams,
            key=lambda s: abs(int(s.get("resolution", "0p").rstrip("p") or 0) - target)
        )

    return StreamInfo(
        title=data.get("title", "Unknown"),
        url=chosen["url"],
        audio_url=None,  # formatStreamsは結合済みなので分離音声は無し
        format_id=str(chosen.get("itag", "")),
        ext=chosen.get("container", "mp4"),
        protocol="https",
        resolution=chosen.get("resolution"),
        fps=chosen.get("fps"),
        vcodec=chosen.get("encoding"),
        acodec="aac" if not audio_only else chosen.get("encoding"),
        filesize=chosen.get("clen") and int(chosen["clen"]),
        is_merged=not audio_only,
    )


def list_formats(url: str) -> list[dict]:
    video_id = _extract_video_id(url)
    data = _fetch_video_data(video_id)

    formats = []
    for s in data.get("formatStreams", []) + data.get("adaptiveFormats", []):
        formats.append({
            "format_id": s.get("itag"),
            "ext": s.get("container"),
            "protocol": "https",
            "resolution": s.get("resolution", "audio only"),
            "fps": s.get("fps"),
            "vcodec": s.get("encoding"),
            "acodec": s.get("type", ""),
            "filesize": s.get("clen") and int(s["clen"]),
            "url": s.get("url"),
        })
    return formats


# ─── CLI ───────────────────────────────────────────────────────────────────────

def _fmt_size(n):
    if not n:
        return "不明"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def main():
    parser = argparse.ArgumentParser(description="YouTube ストリームリンク取得ツール (Invidious版)")
    parser.add_argument("url", help="YouTube動画のURL")
    parser.add_argument("--quality", default="best")
    parser.add_argument("--audio-only", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        if args.list:
            formats = list_formats(args.url)
            print(json.dumps(formats, ensure_ascii=False, indent=2) if args.json else formats)
            return

        info = get_stream_links(args.url, quality=args.quality, audio_only=args.audio_only)
        if args.json:
            print(json.dumps(asdict(info), ensure_ascii=False, indent=2))
        else:
            print(f"\n🎬 {info.title}")
            print(f"   format_id: {info.format_id} ({info.ext})")
            print(f"   resolution: {info.resolution}")
            print(f"\n📺 URL:\n  {info.url}\n")

    except ValueError as e:
        print(f"エラー: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()