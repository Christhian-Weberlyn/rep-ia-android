"""Módulo 06 — Saúde financeira.
Linhagem: P25-P31, T1.05, T1.14, T1.15, T1.16, T1.25, A2.04, A2.14.
Hipóteses: H07 limiares, H10 limite por categoria. P47: recomendar."""
from dataclasses import dataclass
from enum import Enum
from .modelos import Cliente


@dataclass(frozen=True)
class TicketMedio:
    # P25: ticket médio em moeda.
    valor: float


@dataclass(frozen=True)
class Pontualidade:
    # P26: fração paga em dia, 0..1.
    fracao: float

    def __post_init__(self):
        if not 0.0 <= self.fracao <= 1.0:
            raise ValueError("pontualidade fora de [0,1] (P26)")


@dataclass(frozen=True)
class LimiteCredito:
    # P27: teto de exposição para venda a prazo.
    valor: float


@dataclass(frozen=True)
class CondicaoComercial:
    # P29: condição declarada, ex. 14/21 dias.
    texto: str = "14/21 dias"


class EstadoInadimplencia(Enum):
    # P30: inadimplência é estado com consequências próprias.
    ADIMPLENTE = "adimplente"
    INADIMPLENTE = "inadimplente"


class Faixa(Enum):
    EM_DIA = "em dia"
    ATENCAO = "atenção"
    INADIMPLENTE = "inadimplente"


# T1.05: limiares declarados. H07 (assuma que pontualidade passada
# prediz o próximo pagamento) mora nestes números, visíveis.
LIMIAR_EM_DIA = 0.9
LIMIAR_ATENCAO = 0.6


def faixa(c: Cliente, limiar_em_dia: float = LIMIAR_EM_DIA,
          limiar_atencao: float = LIMIAR_ATENCAO) -> Faixa:
    # T1.05 (de P26+P30): classificação por pontualidade.
    p = Pontualidade(c.pontualidade).fracao
    if p >= limiar_em_dia:
        return Faixa.EM_DIA
    if p >= limiar_atencao:
        return Faixa.ATENCAO
    return Faixa.INADIMPLENTE


def estado_inadimplencia(c: Cliente) -> EstadoInadimplencia:
    # P30
    return (EstadoInadimplencia.INADIMPLENTE
            if faixa(c) is Faixa.INADIMPLENTE
            else EstadoInadimplencia.ADIMPLENTE)


def risco(c: Cliente) -> float:
    # T1.14 (de P26): risco = 1 − pontualidade.
    return 1.0 - Pontualidade(c.pontualidade).fracao


def valor_pedido(c: Cliente, caixas: int | None = None,
                 preco_caixa: float | None = None) -> float:
    # P31: valor do pedido; sem preço, ticket de referência (P25).
    if caixas is not None and preco_caixa is not None:
        return caixas * preco_caixa
    return TicketMedio(c.ticket_medio).valor


def exposicao(c: Cliente, valor: float | None = None) -> dict:
    # T1.16 (de P27+P31): pedido vs limite.
    v = valor_pedido(c) if valor is None else valor
    if c.limite_credito is None:
        return {"valor": v, "limite": None,
                "situacao": "sem limite declarado (P50)"}
    limite = LimiteCredito(c.limite_credito).valor
    situacao = ("dentro" if v < limite else
                "no teto" if v == limite else "acima do limite")
    return {"valor": v, "limite": limite, "situacao": situacao,
            "folga": limite - v}


def acao_recomendada(c: Cliente) -> str:
    # A2.04 (de T1.05+P47): ação por faixa, recomendação ao humano.
    return {
        Faixa.EM_DIA: "pode oferecer condição especial",
        Faixa.ATENCAO: "negociar / enviar segunda via",
        Faixa.INADIMPLENTE: "vender só à vista; cobrança presencial",
    }[faixa(c)]


def resumo_carteira(clientes: list[Cliente]) -> dict:
    # T1.15 (de P03+T1.05): somam a carteira inteira (T0: 74/17/9).
    total = len(clientes) or 1
    contagem = {f: 0 for f in Faixa}
    for c in clientes:
        contagem[faixa(c)] += 1
    return {f.value: (n, round(100 * n / total)) for f, n in contagem.items()}


def concentracao_ticket(clientes: list[Cliente], top: int = 10) -> float:
    # T1.25 (de P25+P03): participação dos maiores tickets.
    total = sum(c.ticket_medio for c in clientes)
    if total <= 0:
        return 0.0
    maiores = sorted((c.ticket_medio for c in clientes), reverse=True)[:top]
    return sum(maiores) / total


def conferir_pedido(c: Cliente, caixas_sugeridas: int,
                    preco_caixa: float | None = None) -> dict:
    # A2.14 (de T1.03+T1.16+P29): conferir contra limite/condição (P47).
    valor = valor_pedido(c, caixas_sugeridas, preco_caixa)
    return {"cliente": c.nome, "caixas": caixas_sugeridas, "valor": valor,
            "condicao": CondicaoComercial(c.condicao_comercial).texto,
            "exposicao": exposicao(c, valor), "acao": acao_recomendada(c)}
