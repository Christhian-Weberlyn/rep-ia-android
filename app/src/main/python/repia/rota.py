"""Módulo 04 — Rota inteligente e próxima melhor ação.
Linhagem: P09, P11, P12, P41-P47, T1.06, T1.07, T1.10, T1.12, T1.13,
T1.29, T1.30, A2.01, A2.02, A2.11, A3.09, A3.18, A4.08.
Hipóteses: H04 pesos (assuma que expressam preferência),
H13 peso_vip=0 (assuma que VIP não pesa além do medido),
H14 cobertura_minima opcional."""
from dataclasses import dataclass, replace
from .modelos import Cliente
from . import estoque, financeira, sinais
from .tempo_espaco import OrcamentoDia, Rota, custo_visita


@dataclass
class Criterios:
    # P41: critérios numéricos comparáveis por cliente.
    urgencia: float
    proximidade: float
    ticket: float
    risco: float


@dataclass
class Pesos:
    # P42: pesos pertencem ao representante, ajustáveis (cena 11).
    # H04 (assuma que expressam a preferência dele) é por isso parâmetro.
    urgencia: float = 0.45
    proximidade: float = 0.20
    ticket: float = 0.20
    risco: float = 0.15
    vip: float = 0.0  # H13 (assuma que VIP não pesa além do medido)

    def __post_init__(self):
        if min(self.urgencia, self.proximidade, self.ticket,
               self.risco, self.vip) < 0:
            raise ValueError("pesos negativos invertem critério (P43)")


@dataclass
class FilaDeclarada:
    # P46: fora da rota permanece declarado; descarte silencioso proibido.
    clientes: list[Cliente]

    def __len__(self) -> int:
        return len(self.clientes)


def proximidade(c: Cliente, alcance_km: float = 10.0) -> float:
    # T1.12 (de P12): [0,1] decrescente na distância.
    return max(0.0, 1.0 - c.distancia_km / alcance_km)


def ticket_normalizado(c: Cliente, ticket_max: float) -> float:
    # T1.13 (de P25+P03): ticket / maior ticket da carteira.
    return c.ticket_medio / ticket_max if ticket_max > 0 else 0.0


def criterios(c: Cliente, ticket_max: float) -> Criterios:
    # P41: vetor de critérios medidos do cliente.
    return Criterios(estoque.urgencia(c), proximidade(c),
                     ticket_normalizado(c, ticket_max), financeira.risco(c))


def score(c: Cliente, pesos: Pesos, ticket_max: float) -> float:
    # T1.06 (de P41+P42+P43): soma ponderada monótona menos risco.
    # P43: mais urgência/proximidade/ticket nunca diminui o score.
    k = criterios(c, ticket_max)
    return (pesos.urgencia * k.urgencia
            + pesos.proximidade * k.proximidade
            + pesos.ticket * k.ticket
            - pesos.risco * k.risco
            + pesos.vip * (1.0 if c.vip else 0.0))  # P32/H13


def chave_ordenacao(c: Cliente, pesos: Pesos, ticket_max: float):
    # P44: desempate determinístico por T1.01, depois identidade P02.
    d = estoque.dias_ate_ruptura(c)
    return (-score(c, pesos, ticket_max),
            d if d is not None else 999.0, c.id)


def ordenar(clientes: list[Cliente],
            pesos: Pesos | None = None) -> list[Cliente]:
    # T1.07 (de T1.06+P44): ordenação total determinística (A4.08).
    pesos = pesos or Pesos()
    ticket_max = max((c.ticket_medio for c in clientes), default=0.0)
    return sorted(clientes, key=lambda c: chave_ordenacao(c, pesos, ticket_max))


def motivo(c: Cliente) -> str:
    # T1.30 (de P50+T1.01+T1.04+T1.05): motivo derivado, nunca inventado.
    d = estoque.dias_ate_ruptura(c)
    if d is not None and d <= 3:
        return f"estoque dura só mais {d:.0f} dia(s) (T1.01)"
    a = sinais.alerta(c)
    if a:
        return a
    if financeira.faixa(c) is financeira.Faixa.INADIMPLENTE:
        return "inadimplente: cobrança presencial (A2.04)"
    if d is not None:
        return f"ruptura em {d:.0f} dias (T1.01)"
    return "sem histórico: visita de cadastro/relacionamento (H02)"


