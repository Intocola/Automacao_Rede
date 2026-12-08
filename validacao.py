"""Validação dos dados introduzidos pelo administrador.
Este módulo não depende da interface gráfica nem da rede.
"""
import ipaddress
import re


class ErroValidacao(ValueError):
    """Dado inválido; a mensagem pode ser mostrada ao utilizador."""


def validar_obrigatorio(valor: str, nome: str) -> str:
    """Rejeita campos vazios e caracteres que alteram um comando na CLI."""
    valor = valor.strip()
    if not valor:
        raise ErroValidacao(f"{nome} é obrigatório.")
    if "?" in valor or not valor.isprintable():
        raise ErroValidacao(f"{nome} contém caracteres não permitidos.")
    return valor


def validar_inteiro(valor: str, nome: str, minimo: int, maximo: int) -> int:
    valor = valor.strip()
    if not re.fullmatch(r"[0-9]+", valor) or not minimo <= int(valor) <= maximo:
        raise ErroValidacao(f"{nome}: indique um número entre {minimo} e {maximo}.")
    return int(valor)


def validar_ip(valor: str, nome: str = "Endereço IP") -> str:
    try:
        return str(ipaddress.IPv4Address(valor.strip()))
    except ValueError:
        raise ErroValidacao(f"{nome}: endereço IPv4 inválido.") from None


def validar_mascara(valor: str) -> str:
    """Aceita só máscaras com bits 1 contíguos, como 255.255.255.0."""
    mascara = validar_ip(valor, "Máscara")
    bits = format(int(ipaddress.IPv4Address(mascara)), "032b")
    if not re.fullmatch(r"1+0*", bits):
        raise ErroValidacao("Máscara inválida. Exemplo: 255.255.255.0")
    return mascara


def validar_porta_tcp(valor: str) -> int:
    return validar_inteiro(valor, "Porta SSH", 1, 65535)


def validar_vlan(valor: str) -> int:
    vlan = validar_inteiro(valor, "VLAN ID", 1, 4094)
    if 1002 <= vlan <= 1005:
        raise ErroValidacao("As VLANs 1002-1005 são reservadas.")
    return vlan


def validar_hostname(valor: str) -> str:
    """Letras, dígitos e hífen; começa por letra; até 63 caracteres."""
    valor = validar_obrigatorio(valor, "Hostname")
    if not re.fullmatch(r"[A-Za-z]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?", valor):
        raise ErroValidacao("Hostname inválido. Exemplo: SW-ANDAR-1")
    return valor
