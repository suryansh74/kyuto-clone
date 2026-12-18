# Checkmate Aura Engine

Local pipeline that turns Lichess games with brilliant moves into vertical, beat-synced YouTube Shorts.

Python, ffmpeg, and headless Chromium draw every frame. No video-generation API. Stockfish runs on this machine. A human can approve candidates first, or the same command can collect, score, and render overnight.

## What you get

- Games collected from Lichess users, explicit game ids, or the optional Kaggle CSV.
- Full Stockfish analysis. The WintrChess analyzer (Docker) is used when it is running; otherwise a local classifier labels brilliant, great, best, book, blunder, and the rest.
- An edit score that prefers short tactics: underpromotions, promotions, stalemate tricks, sacrifices, eval swings, and king hunts. The cut targets 15–35 seconds.
- Template title, hook, description (full PGN, move analysis, music credit, Lichess link), and tags. LLM rewrites stay off unless `llm: true` is set. `AURA_USE_LLM=0` forces them off.
- A 1080×1920 scene: piece lift, arrows, shockwave, particles, flash, shake, zoom punch, eval bar, and captions slammed to the beat.
- High-energy packs: `phonk-ember`, `kyuto-dark`, `kyuto-neon`, `void-neon`, `ice-strike`, plus the original packs. Each pack has an `intensity` value that scales shake, zoom, and the piece slam.
- MP4 plus `metadata.json` in `outputs/videos/`. `modules/publish/youtube.py` is the upload placeholder.

## Setup

```bash
git clone https://github.com/suryansh74/kyuto-clone.git
cd kyuto-clone
./setup.sh && source .venv/bin/activate
# ffmpeg and stockfish must be on PATH
python scripts/make_demo_track.py          # original test beds in assets/music/
```

Playwright uses the system Chrome when it can (`channel="chrome"`). If that fails:

```bash
playwright install chromium
```

Optional, only for scanning a music file's BPM and drop:

```bash
pip install -r requirements-audio.txt
python -m modules.pipeline.run beats path/to/track.wav
```

Copy `.env.example` to `.env` if you want a Lichess token, Groq, or a custom Stockfish path. Do not commit `.env`.

## Render the sample Short

