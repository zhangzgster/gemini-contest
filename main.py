#!/usr/bin/env python3
"""
Mini-game: uses grades and interests with the Gemini API to suggest university majors.
Run without flags for a Tk GUI (works on macOS with Python+Tk). Use --cli for terminal mode.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import textwrap
import threading
import time

try:
    from google import genai
except ModuleNotFoundError:
    print(
        "The 'google-genai' package is not installed for this Python interpreter.\n"
        "  If this path is already .venv/bin/python, the venv was never finished:\n"
        "    rm -rf .venv && ./install.sh\n"
        "  Or repair manually:\n"
        "    source .venv/bin/activate && python -m ensurepip --upgrade\n"
        "    python -m pip install -r requirements.txt\n"
        f"  Interpreter: {sys.executable}",
        file=sys.stderr,
    )
    raise SystemExit(1) from None

from dotenv import load_dotenv

SUBJECTS = [
    ("Chinese / literature", "chinese"),
    ("Math", "math"),
    ("English", "english"),
    ("Physics", "physics"),
    ("Chemistry", "chemistry"),
    ("Biology", "biology"),
    ("History", "history"),
    ("Geography", "geography"),
    ("Civics / social studies", "politics"),
]


def parse_score(raw: str) -> float | None:
    raw = raw.strip()
    if not raw:
        return None
    raw = re.sub(r"\s*(pts?|points?|%)\s*$", "", raw, flags=re.IGNORECASE)
    try:
        v = float(raw)
    except ValueError:
        return None
    if v < 0 or v > 100:
        return None
    return v


def banner() -> None:
    print()
    print("  ╔══════════════════════════════════════════╗")
    print("  ║   🎓  Major Match · Gemini advisor       ║")
    print("  ╚══════════════════════════════════════════╝")
    print()


def read_score(label: str) -> float | None:
    raw = input(f"  {label} score (0–100, Enter to skip): ").strip()
    if not raw:
        return None
    v = parse_score(raw)
    if v is None:
        print("    (Could not parse a number — skipping.)")
        return None
    return v


def collect_profile() -> dict:
    print("  Let's get to know you a bit.\n")
    name = input("  Nickname (optional): ").strip() or "Student"

    print("\n  Enter rough grades by subject (you can skip any).\n")
    grades: dict[str, float] = {}
    for display, key in SUBJECTS:
        s = read_score(display)
        if s is not None:
            grades[key] = s

    print()
    interests = input("  Hobbies or things you want to do (optional): ").strip()
    print()
    avoid = input("  Fields you definitely want to avoid (optional): ").strip()

    return {
        "name": name,
        "grades": grades,
        "interests": interests,
        "avoid": avoid,
    }


def profile_from_form(
    name: str,
    grade_inputs: dict[str, str],
    interests: str,
    avoid: str,
) -> tuple[dict, list[str]]:
    """Build profile dict; return (profile, list of validation warnings)."""
    warnings: list[str] = []
    grades: dict[str, float] = {}
    for _label, key in SUBJECTS:
        raw = grade_inputs.get(key, "").strip()
        if not raw:
            continue
        v = parse_score(raw)
        if v is None:
            warnings.append(f"Ignored invalid score for {key}: {raw!r}")
        else:
            grades[key] = v

    return (
        {
            "name": name.strip() or "Student",
            "grades": grades,
            "interests": interests.strip(),
            "avoid": avoid.strip(),
        },
        warnings,
    )


def build_prompt(profile: dict) -> str:
    lines = [
        "You are a friendly, slightly playful university-advising coach running a short "
        '"major match" game with a student.',
        "",
        "## Student",
        f"- Name / nickname: {profile['name']}",
    ]
    if profile["grades"]:
        g = profile["grades"]
        pretty = ", ".join(f"{k}={v}" for k, v in g.items())
        lines.append(f"- Subject scores (assume scale 0–100): {pretty}")
    else:
        lines.append("- Subject scores: not provided")
    lines.append(f"- Interests: {profile['interests'] or 'not provided'}")
    lines.append(f"- Areas to avoid: {profile['avoid'] or 'none'}")
    lines.append("")
    lines.extend(
        [
            "## Your reply (English, easy to read in a terminal)",
            "1. In one or two sentences, summarize their academic profile (strengths / gaps).",
            "2. Suggest 3–5 undergraduate majors that could fit (any country’s common names are fine). "
            "For each major:",
            "   - One line on why it matches them",
            "   - One line on challenges or skills to build",
            "3. If there is too little data, say so honestly and suggest what to gather next.",
            "4. Do not invent exact admission scores, cutoffs, or rankings; you may mention broad "
            "STEM vs humanities leanings.",
            "5. Tone: light NPC energy, not childish; keep the whole answer under ~500 English words.",
        ]
    )
    return "\n".join(lines)


def call_gemini(prompt: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY (or GOOGLE_API_KEY) is not set. "
            "Create a .env file (or export the variable) with your key."
        )

    model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
    )

    if not response.candidates:
        return (
            "(No valid model output — possibly blocked by safety settings. "
            "Try rephrasing interests and run again.)"
        )

    try:
        return (response.text or "").strip()
    except ValueError:
        return (
            "(Could not read reply text — check API quota or GEMINI_MODEL name.)"
        )


def run_cli() -> int:
    load_dotenv()
    banner()

    print(
        "  Rules: enter rough grades by subject; Gemini will suggest majors that might fit.\n"
    )
    input("  Press Enter to start… ")
    print()

    profile = collect_profile()

    print("  ⏳ Asking Gemini", end="", flush=True)
    for _ in range(3):
        time.sleep(0.35)
        print(".", end="", flush=True)
    print("\n")

    prompt = build_prompt(profile)
    try:
        answer = call_gemini(prompt)
    except Exception as e:
        print(f"  Request failed: {e}", file=sys.stderr)
        return 1

    print("  ─── Advisor reply ───\n")
    for line in answer.splitlines():
        print(textwrap.fill(line, width=72, initial_indent="  ", subsequent_indent="  "))
    print("\n  ───────────────────\n")
    print(
        "  Note: for fun only — real applications depend on official policies and each "
        "school’s requirements.\n"
    )
    return 0


def run_gui() -> int:
    load_dotenv()
    try:
        import tkinter as tk
        from tkinter import messagebox, scrolledtext, ttk
    except ImportError:
        print(
            "tkinter is not available. On macOS with Homebrew Python, try: "
            "brew install python-tk\n"
            "Or run: python main.py --cli",
            file=sys.stderr,
        )
        return 1

    root = tk.Tk()
    root.title("Major Match · Gemini")
    root.minsize(520, 640)
    root.geometry("720x780")

    # Slightly closer to macOS light chrome
    root.configure(bg="#ececf0")

    main = ttk.Frame(root, padding=16)
    main.pack(fill=tk.BOTH, expand=True)

    ttk.Label(
        main,
        text="Major Match",
        font=(".SF NS Display", 20, "bold"),
    ).pack(anchor=tk.W)
    ttk.Label(
        main,
        text="Enter scores (0–100), optional fields, then get major suggestions from Gemini.",
        wraplength=640,
    ).pack(anchor=tk.W, pady=(0, 12))

    form = ttk.LabelFrame(main, text="Profile", padding=10)
    form.pack(fill=tk.X, pady=(0, 10))

    ttk.Label(form, text="Nickname").grid(row=0, column=0, sticky=tk.W, pady=2)
    name_var = tk.StringVar()
    ttk.Entry(form, textvariable=name_var, width=40).grid(
        row=0, column=1, columnspan=2, sticky=tk.EW, pady=2
    )

    grade_vars: dict[str, tk.StringVar] = {}
    for i, (display, key) in enumerate(SUBJECTS, start=1):
        ttk.Label(form, text=display).grid(row=i, column=0, sticky=tk.W, pady=1)
        v = tk.StringVar()
        grade_vars[key] = v
        ttk.Entry(form, textvariable=v, width=8).grid(row=i, column=1, sticky=tk.W, pady=1)

    form.columnconfigure(1, weight=1)

    ttk.Label(main, text="Hobbies / goals (optional)").pack(anchor=tk.W)
    interests_box = scrolledtext.ScrolledText(main, height=3, wrap=tk.WORD, font=("Menlo", 12))
    interests_box.pack(fill=tk.X, pady=(0, 8))

    ttk.Label(main, text="Fields to avoid (optional)").pack(anchor=tk.W)
    avoid_box = scrolledtext.ScrolledText(main, height=2, wrap=tk.WORD, font=("Menlo", 12))
    avoid_box.pack(fill=tk.X, pady=(0, 10))

    btn_row = ttk.Frame(main)
    btn_row.pack(fill=tk.X, pady=(0, 12))

    def set_output(text: str) -> None:
        output.configure(state=tk.NORMAL)
        output.delete("1.0", tk.END)
        output.insert(tk.END, text)
        output.configure(state=tk.DISABLED)

    def set_busy(busy: bool) -> None:
        go_btn.configure(state=tk.DISABLED if busy else tk.NORMAL)

    def on_submit() -> None:
        grade_inputs = {k: grade_vars[k].get() for k in grade_vars}
        profile, warns = profile_from_form(
            name_var.get(),
            grade_inputs,
            interests_box.get("1.0", tk.END),
            avoid_box.get("1.0", tk.END),
        )
        if warns:
            messagebox.showinfo("Note", "\n".join(warns))

        set_busy(True)
        set_output("Asking Gemini…")

        def work() -> None:
            err: Exception | None = None
            text = ""
            try:
                prompt = build_prompt(profile)
                text = call_gemini(prompt)
            except Exception as e:
                err = e

            def finish() -> None:
                set_busy(False)
                if err is not None:
                    set_output("")
                    messagebox.showerror("Request failed", str(err))
                else:
                    set_output(text)

            root.after(0, finish)

        threading.Thread(target=work, daemon=True).start()

    go_btn = ttk.Button(
        btn_row,
        text="Ask Gemini",
        command=on_submit,
    )
    go_btn.pack(side=tk.LEFT, ipadx=12, ipady=6)

    ttk.Label(btn_row, text="  (⌘↩ also runs)").pack(side=tk.LEFT, padx=(8, 0))

    out_frame = ttk.LabelFrame(main, text="Advisor reply", padding=6)
    out_frame.pack(fill=tk.BOTH, expand=True)
    output = scrolledtext.ScrolledText(
        out_frame,
        height=14,
        wrap=tk.WORD,
        font=(".SF NS Text", 13),
        state=tk.DISABLED,
    )
    output.pack(fill=tk.BOTH, expand=True)

    foot = ttk.Label(
        main,
        text="For fun only — not admissions advice. Needs GEMINI_API_KEY in .env.",
        wraplength=640,
        font=(".SF NS Text", 11),
        foreground="#555",
    )
    foot.pack(anchor=tk.W, pady=(8, 0))

    # macOS: Command-Return triggers Gemini (Meta = Command in Tk on Aqua).
    root.bind_all("<Meta-Return>", lambda _e: on_submit())
    root.bind_all("<Control-Return>", lambda _e: on_submit())

    root.mainloop()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Major Match · Gemini advisor")
    parser.add_argument(
        "--cli",
        action="store_true",
        help="terminal mode instead of the graphical window",
    )
    args = parser.parse_args()
    if args.cli:
        return run_cli()
    return run_gui()


if __name__ == "__main__":
    raise SystemExit(main())
