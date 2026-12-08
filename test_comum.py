import unittest

from modulos import comum
from validacao import ErroValidacao

UTILIZADOR = {"username": "admin", "password": "Teste@2026", "privilege": "15"}


class TestComum(unittest.TestCase):
    def test_hostname(self):
        self.assertEqual(comum.comandos_hostname({"hostname": "RT-01"}),
                         ["hostname RT-01"])

    def test_utilizador(self):
        self.assertEqual(comum.comandos_utilizador(UTILIZADOR),
                         ["username admin privilege 15 secret Teste@2026"])

    def test_senha_curta_e_rejeitada(self):
        with self.assertRaises(ErroValidacao):
            comum.comandos_utilizador({**UTILIZADOR, "password": "123"})

    def test_ssh_nao_gera_chave_por_defeito(self):
        comandos = comum.comandos_ssh({"dominio": "isdb.ac.mz"})
        self.assertEqual(comandos[0], "ip domain-name isdb.ac.mz")
        self.assertNotIn("crypto key generate rsa modulus 2048", comandos)

    def test_senha_e_ocultada(self):
        comandos = comum.ocultar_segredos(comum.comandos_utilizador(UTILIZADOR))
        self.assertNotIn("Teste@2026", comandos[0])


if __name__ == "__main__":
    unittest.main()
