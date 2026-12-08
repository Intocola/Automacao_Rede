import unittest
from unittest.mock import patch

import servicos

BASE = {"tipo_equipamento": "Router", "ip": "192.168.100.10",
        "tipo_config": "Hostname", "parametros": {"hostname": "RT-01"}}


@patch("servicos.aplicar_configuracao")
class TestServicos(unittest.TestCase):
    def test_envia_comandos(self, aplicar):
        self.assertTrue(servicos.executar_dispositivo(BASE).startswith("SUCESSO"))
        aplicar.assert_called_once_with(BASE, ["hostname RT-01"])

    def test_dado_invalido_nao_envia(self, aplicar):
        mau = {**BASE, "parametros": {"hostname": "RT 01"}}
        self.assertTrue(servicos.executar_dispositivo(mau).startswith("ERRO"))
        aplicar.assert_not_called()

    def test_configuracao_nao_suportada(self, aplicar):
        outro = {**BASE, "tipo_config": "NAT"}
        self.assertTrue(servicos.executar_dispositivo(outro).startswith("IGNORADO"))
        aplicar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
