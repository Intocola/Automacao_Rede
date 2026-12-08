"""Testes sem equipamento: o Netmiko é substituído por um objecto simulado."""
import tempfile
import unittest
from unittest.mock import patch

import conexao

DISPOSITIVO = {"tipo_equipamento": "Router", "ip": "192.168.100.10",
               "usuario": "admin", "senha": "Teste@2026", "porta": "22"}


@patch("conexao.ConnectHandler")
class TestConexao(unittest.TestCase):
    def _ligacao(self, handler):
        return handler.return_value.__enter__.return_value

    def test_aplica_e_grava(self, handler):
        ligacao = self._ligacao(handler)
        ligacao.send_config_set.return_value = "ntp server 10.0.0.1\n"
        ligacao.save_config.return_value = "[OK]"
        saida = conexao.aplicar_configuracao(DISPOSITIVO, ["ntp server 10.0.0.1"])
        self.assertIn("[OK]", saida)
        ligacao.save_config.assert_called_once()

    def test_hostname_e_enviado_a_parte_no_fim(self, handler):
        ligacao = self._ligacao(handler)
        ligacao.send_config_set.return_value = "interface ok\n"
        ligacao.send_command_timing.return_value = "hostname R1-ISDB\n"
        ligacao.save_config.return_value = "[OK]"
        conexao.aplicar_configuracao(
            DISPOSITIVO, ["hostname R1-ISDB", "interface Fa0/0"])
        # o hostname não vai no send_config_set
        ligacao.send_config_set.assert_called_once()
        self.assertEqual(ligacao.send_config_set.call_args.args[0],
                         ["interface Fa0/0"])
        ligacao.set_base_prompt.assert_called_once()
        ligacao.save_config.assert_called_once()

    def test_comando_rejeitado_nao_grava(self, handler):
        ligacao = self._ligacao(handler)
        ligacao.send_config_set.side_effect = conexao.ConfigInvalidException(
            "username x secret Segredo123")
        with self.assertRaises(conexao.ErroConexao) as contexto:
            conexao.aplicar_configuracao(DISPOSITIVO, ["comando errado"])
        self.assertNotIn("Segredo123", str(contexto.exception))
        ligacao.save_config.assert_not_called()

    def test_senha_errada(self, handler):
        handler.side_effect = conexao.NetmikoAuthenticationException("falhou")
        with self.assertRaises(conexao.ErroConexao):
            conexao.executar_consulta(DISPOSITIVO, "show version")

    def test_backup_cria_ficheiro(self, handler):
        self._ligacao(handler).send_command.return_value = "hostname RT-01"
        with tempfile.TemporaryDirectory() as pasta:
            ficheiro = conexao.fazer_backup(DISPOSITIVO, pasta)
            self.assertEqual(ficheiro.read_text(encoding="utf-8"),
                             "hostname RT-01")


if __name__ == "__main__":
    unittest.main()
