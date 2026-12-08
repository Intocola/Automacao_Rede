"""Ligação SSH aos equipamentos Cisco IOS através do Netmiko.

Não depende da interface gráfica. Em caso de falha lança ErroConexao,
com uma mensagem que pode ser mostrada ao administrador.
"""
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import re

from netmiko import ConnectHandler
from netmiko.exceptions import (ConfigInvalidException,
                                NetmikoAuthenticationException,
                                NetmikoTimeoutException)

from modulos.comum import ocultar_segredos

TIPOS_NETMIKO = {"Switch": "cisco_ios", "Router": "cisco_ios"}
ERROS_IOS = r"% (Invalid|Incomplete|Ambiguous)"


class ErroConexao(Exception):
    """Falha na ligação ou na execução de comandos."""


@contextmanager
def _sessao(dispositivo: dict):
    """Abre a sessão, entra em modo privilegiado e fecha no fim."""
    tipo = dispositivo["tipo_equipamento"]
    if tipo not in TIPOS_NETMIKO:
        raise ErroConexao(f"O tipo '{tipo}' ainda não é suportado.")

    ip = dispositivo["ip"]
    try:
        with ConnectHandler(
            device_type=TIPOS_NETMIKO[tipo],
            host=ip,
            username=dispositivo["usuario"],
            password=dispositivo["senha"],
            port=int(dispositivo.get("porta", 22)),
            secret=dispositivo.get("enable", ""),
            use_keys=False,     # só autenticação por senha
            allow_agent=False,  # não tentar chaves do agente SSH
        ) as ligacao:
            if not ligacao.check_enable_mode():
                ligacao.enable()
            yield ligacao
    except ConfigInvalidException as erro:
        detalhe = ocultar_segredos([str(erro)])[0]
        raise ErroConexao(
            f"{ip}: comando rejeitado. A configuração não foi gravada, mas os "
            f"comandos anteriores podem estar activos.\n{detalhe}") from None
    except NetmikoAuthenticationException:
        raise ErroConexao(f"{ip}: utilizador ou senha incorrectos.") from None
    except NetmikoTimeoutException as erro:
        raise ErroConexao(f"{ip}: não foi possível ligar.\n{erro}") from None
    except ErroConexao:
        raise
    except Exception as erro:
        detalhe = ocultar_segredos([str(erro)])[0]
        raise ErroConexao(f"{ip}: {detalhe}") from None


def executar_consulta(dispositivo: dict, comando: str) -> str:
    """Executa um comando 'show' e devolve a resposta."""
    with _sessao(dispositivo) as ligacao:
        return ligacao.send_command(comando, read_timeout=90)


def aplicar_configuracao(dispositivo: dict, comandos: list[str]) -> str:
    """Envia os comandos e grava apenas se nenhum for rejeitado."""
    if not comandos:
        raise ErroConexao("Não há comandos para enviar.")
    # O 'hostname' muda o prompt a meio da sessão, e o Netmiko continuaria à
    # espera do prompt antigo. Por isso é enviado à parte, no fim.
    hostnames = [c for c in comandos if c.startswith("hostname ")]
    normais = [c for c in comandos if not c.startswith("hostname ")]

    with _sessao(dispositivo) as ligacao:
        saida = ""
        if normais:
            saida += ligacao.send_config_set(
                normais, error_pattern=ERROS_IOS, read_timeout=60)
        for comando in hostnames:
            ligacao.config_mode()
            resposta = ligacao.send_command_timing(
                comando, strip_prompt=False, strip_command=False)
            ligacao.exit_config_mode()
            ligacao.set_base_prompt()  # passa a usar o prompt novo
            if re.search(ERROS_IOS, resposta):
                raise ErroConexao(
                    f"{dispositivo['ip']}: hostname rejeitado.\n{resposta}")
            saida += resposta
        saida += ligacao.save_config()
    return "\n".join(ocultar_segredos(saida.splitlines()))


def fazer_backup(dispositivo: dict, pasta: str = "backups") -> Path:
    """Guarda a running-config num ficheiro com data e hora."""
    configuracao = executar_consulta(dispositivo, "show running-config")
    nome = re.sub(r"[^0-9A-Za-z.-]", "_", dispositivo["ip"])
    destino = Path(pasta)
    destino.mkdir(parents=True, exist_ok=True)
    ficheiro = destino / f"{nome}_{datetime.now():%Y%m%d_%H%M%S}.txt"
    ficheiro.write_text(configuracao, encoding="utf-8")
    return ficheiro
