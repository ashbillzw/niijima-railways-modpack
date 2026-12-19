"""Local transport for the authenticated /wake/send location. No client-supplied arguments."""
import os
import socketserver
import subprocess
import time
from http.server import BaseHTTPRequestHandler


class WakeHandler(BaseHTTPRequestHandler):
    timeout = 5

    def do_POST(self):
        if self.path != '/wake/send' or self.headers.get('X-Niijima-Wake') != '1':
            self.send_error(403)
            return
        # One serial worker and one fixed target, including requests from different browsers.
        now = time.monotonic()
        if now < self.server.next_send:
            self.send_error(429)
            return
        self.server.next_send = now + 5
        try:
            subprocess.run(['/bin/sh', '/usr/local/lib/niijima-wake/wakecomputer.sh'],
                           env={'PATH': '/usr/bin:/bin'}, check=True, timeout=4,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            self.send_error(502)
            return
        self.send_response(204)
        self.end_headers()

    def address_string(self):
        return 'nginx'


if __name__ == '__main__':
    # systemd owns the private runtime directory. No network listener.
    path = '/run/niijima-wake/http.sock'
    if os.path.exists(path):
        os.unlink(path)
    with socketserver.UnixStreamServer(path, WakeHandler) as server:
        server.next_send = 0
        server.serve_forever()
