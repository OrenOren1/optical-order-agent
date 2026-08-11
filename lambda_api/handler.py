import base64
import json
import os
import pathlib

import anthropic

ROOT = pathlib.Path(__file__).resolve().parent
MODEL = "claude-opus-5"
MAX_IMAGES = 8

_schema = None
_system_prompt = None
_client = None


def resolve(*candidates: pathlib.Path) -> pathlib.Path:
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(candidates[0])


def get_schema() -> dict:
    global _schema
    if _schema is None:
        path = resolve(
            ROOT / "order_payload.schema.json",
            ROOT.parent / "schema" / "order_payload.schema.json",
        )
        _schema = json.loads(path.read_text(encoding="utf-8"))
    return _schema


def get_system_prompt() -> str:
    global _system_prompt
    if _system_prompt is None:
        path = resolve(
            ROOT / "prompt.md",
            ROOT.parent / "extraction" / "prompt.md",
        )
        text = path.read_text(encoding="utf-8")
        _system_prompt = text.split("\n---\n", 1)[-1].strip()
    return _system_prompt


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def respond(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def normalize_images(data: dict) -> list[dict]:
    raw = data.get("images", [])
    images = []
    for item in raw[:MAX_IMAGES]:
        if isinstance(item, str):
            images.append({"data": item, "media_type": "image/jpeg"})
        elif isinstance(item, dict) and "data" in item:
            images.append(
                {
                    "data": item["data"],
                    "media_type": item.get("media_type", "image/jpeg"),
                }
            )
        else:
            raise ValueError("each image must be a base64 string or {data, media_type}")
    for img in images:
        base64.b64decode(img["data"], validate=True)
    return images


def identify(images: list[dict]) -> dict:
    content = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": img["media_type"],
                "data": img["data"],
            },
        }
        for img in images
    ]
    content.append(
        {
            "type": "text",
            "text": "Extract the order payload from the attached order-form photo(s). "
            "Multiple photos belong to the same order.",
        }
    )
    response = get_client().beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=get_system_prompt(),
        output_config={"format": {"type": "json_schema", "schema": get_schema()}},
        messages=[{"role": "user", "content": content}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"extraction refused: {response.stop_details}")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def lambda_handler(event, context):
    secret = os.environ.get("API_SHARED_SECRET", "")
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    if secret and headers.get("x-api-secret") != secret:
        return respond(401, {"error": "unauthorized"})

    try:
        body = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode("utf-8")
        data = json.loads(body)
        images = normalize_images(data)
    except (ValueError, TypeError) as exc:
        return respond(400, {"error": f"bad request: {exc}"})

    if not images:
        return respond(400, {"error": "no images provided"})

    try:
        payload = identify(images)
    except anthropic.APIStatusError as exc:
        return respond(502, {"error": f"anthropic api error {exc.status_code}: {exc.message}"})
    except anthropic.APIConnectionError:
        return respond(502, {"error": "anthropic api connection error"})
    except RuntimeError as exc:
        return respond(502, {"error": str(exc)})

    questions = [u["validation_question_he"] for u in payload.get("uncertain_fields", [])]
    return respond(
        200,
        {
            "form_type": payload.get("form_type"),
            "needs_validation": bool(questions),
            "validation_questions": questions,
            "payload": payload,
        },
    )
