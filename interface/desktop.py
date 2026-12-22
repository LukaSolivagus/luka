"""LUKA — masaüstü arayüzü.

Tkinter (Python ile gelir) ile basit bir pencere: durum, yanıt alanı, giriş kutusu.
Sesli yanıt açıkken yanıt ayrıca okunur (voice/text_to_speech).
"""
from __future__ import annotations

import threading

from config import settings
from core.assistant import Assistant


class DesktopApp:
    def __init__(self, assistant: Assistant | None = None, speak: bool = False) -> None:
        self.assistant = assistant or Assistant()
        self.speak = speak
        self.root = None

    def run(self) -> None:
        import tkinter as tk
        from tkinter import scrolledtext

        root = tk.Tk()
        self.root = root
        root.title(f"{settings.ASSISTANT_NAME} — kişisel asistan")
        root.geometry("720x520")
        root.configure(bg="#0d1117")

        header = tk.Label(
            root, text=settings.ASSISTANT_NAME,
            font=("Segoe UI", 18, "bold"), fg="#7ee787", bg="#0d1117",
        )
        header.pack(pady=(12, 4))

        status = tk.Label(
            root, text="Hazır", font=("Segoe UI", 9), fg="#8b949e", bg="#0d1117",
        )
        status.pack()

        chat = scrolledtext.ScrolledText(
            root, wrap="word", font=("Segoe UI", 11),
            bg="#161b22", fg="#c9d1d9", insertbackground="#c9d1d9",
            relief="flat", padx=12, pady=10,
        )
        chat.pack(fill="both", expand=True, padx=12, pady=10)
        chat.configure(state="disabled")

        entry_row = tk.Frame(root, bg="#0d1117")
        entry_row.pack(fill="x", padx=12, pady=(0, 12))

        entry = tk.Entry(
            entry_row, font=("Segoe UI", 12), bg="#161b22", fg="#c9d1d9",
            insertbackground="#c9d1d9", relief="flat",
        )
        entry.pack(side="left", fill="x", expand=True, ipady=8)
        entry.focus_set()

        def append(speaker: str, text: str) -> None:
            chat.configure(state="normal")
            chat.insert("end", f"{speaker}: {text}\n")
            chat.see("end")
            chat.configure(state="disabled")

        def send(_event=None) -> None:
            text = entry.get().strip()
            if not text:
                return
            entry.delete(0, "end")
            append("Sen", text)
            status.configure(text="Düşünüyor…")
            reply = self.assistant.handle_input(text)
            append(settings.ASSISTANT_NAME, reply)
            status.configure(text="Hazır")
            if self.speak:
                threading.Thread(target=_speak, args=(reply,), daemon=True).start()

        def _speak(text: str) -> None:
            try:
                from voice.text_to_speech import speak as say

                say(text)
            except Exception:
                pass

        tk.Button(
            entry_row, text="Gönder", command=send,
            font=("Segoe UI", 10, "bold"), bg="#238636", fg="white",
            relief="flat", padx=14, pady=8, activebackground="#2ea043",
        ).pack(side="left", padx=(8, 0))

        entry.bind("<Return>", send)
        root.bind("<Escape>", lambda _e: root.destroy())
        root.mainloop()


if __name__ == "__main__":
    DesktopApp().run()
