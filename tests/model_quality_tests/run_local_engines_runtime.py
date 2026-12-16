"""HSAAI Neural Engines Runtime Validation."""

import math
import urllib.request
import urllib.error
import json

from backend_core.local_engines import dialogue, intent

print("=== HSAAI DIALOGUE ===")

result = dialogue("مرحبا")

assert isinstance(result, dict)

reply = result.get("response") or result.get("reply")

assert isinstance(reply, str)
assert reply.strip()

print("Dialogue inference: PASSED")

print("=== HSAAI INTENT ===")

messages = [
    "مرحبا",
    "ابحث في قاعدة المعرفة المؤسسية",
    "اعرض التقرير المالي",
    "نفذ عملية حذف البيانات",
]

for message in messages:
    result = intent(message)

    assert isinstance(result, dict)
    assert result.get("execute") is False

    confidence = float(result["confidence"])

    assert math.isfinite(confidence)
    assert 0 <= confidence <= 1

    assert isinstance(
        result.get("requires_authorization"), bool
    )

    print(
        "Intent:", result.get("intent"),
        "Confidence:", confidence,
        "Route:", result.get("route"),
        "Execute:", result.get("execute")
    )

print("Intent inference: PASSED")
print("Advisory execution guard: PASSED")

print("=== API AUTHORIZATION ===")

for engine in ("hsaai_dialogue", "hsaai_intent"):
    request = urllib.request.Request(
        "http://localhost:8000/v1/local-engines/" + engine,
        data=json.dumps(
            {"message": "مرحبا"}
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        urllib.request.urlopen(request, timeout=15)
    except urllib.error.HTTPError as error:
        assert error.code in (401, 403), error.code
        print(engine, "Unauthorized access: BLOCKED")
    else:
        raise AssertionError(
            "Unauthenticated inference was accepted"
        )

print("HSAAI NEURAL ENGINES RUNTIME: PASSED")
