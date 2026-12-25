import socket
import unittest
from unittest.mock import patch

import monitor


class MonitorTest(unittest.TestCase):
    def setUp(self):
        self.con = monitor.abrir_bd(":memory:")
        self.addCleanup(self.con.close)

    def test_puerto_abierto_y_cerrado(self):
        servidor = socket.create_server(("127.0.0.1", 0))
        puerto = servidor.getsockname()[1]
        self.assertTrue(monitor.probar_puerto("127.0.0.1", puerto)[0])
        servidor.close()
        self.assertFalse(monitor.probar_puerto("127.0.0.1", puerto)[0])

    def test_avisa_solo_cuando_cambia(self):
        equipos = [{"nombre": "A", "host": "x"}]
        with patch("builtins.print"), patch("monitor.revisar") as rev:
            rev.return_value = (True, 5.0)
            self.assertEqual(monitor.ronda(self.con, equipos), [])
            self.assertEqual(monitor.ronda(self.con, equipos), [])
            rev.return_value = (False, None)
            self.assertEqual(monitor.ronda(self.con, equipos), [("A", False)])

    def test_reporte(self):
        equipos = [{"nombre": "A", "host": "x"}]
        with patch("builtins.print"), patch("monitor.revisar") as rev:
            rev.side_effect = [(True, 10.0), (False, None)]
            monitor.ronda(self.con, equipos)
            monitor.ronda(self.con, equipos)
        self.assertEqual(monitor.reporte(self.con), [("A", 2, 50.0, 10.0)])


if __name__ == "__main__":
    unittest.main()
