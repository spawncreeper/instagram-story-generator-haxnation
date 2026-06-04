# 🔒 CyberPost — Instagram Story Generator & Scheduler

Automatically generate branded **cybersecurity awareness post images** from a spreadsheet and publish or schedule them directly to **Instagram Stories** (or Feed) via the Meta Graph API.

---

## ✨ Features

| Feature | Details |
|---|---|
| 🎨 Image generation | Pillow-powered story cards with gradient headers, white info card, decorative accents |
| 📊 Data sources | Excel (`.xlsx`) or CSV — just fill a spreadsheet and run |
| 🏷️ Auto-categorisation | Detects category from keywords (Zero Day, Phishing, Ransomware, etc.) |
| 📱 Instagram Stories | Posts 1080×1920 px images via Meta Graph API |
| 🗓️ Scheduling | Add a `ScheduleTime` column to queue posts for future publishing |
| 🖼️ Multiple backgrounds | Randomly selects from a pool of background images per post |
| 🔐 Secret-safe | `.env` file for all credentials; `.gitignore` keeps them out of git |
| 🪵 Logging | Per-run log file in `logs/` for audit trail |
| 🧪 Dry-run mode | Test the full pipeline without making any API calls |

---

## 🗂️ Project Structure

```
cyberpost/
├── main.py                  # CLI entry point — runs the full pipeline
├── requirements.txt
├── .env.example             # Template — copy to .env, fill in secrets
├── .gitignore
│
├── src/
│   ├── generator.py         # Image generation (CyberPostGenerator)
│   ├── scheduler.py         # Instagram Graph API wrapper
│   └── image_host.py        # Dev HTTP server for local image hosting
│
├── data/
│   └── sample_posts.csv     # Example data file
│
├── backgrounds/             # Drop your background images here (not committed)
├── generated_posts/         # Output folder (not committed)
├── logs/                    # Pipeline logs (not committed)
│
└── docs/
    └── DEPLOYMENT.md        # Image hosting options (ngrok, S3, NGINX)
```

---

## ⚡ Quick Start

### 1. Clone & install dependencies

```bash
git clone https://github.com/you/cyberpost.git
cd cyberpost
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure secrets

```bash
cp .env.example .env
# Edit .env with your real credentials (see "Configuration" below)
```

### 3. Add your background images

Drop any `.jpg` / `.png` files into the `backgrounds/` folder.  
The generator randomly picks one per post.

### 4. Prepare your data

Use `data/sample_posts.csv` as a template. Required columns:

| Column | Required | Notes |
|---|---|---|
| `Title` | ✅ | Headline shown on the card (bold blue) |
| `Description` | ✅ | Body text shown on the card (grey) |
| `Category` | ❌ | Auto-detected if left blank |
| `ScheduleTime` | ❌ | ISO-8601 datetime, e.g. `2025-03-15T09:00:00` |

### 5. Run the pipeline

```bash
# Generate images only
python main.py --data data/sample_posts.csv --backgrounds backgrounds/

# Generate + post to Instagram Stories immediately
python main.py --data data/sample_posts.csv --backgrounds backgrounds/ --post

# Dry run (no API calls)
python main.py --data data/sample_posts.csv --backgrounds backgrounds/ --post --dry-run
```

---

## ⚙️ Configuration (`.env`)

| Variable | Required | Description |
|---|---|---|
| `IG_ACCESS_TOKEN` | ✅ | Long-lived Instagram Page Access Token |
| `IG_ACCOUNT_ID` | ✅ | Instagram Business Account numeric ID |
| `IMAGE_HOST_URL` | ✅ (to post) | Public HTTPS URL where images are served |
| `WATERMARK_TEXT` | ❌ | Text overlaid on images, e.g. `@yourhandle` |
| `CAPTION_TEMPLATE` | ❌ | Caption with `{title}` placeholder + hashtags |

### Getting your Instagram credentials

1. Go to [Meta for Developers](https://developers.facebook.com/)
2. Create an app → add **Instagram Graph API** product
3. Connect your Instagram Professional Account via a Facebook Page
4. Generate a **long-lived Page Access Token** (valid 60 days; see `docs/DEPLOYMENT.md` for refresh instructions)
5. Find your **Account ID**: Business Settings → Instagram Accounts

---

## 🖥️ CLI Reference

```
python main.py --help

  --data            Path to .xlsx or .csv data file          [required]
  --backgrounds     Folder or single image path              [default: backgrounds/]
  --output          Output folder for generated images       [default: generated_posts/]
  --post            Publish to Instagram after generating
  --feed            Post to Feed instead of Stories
  --schedule        Respect ScheduleTime column
  --dry-run         Simulate posting, no API calls
  --caption         Caption template with {title} placeholder
  --watermark       Watermark text on every image
  --timezone        Timezone for schedule times              [default: Asia/Kolkata]
```

---

## 🚀 Deployment

See **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)** for full instructions on:

- **ngrok** — for local development and testing
- **AWS S3** — recommended for production (images need a public URL for the API)
- **NGINX on a VPS** — if self-hosting

---

## 🛠️ Extending / Customising

### Add a new auto-detected category

In `src/generator.py`, add an entry to `CATEGORY_KEYWORDS`:

```python
CATEGORY_KEYWORDS = {
    ...
    "botnet": "Botnet Activity",
}
```

### Change colours or fonts

Edit the `self.colors` dict or `_load_fonts()` in `CyberPostGenerator.__init__`.

### Use programmatically

```python
from src.generator import CyberPostGenerator
from src.scheduler import InstagramScheduler

gen = CyberPostGenerator(["backgrounds/bg1.jpg"], output_folder="out/")
path = gen.generate_post(
    title="Critical Vulnerability in Apache",
    description="CVE-2025-XXXX allows unauthenticated RCE. Patch immediately.",
)

sched = InstagramScheduler()
sched.post_story_now(path, caption="#cybersecurity #infosec")
```

---

## 📋 Auto-Detected Categories

| Keyword in text | Category label |
|---|---|
| vulnerability | Critical Vulnerability |
| exploit | Security Exploit |
| breach | Data Breach |
| ransomware / malware | Malware Alert |
| phishing | Phishing Alert |
| supply chain | Supply Chain |
| apt / nation | Nation State |
| infrastructure | Infrastructure Attack |
| insider | Insider Threat |
| crypto / defi | Crypto Security |
| zero-day / 0day | Zero Day |
| ddos / disruption | Service Disruption |
| backdoor | Backdoor Threat |
| spyware | Spyware Alert |
| *(no match)* | Security Alert |

---

## 🔒 Security Notes

- **Never commit `.env`** — it is in `.gitignore` by default
- Rotate your `IG_ACCESS_TOKEN` every 60 days (tokens expire)
- If you use ngrok for hosting images, the tunnel URL changes on restart — update `IMAGE_HOST_URL` accordingly
- For production, prefer S3 or a proper server over ngrok

---

## 📄 License

MIT — use freely, attribution appreciated.
