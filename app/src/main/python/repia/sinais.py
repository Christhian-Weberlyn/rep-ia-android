"""Módulo 03 — Sinais do cliente.
Linhagem: P28, P45, T1.04, T1.24, A2.03.
Hipótese H05 (assuma que queda antecede perda) = limiar_queda."""
from dataclasses import dataclass
from .modelos import Cliente


@dataclass(frozen=True)
class Volumes:
    # P28: média histórica e período atual comparáveis.
    medio_historico: float
    periodo_atual: float


@dataclass(frozen=True)
class LimiarAlerta:
    # P45: alerta por limiar declarado, não por impressão.
    queda: float = -0.20


LIMIAR_QUEDA = LimiarAlerta().queda


def variacao_volume(c: Cliente) -> float | None:
    # T1.04 (de P28): (atual − média)/média; None sem média (P50/H02).
    v = Volumes(c.volume_medio_historico, c.volume_periodo_atual)
    if v.medio_historico <= 0:
        return None
    return (v.periodo_atual - v.medio_historico) / v.medio_historico


def queda_absoluta(c: Cliente) -> float | None:
    # T1.24 (de P28+T1.04): leitura absoluta ao lado da relativa.
    if c.volume_medio_historico <= 0:
        return None
    return c.volume_periodo_atual - c.volume_medio_historico


def alerta(c: Cliente, limiar_queda: float = LIMIAR_QUEDA) -> str | None:
    # A2.03 (de T1.04+P45, assuma que H05): alerta com ação recomendada.
    LimiarAlerta(limiar_queda)
    v = variacao_volume(c)
    if v is not None and v <= limiar_queda:
        return (f"queda de {abs(v):.0%} no volume — "
                f"ação recomendada: visita de negociação (assuma que H05)")
    return None


def clientes_em_queda(clientes: list[Cliente],
                      limiar_queda: float = LIMIAR_QUEDA) -> list[Cliente]:
    # A2.03 aplicado à carteira (P03).
    return [c for c in clientes if alerta(c, limiar_queda)]