def proxima_melhor_acao(clientes: list[Cliente],
                        pesos: Pesos | None = None
                        ) -> tuple[Cliente, str] | None:
    # A2.01 (de T1.07+T1.30): maior score, motivo derivado.
    if not clientes:
        return None
    topo = ordenar(clientes, pesos)[0]
    return topo, motivo(topo)


def rota_do_dia(clientes: list[Cliente], minutos_disponiveis: float,
                pesos: Pesos | None = None,
                minutos_por_visita: float = 30.0,
                cobertura_minima: int = 0
                ) -> tuple[list[Cliente], list[Cliente]]:
    # A2.02 (de T1.07+T1.18+P46): prefixo viável; resto é fila declarada.
    # H14 (assuma que piso pode ser exigido) = cobertura_minima opcional:
    # garante ao menos N visitas mesmo estourando a estimativa, declarando.
    orcamento = OrcamentoDia(minutos_disponiveis)  # P09
    ordenados = ordenar(clientes, pesos)
    caminho, fila, gasto = [], [], 0.0
    for c in ordenados:
        custo = custo_visita(c, minutos_por_visita)  # T1.17
        if orcamento.cabe(custo, gasto) or len(caminho) < cobertura_minima:
            caminho.append(c)
            gasto += custo
        else:
            fila.append(c)
    Rota(caminho)  # P13: sequência ordenada
    FilaDeclarada(fila)  # P46
    return caminho, fila


def economia_minutos(clientes: list[Cliente],
                     pesos: Pesos | None = None) -> float:
    # T1.10 (de P09+P11+T1.07): deslocamento ingênuo menos o por score.
    # O teorema garante computabilidade; o valor é dos dados.
    ingenua = sorted(clientes, key=lambda c: c.distancia_km)
    inteligente = ordenar(clientes, pesos)
    return float(sum(c.tempo_deslocamento_min for c in ingenua)
            - sum(c.tempo_deslocamento_min for c in inteligente))


def sensibilidade_peso(clientes: list[Cliente], criterio: str,
                       delta: float = 0.1,
                       pesos: Pesos | None = None) -> dict:
    # T1.29 (de P42+P43+T1.06): variar um peso só age via seu critério.
    base = pesos or Pesos()
    variado = replace(base, **{criterio: getattr(base, criterio) + delta})
    antes = [c.nome for c in ordenar(clientes, base)]
    depois = [c.nome for c in ordenar(clientes, variado)]
    return {"criterio": criterio, "delta": delta,
            "mudou_ordem": antes != depois, "antes": antes, "depois": depois}


def recalcular_com_pesos(clientes: list[Cliente], pesos: Pesos,
                         minutos_disponiveis: float = 480.0) -> dict:
    # A2.11 (de P42+T1.06+T1.10, assuma que H04): recálculo imediato.
    caminho, fila = rota_do_dia(clientes, minutos_disponiveis, pesos)
    return {"ordenacao": [c.nome for c in ordenar(clientes, pesos)],
            "rota": [c.nome for c in caminho], "fila": len(fila),
            "economia_min": economia_minutos(clientes, pesos)}


def simular_pesos(clientes: list[Cliente], pesos: Pesos) -> dict:
    # A3.09 (de A2.11+P47): simula sem gravar; gravar é ato separado.
    resultado = recalcular_com_pesos(clientes, pesos)
    resultado["gravado"] = False
    return resultado


def comparar_ordens(clientes: list[Cliente]) -> dict:
    # A3.18 (de T1.10+A2.11): score vs proximidade vs urgência.
    ordens = {
        "score": ordenar(clientes),
        "proximidade": ordenar(clientes, Pesos(0, 1, 0, 0)),
        "urgencia": ordenar(clientes, Pesos(1, 0, 0, 0)),
    }
    return {nome: {"primeiro": lista[0].nome if lista else None,
                   "deslocamento_total_min": sum(
                       c.tempo_deslocamento_min for c in lista)}
            for nome, lista in ordens.items()}
