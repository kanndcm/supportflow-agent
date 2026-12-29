import math
from numbers import Real

from openai import OpenAI

from app.core.config import settings


class EmbeddingConfigurationError(ValueError):
    """Embedding 服务配置错误。"""


class EmbeddingService:
    """调用 SiliconFlow Embedding API 生成文本向量。"""

    def __init__(self) -> None:
        if not settings.SILICONFLOW_API_KEY:
            raise RuntimeError(
                "未配置 SILICONFLOW_API_KEY，请检查项目根目录下的 .env 文件"
            )

        if settings.SILICONFLOW_EMBEDDING_DIMENSIONS <= 0:
            raise EmbeddingConfigurationError(
                "Embedding dimensions must be greater than 0"
            )

        if settings.SILICONFLOW_EMBEDDING_BATCH_SIZE <= 0:
            raise EmbeddingConfigurationError(
                "Embedding batch size must be greater than 0"
            )

        self.model = settings.SILICONFLOW_EMBEDDING_MODEL
        self.dimensions = settings.SILICONFLOW_EMBEDDING_DIMENSIONS
        self.batch_size = settings.SILICONFLOW_EMBEDDING_BATCH_SIZE

        self.client = OpenAI(
            api_key=settings.SILICONFLOW_API_KEY,
            base_url=settings.SILICONFLOW_BASE_URL,
            timeout=settings.SILICONFLOW_TIMEOUT_SECONDS,
            max_retries=1,
        )

    def embed_text(self, text: str) -> list[float]:
        """将一条文本转换为向量。"""
        return self.embed_texts([text])[0]

    def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """批量将文本转换为向量，并自动分批请求 API。"""

        if not isinstance(texts, list):
            raise TypeError("texts must be a list")

        if not texts:
            return []

        for text in texts:
            if not isinstance(text, str):
                raise TypeError("Each text must be a string")

            if not text.strip():
                raise ValueError("Text cannot be empty")

        all_embeddings: list[list[float]] = []

        for start in range(0, len(texts), self.batch_size):
            batch = texts[start:start + self.batch_size]

            response = self.client.embeddings.create(
                model=self.model,
                input=batch,
            )

            response_data = response.data

            if len(response_data) != len(batch):
                raise RuntimeError(
                    "Embedding API returned an unexpected number of vectors"
                )

            ordered_embeddings: list[list[float] | None] = [
                None
            ] * len(batch)

            for item in response_data:
                index = item.index

                if (
                    not isinstance(index, int)
                    or index < 0
                    or index >= len(batch)
                ):
                    raise RuntimeError(
                        "Embedding API returned an invalid vector index"
                    )

                if ordered_embeddings[index] is not None:
                    raise RuntimeError(
                        "Embedding API returned a duplicate vector index"
                    )

                embedding = item.embedding

                if len(embedding) != self.dimensions:
                    raise ValueError(
                        "Embedding dimension mismatch: "
                        f"expected {self.dimensions}, "
                        f"received {len(embedding)}"
                    )

                vector: list[float] = []

                for value in embedding:
                    if (
                        isinstance(value, bool)
                        or not isinstance(value, Real)
                    ):
                        raise ValueError(
                            "Embedding contains a non-numeric value"
                        )

                    numeric_value = float(value)

                    if not math.isfinite(numeric_value):
                        raise ValueError(
                            "Embedding contains a non-finite value"
                        )

                    vector.append(numeric_value)

                ordered_embeddings[index] = vector

            if any(item is None for item in ordered_embeddings):
                raise RuntimeError(
                    "Embedding API returned incomplete vector indexes"
                )

            all_embeddings.extend(
                item
                for item in ordered_embeddings
                if item is not None
            )

        return all_embeddings