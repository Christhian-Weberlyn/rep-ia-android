"""Painel diário. Linhagem: A3.01, A3.02, A3.10, A3.14, A4.06.
Mostra o que G2 deriva, e só isso; escopo H18 declarado em toda saída."""
from .modelos import Cliente
from . import estoque, financeira, rota, sinais, agenda
from .dados import REPRESENTANTE, CIDADE
from .modulos import MODULOS_CONHECIDOS, aplicar_modulos
from .tempo_espaco import OrcamentoDia, tempo_livre

MODULOS = MODULOS_CONHECIDOS
VERSAO = "REP IA v2.5 — Modo Campo"


def cabecalho() -> dict:
    # A3.14 (de H18+P50) + A4.06: versão, cidade e escopo declarados;
    # nenhuma promessa fora de G0.
    return {"versao": VERSAO, "representante": REPRESENTANTE,
            "cidade": CIDADE,
            "escopo": "assuma que H18 (escopo restrito); fora dele, "
                      "nada se afirma",
            "nao_promete": "aumento de vendas, acerto de previsão, "
                           "execução sem confirmação (P47)"}


def alertas_consolidados(clientes: list[Cliente],
                         dia_atual: int = 0) -> dict:
    # A3.10 (de A2.03+A2.07+T1.26): sinal, ruptura e retorno vencido
    # consolidados sem duplicar cliente.
    consolidado: dict[str, list[str]] = {}
    for c in clientes:
        motivos = []
        if sinais.alerta(c):
            motivos.append(sinais.alerta(c))
        if estoque.precisa_repor(c):
            motivos.append(f"reposição: ruptura em "
                           f"{estoque.dias_ate_ruptura(c):.0f} dia(s) (T1.01)")
        if c in agenda.retornos_vencidos(clientes, dia_atual):
            motivos.append("retorno vencido (T1.26)")
        if motivos:
            consolidado[c.nome] = motivos
    return consolidado


def painel(clientes: list[Cliente], minutos_disponiveis: float = 480,
           pesos: rota.Pesos | None = None,
           modulos_ativos: list[str] | None = None,
           dia_atual: int = 0) -> dict:
    # A3.01 (de A2.01+A2.02+A2.07+A2.20+A2.03+T1.28): painel diário.
    # A3.02 (de A3.01+A2.19): respeita módulos desligados (T1.35).
    ativos = modulos_ativos if modulos_ativos is not None else MODULOS
    resultado: dict = {**cabecalho(), "contas": len(clientes)}
    caminho: list[Cliente] = []
    if "rota" in ativos:
        acao = rota.proxima_melhor_acao(clientes, pesos)
        if acao:
            topo, motivo = acao
            resultado["proxima_melhor_acao"] = {
                "cliente": topo.nome, "bairro": topo.bairro,
                "distancia_km": topo.distancia_km, "motivo": motivo}
        caminho, fila = rota.rota_do_dia(clientes, minutos_disponiveis, pesos)
        resultado["rota_do_dia"] = [c.nome for c in caminho]
        resultado["fila_declarada"] = len(fila)  # P46/A2.02
        resultado["tempo_livre_min"] = tempo_livre(
            caminho, OrcamentoDia(minutos_disponiveis))  # T1.28
        resultado["progresso_rota"] = agenda.progresso_rota(caminho, dia_atual)
    if "estoque" in ativos:
        resultado["reposicoes_sugeridas"] = len(
            estoque.reposicoes_sugeridas(clientes))  # A2.07
    if "financeira" in ativos:
        resultado["saude_financeira"] = financeira.resumo_carteira(clientes)
    if "sinais" in ativos:
        resultado["alertas"] = {c.nome: sinais.alerta(c) for c in clientes
                                if sinais.alerta(c)}  # A2.03, assuma H05
    resultado["alertas_consolidados"] = alertas_consolidados(
        clientes, dia_atual)  # A3.10
    resultado["retornos"] = agenda.retornos_do_dia(clientes, dia_atual)
    return aplicar_modulos(resultado, ativos,
                           {"voz": [], "pdv": []})  # T1.35


def registrar_feedback(feedback: list[dict], tipo: str, texto: str,
                       estrelas: int) -> dict:
    # Compatibilidade: ver feedback.CaixaFeedback (P37/T1.34/A2.16).
    item = {"tipo": tipo, "texto": texto, "estrelas": estrelas,
            "status": "em análise"}
    feedback.append(item)
    return item
