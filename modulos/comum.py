"""Configurações comuns a Switches e Routers Cisco IOS.

Cada função recebe um dicionário de parâmetros (texto vindo da interface),
valida-os e devolve a lista de comandos para o send_config_set() do Netmiko.
"""
import re

from validacao import (ErroValidacao, validar_hostname, validar_inteiro,
                       validar_obrigatorio)


def _sem_espacos(valor: str, nome: str) -> str:
    valor = validar_obrigatorio(valor, nome)
    if " " in valor:
        raise ErroValidacao(f"{nome} não pode conter espaços.")
    return valor


def comandos_hostname(p: dict) -> list[str]:
    return [f"hostname {validar_hostname(p['hostname'])}"]


def comandos_utilizador(p: dict) -> list[str]:
    nome = _sem_espacos(p["username"], "Nome do utilizador")
    senha = _sem_espacos(p["password"], "Senha")
    if len(senha) < 8:
        raise ErroValidacao("A senha deve ter pelo menos 8 caracteres.")
    nivel = validar_inteiro(p["privilege"], "Privilégio", 0, 15)
    # 'secret' guarda a senha cifrada (hash) no equipamento
    return [f"username {nome} privilege {nivel} secret {senha}"]


def comandos_ssh(p: dict) -> list[str]:
    """Requer um utilizador local já criado, por causa do 'login local'."""
    dominio = _sem_espacos(p["dominio"], "Domínio")
    comandos = [f"ip domain-name {dominio}"]
    # Opcional: se já existir uma chave, o IOS pede confirmação
    if p.get("gerar_chave", False):
        comandos.append("crypto key generate rsa modulus 2048")
    comandos += [
        "ip ssh version 2",
        "line vty 0 15",
        " login local",
        " transport input ssh",
        "exit",
    ]
    return comandos


def ocultar_segredos(comandos: list[str]) -> list[str]:
    """Esconde senhas antes de mostrar os comandos no ecrã ou no log."""
    return [re.sub(r"\b(secret|password) \S+", r"\1 ********", c)
            for c in comandos]


GERADORES = {
    "Hostname": comandos_hostname,
    "Usuários Locais": comandos_utilizador,
    "Configuração SSH": comandos_ssh,
}
