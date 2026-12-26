"""Streams video through the ASCII pipeline and encodes MP4 with FFmpeg."""
import os, shutil, subprocess, tempfile
from pathlib import Path
import config
import cv2
import numpy as np
from ascii_engine import AsciiEngine, CHARSETS
from renderer import GlyphRenderer

class VideoError(Exception):
    pass

def find_ffmpeg():
    if exe := shutil.which("ffmpeg"):
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def probe(path):
    cap = cv2.VideoCapture(str(path))
    ok, frame = cap.read()
    fps, count = cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    if not ok:
        raise VideoError("Could not read this video. It may be corrupted or unsupported.")
    h, w = frame.shape[:2]
    return {"width": w, "height": h, "fps": fps if 0 < fps < 240 else 30.0, "frames": int(max(count, 0))}

AUDIO_TYPES = {".mp3", ".m4a", ".wav", ".aac", ".ogg", ".flac"}

def find_song():
    folder = Path(__file__).parent / config.SONG_FOLDER
    songs = sorted(p for p in folder.glob("*") if p.suffix.lower() in AUDIO_TYPES)
    return songs[0] if songs else None

def remove_date(frame):
    """Erase orange stamp pixels inside DATE_BOX and fill them from their surroundings."""
    h, w = frame.shape[:2]
    x, y, bw, bh = config.DATE_BOX
    area = (slice(int(y * h), int((y + bh) * h)), slice(int(x * w), int((x + bw) * w)))
    hsv = cv2.cvtColor(frame[area], cv2.COLOR_BGR2HSV)
    mask = np.zeros((h, w), np.uint8)
    mask[area] = cv2.inRange(hsv, (10, 120, 120), (35, 255, 255))
    mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
    return cv2.inpaint(frame, mask, 5, cv2.INPAINT_TELEA)

def timed_frames(path, fps):
    """Yield (start_seconds, frame), one at a time."""
    cap = cv2.VideoCapture(str(path))
    last, i, first = -1.0, 0, None
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
            first = t if first is None else first
            t -= first
            if t <= last:  # missing or broken timestamp
                t = last + 1 / fps
            yield t, frame
            last, i = t, i + 1
    finally:
        cap.release()

def convert_video(src, dst, cols=160, charset="Classic", custom_chars="", width=1080,
                  brightness=0, contrast=1.0, gamma=1.0, stability=6, fps=None,
                  crf=18, progress=None, word="", erase_date=True):
    info = probe(src)
    out_fps = float(fps or info["fps"])
    renderer = GlyphRenderer(word or custom_chars or CHARSETS[charset], max(3, round(width / cols)), bool(word))
    rows = max(1, round(cols * info["height"] / info["width"] * renderer.cw / renderer.ch))
    engine = AsciiEngine(len(renderer.atlas), cols, rows, brightness, contrast, gamma, stability)
    engine.word_length = len(word)
    w, h = cols * renderer.cw, rows * renderer.ch
    W, H = w + w % 2, h + h % 2  # H.264 needs even dimensions
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        part, log = os.path.join(tmp, "out.mp4"), os.path.join(tmp, "ffmpeg.log")
        cmd = [find_ffmpeg(), "-y", "-v", "error",
               "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(out_fps), "-i", "-",
               "-i", str(src), "-map", "0:v", "-map", "1:a:0?",
               "-c:v", "libx264", "-preset", "medium", "-tune", "animation", "-crf", str(crf),
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", part]
        with open(log, "w") as err:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err)
            written = 0

            def emit(image, until):
                nonlocal written
                while written / out_fps < until - 1e-4:
                    proc.stdin.write(image)
                    written += 1

            try:
                current, last_t, step, n = None, 0.0, 1 / info["fps"], 0
                for t, frame in timed_frames(src, info["fps"]):
                    if current is not None:
                        emit(current, t)
                        step = t - last_t
                    canvas = np.zeros((H, W), np.uint8)
                    canvas[:h, :w] = renderer.render(engine.convert(remove_date(frame) if erase_date else frame))
                    current, last_t, n = canvas.tobytes(), t, n + 1
                    if progress and info["frames"]:
                        progress(min(n / info["frames"], 0.99))
                emit(current, last_t + step)
                proc.stdin.close()
                code = proc.wait()
            except BrokenPipeError:
                code = proc.wait() or 1
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
        if code:
            raise VideoError("FFmpeg failed: " + Path(log).read_text()[-800:])
        if song := find_song():
            mixed = os.path.join(tmp, "song.mp4")
            done = subprocess.run(
                [find_ffmpeg(), "-y", "-v", "error", "-i", part, "-stream_loop", "-1", "-i", str(song),
                 "-map", "0:v", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                 "-t", str(written / out_fps), "-movflags", "+faststart", mixed],
                capture_output=True, text=True)
            if done.returncode:
                raise VideoError("Could not add the song: " + done.stderr[-500:])
            part = mixed
        shutil.move(part, dst)
    if progress:
        progress(1.0)
    return {"path": str(dst), "width": W, "height": H, "cols": cols, "rows": rows,
            "fps": out_fps, "frames": written}
