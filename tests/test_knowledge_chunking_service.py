
import pytest
import tiktoken

from app.services.knowledge_chunking_service import (
    DocumentChunkingService,
)


def test_clean_text():
    service = DocumentChunkingService()

    text = "  第一行   \r\n\r\n\r\n 第二行  \x00 "

    result = service.clean_text(text)

    assert result == "第一行\n\n第二行"


def test_empty_text_returns_empty_list():
    service = DocumentChunkingService()

    assert service.chunk_text("") == []
    assert service.chunk_text("   \n  ") == []


def test_short_text_returns_one_chunk():
    service = DocumentChunkingService(chunk_size=100)

    chunks = service.chunk_text("SupportFlow 智能客服知识库")

    assert len(chunks) == 1
    assert chunks[0].chunk_index == 0
    assert chunks[0].content == "SupportFlow 智能客服知识库"
    assert chunks[0].token_count > 0


def test_long_text_is_split_into_multiple_chunks():
    service = DocumentChunkingService(
        chunk_size=50,
        chunk_overlap=10,
    )

    text = "SupportFlow 智能客服系统。 " * 100

    chunks = service.chunk_text(text)

    assert len(chunks) > 1

    for index, chunk in enumerate(chunks):
        assert chunk.chunk_index == index
        assert chunk.content
        assert chunk.token_count <= 50


def test_adjacent_chunks_have_token_overlap():
    overlap = 10

    service = DocumentChunkingService(
        chunk_size=50,
        chunk_overlap=overlap,
    )

    text = "SupportFlow customer support knowledge base. " * 100

    chunks = service.chunk_text(text)

    assert len(chunks) > 1

    encoding = tiktoken.get_encoding("cl100k_base")

    first_tokens = encoding.encode(
        chunks[0].content,
        disallowed_special=(),
    )
    second_tokens = encoding.encode(
        chunks[1].content,
        disallowed_special=(),
    )

    assert first_tokens[-overlap:] == second_tokens[:overlap]


def test_token_count_matches_content():
    service = DocumentChunkingService()

    text = "这是一个用于测试中文和 English token 计算的文本。"

    chunks = service.chunk_text(text)

    assert chunks[0].token_count == service.count_tokens(
        chunks[0].content
    )


def test_invalid_chunk_size_raises_error():
    with pytest.raises(ValueError):
        DocumentChunkingService(chunk_size=0)


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValueError):
        DocumentChunkingService(
            chunk_size=100,
            chunk_overlap=100,
        )


def test_negative_overlap_raises_error():
    with pytest.raises(ValueError):
        DocumentChunkingService(
            chunk_size=100,
            chunk_overlap=-1,
        )


def test_non_string_text_raises_error():
    service = DocumentChunkingService()

    with pytest.raises(TypeError):
        service.clean_text(None)
