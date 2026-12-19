import contextlib
import http.client
import socketserver
import subprocess
import threading
import unittest
from unittest.mock import patch

from wake import WakeHandler


class WakeTest(unittest.TestCase):
    def setUp(self):
        server = socketserver.TCPServer(('127.0.0.1', 0), WakeHandler)
        self.address = server.server_address
        server.next_send = 0
        self.addCleanup(server.server_close)
        t = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        t.start()
        self.addCleanup(server.shutdown)
        mock = patch('wake.subprocess.run')
        self.run_command = mock.start()
        self.addCleanup(mock.stop)

    def request(self, method='POST', path='/wake/send', marker='1'):
        with contextlib.closing(http.client.HTTPConnection(*self.address, timeout=2)) as conn:
            conn.request(method, path, headers={'X-Niijima-Wake':marker} if marker else {})
            return conn.getresponse().status

    def test_reject(self):
        for method in ['GET','HEAD','OPTIONS']:
            self.assertNotEqual(self.request(method),204)
        self.assertEqual(self.request(marker=''),403)
        self.assertEqual(self.request(marker='0'),403)
        self.assertEqual(self.request(path='/wake/send?x=1'),403)
        self.assertEqual(self.request(path='/wake/'),403)
        self.run_command.assert_not_called()

    def test_request(self):
        self.assertEqual(self.request(),204)
        self.assertEqual(self.request(),429)
        self.run_command.assert_called_once()
        self.assertEqual(self.run_command.call_args.args, (['/bin/sh', '/usr/local/lib/niijima-wake/wakecomputer.sh'],))

    def test_missing(self):
        self.run_command.side_effect = FileNotFoundError()
        self.assertEqual(self.request(),502)

    def test_timeout(self):
        self.run_command.side_effect = subprocess.TimeoutExpired('wakecomputer',4)
        self.assertEqual(self.request(),502)

    def test_failure(self):
        self.run_command.side_effect = subprocess.CalledProcessError(1,'wakecomputer')
        self.assertEqual(self.request(),502)


if __name__ == '__main__':
    unittest.main()
