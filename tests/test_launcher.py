import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from run_demo import HOST, free_port, running


def test_launcher_skips_an_occupied_port() -> None:
    with socket.socket() as listener:
        listener.bind((HOST, 0))
        listener.listen()
        used = listener.getsockname()[1]
        assert free_port(used) != used


def test_launcher_recognizes_only_the_simulator() -> None:
    class Home(BaseHTTPRequestHandler):
        body = b"Other app"

        def do_GET(self) -> None:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(self.body)

    with HTTPServer((HOST, 0), Home) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            assert not running(server.server_port)
            Home.body = b'<section id="schedule-lab">'
            assert running(server.server_port)
        finally:
            server.shutdown()
            thread.join()
