## PA AI Avatar Demo Board (A–G)

This folder is a **simple local website** for showing your results during the 10–15 min sharing segment.

### Quick start (recommended)
- **Open** `demo-board/index.html` in your browser.
- Click **Reload data** after you update `data.json`.

### How prep works (fast under pressure)
You put your generated outputs into `demo-board/assets/…` and update `demo-board/data.json`.

Two options:

- **Option 1 (manual)**: edit `data.json` and point media paths to your files.
- **Option 2 (faster)**: drop files into the suggested folders, then run `scripts/build-manifest.py` to auto-build `data.json`.

### Suggested folder layout
Create these (as needed):

- `assets/A/before/` and `assets/A/after/` (paired image enhancement)
- `assets/B/` (10 simple 5s clips)
- `assets/C/reference/` and `assets/C/result/` (k-pop reference vs output)
- `assets/D/` (final stitched story, e.g. `story_30s.mp4`)
- `assets/E/` (mined highlights, short MP4/GIF)

### Build `data.json` automatically
From the project root (`PA/`), run:

```powershell
python .\demo-board\scripts\build-manifest.py
```

Then refresh `index.html` and click **Reload data**.

### Presenter-friendly “tight” run-of-show (10–15 min)
- **0:00–1:00**: What we’re doing + overall pipeline (A→G)
- **1:00–4:00**: A (before/after with full context prompts)
- **4:00–7:00**: B (10 quick 5s actions; consistent style)
- **7:00–9:00**: C (1–2 k-pop ref examples for wow-factor)
- **9:00–12:00**: D (30s story, continuity + shot list mindset)
- **12:00–13:30**: E (mining—how to salvage best moments)
- **13:30–15:00**: F + G (resources + takeaway checklist)

### Notes
- If your browser blocks `fetch()` when opening `index.html` directly, start a tiny local server:

```powershell
cd .\demo-board
python -m http.server 5173
```

Then open `http://localhost:5173`.

