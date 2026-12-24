import requests
import pytest
from services.assistant import OllamaError, check_ollama, generate, generate_structured
class Response:
    def __init__(self, payload): self.payload = payload
    def raise_for_status(self): pass
    def json(self): return self.payload
def test_available_server_and_required_model(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Response({"models": [{"name": "qwen2.5:7b"}]}))
    result = check_ollama()
    assert result.available and result.model_available
def test_missing_model(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Response({"models": []}))
    result = check_ollama()
    assert result.available and not result.model_available
def test_connection_failure(monkeypatch):
    def fail(*a, **k): raise requests.ConnectionError()
    monkeypatch.setattr(requests, "get", fail)
    assert not check_ollama().available
def test_timeout(monkeypatch):
    def fail(*a, **k): raise requests.Timeout()
    monkeypatch.setattr(requests, "get", fail)
    assert "timed out" in check_ollama().message
def test_invalid_model_payload(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Response({"models": "wrong"}))
    assert not check_ollama().available
    monkeypatch.setattr(requests, "get", lambda *a, **k: Response([]))
    assert not check_ollama().available
def test_generation_options_and_malformed_response(monkeypatch):
    captured = {}
    def post(url, **kwargs):
        captured.update(kwargs)
        return Response({"response": "412 mm and 5.2 tonnes per hectare"})
    monkeypatch.setattr(requests, "post", post)
    assert generate("412 mm", language="Urdu")["response"].startswith("412")
    assert captured["json"]["options"] == {"num_ctx": 2048, "num_predict": 300}
    monkeypatch.setattr(requests, "post", lambda *a, **k: Response({"bad": True}))
    with pytest.raises(OllamaError, match="malformed"):
        generate("test")

def test_remote_or_non_http_endpoints_are_rejected_without_network(monkeypatch):
    calls=[]
    monkeypatch.setattr(requests,"post",lambda *a,**k:calls.append(a))
    for url in ("https://127.0.0.1:11434", "http://example.com:11434", "http://127.0.0.1:11434/elsewhere", "http://user@127.0.0.1:11434"):
        with pytest.raises(OllamaError): generate_structured("{}",output_schema={},base_url=url)
    assert calls==[]

def test_structured_generation_is_deterministic_and_does_not_follow_redirects(monkeypatch):
    captured={}
    def post(url,**kwargs):
        captured["url"]=url; captured.update(kwargs); return Response({"response":"{}"})
    monkeypatch.setattr(requests,"post",post)
    schema={"type":"object"}
    assert generate_structured("private prompt",output_schema=schema,model="qwen2.5:7b")["response"]=="{}"
    assert captured["allow_redirects"] is False
    assert captured["json"]["model"]=="qwen2.5:7b"
    assert captured["json"]["format"]==schema
    assert captured["json"]["options"]=={"num_ctx":4096,"num_predict":300,"temperature":0}
    monkeypatch.setattr(requests,"post",lambda *a,**k:type("Redirect",(),{"status_code":307})())
    with pytest.raises(OllamaError,match="redirect"):
        generate_structured("{}",output_schema=schema)

def test_generation_timeout_is_finite_positive_and_bounded(monkeypatch):
    captured={}
    def post(url,**kwargs): captured.update(kwargs); return Response({"response":"{}"})
    monkeypatch.setattr(requests,"post",post)
    generate_structured("{}",output_schema={},timeout=10000)
    assert captured["timeout"]==180
    with pytest.raises(OllamaError,match="timeout"):
        generate_structured("{}",output_schema={},timeout=float("inf"))
