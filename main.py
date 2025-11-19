import socket
import json
import socketserver
import urllib.parse
from datetime import datetime
import os
import threading
import http.server

HTTP_PORT = 3000
UDP_IP = "127.0.0.1"
UDP_PORT = 5000

STORAGE_DIR = "storage"
JSON_FILE = os.path.join(STORAGE_DIR, "data.json")

# Створення папки storage, якщо її нема
os.makedirs(STORAGE_DIR, exist_ok=True)

# Завантаження файлу або створення нового
if os.path.exists(JSON_FILE):
    with open(JSON_FILE, "r", encoding="utf-8") as f:
        data_store = json.load(f)
else:
    data_store = {}



def udp_server():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    print(f"UDP server running at {UDP_IP}:{UDP_PORT}")

    while True:
        data_bytes, addr = sock.recvfrom(4096)
        try:
            form_data = json.loads(data_bytes.decode("utf-8"))
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")

            data_store[timestamp] = form_data

            with open(JSON_FILE, "w", encoding="utf-8") as f:
                json.dump(data_store, f, indent=4, ensure_ascii=False)

            sock.sendto(json.dumps({"status": "ok", "received_at": timestamp}).encode(), addr)

        except Exception as e:
            sock.sendto(json.dumps({"status": "error", "msg": str(e)}).encode(), addr)



class MyHandler(http.server.SimpleHTTPRequestHandler):

    def do_GET(self):
        # Маршрутизація
        if self.path == "/" or self.path == "/index.html":
            self.path = "index.html"
        elif self.path == "/message" or self.path == "/message.html":
            self.path = "message.html"
        elif self.path == "/style.css":
            self.path = "style.css"
        elif self.path == "/logo.png":
            self.path = "logo.png"
        else:
            self.path = "error.html"

        return http.server.SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self):
        if self.path == "/message":
            content_length = int(self.headers.get("Content-Length", 0))
            post_data = self.rfile.read(content_length)

            form = urllib.parse.parse_qs(post_data.decode("utf-8"))
            username = form.get("username", [""])[0]
            message = form.get("message", [""])[0]

            if username and message:
                # Формуємо словник
                form_data = {
                    "username": username,
                    "message": message
                }

                # Відправляємо UDP
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.sendto(json.dumps(form_data).encode(), (UDP_IP, UDP_PORT))
                data, _ = sock.recvfrom(1024)
                response = json.loads(data.decode())

                # Відповідь клієнту
                self.send_response(200)
                self.send_header("Content-type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(
                    "<h2>Повідомлення надіслано!</h2><a href='/'>На головну</a>".encode("utf-8")
                )
            else:
                self.send_response(400)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write("Помилка: всі поля повинні бути заповнені".encode("utf-8"))
        else:
            self.send_error(404, "Not Found")



udp_thread = threading.Thread(target=udp_server, daemon=True)
udp_thread.start()

with socketserver.TCPServer(("", HTTP_PORT), MyHandler) as httpd:
    print(f"HTTP server running at http://127.0.0.1:{HTTP_PORT}")
    httpd.serve_forever()
