"""
Nova Prank Screen - a harmless, consensual joke.

A standalone window that fills the screen with a fake "you've been hacked" scene (fake file-encryption
bars, a scrolling fake terminal, a glitching red title and a siren beep) and then reveals itself as a
joke. It never touches a real file, a real setting or anything outside its own window, and it needs
someone to actually run it - it is not hidden inside anything else and it does not install itself or
run again on its own.

End it any time with Escape, or just wait: it reveals itself on its own after a while.
"""
from __future__ import annotations

import random
import sys
import threading
import time
import tkinter as tk
from tkinter import font as tkfont

AUTO_REVEAL_SECONDS = 20.0

TERMINAL_LINES = [
    "root@device:~$ sudo override --firewall=off",
    "scanning ports... 22 23 80 443 3389 OPEN",
    "extracting credentials.db ................. ok",
    "uploading browser_history.zip to 10.13.37.2",
    "disabling antivirus service ............... ok",
    "enumerating photos/ (1,204 files found)",
    "keylogger.sys injected into explorer.exe",
    "webcam0: stream started",
    "encrypting shadow volume .................. 42%",
    "contacting command server ................. timeout, retrying",
]
SUBTITLES = [
    "Unauthorized access detected - encrypting local files",
    "Webcam access granted - recording started",
    "Sending your files to a remote server",
    "Do not turn off your computer",
]
BAR_LABELS = ["drive_c/", "user/pictures/", "webcam.feed"]


def _beep_loop(stop: threading.Event) -> None:
    """A siren: two tones alternating. winsound is Windows-only, which matches this build."""
    try:
        import winsound
    except ImportError:
        return
    low, high = 420, 860
    while not stop.is_set():
        for freq in (low, high):
            if stop.is_set():
                return
            try:
                winsound.Beep(freq, 140)
            except RuntimeError:
                return


