import re
from typing import Optional
from urllib.parse import parse_qs, urlparse

import streamlit as st
from yt_dlp import YoutubeDL


def extract_video_id(value: Optional[str]) -> Optional[str]:
    """Return an 11-character YouTube video id from a URL or raw id."""
    if not value:
        return None

    parsed = urlparse(value)
    query_id = parse_qs(parsed.query).get("v")
    if query_id and is_video_id(query_id[0]):
        return query_id[0]

    path_match = re.search(r"(?:/shorts/|/embed/|/watch/)?([A-Za-z0-9_-]{11})", parsed.path)
    if path_match and is_video_id(path_match.group(1)):
        return path_match.group(1)

    if is_video_id(value):
        return value

    return None


def is_video_id(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", value))


def get_playlist_video_ids(playlist_url: str) -> list[str]:
    ydl_opts = {
        "extract_flat": "in_playlist",
        "ignoreerrors": True,
        "no_warnings": True,
        "quiet": True,
        "skip_download": True,
    }

    with YoutubeDL(ydl_opts) as ydl:
        playlist = ydl.extract_info(playlist_url, download=False)

    entries = playlist.get("entries") or []
    video_ids: list[str] = []

    for entry in entries:
        if not entry:
            continue

        video_id = (
            extract_video_id(entry.get("id"))
            or extract_video_id(entry.get("url"))
            or extract_video_id(entry.get("webpage_url"))
        )

        if video_id:
            video_ids.append(video_id)

    return video_ids


st.set_page_config(page_title="Playlist to Video IDs", layout="centered")

st.title("YouTube Playlist to Video IDs")
st.write("Paste a YouTube or YouTube Music playlist URL to get video IDs in the same order.")

playlist_url = st.text_input("Playlist URL")

if st.button("Get video IDs", type="primary"):
    if not playlist_url.strip():
        st.error("Please enter a playlist URL.")
    else:
        with st.spinner("Reading playlist..."):
            try:
                video_ids = get_playlist_video_ids(playlist_url.strip())
            except Exception as exc:
                st.error(f"Could not read this playlist: {exc}")
            else:
                if not video_ids:
                    st.warning("No video IDs were found. Check that the playlist is public.")
                else:
                    output = ",".join(video_ids)

                    st.success(f"Found {len(video_ids)} video IDs.")
                    st.text_area("Comma-separated video IDs", value=output, height=180)
                    st.download_button(
                        "Download as TXT",
                        data=output,
                        file_name="video_ids.txt",
                        mime="text/plain",
                    )
