from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
import mimetypes
import pathlib
import socket
import threading
import json
from datetime import datetime


class HttpHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        pr_url = urllib.parse.urlparse(self.path)

        if pr_url.path == "/":
            self.send_html_file("index.html")

        elif pr_url.path == "/message":
            self.send_html_file("message.html")

        else:
            if pathlib.Path().joinpath(pr_url.path[1:]).exists():
                self.send_static()
            else:
                self.send_html_file("error.html", 404)

    def do_POST(self):
        data = self.rfile.read(int(self.headers["Content-Length"]))

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.sendto(data, ("localhost", 5000))
        sock.close()

        self.send_response(302)
        self.send_header("Location", "/")
        self.end_headers()

    def send_html_file(self, filename, status=200):
        self.send_response(status)
        self.send_header("Content-type", "text/html")
        self.end_headers()

        with open(filename, "rb") as fd:
            self.wfile.write(fd.read())

    def send_static(self):
        self.send_response(200)

        mt = mimetypes.guess_type(self.path)

        if mt[0]:
            self.send_header("Content-type", mt[0])
        else:
            self.send_header("Content-type", "text/plain")

        self.end_headers()

        with open(f".{self.path}", "rb") as file:
            self.wfile.write(file.read())


def http_server(server_class=HTTPServer, handler_class=HttpHandler):
    server_address = ("", 3000)

    with server_class(server_address, handler_class) as http:
        print("HTTP server started: http://localhost:3000")

        try:
            http.serve_forever(poll_interval=0.5)
        except KeyboardInterrupt:
            print("\nStopping HTTP server...")
        finally:
            http.server_close()


def socket_server(ip, port):
    pathlib.Path("storage").mkdir(exist_ok=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((ip, port))
    sock.settimeout(1)

    print(f"Socket server started: {ip}:{port}")

    try:
        while True:
            try:
                data, address = sock.recvfrom(1024)
            except socket.timeout:
                continue

            data_parse = urllib.parse.unquote_plus(data.decode())

            data_dict = {
                key: value
                for key, value in (
                    item.split("=")
                    for item in data_parse.split("&")
                )
            }

            try:
                with open("storage/data.json", "r", encoding="utf-8") as file:
                    storage = json.load(file)
            except (FileNotFoundError, json.JSONDecodeError):
                storage = {}

            storage[str(datetime.now())] = data_dict

            with open("storage/data.json", "w", encoding="utf-8") as file:
                json.dump(storage, file, ensure_ascii=False, indent=4)

    finally:
        print("Socket server stopped")
        sock.close()


def setup():
    server_socket = threading.Thread(
        target=socket_server,
        args=("localhost", 5000),
        daemon=True
    )

    server_socket.start()

    http_server()


if __name__ == "__main__":
    setup()