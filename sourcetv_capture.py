"""
SourceTV Screenshot Capture Utility

Connects to a HL2:DM SourceTV server and captures screenshots
while spectating the live stream.
"""

import argparse
import ctypes
import subprocess
import sys
import time
from pathlib import Path

import mss
import pyautogui


def find_hl2_path() -> Path | None:
    """Locate HL2:DM installation via common Steam paths."""
    common_paths = [
        Path("C:/Program Files (x86)/Steam/steamapps/common/Half-Life 2 Deathmatch"),
        Path("C:/Program Files/Steam/steamapps/common/Half-Life 2 Deathmatch"),
        Path("D:/Steam/steamapps/common/Half-Life 2 Deathmatch"),
        Path("D:/SteamLibrary/steamapps/common/Half-Life 2 Deathmatch"),
        Path("E:/SteamLibrary/steamapps/common/Half-Life 2 Deathmatch"),
    ]

    for path in common_paths:
        hl2_exe = path / "hl2mp.exe"
        if hl2_exe.exists():
            return path

    return None


def find_window_by_title(title_substring: str) -> tuple[int, int, int, int] | None:
    """Find a window by partial title match and return its bounding box."""
    import win32gui

    result = []

    def enum_callback(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            window_title = win32gui.GetWindowText(hwnd)
            if title_substring.lower() in window_title.lower():
                rect = win32gui.GetWindowRect(hwnd)
                result.append((hwnd, rect))

    win32gui.EnumWindows(enum_callback, None)

    if result:
        hwnd, rect = result[0]
        # Bring window to front
        try:
            win32gui.SetForegroundWindow(hwnd)
        except Exception:
            pass
        return rect
    return None


def connect_to_sourcetv(hl2_path: Path, server_ip: str, port: int, windowed: bool = True) -> subprocess.Popen:
    """Launch HL2:DM and connect to SourceTV server."""
    hl2_exe = hl2_path / "hl2mp.exe"

    args = [
        str(hl2_exe),
        "-game", "hl2mp",
        "+connect", f"{server_ip}:{port}",
    ]

    if windowed:
        args.extend(["-windowed", "-noborder"])

    print(f"Launching: {' '.join(args)}")

    process = subprocess.Popen(
        args,
        cwd=str(hl2_path),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    return process


def list_visible_windows() -> list[tuple[str, tuple[int, int, int, int]]]:
    """List all visible windows with their titles and bounds."""
    import win32gui

    windows = []

    def enum_callback(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title:  # Only include windows with titles
                rect = win32gui.GetWindowRect(hwnd)
                windows.append((title, rect))

    win32gui.EnumWindows(enum_callback, None)
    return windows


def wait_for_game_window(timeout: float = 60.0) -> tuple[int, int, int, int] | None:
    """Wait for the game window to appear."""
    print("Waiting for game window...")
    start_time = time.time()

    # Possible window title patterns for HL2:DM / Source engine games
    title_patterns = [
        "Half-Life 2: Deathmatch",
        "Half-Life 2",
        "hl2",
        "HALF-LIFE",
    ]

    while time.time() - start_time < timeout:
        for pattern in title_patterns:
            rect = find_window_by_title(pattern)
            if rect:
                print(f"Found game window matching '{pattern}' at {rect}")
                return rect

        # Every 10 seconds, print visible windows for debugging
        elapsed = time.time() - start_time
        if int(elapsed) % 10 == 0 and int(elapsed) > 0:
            print(f"Still waiting... ({int(elapsed)}s elapsed)")
            print("Visible windows:")
            for title, _ in list_visible_windows():
                if len(title) > 3:  # Skip very short titles
                    print(f"  - {title}")

        time.sleep(1.0)

    # Final debug output on failure
    print("Timeout reached. Visible windows at failure:")
    for title, _ in list_visible_windows():
        if len(title) > 3:
            print(f"  - {title}")

    return None


def find_game_window() -> tuple[int, int, int, int] | None:
    """Find the game window using known title patterns."""
    title_patterns = [
        "Half-Life 2: Deathmatch",
        "Half-Life 2",
        "hl2",
        "HALF-LIFE",
    ]
    for pattern in title_patterns:
        rect = find_window_by_title(pattern)
        if rect:
            return rect
    return None


def capture_screenshots(
    output_dir: Path,
    count: int = 10,
    interval: float = 2.0,
) -> list[Path]:
    """Capture screenshots of the game window."""
    output_dir.mkdir(parents=True, exist_ok=True)
    captured = []

    with mss.mss() as sct:
        for i in range(count):
            if i > 0:
                time.sleep(interval)

            # Find game window each time in case it moved
            rect = find_game_window()

            if rect:
                left, top, right, bottom = rect
                monitor = {
                    "left": left,
                    "top": top,
                    "width": right - left,
                    "height": bottom - top,
                }
            else:
                print(f"Warning: Game window not found for screenshot {i+1}, skipping")
                continue

            screenshot = sct.grab(monitor)

            filename = output_dir / f"screenshot_{i+1:02d}.png"
            mss.tools.to_png(screenshot.rgb, screenshot.size, output=str(filename))

            captured.append(filename)
            print(f"Captured: {filename.name} ({i+1}/{count})")

    return captured


def main():
    parser = argparse.ArgumentParser(
        description="Capture screenshots from HL2:DM SourceTV stream"
    )
    parser.add_argument(
        "--server", "-s",
        required=True,
        help="SourceTV server IP address"
    )
    parser.add_argument(
        "--port", "-p",
        type=int,
        default=27020,
        help="SourceTV port (default: 27020)"
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=Path("./screenshots"),
        help="Output directory for screenshots"
    )
    parser.add_argument(
        "--count", "-c",
        type=int,
        default=10,
        help="Number of screenshots to capture (default: 10)"
    )
    parser.add_argument(
        "--interval", "-i",
        type=float,
        default=2.0,
        help="Interval between screenshots in seconds (default: 2.0)"
    )
    parser.add_argument(
        "--delay", "-d",
        type=float,
        default=30.0,
        help="Delay after connecting before capturing (default: 30.0)"
    )
    parser.add_argument(
        "--hl2-path",
        type=Path,
        default=None,
        help="Path to HL2:DM installation (auto-detected if not specified)"
    )
    parser.add_argument(
        "--no-launch",
        action="store_true",
        help="Don't launch the game, assume it's already running"
    )

    args = parser.parse_args()

    # Find HL2:DM installation
    if args.hl2_path:
        hl2_path = args.hl2_path
    else:
        hl2_path = find_hl2_path()

    if not args.no_launch:
        if not hl2_path:
            print("Error: Could not find HL2:DM installation.")
            print("Please specify --hl2-path or install HL2:DM via Steam.")
            sys.exit(1)

        if not (hl2_path / "hl2mp.exe").exists():
            print(f"Error: hl2mp.exe not found at {hl2_path}")
            sys.exit(1)

        print(f"Found HL2:DM at: {hl2_path}")

    game_process = None

    try:
        if not args.no_launch:
            # Launch the game
            game_process = connect_to_sourcetv(hl2_path, args.server, args.port)
            print(f"Game launched (PID: {game_process.pid})")

        # Wait for game window
        window_rect = wait_for_game_window(timeout=60.0)
        if not window_rect:
            print("Error: Game window not found within timeout.")
            sys.exit(1)

        # Wait for connection to establish and map to load
        print(f"Waiting {args.delay}s for connection to establish...")
        time.sleep(args.delay)

        # Capture screenshots
        print(f"Capturing {args.count} screenshots at {args.interval}s intervals...")
        captured = capture_screenshots(
            args.output,
            count=args.count,
            interval=args.interval,
        )

        print(f"\nDone! Captured {len(captured)} screenshots to {args.output.absolute()}")

    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    finally:
        if game_process:
            print("Terminating game...")
            # Use kill() directly - terminate() is too gentle for Source engine
            game_process.kill()
            try:
                game_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                # Force kill via taskkill as fallback
                subprocess.run(
                    ["taskkill", "/F", "/PID", str(game_process.pid)],
                    capture_output=True,
                )
            print("Game terminated.")


if __name__ == "__main__":
    main()
