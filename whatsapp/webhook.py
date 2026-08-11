import json
import os
import pathlib
import time

import httpx
from fastapi import FastAPI, HTTPException, Query, Request

from extraction.extract import extract

GRAPH_API = "https://graph.facebook.com/v21.0"
VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
ACCESS_TOKEN = os.environ.get("WHATSAPP_ACCESS_TOKEN", "")
PHONE_NUMBER_ID = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "")

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "samples" / "raw"
EXTRACTED_DIR = ROOT / "samples" / "extracted"

app = FastAPI(title="optical-order-agent")


@app.get("/webhook")
def verify(
    mode: str = Query(alias="hub.mode", default=""),
    token: str = Query(alias="hub.verify_token", default=""),
    challenge: str = Query(alias="hub.challenge", default=""),
):
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return int(challenge)
    raise HTTPException(status_code=403, detail="verification failed")


@app.post("/webhook")
async def receive(request: Request):
    body = await request.json()
    for entry in body.get("entry", []):
        for change in entry.get("changes", []):
            for message in change.get("value", {}).get("messages", []):
                if message.get("type") == "image":
                    handle_image_message(message)
    return {"status": "ok"}


def handle_image_message(message: dict) -> None:
    sender = message["from"]
    media_id = message["image"]["id"]
    image_path = download_media(media_id, sender)
    payload = extract([image_path])
    save_payload(image_path, payload)
    reply = build_reply(payload)
    send_text(sender, reply)


def download_media(media_id: str, sender: str) -> pathlib.Path:
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
    with httpx.Client(timeout=30) as client:
        meta = client.get(f"{GRAPH_API}/{media_id}", headers=headers).json()
        blob = client.get(meta["url"], headers=headers).content
    ext = meta.get("mime_type", "image/jpeg").split("/")[-1]
    path = RAW_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}_{sender}_{media_id}.{ext}"
    path.write_bytes(blob)
    return path


def save_payload(image_path: pathlib.Path, payload: dict) -> None:
    out = EXTRACTED_DIR / (image_path.stem + ".json")
    out.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def build_reply(payload: dict) -> str:
    if payload.get("form_type") == "not_an_order":
        return "קיבלתי את התמונה, אבל היא לא נראית כמו טופס הזמנה. אפשר לשלוח צילום של דף ההזמנה?"
    questions = [u["validation_question_he"] for u in payload.get("uncertain_fields", [])]
    if not questions:
        customer = payload.get("order", {}).get("customer_name") or "ללא שם"
        return f"ההזמנה נקלטה ({customer}). הכל נקרא בבירור."
    lines = ["ההזמנה נקלטה, אבל יש כמה דברים לוודא:"]
    lines += [f"{i}. {q}" for i, q in enumerate(questions, start=1)]
    return "\n".join(lines)


def send_text(to: str, text: str) -> None:
    with httpx.Client(timeout=30) as client:
        client.post(
            f"{GRAPH_API}/{PHONE_NUMBER_ID}/messages",
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
            json={
                "messaging_product": "whatsapp",
                "to": to,
                "type": "text",
                "text": {"body": text},
            },
        )
