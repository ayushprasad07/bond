"""Uploads the finished video and web page to a GitHub Pages repository."""
import shutil, subprocess
import base64, io, json, urllib.error, urllib.request, zipfile
from pathlib import Path

def _call(url, token, data=None):
    request = urllib.request.Request(
        url, data=json.dumps(data).encode() if data else None,
        method="PUT" if data else "GET",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.object+json"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)

def _upload(repo, token, name, content):
    url = f"https://api.github.com/repos/{repo}/contents/{name}"
    body = {"message": f"Update {name}", "content": base64.b64encode(content).decode()}
    try:
        body["sha"] = _call(url, token)["sha"]  # needed to replace an existing file
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    _call(url, token, body)

def publish(video_path, repo, token):
    _upload(repo, token, "index.html", (Path(__file__).parent / "site" / "index.html").read_bytes())
    _upload(repo, token, "video.mp4", Path(video_path).read_bytes())
    user, name = repo.split("/")
    return f"https://{user}.github.io/{name}/"

def publish_netlify(video_path, site_id, token):
    """Deploy the page and video to Netlify as one zip."""
    if not site_id:
        raise ValueError("Set NETLIFY_SITE_ID in config.py first.")
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.write(Path(__file__).parent / "site" / "index.html", "index.html")
        z.write(video_path, "video.mp4")
    request = urllib.request.Request(
        f"https://api.netlify.com/api/v1/sites/{site_id}/deploys", data=archive.getvalue(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/zip"})
    with urllib.request.urlopen(request, timeout=300) as response:
        deploy = json.load(response)
    return deploy.get("ssl_url") or deploy.get("url")

def publish_vercel(video_path, token):
    """Copy the video into web/ and deploy the whole site with the Vercel CLI (needs Node.js)."""
    web = Path(__file__).parent / "web"
    shutil.copy(video_path, web / "video.mp4")
    npx = shutil.which("npx")
    if not npx:
        raise RuntimeError("Install Node.js first.")
    done = subprocess.run([npx, "--yes", "vercel", "deploy", "--prod", "--yes", "--token", token],
                          cwd=web, capture_output=True, text=True, timeout=600)
    if done.returncode:
        raise RuntimeError(done.stderr[-600:].replace(token, "***"))
    return "your Vercel address"
