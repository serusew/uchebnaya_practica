from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse
import json
import re
import shutil

DATA_FILE = Path(__file__).resolve().parent / "data" / "events.json"
SEED_FILE = DATA_FILE.with_name("seed.json")
EVENT_TYPES = ("assignment", "test", "exam")


def load_events():
    with DATA_FILE.open(encoding="utf-8") as file:
        return json.load(file)["items"]


def save_events(events):
    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump({"items": events}, file, ensure_ascii=False, indent=2)
        file.write("\n")


def validate_event(data):
    if not isinstance(data, dict):
        return "Нужно передать объект JSON"
    for field in ("title", "subject"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            return f"Поле {field} не должно быть пустым"
    if data.get("type") not in EVENT_TYPES:
        return "Поле type должно быть assignment, test или exam"
    due_at = data.get("dueAt")
    if not isinstance(due_at, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2})?", due_at
    ):
        return "Поле dueAt должно содержать дату и время в формате ISO 8601"
    try:
        datetime.fromisoformat(due_at.replace("Z", "+00:00"))
    except ValueError:
        return "Поле dueAt содержит неверную дату или время"
    return None


class EventHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/")
        if path == "/events":
            self.send_json(200, {"items": load_events()})
            return
        if path.startswith("/events/"):
            event_id = unquote(path.rsplit("/", 1)[-1])
            event = next((item for item in load_events() if item["id"] == event_id), None)
            if event:
                self.send_json(200, event)
            else:
                self.send_json(404, {"error": f"Событие с id {event_id} не найдено"})
            return
        self.send_json(404, {"error": "Маршрут не найден"})

    def do_POST(self):
        if urlparse(self.path).path.rstrip("/") != "/events":
            self.send_json(404, {"error": "Маршрут не найден"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self.send_json(400, {"error": "Неверный JSON"})
            return
        error = validate_event(data)
        if error:
            self.send_json(400, {"error": error})
            return
        events = load_events()
        numbers = [int(item["id"][4:]) for item in events if re.fullmatch(r"evt-\d+", item["id"])]
        event = {
            "id": f"evt-{max(numbers, default=0) + 1:03d}",
            "title": data["title"].strip(),
            "subject": data["subject"].strip(),
            "type": data["type"],
            "dueAt": data["dueAt"],
            "status": "open",
        }
        events.append(event)
        save_events(events)
        self.send_json(201, event)

    def do_PATCH(self):
        parts = urlparse(self.path).path.strip("/").split("/")
        if len(parts) != 2 or parts[0] != "events":
            self.send_json(404, {"error": "Маршрут не найден"})
            return
        event_id = unquote(parts[1])
        events = load_events()
        event = next((item for item in events if item["id"] == event_id), None)
        if event is None:
            self.send_json(404, {"error": f"Событие с id {event_id} не найдено"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            changes = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self.send_json(400, {"error": "Неверный JSON"})
            return
        if not isinstance(changes, dict) or not changes:
            self.send_json(400, {"error": "Передайте dueAt и/или status"})
            return
        if set(changes) - {"dueAt", "status"}:
            self.send_json(400, {"error": "Можно изменить только dueAt и status"})
            return
        if "status" in changes and changes["status"] not in ("open", "done"):
            self.send_json(400, {"error": "Статус должен быть open или done"})
            return
        updated = {**event, **changes}
        error = validate_event(updated)
        if error:
            self.send_json(400, {"error": error})
            return
        event.update(changes)
        save_events(events)
        self.send_json(200, event)


if __name__ == "__main__":
    if not DATA_FILE.exists():
        shutil.copyfile(SEED_FILE, DATA_FILE)
    server = HTTPServer(("127.0.0.1", 3006), EventHandler)
    print("Сервер запущен: http://127.0.0.1:3006")
    server.serve_forever()
