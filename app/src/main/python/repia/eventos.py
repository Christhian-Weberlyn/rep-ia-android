"""Eventos e histórico. Linhagem: P07, P20, P36, P40."""
from dataclasses import dataclass, field
from enum import Enum


class TipoEvento(Enum):
    # P07: visitas, pedidos, pagamentos e feedback são eventos datáveis.
    VISITA = "visita"
    PEDIDO = "pedido"
    PAGAMENTO = "pagamento"
    CHECKIN = "checkin"  # P40
    FEEDBACK = "feedback"
    CADASTRO = "cadastro"


@dataclass
class Evento:
    # P07: evento com instante registrável e ordem temporal.
    tipo: TipoEvento
    cliente_id: int | None
    dia: int
    detalhe: str = ""
    origem: str = "sistema"  # P36: proveniência

    def chave_temporal(self) -> tuple[int, str]:
        # P07: ordem temporal total para sincronização (T1.32).
        return (self.dia, self.tipo.value)


@dataclass
class CheckIn:
    # P40: chegada registrada como evento próprio; prova presença,
    # não transação.
    cliente_id: int
    dia: int
    origem: str = "campo"  # P36

    def como_evento(self) -> Evento:
        # P40 -> P07
        return Evento(TipoEvento.CHECKIN, self.cliente_id, self.dia,
                      "check-in", self.origem)


@dataclass
class HistoricoPedidos:
    # P20: pedidos passados por cliente, quantidade e data.
    registros: list[tuple[int, int]] = field(default_factory=list)  # (dia, caixas)

    def registrar(self, dia: int, caixas: int) -> None:
        # P20 + P06 (inteiro, via modelos.validar_caixas no chamador)
        self.registros.append((dia, caixas))
        self.registros.sort()

    def ultimo_dia(self) -> int | None:
        # P20/P07
        return self.registros[-1][0] if self.registros else None

    def total_caixas(self) -> int:
        # P20
        return sum(q for _, q in self.registros)


@dataclass
class LivroEventos:
    # P07 + P36: livro de eventos com proveniência, base da auditoria.
    eventos: list[Evento] = field(default_factory=list)

    def registrar(self, evento: Evento) -> Evento:
        # P07
        self.eventos.append(evento)
        return evento

    def do_cliente(self, cliente_id: int) -> list[Evento]:
        # P07/P02: linha do tempo de um cliente (A3.11).
        return sorted((e for e in self.eventos if e.cliente_id == cliente_id),
                      key=lambda e: e.chave_temporal())

    def do_dia(self, dia: int) -> list[Evento]:
        # P07 (A2.24)
        return [e for e in self.eventos if e.dia == dia]
