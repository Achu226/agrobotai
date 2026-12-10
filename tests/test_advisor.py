from src.ai_advisor import generate_advice


def _ok_module(name="ok", score=80, confidence=90):
    return {
        "ok": True,
        "display_name": name,
        "raw_class": name,
        "status": "ok",
        "score": score,
        "confidence": confidence,
        "confidence_raw": confidence / 100.0,
        "is_healthy_class": False,
        "error": None,
    }


class _RecordingOpenAI:
    """Stands in for openai.OpenAI: records the model asked for, then fails so the code uses its fallback."""
    models: list = []

    def __init__(self, **kwargs):
        self.chat = self
        self.completions = self

    def create(self, model, **kwargs):
        _RecordingOpenAI.models.append(model)
        raise ConnectionError("offline in tests")


def test_local_advice_and_chat_use_the_advisor_model(monkeypatch):
    # agri-qwen:7b wrote meaningless Tamil; on the local Ollama both paths must use ADVISOR_MODEL (gemma3:4b)
    import openai

    from src.multilingual_chatbot import MultilingualFarmingAssistant

    _RecordingOpenAI.models = []
    monkeypatch.setattr(openai, "OpenAI", _RecordingOpenAI)
    monkeypatch.setattr("src.config.OPENAI_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("OPENAI_API_KEY", "ollama")
    monkeypatch.setattr("src.ai_advisor.ADVISOR_MODEL", "advice-model")
    monkeypatch.setattr("src.multilingual_chatbot.ADVISOR_MODEL", "advice-model")
    disease = _ok_module("Tomato Early Blight", 40, 95)
    ndre = {"ok": True, "value": 0.7, "status": "Healthy", "score": 70, "error": None}
    overall = {"ok": True, "overall_score": 60, "overall_status": "MILD STRESS", "assessment_confidence": "High",
               "failed_modules": []}
    generate_advice("Tomato", _ok_module("No Pest", 100, 90), disease, ndre, ndre, overall)
    MultilingualFarmingAssistant(language="ta").ask_question("தக்காளி இலைக்கருகல்?")
    assert _RecordingOpenAI.models and set(_RecordingOpenAI.models) == {"advice-model"}


def test_advisor_falls_back_without_api_key(monkeypatch):
    monkeypatch.setattr("src.ai_advisor.OPENAI_API_KEY", "")
    monkeypatch.setattr("src.config.OPENAI_BASE_URL", "https://api.openai.com/v1")
    pest = _ok_module("Aphids", 40, 88)
    disease = _ok_module("Tomato Healthy", 95, 91)
    disease["is_healthy_class"] = True
    ndre = {"ok": True, "value": 0.7, "status": "Healthy", "score": 70, "error": None}
    cri = {"ok": True, "value": 0.4, "status": "Moderate", "score": 60, "error": None}
    overall = {
        "ok": True,
        "overall_score": 68.5,
        "overall_status": "MILD STRESS",
        "assessment_confidence": "High",
        "failed_modules": [],
    }
    advice = generate_advice("Tomato", pest, disease, ndre, cri, overall)
    assert advice["ok"] is True
    assert advice["emergency_actions"]
    assert advice["schedule"]
    assert advice["pest_disease_control"]
    assert advice["safety"]
    assert advice["source"].startswith("fallback")
