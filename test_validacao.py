import unittest

import validacao as v


class TestValidacao(unittest.TestCase):
    def test_valores_validos(self):
        self.assertEqual(v.validar_ip(" 192.168.1.10 "), "192.168.1.10")
        self.assertEqual(v.validar_mascara("255.255.255.0"), "255.255.255.0")
        self.assertEqual(v.validar_porta_tcp("22"), 22)
        self.assertEqual(v.validar_vlan("10"), 10)
        self.assertEqual(v.validar_hostname("SW-ANDAR-1"), "SW-ANDAR-1")

    def test_valores_invalidos(self):
        casos = [
            (v.validar_ip, "300.1.1.1"),
            (v.validar_mascara, "0.0.0.255"),
            (v.validar_porta_tcp, "70000"),
            (v.validar_vlan, "1002"),
            (v.validar_vlan, "abc"),
            (v.validar_hostname, "SW ANDAR"),
            (v.validar_hostname, ""),
        ]
        for funcao, valor in casos:
            with self.subTest(funcao=funcao.__name__, valor=valor):
                with self.assertRaises(v.ErroValidacao):
                    funcao(valor)


if __name__ == "__main__":
    unittest.main()
