"""Search parsing, retries, cache, and paid adapters that stay off without a key."""
import json

from ai_strategy_analyst.gather.search import (
    BraveProvider, DuckDuckGoProvider, FileCache, SearchHit, SerperProvider, TavilyProvider,
    WikipediaProvider, default_providers, extract_text, parse_results, search,
)
from ai_strategy_analyst.llm import parse_json


class _Flaky:
    name = "flaky"

    def __init__(self):
        self.calls = 0

    def search(self, query, limit, timeout=15):
        self.calls += 1
        if self.calls < 3:
            raise TimeoutError("temporary")
        return [SearchHit("Ok", "https://example.test/a", self.name)]


def test_parse_results_unwraps_redirect():
    page = '<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fex.com%2Fa&rut=1">Ex &amp; Co</a>'
    assert parse_results(page, 5) == [("Ex & Co", "https://ex.com/a")]


def test_extract_text_strips_scripts():
    assert extract_text("<html><script>x()</script><p>Hello <b>world</b></p></html>") == "Hello world"


def test_retries_then_succeeds(tmp_path):
    provider = _Flaky()
    hits = search("q", providers=[provider], cache=FileCache(tmp_path), sleeper=lambda _s: None)
    assert hits[0].url == "https://example.test/a"
    assert provider.calls == 3
    again = search("q", providers=[provider], cache=FileCache(tmp_path), sleeper=lambda _s: None)
    assert again[0].title == "Ok"
    assert provider.calls == 3


def test_falls_through_to_the_next_provider(tmp_path):
    class Empty:
        name = "empty"

        def search(self, query, limit, timeout=15):
            return []

    class Good:
        name = "good"

        def search(self, query, limit, timeout=15):
            return [SearchHit("G", "https://example.test/g", self.name)]

    hits = search("other", providers=[Empty(), Good()], cache=FileCache(tmp_path), sleeper=lambda _s: None)
    assert hits[0].provider == "good"


def test_paid_providers_are_absent_without_keys(monkeypatch):
    for name in ("TAVILY_API_KEY", "SERPER_API_KEY", "BRAVE_API_KEY", "STRATEGY_SEARCH_PROVIDER"):
        monkeypatch.delenv(name, raising=False)
    names = [p.name for p in default_providers()]
    assert names[0] == "duckduckgo"
    assert "tavily" not in names and "serper" not in names and "brave" not in names


def test_search_broad_uses_a_paid_adapter_when_its_key_is_set(monkeypatch, tmp_path):
    from ai_strategy_analyst.gather.search import FileCache, SearchHit, search_broad

    class Free:
        name = "duckduckgo"

        def search(self, query, limit, timeout=15):
            return [SearchHit("Free", "https://free.example/a", self.name)]

    class Paid:
        name = "tavily"
        called = False

        def search(self, query, limit, timeout=15):
            self.called = True
            return [SearchHit("Paid", "https://paid.example/b", self.name)]

    paid = Paid()
    hits = search_broad("q", providers=[Free(), paid], cache=FileCache(tmp_path), sleeper=lambda _s: None)
    assert paid.called
    assert {h.provider for h in hits} == {"duckduckgo", "tavily"}


def test_queries_cover_competitors_and_modules():
    from ai_strategy_analyst.context import RunConfig
    from ai_strategy_analyst.gather.queries import build_queries
    queries = build_queries(RunConfig("BytePlus", "enterprise AI cloud", "Hong Kong", competitors=["AWS"]))
    blob = "\n".join(queries)
    assert "Hong Kong" in blob and "AWS" in blob and "BytePlus" in blob
    assert len(queries) > 12


def test_temperature_is_omitted_when_the_server_rejects_it(monkeypatch):
    from ai_strategy_analyst.llm import OpenAICompatibleBackend

    calls = []

    class Resp:
        def __init__(self, status, body):
            self.status_code = status
            self.text = body
            self._body = body

        def raise_for_status(self):
            if self.status_code >= 400:
                raise AssertionError("should have retried")

        def json(self):
            return {"choices": [{"message": {"content": "{\"ok\": 1}"}}]}

    def fake_post(url, timeout=None, headers=None, json=None, **kwargs):
        body = json if isinstance(json, dict) else kwargs.get("json")
        calls.append(body)
        if isinstance(body, dict) and "temperature" in body:
            return Resp(400, "Unsupported parameter: temperature")
        return Resp(200, "")

    monkeypatch.delenv("STRATEGY_LLM_TEMPERATURE", raising=False)
    monkeypatch.setattr("ai_strategy_analyst.llm.requests.post", fake_post)
    backend = OpenAICompatibleBackend(api_key="k", model="gpt-6.1-terra")
    assert backend.temperature() == 0.2
    assert backend.chat_json("s", "u") == {"ok": 1}
    assert "temperature" in calls[0] and "temperature" not in calls[1]


