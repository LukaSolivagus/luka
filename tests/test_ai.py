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


def test_router_basit_istek_yerel():
    from ai import model_router

    d = model_router.choose("merhaba", local_ok=True, cloud_ok=True, online=True, prefer_local=False)
    assert d.provider == "local" and d.reason == "basit görev"


def test_router_karmasik_istek_bulut():
    from ai import model_router

    d = model_router.choose("bu kodu analiz et ve detaylı açıkla", local_ok=True, cloud_ok=True,
                            online=True, prefer_local=False)
    assert d.provider == "cloud" and d.complex_task is True


def test_router_internet_yoksa_yerel():
    from ai import model_router

    d = model_router.choose("detaylı analiz yap", local_ok=True, cloud_ok=True, online=False, prefer_local=False)
    assert d.provider == "local" and d.reason == "internet yok"


def test_router_gizli_istek_buluta_gitmez():
    from ai import model_router

    d = model_router.choose("şifremi detaylı analiz et", local_ok=True, cloud_ok=True, online=True, prefer_local=False)
    assert d.provider == "local" and d.reason == "gizli içerik"


def test_router_yerel_yoksa_bulut():
    from ai import model_router

    d = model_router.choose("merhaba", local_ok=False, cloud_ok=True, online=True)
    assert d.provider == "cloud"


def test_router_hic_saglayici_yok():
    from ai import model_router

    assert model_router.choose("merhaba", local_ok=False, cloud_ok=False).provider == "none"


def test_cevap_temizleme():
    from ai import response_handler

    raw = "**Merhaba** efendim.\n\n- bir\n- iki\n\n```python\nprint(1)\n```"
    out = response_handler.clean(raw)
    assert "**" not in out and "• bir" in out and "print(1)" in out


def test_sesli_cevap_kisaltma():
    from ai import response_handler

    long_text = "Bu bir cümledir. " * 60
    out = response_handler.for_voice(long_text)
    assert len(out) <= 420 and "•" not in out


def test_sistem_talimati_kurulur():
    from ai import prompts

    msgs = prompts.build_messages([{"role": "user", "content": "selam"}], "saat kaç", system="S")
    assert msgs[0] == {"role": "system", "content": "S"}
    assert msgs[-1]["content"] == "saat kaç"
    assert len(msgs) == 3


def test_gecmis_sinirlanir():
    from ai import prompts

    hist = [{"role": "user", "content": str(i)} for i in range(20)]
    msgs = prompts.build_messages(hist, "son", system="S")
    assert len(msgs) == 10  # system + 8 geçmiş + user


def test_ai_manager_gecmisi_hatirlar():
    class FakeLocal:
        model = "x"

        def available(self):
            return True

        def models(self):
            return ["llama3.2:latest"]

        def ask(self, prompt, system=None, timeout=None):
            return f"cevap: {prompt}"

    mgr = AIManager(local=FakeLocal(), cloud=object(), enabled=True, allow_cloud=False)
    assert mgr.answer("merhaba") == "cevap: merhaba"
    assert mgr.last_provider == "local"
    assert mgr.history[-1]["content"] == "cevap: merhaba"
    assert mgr.history[-2]["role"] == "user"
    mgr.clear_history()
    assert mgr.history == []


def test_ai_manager_bulut_hatasi_yerele_duser():
    class FakeLocal:
        model = "x"

        def available(self):
            return True

        def models(self):
            return ["llama3.2:latest"]

        def ask(self, prompt, system=None, timeout=None):
            return "yerelden geldi"

    class FakeCloud:
        def available(self):
            return True

        def ask(self, prompt, system=None):
            return None

    mgr = AIManager(local=FakeLocal(), cloud=FakeCloud(), enabled=True, allow_cloud=True)
    mgr.local.available = lambda: True
    # yönlendiriciyi buluta zorla
    from ai import model_router

    orig = model_router.choose
    model_router.choose = lambda *a, **k: model_router.RouteDecision("cloud", "test", True)
    try:
        assert mgr.answer("detaylı analiz yap") == "yerelden geldi"
        assert mgr.last_provider == "local"
    finally:
        model_router.choose = orig
