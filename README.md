# Twitch Plays GB 🎮

**Chat-controlled Game Boy emulator.** Viewers type button names in Twitch chat (`up`, `down`, `left`, `right`, `a`, `b`, `start`, `select`), votes are queued, and one is executed every N seconds against a Game Boy ROM running in [PyBoy](https://github.com/BattleRattle/pyboy).

Comes with OBS overlays — a last-input display and a controls guide — plus a **generated dummy ROM** so you can test without any commercial ROM.

---

## Quick Start

```bash
pip install -r requirements.txt
cp .env.example .env        # then edit .env with your Twitch credentials
python generate_rom.py      # creates summy.gb (no commercial ROM needed)
python play.py              # uses summy.gb by default
```

Open in OBS:
- `http://localhost:3000/overlay` — last-input bar
- `http://localhost:3000/guide` — controls reference

---

## Setup

### 1. Twitch Credentials

Copy `.env.example` to `.env` and fill in:

```
TWITCH_USER=your_channel_name
TWITCH_OAUTH=oauth:your_oauth_token
TWITCH_CHANNEL=#your_channel_name
COMMAND_INTERVAL=5.0
```

Get an OAuth token at **[twitchapps.com/tmi](https://twitchapps.com/tmi/)** (the safe community-run token generator).

### 2. Install

```bash
pip install -r requirements.txt
```

Only dependency is [PyBoy](https://github.com/BattleRattle/pyboy) (Game Boy emulator).

### 3. ROM

**No commercial ROM needed.** Generate a dummy one:

```bash
python generate_rom.py
```

This creates `summy.gb` — a 32KB ROM with a valid Nintendo logo, header checksum, and a visible checkerboard screen. Perfect for testing.

Or pass any `.gb` / `.gbc` file:

```bash
python play.py path/to/pokemon.gbc
```

### 4. Run

```bash
python play.py
```

The emulator window opens, connects to Twitch IRC, and waits for chat commands.

### 5. OBS Overlays (optional)

Add two **Browser Sources** in OBS:

| Source | URL | Size |
|---|---|---|
| Last-input bar | `http://localhost:3000/overlay` | ~700×100 |
| Controls guide | `http://localhost:3000/guide` | ~180×500 |

Both are transparent with a retro Game Boy CRT aesthetic.

---

## How It Works

```
 Twitch Chat              play.py                    OBS
 ──────────               ────────                   ───
 "up" ─────┐              ┌──────────┐
 "left" ───┤─── IRC ─────▶│  Queue   │──▶ PyBoy ──▶ Emulator window
 "a" ──────┘              │ (random  │
                           │  pick    │──▶ /state ──▶ Overlays
                           └──────────┘
```

- Each chat message is scanned for button names
- Valid commands go into a queue
- Every `COMMAND_INTERVAL` seconds, one is picked at random
- The button is held for ~10 frames (~167ms) then released
- The `/state` JSON endpoint feeds the OBS overlays

---

## Chat Commands

| Command | Button | Icon |
|---|---|---|
| `up` | ▲ | D-Pad Up |
| `down` | ▼ | D-Pad Down |
| `left` | ◀ | D-Pad Left |
| `right` | ▶ | D-Pad Right |
| `a` | Ａ | A Button |
| `b` | Ｂ | B Button |
| `start` | ▶▶ | Start |
| `select` | ◀◀ | Select |

Multiple words in one message all get queued (e.g. `"up up down down left right"`).

---

## Project Structure

```
├── play.py              # Main — PyBoy emulator + Twitch IRC + HTTP server
├── config.py            # Config loader (.env or env vars)
├── generate_rom.py      # Generates summy.gb (no commercial ROM needed)
├── summy.gb             # Dummy ROM (generated, 32KB)
├── overlay.html         # OBS last-input overlay (GB CRT aesthetic)
├── guide.html           # OBS controls reference overlay
├── requirements.txt     # pyboy
├── .env.example         # Credential template (copy to .env)
├── .gitignore           # Ignores .env, __pycache__, *.pyc
└── README.md
```

---

## Configuration

All settings go in `.env` (or set as real environment variables):

| Variable | Default | Description |
|---|---|---|
| `TWITCH_USER` | — | Twitch account name |
| `TWITCH_OAUTH` | — | OAuth token (`oauth:...`) |
| `TWITCH_CHANNEL` | — | Channel to join (`#channel`) |
| `COMMAND_INTERVAL` | `5.0` | Seconds between command execution |

Priority: `.env` file → actual environment variables → defaults.

---

## Generating the Dummy ROM

`generate_rom.py` creates `summy.gb` — a minimal but valid Game Boy ROM:

- ✅ Correct entry point (`NOP; JP 0x150`)
- ✅ Exact Nintendo logo bytes (boot ROM passes it)
- ✅ Valid header checksum
- ✅ LCD initialisation with a visible checkerboard pattern
- ❌ No commercial code
- ❌ No ROM data from any game

The ROM is **32KB, ROM-ONLY** (no MBC). PyBoy runs it without issues.

---

## License

MIT
