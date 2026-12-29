
import re
from dataclasses import dataclass

import tiktoken


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    content: str
    token_count: int


class DocumentChunkingService:
    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 80,
        encoding_name: str = "cl100k_base",
    ) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than 0")

        if chunk_overlap < 0:
            raise ValueError("chunk_overlap cannot be negative")

        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.encoding = tiktoken.get_encoding(encoding_name)

    @staticmethod
    def clean_text(text: str) -> str:
        if not isinstance(text, str):
            raise TypeError("text must be a string")

        # 删除空字符
        text = text.replace("\x00", "")

        # 统一换行符
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # 清理每行多余的空格和制表符
        lines = [
            re.sub(r"[ \t\f\v]+", " ", line).strip()
            for line in text.split("\n")
        ]

        text = "\n".join(lines)

        # 连续三个及以上换行压缩为两个
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()

    def count_tokens(self, text: str) -> int:
        tokens = self.encoding.encode(
            text,
            disallowed_special=(),
        )
        return len(tokens)

    def chunk_text(self, text: str) -> list[TextChunk]:
        cleaned_text = self.clean_text(text)

        if not cleaned_text:
            return []

        tokens = self.encoding.encode(
            cleaned_text,
            disallowed_special=(),
        )

        chunks: list[TextChunk] = []

        start = 0
        chunk_index = 0

        while start < len(tokens):
            end = min(start + self.chunk_size, len(tokens))

            current_tokens = tokens[start:end]
            content = self.encoding.decode(current_tokens)

            chunks.append(
                TextChunk(
                    chunk_index=chunk_index,
                    content=content,
                    token_count=len(current_tokens),
                )
            )

            chunk_index += 1

            if end >= len(tokens):
                break

            start = end - self.chunk_overlap

        return chunks
