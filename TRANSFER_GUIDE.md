# AGROBOTAI - set up again after a Windows reinstall or on a new laptop

## 1. Before you wipe the disk: what is NOT on GitHub

GitHub has all the code. These files are kept off GitHub on purpose (secrets, farmers' data, size) and must be
copied to an external drive:

| What | Where | Why it matters |
|---|---|---|
| `.env` | project folder | Your settings and keys (weather, market-price key, Pi sensor token) |
| `outputs/scans.db`, `outputs/scan_images/`, `outputs/community_images/` | project folder | Farmers' accounts, scans, diary and village-board photos |
| `models/` (about 2 GB) | project folder | The trained disease, pest, fruit-quality and phone models |
| `data/` (about 24 GB) | project folder | Training photos (only needed to train again) |
| `debug.keystore` | `C:\Users\<you>\.android\` | Signs the phone app. With a new key, phones must uninstall the old app before installing a new APK |
| `.ssh\` | `C:\Users\<you>\.ssh\` | The key that logs in to the Raspberry Pi (it has no password login) |
| Viva / presentation files | project folder (`*.pptx`, `*.docx`, `handover.md`) | Kept local: they contain team and college names |

The simplest safe backup is the whole project folder without the rebuildable folders:

```powershell
robocopy E:\AGROBOTAI F:\AGROBOTAI_backup /E /XD .venv node_modules build .dart_tool .gradle __pycache__
```

## 2. After the reinstall

1. Copy the project folder back (for example to `E:\AGROBOTAI`). Or clone it and copy the files from the table back in:
   `git clone https://github.com/Achu226/agrobotai.git`
2. Put `debug.keystore` back in `C:\Users\<you>\.android\` and `.ssh\` back in `C:\Users\<you>\.ssh\`.
3. Double-click **`INSTALL_ALL.bat`** once (internet needed, about 10 GB, 20-60 minutes). It installs Python and the
   GPU PyTorch, all packages, Ollama with `gemma3:4b`, Whisper and the offline voices, Node.js and the website, and
   (optional) the Android/Flutter tools. Run `INSTALL_ALL.bat check` to see what is still missing.
4. Every day after that: double-click **`START_AGROBOTAI.bat`** (server, AI models, website, and the app on a USB phone).

## 3. Check it works

- Website: http://localhost:8000 (farmer page `#farm`, admin `#admin`, disease guide `#library`)
- Health: http://localhost:8000/health shows the disease and pest models as ready
- Phone app: same Wi-Fi as the laptop; it finds the server by itself
- Market prices: run `scripts\set_market_key.ps1` once if the data.gov.in key was not in the restored `.env`
