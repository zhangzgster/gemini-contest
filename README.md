# gemini-contest

Mini-game: Gemini suggests university majors from grades and interests.

## Setup (macOS)

There is often no `pip` on your PATH — use **`python3 -m pip`** instead.

```bash
./install.sh
source .venv/bin/activate   # required each new terminal session
python main.py
```

If you see `No module named 'google'` while already on `.venv/bin/python`, the venv is incomplete (often no `pip` inside). Reset it:

```bash
rm -rf .venv && ./install.sh
```

Manual equivalent:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r requirements.txt
python main.py
```

Terminal-only UI: `python main.py --cli`

Put your API key in `.env` as `GEMINI_API_KEY=...` (see Google AI Studio).
