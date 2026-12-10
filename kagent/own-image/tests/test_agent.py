"""Tests for the workflow with a stand-in model and web page."""

import json

import agent
import httpx
import pytest
from google.protobuf.json_format import MessageToDict
from kagent.config.v1.adk_pb2 import ADKConfig
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI

URL = "https://prokube.ai"
PAGE = """
<html><head><style>body { color: red }</style><script>track()</script></head>
<body><h1>prokube</h1>   <p>An AI platform
on Kubernetes.</p><noscript>Enable JavaScript</noscript></body></html>
"""
SUMMARY = "prokube is an AI platform on Kubernetes."


class FakeModel:
    """Records the prompts and answers with a fixed summary."""

    def __init__(self):
        self.prompts = []

    def invoke(self, messages):
        self.prompts.append(messages)
        return AIMessage(SUMMARY)


def request(text):
    return {"messages": [HumanMessage(text)]}


def serve(monkeypatch, respond):
    def get(url, **kwargs):
        return respond(httpx.Request("GET", url))

    monkeypatch.setattr(agent.httpx, "get", get)


def write_config(tmp_path, provider):
    """Write the model part of config.json the way the kagent controller does."""
    config = ADKConfig()
    model = config.agent.model
    model.model = "test-model"
    model.headers["X-Test"] = "1"
    getattr(model, provider).base_url = "http://gateway.test/v1"
    path = tmp_path / "config.json"
    path.write_text(json.dumps(MessageToDict(config, preserving_proto_field_name=True)))
    return str(path)


@pytest.fixture
def platform_api_keys(monkeypatch):
    # The platform sets these to a placeholder and adds the real key on egress.
    monkeypatch.setenv("OPENAI_API_KEY", "kagent-credential-injected")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "kagent-credential-injected")


@pytest.mark.usefixtures("platform_api_keys")
def test_chat_model_openai(tmp_path):
    model = agent.chat_model(write_config(tmp_path, "openai"))

    assert isinstance(model, ChatOpenAI)
    assert model.model_name == "test-model"
    assert model.openai_api_base == "http://gateway.test/v1"
    assert model.default_headers == {"X-Test": "1"}


@pytest.mark.usefixtures("platform_api_keys")
def test_chat_model_anthropic(tmp_path):
    model = agent.chat_model(write_config(tmp_path, "anthropic"))

    assert isinstance(model, ChatAnthropic)
    assert model.model == "test-model"
    assert model.anthropic_api_url == "http://gateway.test/v1"
    assert model.default_headers == {"X-Test": "1"}


@pytest.mark.parametrize(
    "text, url",
    [
        ("Summarize https://prokube.ai.", "https://prokube.ai"),
        ("What is on https://prokube.ai/docs/?", "https://prokube.ai/docs/"),
        ('Summarize "https://prokube.ai"', "https://prokube.ai"),
        ("(see https://prokube.ai)", "https://prokube.ai"),
    ],
)
def test_find_url(text, url):
    assert agent.find_url(request(text)) == {"url": url, "error": ""}


@pytest.mark.parametrize(
    "text", ["Summarize prokube.ai", "Summarize http://prokube.ai"]
)
def test_find_url_requires_https(text):
    assert agent.find_url(request(text)) == {
        "error": "Include an https:// URL in your request."
    }


def test_fetch_page_keeps_only_visible_text(monkeypatch):
    serve(monkeypatch, lambda req: httpx.Response(200, html=PAGE, request=req))

    assert agent.fetch_page({"url": URL}) == {
        "page_text": "prokube An AI platform on Kubernetes."
    }


def test_fetch_page_truncates_long_pages(monkeypatch):
    page = f"<p>{'word ' * 5000}</p>"
    serve(monkeypatch, lambda req: httpx.Response(200, html=page, request=req))

    assert len(agent.fetch_page({"url": URL})["page_text"]) == 8000


def test_fetch_page_reports_http_errors(monkeypatch):
    serve(monkeypatch, lambda req: httpx.Response(404, request=req))

    error = agent.fetch_page({"url": URL})["error"]
    assert error.startswith(f"Could not fetch {URL}: ")
    assert "404" in error


def test_fetch_page_reports_unreachable_hosts(monkeypatch):
    def refuse(req):
        raise httpx.ConnectError("connection refused", request=req)

    serve(monkeypatch, refuse)

    assert agent.fetch_page({"url": URL}) == {
        "error": f"Could not fetch {URL}: connection refused"
    }


def test_graph_summarizes_the_page(monkeypatch):
    model = FakeModel()
    monkeypatch.setattr(agent, "chat_model", lambda: model)
    serve(monkeypatch, lambda req: httpx.Response(200, html=PAGE, request=req))

    result = agent.graph.invoke(request(f"Summarize {URL}"))

    assert result["messages"][-1].content == f"{SUMMARY}\n\nSource: {URL}"
    prompt = model.prompts[0][-1].content
    assert prompt == f"URL: {URL}\n\nprokube An AI platform on Kubernetes."


@pytest.mark.parametrize(
    "text, respond, error",
    [
        (
            "Summarize prokube",
            None,
            "Include an https:// URL in your request.",
        ),
        (
            f"Summarize {URL}",
            lambda req: httpx.Response(503, request=req),
            f"Could not fetch {URL}: ",
        ),
    ],
)
def test_graph_reports_errors_without_calling_the_model(
    monkeypatch, text, respond, error
):
    model = FakeModel()
    monkeypatch.setattr(agent, "chat_model", lambda: model)
    if respond:
        serve(monkeypatch, respond)

    result = agent.graph.invoke(request(text))

    assert result["messages"][-1].content.startswith(error)
    assert model.prompts == []
