"""Liga os dados recolhidos pela interface aos geradores e à ligação SSH."""
from conexao import ErroConexao, aplicar_configuracao, fazer_backup
from modulos.comum import GERADORES
from validacao import ErroValidacao


def executar_dispositivo(dispositivo: dict) -> str:
    """Executa a configuração pedida e devolve o texto para o log."""
    tipo = dispositivo["tipo_equipamento"]
    configuracao = dispositivo["tipo_config"]
    try:
        if tipo not in ("Switch", "Router"):
            return f"IGNORADO: o tipo '{tipo}' ainda não é suportado."
        if configuracao == "Backup de Configuração":
            return f"SUCESSO: backup guardado em {fazer_backup(dispositivo)}"
        if configuracao not in GERADORES:
            return f"IGNORADO: '{configuracao}' ainda não é suportado."
        comandos = GERADORES[configuracao](dispositivo["parametros"])
        aplicar_configuracao(dispositivo, comandos)
        return "SUCESSO: configuração aplicada e gravada."
    except (ErroValidacao, ErroConexao) as erro:
        return f"ERRO: {erro}"
    except Exception as erro:  # o log nunca deve ficar sem resposta
        return f"ERRO inesperado: {type(erro).__name__}"
