"""Teste real e só de leitura contra um equipamento do laboratório."""
from getpass import getpass

from conexao import ErroConexao, executar_consulta

dispositivo = {
    "tipo_equipamento": "Router",
    "ip": input("IP do equipamento: ").strip(),
    "usuario": input("Utilizador: ").strip(),
    "senha": getpass("Senha: "),
    "porta": "22",
}

try:
    print(executar_consulta(dispositivo, "show ip interface brief"))
except ErroConexao as erro:
    print("ERRO:", erro)
