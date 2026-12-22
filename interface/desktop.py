"""LUKA — masaüstü arayüzü (PySide6).

Bileşenler: logo + ad, çalışma durumu, sistem bağlantı göstergeleri,
konuşma geçmişi, komut giriş alanı, başlat/durdur düğmeleri.
Görsel tasarım sade; animasyonlar sonraki fazlarda.
"""
from __future__ import annotations

import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from config import settings
from core.assistant import Assistant

BG = "#0d1117"
PANEL = "#161b22"
BORDER = "#30363d"
TEXT = "#c9d1d9"
MUTED = "#8b949e"
GREEN = "#3fb950"
RED = "#f85149"
ACCENT = "#7ee787"


class StatusDot(QLabel):
    """Küçük renkli durum noktası."""

    def __init__(self, text: str, color: str = GREEN) -> None:
        super().__init__("●")
        self.setStyleSheet(f"color: {color}; font-size: 11px;")
        self.text = text
        self.setToolTip(text)

    def set_state(self, color: str, tooltip: str = "") -> None:
        self.setStyleSheet(f"color: {color}; font-size: 11px;")
        if tooltip:
            self.setToolTip(tooltip)


class DesktopApp:
    def __init__(self, assistant: Assistant | None = None, speak: bool = False) -> None:
        self.assistant = assistant or Assistant()
        self.speak = speak
        self.running = False
        self.app: QApplication | None = None

    # --- pencere -------------------------------------------------------------
    def build(self) -> QWidget:
        self.app = QApplication.instance() or QApplication(sys.argv)

        window = QWidget()
        window.setWindowTitle(f"{settings.ASSISTANT_NAME} — kişisel asistan")
        window.resize(780, 600)
        window.setStyleSheet(f"background-color: {BG};")

        root = QVBoxLayout(window)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # --- üst bar: logo + ad + durum ---
        header = QHBoxLayout()
        logo = QLabel("◆")
        logo.setStyleSheet(f"color: {ACCENT}; font-size: 26px;")
        header.addWidget(logo)

        title_box = QVBoxLayout()
        title = QLabel(settings.ASSISTANT_NAME.upper())
        title.setFont(QFont("Segoe UI", 17, QFont.Bold))
        title.setStyleSheet(f"color: {TEXT};")
        title_box.addWidget(title)

        subtitle = QLabel("Kişisel asistan — Core Prototype")
        subtitle.setStyleSheet(f"color: {MUTED}; font-size: 10px;")
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch(1)

        self.state_label = QLabel("Durduruldu")
        self.state_label.setStyleSheet(f"color: {MUTED}; font-size: 12px;")
        header.addWidget(self.state_label)
        self.state_dot = StatusDot("Durduruldu", RED)
        header.addWidget(self.state_dot)
        root.addLayout(header)

        # --- bağlantı göstergeleri ---
        indicators = QHBoxLayout()
        indicators.setSpacing(14)
        self.ind_core = self._indicator("Core", "modül yöneticisi")
        self.ind_cmd = self._indicator("Komut sistemi", "niyet algılama")
        self.ind_ses = self._indicator("Oturum yönetimi", "aktif oturum")
        self.ind_gui = self._indicator("Masaüstü arayüzü", "PySide6")
        for w in (self.ind_core, self.ind_cmd, self.ind_ses, self.ind_gui):
            indicators.addWidget(w)
        indicators.addStretch(1)
        root.addLayout(indicators)

        # --- konuşma geçmişi ---
        self.history = QTextEdit()
        self.history.setReadOnly(True)
        self.history.setStyleSheet(
            f"QTextEdit {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 8px; padding: 10px; font-family: 'Segoe UI'; font-size: 12px; }}"
        )
        root.addWidget(self.history, 1)

        # --- giriş satırı ---
        row = QHBoxLayout()
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Bir komut yaz…  (örn. Chrome'u aç)")
        self.entry.setStyleSheet(
            f"QLineEdit {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 8px; padding: 9px; font-size: 12px; }}"
        )
        self.entry.returnPressed.connect(self.send)
        row.addWidget(self.entry, 1)

        self.send_button = QPushButton("Gönder")
        self.send_button.setStyleSheet(
            f"QPushButton {{ background-color: #238636; color: white; border: none; border-radius: 8px;"
            f" padding: 9px 16px; font-weight: bold; }}"
            f"QPushButton:hover {{ background-color: #2ea043; }}"
        )
        self.send_button.clicked.connect(self.send)
        row.addWidget(self.send_button)
        root.addLayout(row)

        # --- başlat / durdur ---
        buttons = QHBoxLayout()
        self.start_button = QPushButton("Başlat")
        self.start_button.setStyleSheet(
            f"QPushButton {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 8px; padding: 8px 18px; }}"
            f"QPushButton:hover {{ border-color: {ACCENT}; }}"
        )
        self.start_button.clicked.connect(self.start)
        buttons.addWidget(self.start_button)

        self.stop_button = QPushButton("Durdur")
        self.stop_button.setStyleSheet(
            f"QPushButton {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 8px; padding: 8px 18px; }}"
            f"QPushButton:hover {{ border-color: {RED}; }}"
        )
        self.stop_button.clicked.connect(self.stop)
        buttons.addWidget(self.stop_button)
        buttons.addStretch(1)
        root.addLayout(buttons)

        self.entry.setEnabled(False)
        self.send_button.setEnabled(False)

        # idle sayaç (hareketsizlik)
        self._idle_timer = QTimer(window)
        self._idle_timer.timeout.connect(self._check_idle)
        return window

    @staticmethod
    def _indicator(name: str, tip: str) -> QLabel:
        label = QLabel(f"● {name}")
        label.setStyleSheet(f"color: {MUTED}; font-size: 10px;")
        label.setToolTip(tip)
        return label

    # --- oturum --------------------------------------------------------------
    def start(self) -> None:
        self.running = True
        if not self.assistant.sessions.is_active:
            self.assistant.sessions.start()
        self.state_label.setText("Çalışıyor")
        self.state_label.setStyleSheet(f"color: {GREEN}; font-size: 12px;")
        self.state_dot.set_state(GREEN, "Çalışıyor")
        self.entry.setEnabled(True)
        self.send_button.setEnabled(True)
        self.entry.setFocus()
        self._refresh_indicators()
        self._append(settings.ASSISTANT_NAME, "Hazırım efendim.")
        self._idle_timer.start(5000)

    def stop(self) -> None:
        self.running = False
        self.assistant.sessions.close()
        self.state_label.setText("Durduruldu")
        self.state_label.setStyleSheet(f"color: {MUTED}; font-size: 12px;")
        self.state_dot.set_state(RED, "Durduruldu")
        self.entry.setEnabled(False)
        self.send_button.setEnabled(False)
        self._idle_timer.stop()
        self._append(settings.ASSISTANT_NAME, "Görüşmek üzere efendim.")

    def _refresh_indicators(self) -> None:
        active = self.assistant.sessions.is_active
        for w in (self.ind_core, self.ind_cmd, self.ind_ses, self.ind_gui):
            w.setStyleSheet(f"color: {GREEN if active else MUTED}; font-size: 10px;")

    def _check_idle(self) -> None:
        if self.assistant.sessions.check_idle():
            self.stop()
            self._append(settings.ASSISTANT_NAME, "Hareketsizlik nedeniyle oturum kapatıldı.")

    # --- giriş ---------------------------------------------------------------
    def send(self) -> None:
        if not self.running:
            return
        text = self.entry.text().strip()
        if not text:
            return
        self.entry.clear()
        self._append("Sen", text)
        reply = self.assistant.handle_input(text)
        self._append(settings.ASSISTANT_NAME, reply)
        if not self.assistant.sessions.is_active:
            self.stop()
        elif self.speak:
            try:
                from voice.text_to_speech import speak as say

                say(reply)
            except Exception:
                pass

    def _append(self, speaker: str, text: str) -> None:
        color = ACCENT if speaker == settings.ASSISTANT_NAME else MUTED
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
        self.history.append(f'<span style="color:{color}; font-weight:bold;">{speaker}:</span> {safe}')

    def run(self) -> None:
        window = self.build()
        window.show()
        self.start()
        self.app.exec()


if __name__ == "__main__":
    DesktopApp().run()
