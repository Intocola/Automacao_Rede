"""Teste real de escrita: muda o hostname e faz um backup.
 
Usar só em equipamento de laboratório.
"""
from getpass import getpass
 
from conexao import ErroConexao, aplicar_configuracao, fazer_backup
from modulos.comum import GERADORES
 
dispositivo = {
    "tipo_equipamento": "Router",
    "ip": input("IP do equipamento: ").strip(),
    "usuario": input("Utilizador: ").strip(),
    "senha": getpass("Senha: "),
    "porta": "22",
}
novo_nome = input("Novo hostname (ex: R1-ISDB): ").strip()
 
try:
    comandos = GERADORES["Hostname"]({"hostname": novo_nome})
    print("\nComandos a enviar:")
    for comando in comandos:
        print("  ", comando)
    if input("\nEnviar para o equipamento? (s/n): ").strip().lower() != "s":
        raise SystemExit("Cancelado.")
 
    print("\nResposta do equipamento:")
    print(aplicar_configuracao(dispositivo, comandos))
 
    ficheiro = fazer_backup(dispositivo)
    print(f"\nBackup guardado em: {ficheiro}")
    print("Confirme no router com: show running-config | include hostname")
except Exception as erro:
    print("ERRO:", erro)