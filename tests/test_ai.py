from ai.ai_manager import AIManager


class FakeLocal:
    def __init__(self, models, answer="yerel yanıt"):
        self.models_installed = models
        self.answer_text = answer
        self.model = ""

    def available(self):
        return bool(self.models_installed)

    def models(self):
        return list(self.models_installed)

    def ask(self, prompt, system=None, timeout=None):
        return self.answer_text if self.model == "llama3.2:latest" else None


class FakeCloud:
    def __init__(self, ok=True):
        self.ok = ok

    def available(self):
        return self.ok

    def ask(self, prompt, system=None):
        return "bulut yanıtı"


def test_ai_kapaliysa_mesaj_doner():
    mgr = AIManager(local=FakeLocal([]), cloud=FakeCloud(), enabled=False)
    assert "kapalı" in mgr.answer("selam").lower()


def test_yerel_model_secimi():
    mgr = AIManager(local=FakeLocal(["qwen3.5:4b", "llama3.2:latest"]), cloud=FakeCloud(), enabled=True)
    assert mgr.answer("selam") == "yerel yanıt"
    assert mgr.last_provider == "local"


def test_yerel_yoksa_bulut():
    mgr = AIManager(local=FakeLocal([]), cloud=FakeCloud(), enabled=True)
    assert mgr.answer("selam") == "bulut yanıtı"
    assert mgr.last_provider == "cloud"


def test_hicbiri_yoksa_anlamli_mesaj():
    mgr = AIManager(local=FakeLocal([]), cloud=FakeCloud(ok=False), enabled=True)
    assert "kullanılamıyor" in mgr.answer("selam").lower()
