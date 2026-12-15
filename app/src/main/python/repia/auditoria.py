"""Proveniência, auditoria e retroalimentação.
Linhagem: P36, P49, A2.16, A2.24."""
from dataclasses import dataclass
from .eventos import Evento, LivroEventos


@dataclass(frozen=True)
class Proveniencia:
    # P36: origem e instante de todo dado; sem ela, erro não é auditável.
    origem: str
    dia: int
    autor: str = "representante"


@dataclass
class CicloRetroalimentacao:
    # P49: uso gera registro que atualiza estado; sistema é ciclo.
    livro: LivroEventos
    registros: int = 0

    def registrar_uso(self, evento: Evento) -> Evento:
        # P49
        self.registros += 1
        return self.livro.registrar(evento)


def eventos_do_dia(livro: LivroEventos, dia: int) -> list[dict]:
    # A2.24 (de P36+P07+T1.33): quem, quando, origem — listável.
    return [{"tipo": e.tipo.value, "cliente_id": e.cliente_id,
             "dia": e.dia, "detalhe": e.detalhe, "origem": e.origem}
            for e in livro.do_dia(dia)]
