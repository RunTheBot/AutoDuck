# AutoDuck - Windows Audio Ducking System

Automatically reduces the volume of non-priority applications when priority applications are playing audio.

## Features

- Monitors all Windows audio sessions
- Detects when priority apps are playing sound
- Automatically ducks (reduces) volume of other apps
- Restores original volumes when priority apps stop

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd AutoDuck

# Install with uv
uv sync
```

## Usage

1. Edit the `priority_apps` list in `main.py` to include your priority applications
2. Run the system:

```bash
# Activate virtual environment
.venv\Scripts\activate

# Run AutoDuck
python main.py
```

## Configuration

Edit `main.py` to customize:

- `priority_apps`: List of executable names that should have priority
- `duck_volume`: Volume level to reduce other apps to (0.0-1.0)

## Example Priority Apps

- `discord.exe` - Discord voice chat
- `teams.exe` - Microsoft Teams
- `zoom.exe` - Zoom meetings  
- `obs64.exe` - OBS streaming software

## Requirements

- Windows 10/11
- Python 3.8+
- Administrator privileges (for audio control)