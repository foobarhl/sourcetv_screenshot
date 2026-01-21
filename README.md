# SourceTV Screenshot Capture

**EXPERIMENTAL: This tool is experimental and may not work as expected or desired.**

A Python utility that connects to a Half-Life 2: Deathmatch SourceTV server and captures screenshots while spectating the live stream.

## Requirements

- Windows
- Half-Life 2: Deathmatch installed via Steam
- Python 3.10+

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python sourcetv_capture.py --server <IP> [options]
```

### Options

| Option | Description | Default |
|--------|-------------|---------|
| `--server`, `-s` | SourceTV server IP address | (required) |
| `--port`, `-p` | SourceTV port | 27020 |
| `--output`, `-o` | Output directory for screenshots | ./screenshots |
| `--count`, `-c` | Number of screenshots to capture | 10 |
| `--interval`, `-i` | Interval between screenshots (seconds) | 2.0 |
| `--delay`, `-d` | Delay after connecting before capturing (seconds) | 30.0 |
| `--hl2-path` | Path to HL2:DM installation | (auto-detected) |
| `--no-launch` | Don't launch the game, assume it's already running | false |

### Example

```bash
python sourcetv_capture.py -s 192.168.1.100 -c 20 -i 5.0
```

This connects to the SourceTV server at 192.168.1.100:27020, waits for the connection to establish, then captures 20 screenshots at 5-second intervals.
