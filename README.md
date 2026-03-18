## PA (WaveSpeed Python helpers)

This repo includes a small Python client + CLI for the WaveSpeed endpoints you listed (img2img edit, image-to-video, video-to-video).

### Setup

1) Put your key in `.env` (don’t commit it):

```bash
WAVESPEED_API_KEY=...
```

2) Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Easy mode (folders + config)

1) Copy config:

```bash
copy config.example.json config.json
```

2) Put input files here:

- Each task points at its own `input_dir` (example below)
- Common patterns:
  - `inputs/seedream/<task_name>/` (images for img2img edit)
  - `inputs/seedance/<task_name>/` (images for image-to-video)

3) Edit `config.json` and add tasks under `tasks: []`, then run:

```bash
python run.py
```

4) Publish outputs into the slide deck assets, rebuild the manifest, refresh the browser:

```bash
python publish_to_slides.py
python demo-board/scripts/build-manifest.py
```

Outputs go to `generated/seedream/`, `generated/seedance/`, `generated/wan/` (depending on what you enable).

Example `tasks` format:

```json
{
  "common": { "max_side": 1024, "quality": 82, "async_mode": false },
  "tasks": [
    {
      "name": "improve_avatar",
      "type": "seedream",
      "enabled": true,
      "input_dir": "inputs/seedream/improve_avatar",
      "output_dir": "generated/seedream/improve_avatar",
      "publish": { "enabled": true, "section": "A" },
      "prompt": "...",
      "size": "2304*1728"
    },
    {
      "name": "avatar_to_anim",
      "type": "seedance",
      "enabled": false,
      "input_dir": "inputs/seedance/avatar_to_anim",
      "output_dir": "generated/seedance/avatar_to_anim",
      "publish": { "enabled": true, "section": "B" },
      "prompt": "...",
      "duration": 5
    }
  ]
}
```

### CLI mode (one-off commands)

Image edit (seedream):

```bash
python cli.py seedream --image path/to/photo.jpg --prompt "..." --size "2304*1728"
```

Image to video (seedance):

```bash
python cli.py seedance --image path/to/avatar.png --prompt "..." --duration 5
```

Video to video (wan):

```bash
python cli.py wan --video "https://..." --prompt "..." --duration 5
```

Outputs are downloaded into `generated/` by default.

