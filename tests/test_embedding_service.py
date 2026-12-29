
from types import SimpleNamespace

import pytest

from app.core.config import settings
from app.services.embedding_service import EmbeddingService


class FakeEmbeddings:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)

        if not self.responses:
            raise AssertionError("Unexpected API call")

        return self.responses.pop(0)


class FakeOpenAI:
    responses = []
    instances = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.embeddings = FakeEmbeddings(self.responses)
        self.instances.append(self)


def make_response(vectors):
    return SimpleNamespace(
        data=[
            SimpleNamespace(
                index=index,
                embedding=vector,
            )
            for index, vector in vectors
        ]
    )


@pytest.fixture
def fake_openai(monkeypatch):
    FakeOpenAI.instances = []
    FakeOpenAI.responses = []

    monkeypatch.setattr(
        "app.services.embedding_service.OpenAI",
        FakeOpenAI,
    )

    monkeypatch.setattr(
        settings,
        "SILICONFLOW_API_KEY",
        "test-api-key",
    )

    monkeypatch.setattr(
        settings,
        "SILICONFLOW_EMBEDDING_DIMENSIONS",
        3,
    )

    monkeypatch.setattr(
        settings,
        "SILICONFLOW_EMBEDDING_BATCH_SIZE",
        2,
    )

    return FakeOpenAI


def test_embed_text_success(fake_openai):
    fake_openai.responses = [
        make_response([(0, [0.1, 0.2, 0.3])])
    ]

    service = EmbeddingService()

    result = service.embed_text("客服工单查询")

    assert result == [0.1, 0.2, 0.3]

    call = fake_openai.instances[0].embeddings.calls[0]

    assert call["model"] == "BAAI/bge-m3"
    assert call["input"] == ["客服工单查询"]
    assert "dimensions" not in call


def test_embed_texts_success(fake_openai):
    fake_openai.responses = [
        make_response([
            (0, [0.1, 0.2, 0.3]),
            (1, [0.4, 0.5, 0.6]),
        ])
    ]

    service = EmbeddingService()

    result = service.embed_texts(["文本一", "文本二"])

    assert result == [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]


def test_embed_texts_preserves_response_order(fake_openai):
    fake_openai.responses = [
        make_response([
            (1, [0.4, 0.5, 0.6]),
            (0, [0.1, 0.2, 0.3]),
        ])
    ]

    service = EmbeddingService()

    result = service.embed_texts(["文本一", "文本二"])

    assert result == [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]


def test_embed_texts_automatically_batches(fake_openai):
    fake_openai.responses = [
        make_response([
            (0, [0.1, 0.2, 0.3]),
            (1, [0.4, 0.5, 0.6]),
        ]),
        make_response([
            (0, [0.7, 0.8, 0.9]),
        ]),
    ]

    service = EmbeddingService()

    result = service.embed_texts([
        "文本一",
        "文本二",
        "文本三",
    ])

    assert len(result) == 3

    calls = fake_openai.instances[0].embeddings.calls

    assert len(calls) == 2
    assert len(calls[0]["input"]) == 2
    assert len(calls[1]["input"]) == 1


def test_embed_texts_empty_list(fake_openai):
    service = EmbeddingService()

    assert service.embed_texts([]) == []

    assert fake_openai.instances[0].embeddings.calls == []


def test_embed_texts_rejects_empty_text(fake_openai):
    service = EmbeddingService()

    with pytest.raises(ValueError):
        service.embed_texts(["   "])


def test_embed_texts_rejects_non_string(fake_openai):
    service = EmbeddingService()

    with pytest.raises(TypeError):
        service.embed_texts(["正常文本", 123])


def test_embed_text_rejects_wrong_dimensions(fake_openai):
    fake_openai.responses = [
        make_response([
            (0, [0.1, 0.2]),
        ])
    ]

    service = EmbeddingService()

    with pytest.raises(ValueError, match="dimension mismatch"):
        service.embed_text("测试文本")


def test_embed_texts_rejects_duplicate_indexes(fake_openai):
    fake_openai.responses = [
        make_response([
            (0, [0.1, 0.2, 0.3]),
            (0, [0.4, 0.5, 0.6]),
        ])
    ]

    service = EmbeddingService()

    with pytest.raises(RuntimeError, match="duplicate"):
        service.embed_texts(["文本一", "文本二"])


def test_embedding_service_requires_api_key(fake_openai, monkeypatch):
    monkeypatch.setattr(
        settings,
        "SILICONFLOW_API_KEY",
        None,
    )

    with pytest.raises(RuntimeError, match="SILICONFLOW_API_KEY"):
        EmbeddingService()


def test_embedding_service_rejects_invalid_batch_size(
    fake_openai,
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "SILICONFLOW_EMBEDDING_BATCH_SIZE",
        0,
    )

    with pytest.raises(ValueError, match="batch size"):
        EmbeddingService()
