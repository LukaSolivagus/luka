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
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QTabWidget,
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
        if assistant is None:
            from ai.ai_manager import AIManager
            from memory.memory_manager import MemoryManager

            assistant = Assistant(memory=MemoryManager(), ai=AIManager())
        self.assistant = assistant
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

        # --- Faz 5: yönetim paneli (sekmeler) ---
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(
            f"QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 8px; }}"
            f"QTabBar::tab {{ background: {PANEL}; color: {MUTED}; padding: 7px 14px;"
            f" border-top-left-radius: 6px; border-top-right-radius: 6px; }}"
            f"QTabBar::tab:selected {{ background: {ACCENT}; color: #0d1117; font-weight: bold; }}"
        )
        self.tabs.addTab(self._build_status_tab(), "Sistem Durumu")
        self.tabs.addTab(self._build_memory_tab(), "Hafıza")
        self.tabs.addTab(self._build_tasks_tab(), "Görevler")
        self.tabs.addTab(self._build_settings_tab(), "Ayarlar")
        root.addWidget(self.tabs)

        # idle sayaç (hareketsizlik)
        self._idle_timer = QTimer(window)
        self._idle_timer.timeout.connect(self._check_idle)
        return window

    # --- Faz 5: yönetim panelleri -------------------------------------------
    def _build_status_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setStyleSheet(
            f"QTextEdit {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 8px; padding: 8px; font-size: 12px; }}"
        )
        lay.addWidget(self.status_text)
        btn = QPushButton("Yenile")
        btn.setStyleSheet(
            f"QPushButton {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 8px; padding: 6px 14px; }}"
        )
        btn.clicked.connect(self._refresh_status_tab)
        lay.addWidget(btn)
        self._refresh_status_tab()
        return w

    def _build_memory_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        self.memory_text = QTextEdit()
        self.memory_text.setReadOnly(True)
        self.memory_text.setStyleSheet(
            f"QTextEdit {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 8px; padding: 8px; font-size: 12px; }}"
        )
        lay.addWidget(self.memory_text)
        row = QHBoxLayout()
        for label, slot in (("Yenile", self._refresh_memory_tab),
                            ("Yedekle", self._backup_memory),
                            ("Kayıtları Temizle", self._clear_memory)):
            b = QPushButton(label)
            b.setStyleSheet(
                f"QPushButton {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
                f" border-radius: 8px; padding: 6px 14px; }}"
            )
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self._refresh_memory_tab()
        return w

    def _build_tasks_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        self.tasks_text = QTextEdit()
        self.tasks_text.setReadOnly(True)
        self.tasks_text.setStyleSheet(
            f"QTextEdit {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 8px; padding: 8px; font-size: 12px; }}"
        )
        lay.addWidget(self.tasks_text)
        btn = QPushButton("Yenile")
        btn.setStyleSheet(
            f"QPushButton {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 8px; padding: 6px 14px; }}"
        )
        btn.clicked.connect(self._refresh_tasks_tab)
        lay.addWidget(btn)
        self._refresh_tasks_tab()
        return w

    def _build_settings_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)

        # yapay zekâ modeli
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Yapay zekâ modeli:"))
        self.model_combo = QComboBox()
        self.model_combo.addItems(self._available_models())
        self.model_combo.setStyleSheet(
            f"QComboBox {{ background-color: {PANEL}; color: {TEXT}; border: 1px solid {BORDER};"
            f" border-radius: 6px; padding: 5px; }}"
        )
        row1.addWidget(self.model_combo, 1)
        lay.addLayout(row1)

        # ses ayarları
        row2 = QHBoxLayout()
        self.voice_check = QCheckBox("Sesli yanıt")
        self.voice_check.setChecked(bool(settings.VOICE_ENABLED))
        self.voice_check.setStyleSheet(f"color: {TEXT};")
        row2.addWidget(self.voice_check)
        row2.addWidget(QLabel("Ses seviyesi:"))
        self.volume_slider = QSlider()
        self.volume_slider.setOrientation(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(60)
        self.volume_slider.setFixedWidth(160)
        row2.addWidget(self.volume_slider)
        row2.addStretch(1)
        lay.addLayout(row2)

        # uygula
        apply_btn = QPushButton("Ayarları Uygula")
        apply_btn.setStyleSheet(
            f"QPushButton {{ background-color: #238636; color: white; border: none;"
            f" border-radius: 8px; padding: 8px 18px; font-weight: bold; }}"
        )
        apply_btn.clicked.connect(self._apply_settings)
        lay.addWidget(apply_btn)

        self.settings_note = QLabel("")
        self.settings_note.setStyleSheet(f"color: {MUTED}; font-size: 11px;")
        lay.addWidget(self.settings_note)
        lay.addStretch(1)
        return w

    @staticmethod
    def _available_models() -> list[str]:
        """Yerel Ollama modelleri + yapılandırılmış bulut modeli."""
        models: list[str] = []
        try:
            from ai.local_ai import LocalAI

            models = list(LocalAI().models())
        except Exception:
            models = []
        if settings.CLOUD_AI_MODEL:
            models.append(settings.CLOUD_AI_MODEL)
        if not models:
            models = [settings.LOCAL_AI_MODEL or "llama3.2"]
        return models

    def _refresh_status_tab(self) -> None:
        try:
            from tools import process_manager

            snap = process_manager.snapshot(top=5)
            lines = [process_manager.report(snap), ""]
            lines.append("En çok bellek kullanan süreçler:")
            for p in snap.top:
                lines.append(f"• {p.name} — {p.memory_mb} MB")
            lines.append("")
            lines.append(f"Oturum: {self.assistant.sessions.current.id if self.assistant.sessions.current else '-'}")
            from security.audit import audit

            lines.append("")
            lines.append("Son işlemler:")
            for e in audit.tail(5):
                lines.append(f"• {e['time']} — {e['action']} ({e['decision']})")
            self.status_text.setPlainText("\n".join(lines))
        except Exception as exc:
            self.status_text.setPlainText(f"Durum okunamadı: {exc}")

    def _refresh_memory_tab(self) -> None:
        try:
            rows = self.assistant.memory.all(50) if self.assistant.memory else []
            if not rows:
                self.memory_text.setPlainText("Hafızada kayıt yok efendim.")
                return
            lines = [f"• ({r.get('kind', 'info')}) {r['content']}" for r in rows]
            self.memory_text.setPlainText(f"Hafızadaki kayıtlar ({len(rows)}):\n" + "\n".join(lines))
        except Exception as exc:
            self.memory_text.setPlainText(f"Hafıza okunamadı: {exc}")

    def _backup_memory(self) -> None:
        try:
            from security import backup as backup_mod

            info = backup_mod.backup_database()
            self.memory_text.append("\n" + (f"Yedeklendi: {info.name}" if info else "Yedeklenemedi."))
        except Exception as exc:
            self.memory_text.append(f"\nYedek hatası: {exc}")

    def _clear_memory(self) -> None:
        try:
            if self.assistant.memory:
                self.assistant.memory.forget_all()
            self._refresh_memory_tab()
        except Exception as exc:
            self.memory_text.setPlainText(f"Temizlenemedi: {exc}")

    def _refresh_tasks_tab(self) -> None:
        try:
            from automation.task_manager import tasks as task_manager

            lines = [f"• [{t.priority}] {t.title} — {t.status}" for t in task_manager.items]
            if not lines:
                lines = ["Henüz görev yok efendim."]
            self.tasks_text.setPlainText("Görevler:\n" + "\n".join(lines))
        except Exception as exc:
            self.tasks_text.setPlainText(f"Görevler okunamadı: {exc}")

    def _apply_settings(self) -> None:
        model = self.model_combo.currentText()
        try:
            settings.LOCAL_AI_MODEL = model
            settings.VOICE_ENABLED = bool(self.voice_check.isChecked())
            if self.assistant.ai is not None:
                self.assistant.ai.local_model = model
            self.speak = bool(self.voice_check.isChecked())
            self.settings_note.setText(f"Uygulandı: model={model}, ses={'açık' if self.speak else 'kapalı'}")
        except Exception as exc:
            self.settings_note.setText(f"Ayar uygulanamadı: {exc}")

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
