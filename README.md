# Phone Monitor — Doomscroll Detector

A macOS menu bar app that monitors your iPhone screen time and uses Gemini AI to roast you when you're doomscrolling.

## How It Works

```
iPhone Screen Time screenshot
        ↓
   iOS Shortcut sends image via HTTP
        ↓
   Mac menu bar app receives it
        ↓
   Gemini Vision extracts usage data
        ↓
   AI judges if you're doomscrolling
        ↓
   macOS notification roasts you (or praises you)
```

- The Mac app runs a lightweight HTTP server on your local network (port `8765`)
- An iOS Shortcut screenshots your Screen Time and POSTs the image to the Mac
- Gemini Vision reads the screenshot, extracts app usage, and delivers a snarky verdict
- If doomscrolling is detected, you get a macOS push notification
- All checks are logged to `usage_log.json`

## Setup

### 1. Install & Run (Mac)

```bash
cd phone-monitor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

export GEMINI_API_KEY="your-gemini-api-key"
python app.py
```

Get a Gemini API key at [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey).

### 2. Find Your Mac's Local IP

The app listens on port `8765`. Find your Mac's IP:

```bash
ipconfig getifaddr en0
```

Your server URL will be: `http://<YOUR_MAC_IP>:8765`

### 3. Create the iOS Shortcut

Open the **Shortcuts** app on your iPhone and create a new shortcut:

1. **Take Screenshot** — Add action: `Take Screenshot`
2. **Get Contents of URL** — Add action with these settings:
   - URL: `http://<YOUR_MAC_IP>:8765`
   - Method: `POST`
   - Request Body: `File`
   - File: select the screenshot from the previous step

Save it as **"Check Screen Time"** (or whatever you like).

### 4. Automate It (Optional)

To run automatically, go to the **Automation** tab in Shortcuts:

- **Time-based**: Create a Personal Automation → Time of Day → Every 30 minutes → Run the shortcut
- **App-based**: Trigger when you close Instagram/TikTok/Twitter/etc.

> Note: iOS may ask you to confirm the first few times before running silently.

## What You Get

- **Menu bar icon**: Shows `📱 Ready` until first data arrives, then shows total screen time
- **AI verdict**: Last Gemini verdict shown in the dropdown menu
- **Notifications**: macOS push notification whenever doomscrolling is detected
- **Log file**: `usage_log.json` with timestamped usage data and verdicts

## Requirements

- macOS (tested on Ventura/Sonoma/Sequoia)
- iPhone and Mac on the **same Wi-Fi network**
- Python 3.10+
- Gemini API key (free tier works, but has rate limits)

## Troubleshooting

| Problem | Fix |
|---|---|
| iPhone can't reach the Mac server | Make sure both devices are on the same Wi-Fi. Check Mac firewall isn't blocking port 8765. |
| Gemini returns 429 / rate limit | Free tier has daily limits. Wait or upgrade to a paid plan. |
| No notification appears | Check System Settings → Notifications → Script Editor is allowed. |
| Shortcut fails silently | Test the URL manually: `curl -X POST http://<MAC_IP>:8765 --data-binary @screenshot.png` |

## Project Structure

```
phone-monitor/
├── app.py              # Menu bar app + HTTP server + Gemini integration
├── requirements.txt    # Python dependencies
├── usage_log.json      # Auto-generated usage log
├── screenshots/        # Auto-saved screenshots from iPhone
└── README.md
```
