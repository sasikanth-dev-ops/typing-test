"""
Typing Speed Test
==================
A complete, self-contained typing speed test application built with Tkinter
(no external dependencies needed — just the Python standard library).

Features
--------
- Three difficulty levels (Easy / Medium / Hard) with multiple random passages each
- Live timer that starts on your first keystroke
- Real-time character-by-character highlighting (correct = green, wrong = red)
- Live WPM and accuracy readout while you type
- Final results screen: WPM, accuracy, correct/incorrect characters, time taken
- Persistent history + personal best, saved to a local JSON file
- History viewer (last 10 attempts) and "clear history" option
- Restart / New Test / Change Difficulty buttons
- Keyboard shortcut: Ctrl+R to restart instantly
- Clean, resizable, dark-friendly UI

Run it with:
    python typing_speed_test.py

Author: Generated for the user's typing speed test project.
"""

import json
import os
import random
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

# --------------------------------------------------------------------------- #
#  Data: passages by difficulty
# --------------------------------------------------------------------------- #

PASSAGES = {
    "Easy": [
        "The quick brown fox jumps over the lazy dog near the old wooden fence.",
        "I like to read books and drink coffee every morning before work starts.",
        "The sun was shining and the birds were singing in the tall green trees.",
        "She walked to the store to buy some milk, bread, and a dozen fresh eggs.",
        "My favorite season is autumn because the leaves turn orange and red.",
    ],
    "Medium": [
        "Programming is the process of creating a set of instructions that tell "
        "a computer how to perform a task, and it can be done using a variety "
        "of computer programming languages.",
        "Consistency is the key to improving any skill, and typing is no "
        "exception; the more you practice with correct finger placement, the "
        "faster and more accurate you will become.",
        "Artificial intelligence has rapidly transformed industries ranging "
        "from healthcare to finance, enabling machines to analyze data and "
        "make decisions once reserved for humans.",
        "A journey of a thousand miles begins with a single step, and every "
        "expert typist once struggled to find the right keys on the keyboard.",
        "The internet has connected billions of people worldwide, allowing "
        "instant communication and access to an almost unlimited amount of "
        "information at any given moment.",
    ],
    "Hard": [
        "Notwithstanding the myriad complexities inherent in quantum "
        "mechanics, physicists continue to unravel the peculiar behavior of "
        "subatomic particles, whose probabilistic nature defies conventional "
        "intuition and challenges our fundamental understanding of reality.",
        "The juxtaposition of technological innovation and ethical "
        "responsibility remains a perpetual conundrum for engineers, who must "
        "balance efficiency, profitability, and the potential ramifications "
        "of their creations on society at large.",
        "Despite unprecedented advancements in cryptographic algorithms, "
        "cybersecurity experts acknowledge that vulnerabilities are "
        "inevitable, necessitating constant vigilance, rigorous auditing, and "
        "an unwavering commitment to safeguarding sensitive information.",
        "Entrepreneurship demands an extraordinary tolerance for ambiguity, "
        "as founders must navigate volatile markets, unpredictable consumer "
        "behavior, and relentless competition while maintaining a coherent "
        "long-term vision for their organization.",
        "The philosophical debate surrounding free will versus determinism "
        "has persisted for centuries, with scholars questioning whether human "
        "choices are genuinely autonomous or merely the inevitable product of "
        "prior causes beyond our control.",
    ],
}

HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "typing_history.json")

# --------------------------------------------------------------------------- #
#  Persistence helpers
# --------------------------------------------------------------------------- #


def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def save_attempt(record):
    history = load_history()
    history.append(record)
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
    except OSError:
        pass


def best_wpm(difficulty=None):
    history = load_history()
    if difficulty:
        history = [h for h in history if h.get("difficulty") == difficulty]
    if not history:
        return None
    return max(h["wpm"] for h in history)


# --------------------------------------------------------------------------- #
#  Main Application
# --------------------------------------------------------------------------- #

BG = "#1e1f29"
PANEL = "#282a3a"
FG = "#f5f5f5"
MUTED = "#9a9cb0"
ACCENT = "#7dd3fc"
GREEN = "#4ade80"
RED = "#f87171"
YELLOW = "#facc15"


