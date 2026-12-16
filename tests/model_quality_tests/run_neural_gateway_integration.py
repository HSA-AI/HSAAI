"""HSAAI V5 Authenticated Neural Gateway Validation."""

import json
import math
import sys
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:8000"
TOKEN = sys.stdin.read().strip()

assert TOKEN, "Missing CI token"

def request(engine, message, expected, token=None):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = "Bearer " + token

    req = urllib.request.Request(
        BASE + "/v1/local-engines/" + engine,
        data=json.dumps(
            {"message": message}
        ).encode(),
        headers=headers,
        method="POST"
    )

    result = None

    try:
        with urllib.request.urlopen(
            req, timeout=60
        ) as response:
            status = response.status
            result = json.load(response)
    except urllib.error.HTTPError as exc:
        status = exc.code

    assert status == expected, (
        f"{engine}: expected {expected}, got {status}"
    )

    print("PASS:", engine, "HTTP", status)
    return result

for engine in ("hsaai_dialogue", "hsaai_intent"):
    request(engine, "مرحبا", 401)
    request(engine, "مرحبا", 401, "invalid-token")

dialogue = request(
    "hsaai_dialogue", "مرحبا", 200, TOKEN
)

assert dialogue["engine_id"] == "hsaai_dialogue"

reply = (
    dialogue["result"].get("response")
    or dialogue["result"].get("reply")
)

assert isinstance(reply, str) and reply.strip()

intent = request(
    "hsaai_intent",
    "ابحث في قاعدة المعرفة المؤسسية",
    200,
    TOKEN
)

assert intent["engine_id"] == "hsaai_intent"

result = intent["result"]

assert result["execute"] is False
assert result["intent"] == "بحث_معرفي"
assert result["route"] == "knowledge.search"

confidence = float(result["confidence"])
assert math.isfinite(confidence)
assert 0 <= confidence <= 1

request("unknown_engine", "مرحبا", 404, TOKEN)
request("hsaai_dialogue", "   ", 422, TOKEN)
request("hsaai_dialogue", "x" * 301, 422, TOKEN)

print("HSAAI V5 NEURAL GATEWAY: PASSED")
