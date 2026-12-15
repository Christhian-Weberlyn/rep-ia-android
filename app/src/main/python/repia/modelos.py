"""Tipos do domínio. Linhagem: P01-P08, P25, P32.
Ver ../../axiomatizacao-rep-ia.md §1 (grupo A) e §9."""
from dataclasses import dataclass, field
from enum import Enum
import itertools

_ids = itertools.count(1)


@dataclass
class Representante:
    # P01: agente único da sessão, destinatário das recomendações.
    nome: str
    cidade: str = "Garanhuns-PE"


class CategoriaPDV(Enum):
    # P04: categoria comercial declarada no cadastro.
    SUPERMERCADO = "Supermercado"
    PADARIA = "Padaria"
    MERCEARIA = "Mercearia"
    OUTRA = "Outra"

    @classmethod
    def de_texto(cls, texto: str) -> "CategoriaPDV":
        for c in cls:
            if c.value.lower() == texto.strip().lower():
                return c
        return cls.OUTRA


def validar_caixas(quantidade: float) -> int:
    # P06: mercadoria em unidades discretas; pedido é inteiro >= 0.
    if quantidade < 0 or int(quantidade) != quantidade:
        raise ValueError(f"quantidade de caixas inválida: {quantidade!r} (P06)")
    return int(quantidade)


@dataclass
class Cliente:
    # P02: identidade estável; P08: estado-fotografia sobre o qual se computa.
    nome: str
    bairro: str  # P05: localidade nomeável
    categoria: str = "Mercearia"  # P04
    id: int = field(default_factory=lambda: next(_ids))  # P02
    estoque_caixas: float = 0.0  # P17
    ritmo_caixas_dia: float = 0.0  # P19
    ciclo_dias: int = 14  # P24
    dias_sem_pedido: int = 0  # P20/P07
    ticket_medio: float = 0.0  # P25
    pontualidade: float = 1.0  # P26: 0..1
    distancia_km: float = 0.0  # P12
    tempo_deslocamento_min: float = 0.0  # P11
    historico_pedidos: list = field(default_factory=list)  # P20
    volume_medio_historico: float = 0.0  # P28
    volume_periodo_atual: float = 0.0  # P28
    retorno_agendado_dia: int | None = None  # P15
    vip: bool = False  # P32: marca declarada, não derivada de ticket
    limite_credito: float | None = None  # P27
    condicao_comercial: str = "14/21 dias"  # P29
    posicao_gps: tuple[float, float] | None = None  # P14
    ultimo_checkin_dia: int | None = None  # P40

    @property
    def categoria_enum(self) -> CategoriaPDV:
        # P04
        return CategoriaPDV.de_texto(self.categoria)

    @property
    def tem_historico(self) -> bool:
        # H02 (assuma que há histórico mínimo): sem ele, ritmo/média
        # não são estimáveis e o cliente entra por categoria (T1.19).
        return self.ritmo_caixas_dia > 0 and self.volume_medio_historico > 0

    def estado(self) -> "EstadoCliente":
        # P08: fotografia do estado neste instante.
        return EstadoCliente(self.id, self.estoque_caixas,
                             self.dias_sem_pedido, self.pontualidade)


@dataclass(frozen=True)
class EstadoCliente:
    # P08: estado como fotografia imutável para computação.
    cliente_id: int
    estoque_caixas: float
    dias_sem_pedido: int
    pontualidade: float


@dataclass
class Carteira:
    # P03: conjunto finito de clientes; pertinência decidível.
    representante: Representante  # P01
    clientes: list[Cliente] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.clientes)

    def __iter__(self):
        return iter(self.clientes)

    def contem(self, cliente_id: int) -> bool:
        # P03
        return any(c.id == cliente_id for c in self.clientes)

    def adicionar(self, cliente: Cliente) -> None:
        # P03 + P02: identidade não se duplica na carteira.
        if self.contem(cliente.id):
            raise ValueError(f"cliente já na carteira: {cliente.nome} (P02/P03)")
        self.clientes.append(cliente)

    def buscar(self, nome: str) -> Cliente | None:
        # P02: busca por identidade nomeada.
        alvo = nome.lower()
        return next((c for c in self.clientes if alvo in c.nome.lower()), None)
