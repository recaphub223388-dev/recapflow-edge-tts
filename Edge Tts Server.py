#!/usr/bin/env python3
"""
RecapFlow MM - Cloud & Local Edge TTS Server (Thiha & Nilar)
Works on Render, Railway, Hugging Face Spaces, Windows, Mac, Termux.
"""
import asyncio
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
import edge_tts

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8765"))


async def synthesize_mp3(text: str, voice: str, rate: str) -> bytes:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    chunks = []
    async for msg in communicate.stream():
        if msg["type"] == "audio":
            chunks.append(msg["data"])
    return b"".join(chunks)


class EdgeTTSHandler(BaseHTTPRequestHandler):
    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self):
        if self.path in ("/", "/health"):
            body = json.dumps({"ok": True, "voices": ["my-MM-ThihaNeural", "my-MM-NilarNeural"]}).encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self._cors_headers()
        self.end_headers()

    def do_POST(self):
        if self.path != "/tts":
            self.send_response(404)
            self._cors_headers()
            self.end_headers()
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            text = str(payload.get("text", "")).strip()
            voice = str(payload.get("voice", "my-MM-ThihaNeural")).strip() or "my-MM-ThihaNeural"
            rate = str(payload.get("rate", "+0%")).strip() or "+0%"
            if not text:
                raise ValueError("Empty text")

            audio_bytes = asyncio.run(synthesize_mp3(text, voice, rate))
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(len(audio_bytes)))
            self.end_headers()
            self.wfile.write(audio_bytes)
        except Exception as exc:
            err = json.dumps({"error": str(exc)}).encode("utf-8")
            self.send_response(500)
            self._cors_headers()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(err)))
            self.end_headers()
            self.wfile.write(err)


if __name__ == "__main__":
    print(f"RecapFlow MM Edge TTS Server running at http://{HOST}:{PORT}")
    HTTPServer((HOST, PORT), EdgeTTSHandler).serve_forever()