def test_temperature_can_be_configured_off(monkeypatch):
    from ai_strategy_analyst.llm import OpenAICompatibleBackend
    monkeypatch.setenv("STRATEGY_LLM_TEMPERATURE", "omit")
    seen = {}

    class Resp:
        status_code = 200
        text = ""

        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": "hi"}}]}

    def fake_post(url, timeout, headers, json):
        seen["json"] = json
        return Resp()

    monkeypatch.setattr("ai_strategy_analyst.llm.requests.post", fake_post)
    assert OpenAICompatibleBackend(api_key="k").chat_text("s", "u") == "hi"
    assert "temperature" not in seen["json"]


def test_paid_provider_joins_when_its_key_is_set(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "secret")
    monkeypatch.delenv("STRATEGY_SEARCH_PROVIDER", raising=False)
    names = [p.name for p in default_providers()]
    assert "tavily" in names
    assert names[0] == "duckduckgo"


def test_provider_request_shapes(monkeypatch):
    captured = {}

    class Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return captured["json"]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured["kwargs"] = kwargs
        if "tavily" in url:
            captured["json"] = {"results": [{"title": "T", "url": "https://t.example"}]}
        else:
            captured["json"] = {"organic": [{"title": "S", "link": "https://s.example"}]}
        return Resp()

    def fake_get(url, **kwargs):
        captured["url"] = url
        captured["kwargs"] = kwargs
        captured["json"] = {"web": {"results": [{"title": "B", "url": "https://b.example"}]}}
        return Resp()

    monkeypatch.setattr("ai_strategy_analyst.gather.search.requests.post", fake_post)
    monkeypatch.setattr("ai_strategy_analyst.gather.search.requests.get", fake_get)
    assert TavilyProvider("k").search("q", 2)[0].url == "https://t.example"
    assert "api.tavily.com" in captured["url"]
    captured["json"] = {"organic": [{"title": "S", "link": "https://s.example"}]}
    assert SerperProvider("k").search("q", 2)[0].url == "https://s.example"
    assert BraveProvider("k").search("q", 2)[0].url == "https://b.example"


def test_wikipedia_parses_opensearch(monkeypatch):
    class Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return ["q", ["Title"], ["desc"], ["https://en.wikipedia.org/wiki/Title"]]

    monkeypatch.setattr("ai_strategy_analyst.gather.search.requests.get", lambda *a, **k: Resp())
    hits = WikipediaProvider().search("q", 1)
    assert hits[0].url.endswith("/Title")


def test_parse_json_fenced():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('{"a": 2}') == {"a": 2}


def test_duckduckgo_provider_uses_the_html_endpoint(monkeypatch):
    class Resp:
        text = '<a class="result__a" href="https://ex.com">Ex</a>'

        def raise_for_status(self):
            return None

    seen = {}

    def fake_post(url, **kwargs):
        seen["url"] = url
        return Resp()

    monkeypatch.setattr("ai_strategy_analyst.gather.search.requests.post", fake_post)
    hits = DuckDuckGoProvider().search("q", 3)
    assert "duckduckgo" in seen["url"]
    assert hits[0].url == "https://ex.com"


def test_docs_reader_reads_text(tmp_path):
    from ai_strategy_analyst.gather.docs import read_documents
    (tmp_path / "note.md").write_text("A cited fact about revenue.", encoding="utf-8")
    sources = read_documents(str(tmp_path))
    assert sources and "cited fact" in sources[0].text


def test_data_adapter_is_off_without_a_key(monkeypatch):
    from ai_strategy_analyst.gather.data import configured, fetch_company_metrics
    monkeypatch.delenv("STRATEGY_DATA_API_KEY", raising=False)
    monkeypatch.delenv("STRATEGY_DATA_BASE_URL", raising=False)
    assert configured() is False
    assert fetch_company_metrics("Acme") is None


def test_live_extract_drops_a_quote_that_is_not_in_the_source():
    from ai_strategy_analyst.context import Source
    from ai_strategy_analyst.gather.live import accept_evidence
    sources = {"S1": Source("S1", "t", "https://ex.com", "Revenue was 10.")}
    kept = accept_evidence([
        {"id": "E1", "source_id": "S1", "quote": "Revenue was 10.", "value": 10, "unit": "USD", "year": 2024},
        {"id": "E2", "source_id": "S1", "quote": "Invented sentence.", "value": 99, "unit": "USD", "year": 2024},
    ], sources)
    assert [e.id for e in kept] == ["E1"]