The Opera Game (Morphy's queen sacrifice) is bundled, so this needs no network:

```bash
python -m modules.pipeline.run demo
# or: make demo
```

Output: `outputs/videos/demo-opera/short.mp4` and `metadata.json`.

The demo uses `phonk-ember` and `assets/music/aura-phonk-140.wav`. That file is an original synthetic bed (kick, hat, bass, a drop at 12.0s). `aura-slow-100.wav` is a slowed, half-time bed at 100 BPM with the drop at 9.6s. Short games prefer that slowed entry when the file is on disk. Both beds are for local testing. Swap them for a track you have rights to before you publish.

## Autonomous run

Edit `config/pipeline.yaml`:

```yaml
sources:
  users:
    - name: DrNykterstein
      max_games: 3
      perf: classical,rapid
  game_ids: []          # eight-character Lichess ids
  dataset: data/brilliants_no_stalemates.csv   # used only when the file exists
  dataset_limit: 5
approval_gate: false    # true = write candidates and stop
top_k: 1
llm: false              # fully local. true = one optional hook rewrite
```

## Fully local, low-LLM mode

This is the default. Scoring, windowing, titles, and hooks are templates. No model is called.

- Leave `llm: false` in `config/pipeline.yaml`.
- `AURA_USE_LLM=0` turns the rewrite off even if the yaml says `true`.
- Set `llm: true` and `GROQ_API_KEY` only when you want one short hook rewrite. The rewrite is rejected if it invents a mate, a sacrifice, a rating, or a piece.

Overnight batch:

```bash
python -m modules.pipeline.run auto --config config/pipeline.yaml
```

Then:

```bash
python -m modules.pipeline.run auto
```

What it does:

1. **Collect.** Fetch new games, analyze, store `outputs/library/<id>/` (`game.pgn`, `analysis.csv`, `meta.json`). Games already analyzed are skipped. A crash loses at most the game in progress.
2. **Score.** Rank by edit potential. Writes `outputs/pipeline/candidates.json`.
3. **Render.** Top `top_k` games (or the ids you pass) become `outputs/videos/<id>/short.mp4` plus metadata. Already rendered ids are skipped unless `--force`.

Other entry points:

```bash
python -m modules.pipeline.run collect
python -m modules.pipeline.run score
python -m modules.pipeline.run render rUaAugU8
python -m modules.pipeline.run auto --gate                 # stop after candidates
python -m modules.pipeline.run auto --approve rUaAugU8 --skip-collect
python -m modules.pipeline.run auto --no-gate --top 3
```

Logs: `outputs/pipeline/pipeline.log`. State: `outputs/pipeline/state.json`.

`--gate` (or `approval_gate: true`) writes the candidate list and does not render. Rendering those ids is the approval step.

`AURA_ANALYZER=local` skips the Docker API. `AURA_ANALYZER=api` refuses to fall back. The default `auto` uses `http://localhost:3001` when `make analyzer-up` is healthy.

## Beat sync

Every move arrives on a beat. The impact move is placed on the track's `drop` when that drop is late enough for a 15s cut; otherwise the log says the drop was relaxed.

Registry fields on each track: `bpm`, `first_beat` (seconds), `drop` (seconds), `file`, `energy` (`low` | `mid` | `high`), `style` (`slowed` for half-time phonk), `credit`.

To add a licensed track, either edit `assets/registry.json` or POST it to the local UI. Point `file` at a wav/mp3 you are allowed to use, and put the credit line in `credit`. The description writer copies that line into the YouTube description. The empty entry `your-licensed-phonk` is the template.

`librosa` is optional. Without it, sync uses the registry numbers only.

## Style packs

| Pack | When auto mode picks it | Look |
| --- | --- | --- |
| `kyuto-neon` | Underpromotion | Light-on-dark board, cyan punch, readable pieces |
| `kyuto-dark` | Stalemate trick | Ember board, heavier slam and shake |
| `phonk-ember` | Queen/rook sacrifice or a mate | Dark red board, gold punch, heavy shake |
| `void-neon` | King hunt of 3+ checks | Purple board, cyan shockwave |
| `ice-strike` | Everything else | High-contrast ice board, tighter punch |

`render.pack` in the YAML can force one pack. The original `classic-impact`, `night-neon`, and `clean-green` packs are still there for the browser UI.

Pieces are Colin M.L. Burnett's set via python-chess (GPL-3.0+). Captions use [Anton](https://fonts.google.com/specimen/Anton) (SIL Open Font License, `assets/fonts/OFL.txt`) when the file is present.

## YouTube

`modules/publish/youtube.py` exposes `YouTubeUploader.upload` (not implemented) and `dry_run` (writes the payload into `metadata.json` and uploads nothing). A later Data API client only needs to fill in `upload()`. Expected env vars: `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_TOKEN`.

## Original review UI

The browser flow is unchanged:

```bash
make analyzer-up          # optional Docker analyzer on port 3001
make collect N=500        # needs data/brilliants_no_stalemates.csv
make select K=10
make ui                   # http://localhost:8000
make test
```

`make ui` still lets you pick the move, hook, pack, and track, preview the same `scene.html`, and render.

## Layout

| Path | Role |
| --- | --- |
| `modules/data/` | Lichess fetch and the on-disk library |
| `modules/analysis/` | Local Stockfish + sacrifice / label rules |
| `modules/edit/` | Score, window length, title, description, tags |
| `modules/video/` | Registry, scene, Chromium renderer, audio trim, optional beat scan |
| `modules/pipeline/run.py` | Headless command |
| `modules/publish/youtube.py` | Upload placeholder |
| `modules/approval/`, `modules/ui/` | Original CSV collector and review UI |
| `config/pipeline.yaml` | Autonomous run settings |
| `assets/registry.json` | Packs and music |
| `outputs/videos/` | MP4 + metadata |

## Tests

```bash
make test
```

The suite does not need the network, Docker, a browser, or Stockfish. A Stockfish smoke check is not part of `make test`; render the demo when you want a real frame.

## Resource use

Stockfish is pinned to 1 thread and a 16 MB hash. Depth defaults to 10 (`depth` in the YAML). One Chromium renders at a time, with `--disable-dev-shm-usage`. Frames are JPEG into ffmpeg (`libx264`, CRF 18, `yuv420p`, `+faststart`) at 1080×1920, 30 fps.
