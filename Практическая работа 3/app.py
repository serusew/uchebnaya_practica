from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse
import json

PROJECT_DIR = Path(__file__).resolve().parent
DATA_FILE = PROJECT_DIR / "data" / "events.json"


def load_events():
    with DATA_FILE.open(encoding="utf-8") as file:
        return json.load(file)["items"]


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
            if event is None:
                self.send_json(404, {"error": f"Событие с id {event_id} не найдено"})
                return
            self.send_json(200, event)
            return

        self.send_json(404, {"error": "Маршрут не найден"})

    def log_message(self, format, *args):
        print(format % args)


if __name__ == "__main__":
    address = ("127.0.0.1", 3000)
    print(f"Сервер запущен: http://{address[0]}:{address[1]}")
    HTTPServer(address, EventHandler).serve_forever()
