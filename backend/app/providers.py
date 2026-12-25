import time

import httpx
import numpy as np

from .config import Problem, Settings


class Providers:
    def __init__(self, settings: Settings, client: httpx.Client):
        self.cfg = settings
        self.client = client

    def post(self, name, url, secret, payload):
        key = secret.get_secret_value().strip()
        if not key or key == "replace_me":
            raise Problem(f"尚未配置{name} API Key", 503)
        for attempt in range(3):
            try:
                res = self.client.post(
                    url, headers={"Authorization": f"Bearer {key}"}, json=payload
                )
                if res.is_success:
                    try:
                        return res.json()
                    except ValueError:
                        raise Problem(f"{name}返回了无效数据", 502) from None
                if res.status_code not in (408, 429) and res.status_code < 500:
                    raise Problem(
                        f"{name}请求失败（HTTP {res.status_code}），请检查模型与密钥配置",
                        502,
                    )
            except httpx.TransportError:
                pass
            if attempt < 2:
                time.sleep(0.5 * 2**attempt)
        raise Problem(f"{name}暂时无法响应，请稍后重试", 503)

    def embed(self, texts: list[str]):
        cfg = self.cfg
        size = cfg.embedding_batch_size
        if cfg.bailian_embedding_model == "text-embedding-v3":
            size = min(10, size)
        vectors = None
        for start in range(0, len(texts), size):
            batch = texts[start : start + size]
            result = self.post(
                "百炼",
                cfg.bailian_base_url.rstrip("/") + "/embeddings",
                cfg.bailian_api_key,
                {
                    "model": cfg.bailian_embedding_model,
                    "input": batch,
                    "encoding_format": "float",
                },
            )
            try:
                data = sorted(result["data"], key=lambda row: row["index"])
                if [row["index"] for row in data] != list(range(len(batch))):
                    raise ValueError
                matrix = np.asarray([r["embedding"] for r in data], dtype="float32")
                if matrix.ndim != 2 or not 1 <= matrix.shape[1] <= 4096:
                    raise ValueError
                if vectors is None:
                    vectors = np.empty((len(texts), matrix.shape[1]), dtype="float32")
                if vectors.shape[1] != matrix.shape[1]:
                    raise ValueError
                vectors[start : start + len(batch)] = normalize(matrix)
            except (TypeError, KeyError, ValueError, OverflowError):
                raise Problem("百炼向量数量、维度或数值异常", 502) from None
        return vectors

    def complete(self, messages):
        cfg = self.cfg
        data = self.post(
            "DeepSeek",
            cfg.deepseek_base_url.rstrip("/") + "/chat/completions",
            cfg.deepseek_api_key,
            {
                "model": cfg.deepseek_model,
                "messages": messages,
                "temperature": 0.1,
                "max_tokens": 1200,
            },
        )
        try:
            answer = data["choices"][0]["message"]["content"]
            if isinstance(answer, str) and answer.strip():
                return answer.strip()
        except (TypeError, KeyError, IndexError):
            pass
        raise Problem("DeepSeek 未返回有效回答", 502)


def normalize(matrix):
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or (norms <= 0).any():
        raise ValueError
    return np.ascontiguousarray(matrix / norms, dtype=np.float32)
