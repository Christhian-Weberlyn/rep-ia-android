"""Conectividade e sincronização. Linhagem: P38, T1.31, T1.32, A2.17.
Hipótese relacionada: Q15/H-escopo — offline frequente o bastante."""
from dataclasses import dataclass, field
from enum import Enum
from .eventos import Evento, LivroEventos


class EstadoConexao(Enum):
    # P38: online/offline declarado; offline não é perda de registro.
    ONLINE = "online"
    OFFLINE = "offline"


@dataclass
class FilaSincronizacao:
    # T1.31 (de P38+P33+P36): registro offline preservado em fila.
    pendentes: list[Evento] = field(default_factory=list)
    conexao: EstadoConexao = EstadoConexao.ONLINE

    def enfileirar(self, evento: Evento) -> Evento:
        # T1.31
        self.pendentes.append(evento)
        return evento

    def sincronizar(self, livro: LivroEventos) -> int:
        # T1.32 (de T1.31+P07+P36): ordem temporal, proveniência preservada.
        if self.conexao is EstadoConexao.OFFLINE:
            return 0
        ordenados = sorted(self.pendentes, key=lambda e: e.chave_temporal())
        for evento in ordenados:
            livro.registrar(evento)
        self.pendentes.clear()
        return len(ordenados)


def enfileirar(fila: FilaSincronizacao, evento: Evento) -> Evento:
    # T1.31
    return fila.enfileirar(evento)


def sincronizar(fila: FilaSincronizacao, livro: LivroEventos) -> int:
    # T1.32
    return fila.sincronizar(livro)


def modo_offline(fila: FilaSincronizacao) -> EstadoConexao:
    # A2.17 (de P38+T1.31+T1.32): offline, campo continua localmente.
    fila.conexao = EstadoConexao.OFFLINE
    return fila.conexao
