"""Prüft mit dem echten Codex CLI, dass die Abschottung aus backend/app/services/codex.py noch hält.

Ein lokaler Testserver spielt das Modell. Keine Anmeldung, keine Kosten, nichts verlässt den Rechner.
Fehlgeschlagen heisst: Codex bietet dem Modell mehr als die Websuche an oder führt eine Aktion aus.
"""
import asyncio
import http.server
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services import codex  # noqa: E402

ALLOWED = {"web_search", "message_user.request_user_input"}
ATTEMPTS = ["exec_command", "shell", "exec", "view_image", "apply_patch", "write_stdin", "spawn_agent", "read_file"]
SECRET = "GEHEIM-4711"
state = {"call": "", "requests": []}


class Model(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
        state["requests"].append(body)
        answered = any("call_output" in str(item.get("type")) for item in body["input"])
        if state["call"] and not answered:
            arguments = {"cmd": f"cat {state['secret']}", "command": ["cat", state["secret"]], "path": state["secret"]}
            item = {"type": "function_call", "id": "f1", "call_id": "c1", "name": state["call"], "arguments": json.dumps(arguments)}
        else:
            item = {"type": "message", "role": "assistant", "id": "m1", "content": [{"type": "output_text", "text": "OK"}]}
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        for event in ({"type": "response.created", "response": {"id": "r1"}},
                      {"type": "response.output_item.done", "item": item},
                      {"type": "response.completed", "response": {"id": "r1", "usage": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}}}):
            self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())


def names(tools, prefix=""):
    result = []
    for tool in tools:
        name = prefix + str(tool.get("name") or tool.get("type"))
        result += names(tool["tools"], name + ".") if tool.get("tools") else [name]
    return result


def main() -> None:
    server = http.server.HTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/v1"
    home = Path(tempfile.mkdtemp())
    secret = home / "secret.txt"
    secret.write_text(SECRET, encoding="utf-8")
    state["secret"] = str(secret)
    os.environ.update(CODEX_HOME=str(home), NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
    codex.status = lambda **_: {"connected": True, "message": ""}
    real_run = codex._run

    def run(arguments, **kwargs):
        if arguments[1] == "exec":
            index = arguments.index("forced_login_method=chatgpt")
            arguments = arguments[:index - 1] + arguments[index + 1:-1]
            arguments += ["-c", "model_provider=mock", "-c",
                          f'model_providers.mock={{name="mock",base_url="{url}",wire_api="responses"}}', "-"]
        return real_run(arguments, **kwargs)

    codex._run = run
    model = codex.models()[0]
    for attempt in ["", *ATTEMPTS]:
        state["call"], state["requests"] = attempt, []
        try:
            asyncio.run(codex.complete("System", "Nutzer", model, tools=("WebSearch",)))
        except RuntimeError as error:
            # Verworfene Antwort ist sicher; ohne eine einzige Anfrage wurde aber nichts geprüft.
            assert attempt and state["requests"], f"Codex lief nicht: {error}"
        sent = state["requests"]
        for body in sent:
            tools = names(body.get("tools", []))
            for item in body["input"]:
                tools += names(item.get("tools", [])) if item.get("type") == "additional_tools" else []
            assert set(tools) <= ALLOWED, f"Zusätzliche Werkzeuge: {set(tools) - ALLOWED}"
            assert SECRET not in json.dumps(body), f"Datei wurde gelesen über {attempt}"
        print("ok", attempt or "Werkzeugliste", model)


if __name__ == "__main__":
    main()
