# ASCII video generator

## Install (Python 3.9+)
macOS (M1):

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt

Windows (PowerShell):

    py -m venv .venv; .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

FFmpeg on your PATH is used if present; otherwise the copy bundled with imageio-ffmpeg.

## Run

    streamlit run app.py

## Modules
- `app.py`: upload, settings, preview, progress bar, download.
- `ascii_engine.py`: grayscale, brightness/contrast/density, character mapping, flicker reduction.
- `renderer.py`: pre-renders each character once, then builds frames with NumPy indexing.
- `video_processor.py`: frame-by-frame decoding, timing, FFmpeg encoding with original audio.

## Notes
- Finished videos stay in `output/`; delete them when no longer needed.
- Glyphs are pure black and white; H.264 compression can add slight gray at edges.
- Higher resolution shows more detail but encodes more slowly.

## Word, song and date
- Change `WORD` in `config.py` (or type it in the sidebar).
- Put one song in `songs/`. It replaces the original audio, looping or trimming to the video length. With several files, the first by name is used.
- "Remove date stamp" targets orange text inside `DATE_BOX`; adjust it for other videos.

## Publish to your website (one-time setup)
1. On GitHub, create a public repository named `my-video` with a README.
2. In it: Settings > Pages > Deploy from a branch > `main` > Save.
3. Create a fine-grained token (GitHub Settings > Developer settings) for only that repository, with Contents: Read and write.
4. Create `.streamlit/secrets.toml` containing: `GITHUB_TOKEN = "your token"`. Never share or commit it.
5. Run the app, generate, then click "Publish to website".

`publisher.py` uploads `site/index.html` and the video. Old videos remain in the repository history.
Run this app only on your own computer, or anyone using it could change your website.

## Netlify (default)
1. Deploy `index.html` once at https://app.netlify.com/drop, sign up and claim it.
2. Copy the Project ID (Project configuration) into `NETLIFY_SITE_ID` in `config.py`.
3. Create a personal access token (User settings > Applications).
4. In `.streamlit/secrets.toml`: `NETLIFY_TOKEN = "your token"`
Set `HOST = "github"` in `config.py` to use GitHub Pages instead.

## Magical garden and wishlist (Vercel)
1. Install Node.js. Create a token at vercel.com (Account Settings > Tokens).
2. `cd web`, then `npx vercel deploy --prod` once.
3. In the Vercel project, Settings > Environment Variables: `MONGODB_URI`, `WISH_PASSCODE`, `ADMIN_KEY` (two different long secrets). In MongoDB Atlas, allow access from Vercel (Network Access).
4. `.streamlit/secrets.toml`:

       VERCEL_TOKEN = "..."
       SITE_URL = "https://your-project.vercel.app"
       ADMIN_KEY = "same as on Vercel"

5. Run `npx vercel deploy --prod` again so the variables apply. Manage wishes on the "Wishlist admin" page of `streamlit run app.py`.

The admin page has no login of its own, so run the app only on your computer.
