"""Módulo 01 — Previsão de estoque.
Linhagem: P17-P24, T1.01, T1.02, T1.03, T1.11, T1.20-T1.23, A2.07.
Hipóteses: H01 prazo_entrega_dias, H02 historico_minimo,
H06 margem_dias, H16 janela_dias."""
import math
from dataclasses import dataclass
from .modelos import Cliente, validar_caixas


@dataclass(frozen=True)
class PrazoEntrega:
    # P22: prazo positivo entre pedido e entrega.
    dias: float = 1.0

    def __post_init__(self):
        if self.dias <= 0:
            raise ValueError("prazo de entrega deve ser positivo (P22)")


@dataclass(frozen=True)
class CicloCompra:
    # P24: ciclo típico de compra em dias.
    dias: int = 14


class Ruptura(Exception):
    # P23: ruptura é perda, evento a evitar.
    pass


def validar_estoque(estoque_caixas: float) -> float:
    # P17: estoque não-negativo; negativo é erro de registro.
    if estoque_caixas < 0:
        raise ValueError(f"estoque negativo: {estoque_caixas} (P17)")
    return estoque_caixas


def consumir(c: Cliente, dias: float = 1.0) -> float:
    # P18: consumo decresce o estoque monotonicamente entre reposições.
    c.estoque_caixas = max(0.0, c.estoque_caixas - ritmo_estimado(c) * dias)
    return c.estoque_caixas


def repor(c: Cliente, caixas: int) -> float:
    # P21: entrega acresce estoque (P06: inteiro).
    c.estoque_caixas += validar_caixas(caixas)
    return c.estoque_caixas


def ritmo_estimado(c: Cliente, janela_dias: int = 14,
                   historico_minimo: int = 1) -> float:
    # P19: ritmo local estimável; regularidade só local e fraca.
    # H16 (assuma que consumo é regular na janela) = janela_dias.
    # H02 (assuma que há histórico mínimo) = historico_minimo.
    if len(c.historico_pedidos) < historico_minimo and c.ritmo_caixas_dia <= 0:
        return 0.0
    return max(0.0, c.ritmo_caixas_dia)


def dias_ate_ruptura(c: Cliente) -> float | None:
    # T1.01 (de P17+P18+P19): estoque/ritmo; None sem histórico (P50).
    ritmo = ritmo_estimado(c)
    if ritmo <= 0:
        return None
    return validar_estoque(c.estoque_caixas) / ritmo


def precisa_repor(c: Cliente, prazo_entrega_dias: float = 1.0,
                  margem_dias: float = 1.0) -> bool:
    # T1.02 (de T1.01+P22+P23): repor quando dias <= prazo + margem.
    # H01 (assuma que prazo < horizonte útil) = prazo_entrega_dias.
    # H06 (assuma que estoque declarado aproxima a prateleira) = margem_dias.
    PrazoEntrega(prazo_entrega_dias)
    d = dias_ate_ruptura(c)
    return d is not None and d <= prazo_entrega_dias + margem_dias


def pedido_sugerido_caixas(c: Cliente) -> int:
    # T1.03 (de P06+P19+P24): cobrir o ciclo, em caixas inteiras.
    falta = ritmo_estimado(c) * CicloCompra(c.ciclo_dias).dias - c.estoque_caixas
    return max(0, math.ceil(falta))


def urgencia(c: Cliente, horizonte_dias: float = 14.0) -> float:
    # T1.11 (de T1.01+P50): [0,1] decrescente; neutra 0.3 sem histórico.
    d = dias_ate_ruptura(c)
    if d is None:
        return 0.3
    return max(0.0, min(1.0, 1.0 - d / horizonte_dias))


def dias_sem_pedido_calc(c: Cliente, dia_atual: int | None = None,
                         dia_ultimo_pedido: int | None = None) -> int:
    # T1.20 (de P07+P20+P24): tempo desde o último pedido.
    if dia_atual is not None and dia_ultimo_pedido is not None:
        return max(0, dia_atual - dia_ultimo_pedido)
    return c.dias_sem_pedido


def atraso_ciclo(c: Cliente) -> int:
    # T1.21 (de T1.20+P24): dias além do ciclo sem pedir.
    return max(0, dias_sem_pedido_calc(c) - c.ciclo_dias)


def estoque_esperado(c: Cliente, horizonte_dias: float,
                     entregas_caixas: float = 0.0) -> float:
    # T1.22 (de P18+P21+T1.01): atual + entregas − consumo esperado.
    return max(0.0, c.estoque_caixas + entregas_caixas
               - ritmo_estimado(c) * horizonte_dias)


def cobertura(c: Cliente) -> dict:
    # T1.23 (de T1.01+P24): cobertura em dias vs ciclo.
    d = dias_ate_ruptura(c)
    return {"dias_cobertura": d, "ciclo_dias": c.ciclo_dias,
            "cobre_ciclo": bool(d is not None and d >= c.ciclo_dias)}


def reposicoes_sugeridas(clientes: list[Cliente],
                         prazo_entrega_dias: float = 1.0,
                         margem_dias: float = 1.0) -> list[Cliente]:
    # A2.07 (de T1.02+P03): clientes no ponto de reposição.
    return [c for c in clientes
            if precisa_repor(c, prazo_entrega_dias, margem_dias)]
