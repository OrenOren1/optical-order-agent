import argparse
import base64
import json
import mimetypes
import pathlib
import sys

import anthropic

MODEL = "claude-opus-5"
ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "order_payload.schema.json"
PROMPT_PATH = ROOT / "extraction" / "prompt.md"


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def load_system_prompt() -> str:
    text = PROMPT_PATH.read_text(encoding="utf-8")
    return text.split("\n---\n", 1)[-1].strip()


def image_block(path: pathlib.Path) -> dict:
    media_type = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": media_type, "data": data},
    }


def extract(image_paths: list[pathlib.Path]) -> dict:
    client = anthropic.Anthropic()
    content = [image_block(p) for p in image_paths]
    content.append(
        {
            "type": "text",
            "text": "Extract the order payload from the attached order-form photo(s). "
            "Multiple photos belong to the same order.",
        }
    )
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=load_system_prompt(),
        output_config={"format": {"type": "json_schema", "schema": load_schema()}},
        messages=[{"role": "user", "content": content}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(
            f"Extraction refused by safety classifiers: {response.stop_details}"
        )
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract a structured order payload from optical order-form photos."
    )
    parser.add_argument("images", nargs="+", type=pathlib.Path)
    parser.add_argument("-o", "--output", type=pathlib.Path, default=None)
    args = parser.parse_args()

    for p in args.images:
        if not p.exists():
            print(f"error: {p} does not exist", file=sys.stderr)
            return 1

    payload = extract(args.images)
    rendered = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        print(rendered)

    questions = [u["validation_question_he"] for u in payload.get("uncertain_fields", [])]
    if questions:
        print("\nvalidation questions to send back:", file=sys.stderr)
        for q in questions:
            print(f"  - {q}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