class PrankWindow:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Nova Prank Screen")
        self.root.configure(bg="#050506")
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.config(cursor="none")

        self.stop_audio = threading.Event()
        self.revealed = False

        self.canvas = tk.Canvas(self.root, bg="#050506", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.title_font = tkfont.Font(family="Segoe UI", size=46, weight="bold")
        self.sub_font = tkfont.Font(family="Consolas", size=14)
        self.term_font = tkfont.Font(family="Consolas", size=11)
        self.big_font = tkfont.Font(family="Segoe UI", size=28)
        self.body_font = tkfont.Font(family="Segoe UI", size=13)

        self.bars = {label: 0.0 for label in BAR_LABELS}
        self.term_log: list[str] = []
        self.sub_index = 0
        self.tick = 0

        self.root.bind("<Escape>", lambda e: self.reveal())
        self.root.bind("<Key>", self._on_key)
        self.root.bind("<Button>", lambda e: None)  # clicks don't end it early - only Escape or the timer

        threading.Thread(target=_beep_loop, args=(self.stop_audio,), daemon=True).start()
        self.root.after(200, self._tick)
        self.root.after(int(AUTO_REVEAL_SECONDS * 1000), self.reveal)

    def _on_key(self, event: tk.Event) -> None:
        if event.keysym == "Escape":
            self.reveal()

    # ------------------------------------------------------------------ the scare screen
    def _tick(self) -> None:
        if self.revealed:
            return
        self.tick += 1
        w = self.root.winfo_width() or self.root.winfo_screenwidth()
        h = self.root.winfo_height() or self.root.winfo_screenheight()
        c = self.canvas
        c.delete("all")

        # flickering red vignette
        flash = abs((self.tick % 20) - 10) / 10.0
        vignette = f"#{int(0x15 + flash * 0x30):02x}0a0a"
        c.create_rectangle(0, 0, w, h, fill=vignette, outline="")

        cx = w // 2
        c.create_text(cx, h * 0.18, text="\U0001F480", font=("Segoe UI Emoji", 52), fill="#ff2d3d")

        title = "SYSTEM COMPROMISED"
        jitter = random.randint(-2, 2) if self.tick % 2 == 0 else 0
        c.create_text(cx + jitter, h * 0.30, text=title, font=self.title_font, fill="#ff2d3d")
        if self.tick % 3 == 0:
            c.create_text(cx + 3, h * 0.30 + 2, text=title, font=self.title_font, fill="#39ff6a", stipple="gray50")

        if self.tick % 18 == 0:
            self.sub_index = (self.sub_index + 1) % len(SUBTITLES)
        c.create_text(cx, h * 0.38, text=SUBTITLES[self.sub_index].upper(), font=self.sub_font, fill="#ffb020")

        # fake progress bars
        bar_w, bar_h, gap = min(520, int(w * 0.5)), 10, 46
        top = h * 0.46
        for i, label in enumerate(BAR_LABELS):
            self.bars[label] = min(100.0, self.bars[label] + random.uniform(2, 7))
            y = top + i * gap
            x0 = cx - bar_w // 2
            c.create_text(x0, y - 14, text=label, anchor="w", font=self.term_font, fill="#8a9a8f")
            pct = f"{int(self.bars[label])}%"
            c.create_text(x0 + bar_w, y - 14, text=pct, anchor="e", font=self.term_font, fill="#8a9a8f")
            c.create_rectangle(x0, y, x0 + bar_w, y + bar_h, fill="#1a1a1a", outline="")
            fill_w = bar_w * self.bars[label] / 100.0
            c.create_rectangle(x0, y, x0 + fill_w, y + bar_h, fill="#ff2d3d", outline="")

        # fake terminal
        if self.tick % 6 == 0:
            self.term_log.append(random.choice(TERMINAL_LINES))
            self.term_log = self.term_log[-7:]
        term_top = top + len(BAR_LABELS) * gap + 30
        term_w = min(620, int(w * 0.6))
        term_h = 150
        x0 = cx - term_w // 2
        c.create_rectangle(x0, term_top, x0 + term_w, term_top + term_h, fill="#0a0d0a", outline="#1f3a28")
        for i, line in enumerate(self.term_log):
            c.create_text(x0 + 10, term_top + 10 + i * 19, text=line, anchor="w", font=self.term_font, fill="#39ff6a")

        self.root.after(140, self._tick)

    # ------------------------------------------------------------------ the reveal
    def reveal(self) -> None:
        if self.revealed:
            return
        self.revealed = True
        self.stop_audio.set()
        self.root.config(cursor="arrow")
        c = self.canvas
        c.delete("all")
        w = self.root.winfo_width() or self.root.winfo_screenwidth()
        h = self.root.winfo_height() or self.root.winfo_screenheight()
        c.create_rectangle(0, 0, w, h, fill="#06100a", outline="")
        cx, cy = w // 2, h // 2
        c.create_text(cx, cy - 90, text="\U0001F602", font=("Segoe UI Emoji", 46))
        c.create_text(cx, cy - 20, text="Gotcha.", font=self.big_font, fill="#39ff6a")
        message = (
            "Relax - this was a harmless prank from a friend.\n"
            "Nothing on this computer was touched, nothing was\n"
            "encrypted, and nothing was sent anywhere.\n\n"
            "Press Escape or close this window to exit."
        )
        c.create_text(cx, cy + 50, text=message, font=self.body_font, fill="#d7ded9", justify="center")
        self.root.bind("<Escape>", lambda e: self.root.destroy())
        self.root.bind("<Key>", lambda e: self.root.destroy())
        self.root.bind("<Button>", lambda e: self.root.destroy())

    def run(self) -> None:
        self.root.mainloop()
        self.stop_audio.set()


def main(argv: list[str]) -> int:
    if "--version" in argv:
        print("Nova Prank Screen 1.0.0")
        return 0
    if "--selftest" in argv:
        # used by CI: build the window and tear it down without ever showing it, to prove it starts cleanly
        win = PrankWindow()
        win.root.after(400, win.root.destroy)
        win.run()
        return 0
    PrankWindow().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
