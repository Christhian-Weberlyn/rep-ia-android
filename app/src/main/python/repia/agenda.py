"""Agenda, retornos e progresso. Linhagem: P15, P40, T1.26, T1.27,
A2.12, A2.13, A3.03, A3.04. Hipótese H12 (assuma que check-in é honesto)."""
from dataclasses import dataclass
from .modelos import Cliente
from .eventos import CheckIn, Evento, LivroEventos, TipoEvento
from .tempo_espaco import OrcamentoDia, tempo_livre


@dataclass
class RetornoAgendado:
    # P15: retorno futuro agendado obriga atenção naquele dia.
    cliente_id: int
    dia: int


def retornos_vencidos(clientes: list[Cliente], dia_atual: int) -> list[Cliente]:
    # T1.26 (de P15+P40+P07): agendado passado sem check-in posterior.
    return [c for c in clientes
            if c.retorno_agendado_dia is not None
            and c.retorno_agendado_dia < dia_atual
            and (c.ultimo_checkin_dia is None
                 or c.ultimo_checkin_dia < c.retorno_agendado_dia)]


def retornos_do_dia(clientes: list[Cliente], dia_atual: int) -> dict:
    # A2.13 (de P15+T1.26): retornos de hoje e vencidos antes da fila comum.
    return {"hoje": [c.nome for c in clientes
                     if c.retorno_agendado_dia == dia_atual],
            "vencidos": [c.nome for c in retornos_vencidos(clientes, dia_atual)]}


def progresso_rota(planejadas: list[Cliente], dia_atual: int) -> float:
    # T1.27 (de P13+P40): fração com check-in sobre planejadas.
    if not planejadas:
        return 0.0
    feitas = sum(1 for c in planejadas if c.ultimo_checkin_dia == dia_atual)
    return feitas / len(planejadas)


def registrar_checkin(c: Cliente, dia_atual: int,
                      livro: LivroEventos | None = None) -> CheckIn:
    # A2.12 (de P40+T1.27+T1.28, assuma que H12): marca visita realizada.
    checkin = CheckIn(c.id, dia_atual)
    c.ultimo_checkin_dia = dia_atual
    if livro is not None:
        livro.registrar(checkin.como_evento())
    return checkin


def plano_do_dia(rota_clientes: list[Cliente], fila: list[Cliente],
                 clientes: list[Cliente], dia_atual: int,
                 minutos_disponiveis: float = 480.0) -> dict:
    # A3.03 (de A2.02+A2.13+A2.07+P16): plano dentro da janela.
    from . import estoque
    return {"rota": [c.nome for c in rota_clientes],
            "fila_declarada": len(fila),  # P46
            "retornos": retornos_do_dia(clientes, dia_atual),
            "reposicoes": [c.nome for c in
                           estoque.reposicoes_sugeridas(clientes)],
            "tempo_livre_min": tempo_livre(
                rota_clientes, OrcamentoDia(minutos_disponiveis))}  # T1.28


def dia_executado(planejadas: list[Cliente], livro: LivroEventos,
                  dia_atual: int) -> dict:
    # A3.04 (de A2.12+A2.15+T1.27): executado vs planejado.
    eventos = livro.do_dia(dia_atual)
    return {"progresso": progresso_rota(planejadas, dia_atual),
            "checkins": sum(1 for e in eventos
                            if e.tipo is TipoEvento.CHECKIN),
            "pedidos": sum(1 for e in eventos
                           if e.tipo is TipoEvento.PEDIDO),
            "eventos": len(eventos)}
