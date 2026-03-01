import rumps
import subprocess
import json
import os
import base64
import threading
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

from google import genai

# --- Config ---
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "usage_log.json")
SCREENSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")
SERVER_PORT = 8765
GEMINI_MODEL = "gemini-2.0-flash"

os.makedirs(SCREENSHOT_DIR, exist_ok=True)

# Global ref to the menu bar app so the HTTP server can update it
app_instance = None


def notify(title, message):
    message = message.replace('"', '\\"').replace("'", "")
    subprocess.run([
        "osascript", "-e",
        f'display notification "{message}" with title "{title}"'
    ])


def analyze_screenshot(image_path):
    """Send screenshot to Gemini Vision to extract usage and judge doomscrolling."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "No GEMINI_API_KEY set.", {}, False

    client = genai.Client(api_key=api_key)

    with open(image_path, "rb") as f:
        image_data = f.read()

    prompt = (
        "This is a screenshot of iPhone Screen Time. Do two things:\n\n"
        "1. Extract the app usage data you can see (app names and durations).\n"
        "2. Based on this usage, am I doomscrolling? Be brutally honest and snarky.\n\n"
        "Format your response EXACTLY like this:\n"
        "USAGE: app1: Xm, app2: Ym, app3: Zm\n"
        "VERDICT: YES or NO followed by 2-3 snarky sentences.\n"
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": "image/png",
                            "data": base64.b64encode(image_data).decode(),
                        }
                    },
                ]
            }
        ],
    )

    text = response.text.strip()

    # Parse usage from response
    usage = {}
    for line in text.split("\n"):
        if line.startswith("USAGE:"):
            parts = line.replace("USAGE:", "").strip().split(",")
            for part in parts:
                if ":" in part:
                    name, dur = part.strip().rsplit(":", 1)
                    dur = dur.strip().replace("m", "").replace("h", "")
                    try:
                        usage[name.strip()] = float(dur)
                    except ValueError:
                        pass

    # Parse verdict
    verdict = text
    is_doom = False
    for line in text.split("\n"):
        if line.startswith("VERDICT:"):
            verdict = line.replace("VERDICT:", "").strip()
            is_doom = verdict.upper().startswith("YES")
            break

    return verdict, usage, is_doom


def log_usage(usage, verdict):
    log = []
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE) as f:
            log = json.load(f)

    log.append({
        "timestamp": datetime.now().isoformat(),
        "usage": usage,
        "verdict": verdict,
    })

    with open(LOG_FILE, "w") as f:
        json.dump(log, f, indent=2)


class ScreenshotHandler(BaseHTTPRequestHandler):
    """HTTP handler that receives screenshots from iPhone Shortcut."""

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        # Save screenshot
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(SCREENSHOT_DIR, f"screen_{timestamp}.png")
        with open(filepath, "wb") as f:
            f.write(body)

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"OK")

        # Process in background
        threading.Thread(target=process_screenshot, args=(filepath,), daemon=True).start()

    def log_message(self, format, *args):
        pass  # Suppress HTTP logs


def process_screenshot(filepath):
    """Analyze screenshot and update the menu bar."""
    verdict, usage, is_doom = analyze_screenshot(filepath)
    log_usage(usage, verdict)

    if app_instance:
        total = sum(usage.values())
        app_instance.title = f"📱 {total:.0f}m"
        short = verdict[:80] + "..." if len(verdict) > 80 else verdict
        app_instance.verdict_item.title = f"AI: {short}"

    if is_doom:
        notify("Doomscroll Alert", verdict[:200])
    else:
        notify("Phone Monitor", verdict[:200])


def start_server():
    server = HTTPServer(("0.0.0.0", SERVER_PORT), ScreenshotHandler)
    print(f"Listening on port {SERVER_PORT}")
    server.serve_forever()


class DoomScrollDetector(rumps.App):
    def __init__(self):
        super().__init__("📱 Ready", quit_button="Quit")
        self.verdict_item = rumps.MenuItem("Waiting for iPhone data...")
        self.menu = [
            self.verdict_item,
            rumps.MenuItem(f"Server: http://YOUR_MAC_IP:{SERVER_PORT}"),
        ]

        # Start HTTP server in background thread
        threading.Thread(target=start_server, daemon=True).start()


if __name__ == "__main__":
    app_instance = DoomScrollDetector()
    app_instance.run()
