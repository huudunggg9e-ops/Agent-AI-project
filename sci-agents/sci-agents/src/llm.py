"""Client Ollama tối giản (chỉ dùng stdlib). Đặt MOCK_LLM=1 để test không cần model."""
import json
import os
import urllib.request

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("OLLAMA_MODEL", "qwen-researcher")
MOCK = os.getenv("MOCK_LLM") == "1"


def chat_json(system: str, user: str, retries: int = 2) -> dict:
    if MOCK:
        return {"answer": "[mock] nội dung", "quote": "", "location": "",
                "synthesis": "[mock] tổng hợp"}
    payload = {
        "model": MODEL, "stream": False, "format": "json",
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "options": {"temperature": 0.1, "num_ctx": 16384},
    }
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    last = None
    for _ in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                content = json.loads(r.read())["message"]["content"]
            return json.loads(content)
        except (json.JSONDecodeError, KeyError) as e:
            last = e
    raise RuntimeError(f"LLM không trả JSON hợp lệ: {last}")
