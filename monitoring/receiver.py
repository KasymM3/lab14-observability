import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Hook(BaseHTTPRequestHandler):
    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        for alert in payload["alerts"]:
            name = alert["labels"]["alertname"]
            severity = alert["labels"].get("severity", "unknown")
            summary = alert["annotations"].get("summary", "")
            print(f'[{alert["status"].upper()}] {name} severity={severity} :: {summary}', flush=True)
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


HTTPServer(("0.0.0.0", 8080), Hook).serve_forever()
