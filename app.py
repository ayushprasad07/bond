"""Streamlit interface. Run: streamlit run app.py"""
import tempfile, uuid
from pathlib import Path
import streamlit as st
from ascii_engine import CHARSETS
import config
from publisher import publish, publish_netlify, publish_vercel
from video_processor import convert_video, find_song, probe

st.set_page_config(page_title="ASCII video generator", page_icon="▓", layout="wide")
st.title("ASCII video generator")

with st.sidebar:
    cols = st.slider("ASCII resolution (characters across)", 60, 320, 160, 10)
    word = st.text_input("Word to build the video from", config.WORD)
    erase_date = st.checkbox("Remove date stamp", True)
    song = find_song()
    st.caption(f"Song: {song.name}" if song else "No song in songs/, so the original audio is kept.")
    charset = st.selectbox("Character set (used when the word is empty)", list(CHARSETS))
    custom = st.text_input("Custom characters (used when the word is empty)")
    width = st.select_slider("Output width (approx. pixels)", [720, 1080, 1440, 1920], 1080)
    brightness = st.slider("Brightness", -100, 100, 0)
    contrast = st.slider("Contrast", 0.5, 2.5, 1.2, 0.1)
    gamma = st.slider("Density (higher is sparser)", 0.4, 2.5, 1.0, 0.1)
    stability = st.slider("Flicker reduction", 0, 20, 6)
    fps_choice = st.selectbox("Output FPS", ["Original", 12, 15, 24, 30, 60])

upload = st.file_uploader("Reference video", type=["mp4", "mov", "avi", "mkv", "webm", "m4v"])
if not upload:
    st.info("Upload a video to begin.")
    st.stop()

if st.session_state.get("file_id") != upload.file_id:
    folder = tempfile.TemporaryDirectory()  # removed when the session drops it
    src = Path(folder.name) / f"input{Path(upload.name).suffix.lower()}"
    src.write_bytes(upload.getbuffer())
    st.session_state.update(file_id=upload.file_id, folder=folder, src=str(src), result=None)

src = st.session_state.src
left, right = st.columns(2)
left.subheader("Original")
left.video(src)

if st.button("Generate ASCII video", type="primary"):
    bar = st.progress(0.0, "Converting frames")
    try:
        probe(src)
        out = Path(__file__).parent / "output" / f"ascii_{uuid.uuid4().hex[:8]}.mp4"
        st.session_state.result = convert_video(
            src, out, cols, charset, custom, width, brightness, contrast, gamma, stability,
            None if fps_choice == "Original" else fps_choice,
            progress=lambda p: bar.progress(p, f"Converting frames: {p:.0%}"),
            word=word, erase_date=erase_date)
    except Exception as e:
        st.session_state.result = None
        st.error(f"Conversion failed. {e}")

if result := st.session_state.get("result"):
    right.subheader("ASCII result")
    right.video(result["path"])
    right.caption(f"{result['width']}×{result['height']}, {result['cols']}×{result['rows']} characters, {result['fps']:.2f} fps")
    with open(result["path"], "rb") as f:
        right.download_button("Download MP4", f, "ascii_video.mp4", "video/mp4")
    if right.button("Publish to website"):
        try:
            with st.spinner("Uploading"):
                if config.HOST == "vercel":
                    url = publish_vercel(result["path"], st.secrets["VERCEL_TOKEN"])
                else:
                    netlify = config.HOST == "netlify"
                    token = st.secrets["NETLIFY_TOKEN" if netlify else "GITHUB_TOKEN"]
                    send, target = (publish_netlify, config.NETLIFY_SITE_ID) if netlify else (publish, config.GITHUB_REPO)
                    url = send(result["path"], target, token)
            right.success(f"Uploaded. The site updates in a few minutes: {url}")
        except (FileNotFoundError, KeyError):
            right.error("Add your token to .streamlit/secrets.toml first.")
        except Exception as e:
            right.error(f"Publishing failed. {e}")