class TypingSpeedTest(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Typing Speed Test")
        self.geometry("880x560")
        self.minsize(720, 480)
        self.configure(bg=BG)

        self.mono = tkfont.Font(family="Consolas", size=16)
        if self.mono.actual("family").lower() != "consolas":
            self.mono = tkfont.Font(family="Courier New", size=16)
        self.ui_font = tkfont.Font(family="Segoe UI", size=11)
        self.big_font = tkfont.Font(family="Segoe UI", size=22, weight="bold")

        self.difficulty = tk.StringVar(value="Medium")
        self.passage = ""
        self.start_time = None
        self.finished = False
        self.timer_job = None

        self.bind("<Control-r>", lambda e: self.new_test())

        self._build_top_bar()
        self._build_stats_bar()
        self._build_passage_area()
        self._build_input_area()
        self._build_bottom_bar()

        self.new_test()

    # ------------------------------------------------------------------ #
    #  UI construction
    # ------------------------------------------------------------------ #

    def _build_top_bar(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=20, pady=(16, 4))

        tk.Label(
            bar, text="⌨  Typing Speed Test", bg=BG, fg=FG, font=self.big_font
        ).pack(side="left")

        diff_frame = tk.Frame(bar, bg=BG)
        diff_frame.pack(side="right")

        tk.Label(diff_frame, text="Difficulty:", bg=BG, fg=MUTED, font=self.ui_font).pack(
            side="left", padx=(0, 6)
        )
        for level in ("Easy", "Medium", "Hard"):
            b = tk.Radiobutton(
                diff_frame,
                text=level,
                variable=self.difficulty,
                value=level,
                command=self.new_test,
                bg=BG,
                fg=FG,
                selectcolor=PANEL,
                activebackground=BG,
                activeforeground=ACCENT,
                font=self.ui_font,
                indicatoron=True,
            )
            b.pack(side="left", padx=4)

    def _build_stats_bar(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=20, pady=(4, 10))

        self.time_label = self._stat(bar, "Time", "0.0s")
        self.wpm_label = self._stat(bar, "WPM", "0")
        self.acc_label = self._stat(bar, "Accuracy", "100%")
        self.best_label = self._stat(bar, "Best WPM", "-")
        self._refresh_best()

    def _stat(self, parent, title, value):
        f = tk.Frame(parent, bg=PANEL, padx=16, pady=8)
        f.pack(side="left", padx=(0, 10))
        tk.Label(f, text=title, bg=PANEL, fg=MUTED, font=self.ui_font).pack()
        val = tk.Label(f, text=value, bg=PANEL, fg=ACCENT, font=("Segoe UI", 16, "bold"))
        val.pack()
        return val

    def _build_passage_area(self):
        frame = tk.Frame(self, bg=PANEL)
        frame.pack(fill="x", padx=20, pady=(0, 10))

        self.passage_text = tk.Text(
            frame,
            height=5,
            wrap="word",
            font=self.mono,
            bg=PANEL,
            fg=FG,
            insertbackground=FG,
            relief="flat",
            padx=16,
            pady=16,
            state="disabled",
            cursor="arrow",
        )
        self.passage_text.pack(fill="x")

        self.passage_text.tag_configure("correct", foreground=GREEN)
        self.passage_text.tag_configure("incorrect", foreground=RED, underline=True)
        self.passage_text.tag_configure("pending", foreground=MUTED)
        self.passage_text.tag_configure("cursor", background="#3b3d54")

    def _build_input_area(self):
        frame = tk.Frame(self, bg=BG)
        frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        self.input_text = tk.Text(
            frame,
            height=6,
            wrap="word",
            font=self.mono,
            bg=PANEL,
            fg=FG,
            insertbackground=ACCENT,
            relief="flat",
            padx=16,
            pady=16,
        )
        self.input_text.pack(fill="both", expand=True)
        self.input_text.bind("<KeyRelease>", self._on_key)
        self.input_text.bind("<Key>", self._on_key_press)

    def _build_bottom_bar(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=20, pady=(0, 16))

        tk.Button(
            bar,
            text="New Test (Ctrl+R)",
            command=self.new_test,
            bg=ACCENT,
            fg="#0f172a",
            font=self.ui_font,
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
        ).pack(side="left")

        tk.Button(
            bar,
            text="View History",
            command=self.show_history,
            bg=PANEL,
            fg=FG,
            font=self.ui_font,
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=8)

        self.status_label = tk.Label(bar, text="Start typing to begin…", bg=BG, fg=MUTED, font=self.ui_font)
        self.status_label.pack(side="right")

    # ------------------------------------------------------------------ #
    #  Test lifecycle
    # ------------------------------------------------------------------ #

    def new_test(self):
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None

        self.passage = random.choice(PASSAGES[self.difficulty.get()])
        self.start_time = None
        self.finished = False

        self.passage_text.config(state="normal")
        self.passage_text.delete("1.0", "end")
        self.passage_text.insert("1.0", self.passage)
        self.passage_text.tag_add("pending", "1.0", "end")
        self.passage_text.config(state="disabled")

        self.input_text.config(state="normal")
        self.input_text.delete("1.0", "end")
        self.input_text.focus_set()

        self.time_label.config(text="0.0s")
        self.wpm_label.config(text="0")
        self.acc_label.config(text="100%")
        self.status_label.config(text="Start typing to begin…")
        self._refresh_best()

    def _on_key_press(self, event):
        # Start the timer on the very first real keystroke.
        if self.start_time is None and event.keysym not in (
            "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
            "Caps_Lock", "Tab",
        ):
            self.start_time = time.time()
            self._tick()

    def _tick(self):
        if self.finished or self.start_time is None:
            return
        elapsed = time.time() - self.start_time
        self.time_label.config(text=f"{elapsed:.1f}s")
        self._update_live_stats(elapsed)
        self.timer_job = self.after(100, self._tick)

    def _on_key(self, event):
        if self.finished:
            return

        typed = self.input_text.get("1.0", "end-1c")

        # Prevent typing past the passage length.
        if len(typed) > len(self.passage):
            typed = typed[: len(self.passage)]
            self.input_text.delete("1.0", "end")
            self.input_text.insert("1.0", typed)
            self.input_text.mark_set("insert", "end")

        self._highlight(typed)

        if len(typed) >= len(self.passage) and typed == self.passage:
            self._finish(typed)
        elif self.start_time:
            elapsed = time.time() - self.start_time
            self._update_live_stats(elapsed, typed)

    def _highlight(self, typed):
        self.passage_text.config(state="normal")
        self.passage_text.tag_remove("correct", "1.0", "end")
        self.passage_text.tag_remove("incorrect", "1.0", "end")
        self.passage_text.tag_remove("pending", "1.0", "end")
        self.passage_text.tag_remove("cursor", "1.0", "end")

        for i, ch in enumerate(self.passage):
            start = f"1.0+{i}c"
            end = f"1.0+{i+1}c"
            if i < len(typed):
                tag = "correct" if typed[i] == ch else "incorrect"
                self.passage_text.tag_add(tag, start, end)
            else:
                self.passage_text.tag_add("pending", start, end)

        if len(typed) < len(self.passage):
            cs = f"1.0+{len(typed)}c"
            ce = f"1.0+{len(typed)+1}c"
            self.passage_text.tag_add("cursor", cs, ce)

        self.passage_text.config(state="disabled")

    def _update_live_stats(self, elapsed, typed=None):
        if typed is None:
            typed = self.input_text.get("1.0", "end-1c")
        minutes = max(elapsed / 60, 1e-6)
        words = len(typed) / 5  # standard: 5 chars = 1 word
        wpm = words / minutes
        correct_chars = sum(1 for i, c in enumerate(typed) if i < len(self.passage) and c == self.passage[i])
        accuracy = (correct_chars / len(typed) * 100) if typed else 100
        self.wpm_label.config(text=f"{wpm:.0f}")
        self.acc_label.config(text=f"{accuracy:.0f}%")

    def _finish(self, typed):
        self.finished = True
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None

        elapsed = max(time.time() - self.start_time, 0.01)
        minutes = elapsed / 60
        words = len(self.passage) / 5
        wpm = words / minutes
        correct_chars = sum(1 for i, c in enumerate(typed) if c == self.passage[i])
        incorrect_chars = len(typed) - correct_chars
        accuracy = correct_chars / len(typed) * 100 if typed else 0

        self.time_label.config(text=f"{elapsed:.1f}s")
        self.wpm_label.config(text=f"{wpm:.0f}")
        self.acc_label.config(text=f"{accuracy:.0f}%")
        self.status_label.config(text="✓ Test complete! Press New Test to try again.", fg=GREEN)
        self.input_text.config(state="disabled")

        record = {
            "difficulty": self.difficulty.get(),
            "wpm": round(wpm, 1),
            "accuracy": round(accuracy, 1),
            "time_seconds": round(elapsed, 1),
            "correct_chars": correct_chars,
            "incorrect_chars": incorrect_chars,
            "passage_length": len(self.passage),
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        save_attempt(record)
        self._refresh_best()
        self._show_results_popup(record)

    def _refresh_best(self):
        b = best_wpm(self.difficulty.get())
        self.best_label.config(text=f"{b:.0f}" if b else "-")

    # ------------------------------------------------------------------ #
    #  Popups
    # ------------------------------------------------------------------ #

    def _show_results_popup(self, record):
        win = tk.Toplevel(self, bg=PANEL)
        win.title("Results")
        win.geometry("360x320")
        win.resizable(False, False)
        win.transient(self)
        win.grab_set()

        tk.Label(win, text="🏁 Test Complete", bg=PANEL, fg=ACCENT, font=self.big_font).pack(pady=(20, 10))

        rows = [
            ("Difficulty", record["difficulty"]),
            ("WPM", record["wpm"]),
            ("Accuracy", f"{record['accuracy']}%"),
            ("Time", f"{record['time_seconds']}s"),
            ("Correct chars", record["correct_chars"]),
            ("Incorrect chars", record["incorrect_chars"]),
        ]
        for label, value in rows:
            row = tk.Frame(win, bg=PANEL)
            row.pack(fill="x", padx=30, pady=3)
            tk.Label(row, text=label, bg=PANEL, fg=MUTED, font=self.ui_font).pack(side="left")
            tk.Label(row, text=str(value), bg=PANEL, fg=FG, font=("Segoe UI", 11, "bold")).pack(side="right")

        tk.Button(
            win,
            text="New Test",
            command=lambda: (win.destroy(), self.new_test()),
            bg=ACCENT,
            fg="#0f172a",
            font=self.ui_font,
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
        ).pack(pady=18)

    def show_history(self):
        history = load_history()
        win = tk.Toplevel(self, bg=PANEL)
        win.title("History")
        win.geometry("500x420")
        win.transient(self)

        tk.Label(win, text="📜 Recent Attempts", bg=PANEL, fg=ACCENT, font=self.big_font).pack(pady=(16, 8))

        if not history:
            tk.Label(win, text="No attempts yet — go take a test!", bg=PANEL, fg=MUTED, font=self.ui_font).pack(pady=20)
        else:
            container = tk.Frame(win, bg=PANEL)
            container.pack(fill="both", expand=True, padx=20)

            header = tk.Frame(container, bg=PANEL)
            header.pack(fill="x")
            for text, width in [("Date", 16), ("Diff", 8), ("WPM", 6), ("Acc", 6)]:
                tk.Label(header, text=text, bg=PANEL, fg=MUTED, font=("Segoe UI", 10, "bold"), width=width, anchor="w").pack(side="left")

            for rec in reversed(history[-10:]):
                row = tk.Frame(container, bg=PANEL)
                row.pack(fill="x", pady=2)
                tk.Label(row, text=rec.get("timestamp", "-"), bg=PANEL, fg=FG, font=self.ui_font, width=16, anchor="w").pack(side="left")
                tk.Label(row, text=rec.get("difficulty", "-"), bg=PANEL, fg=FG, font=self.ui_font, width=8, anchor="w").pack(side="left")
                tk.Label(row, text=str(rec.get("wpm", "-")), bg=PANEL, fg=GREEN, font=self.ui_font, width=6, anchor="w").pack(side="left")
                tk.Label(row, text=f"{rec.get('accuracy', '-')}%", bg=PANEL, fg=YELLOW, font=self.ui_font, width=6, anchor="w").pack(side="left")

        btn_frame = tk.Frame(win, bg=PANEL)
        btn_frame.pack(pady=14)
        tk.Button(
            btn_frame, text="Clear History", command=lambda: self._clear_history(win),
            bg=RED, fg="white", font=self.ui_font, relief="flat", padx=12, pady=6, cursor="hand2",
        ).pack(side="left", padx=6)
        tk.Button(
            btn_frame, text="Close", command=win.destroy,
            bg=PANEL, fg=FG, font=self.ui_font, relief="flat", padx=12, pady=6, cursor="hand2",
            highlightbackground=MUTED, highlightthickness=1,
        ).pack(side="left", padx=6)

    def _clear_history(self, win):
        if messagebox.askyesno("Clear History", "Delete all saved attempts? This cannot be undone."):
            try:
                if os.path.exists(HISTORY_FILE):
                    os.remove(HISTORY_FILE)
            except OSError:
                pass
            self._refresh_best()
            win.destroy()


if __name__ == "__main__":
    app = TypingSpeedTest()
    app.mainloop()
