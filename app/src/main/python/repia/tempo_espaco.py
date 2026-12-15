"""Tempo e espaço. Linhagem: P09-P16, T1.17, T1.18, T1.28.
Hipóteses: H08 (assuma que deslocamento estimado ordena bem),
H09 (assuma que atendimento médio basta para planejar)."""
from dataclasses import dataclass, field
from .modelos import Cliente


@dataclass
class OrcamentoDia:
    # P09: dia de trabalho é orçamento finito de minutos.
    minutos_disponiveis: float = 480.0

    def cabe(self, custo_min: float, ja_gasto: float = 0.0) -> bool:
        # P09
        return ja_gasto + custo_min <= self.minutos_disponiveis


@dataclass(frozen=True)
class JanelaTrabalho:
    # P16: janela no relógio fora da qual visita não se agenda.
    inicio_min: int = 8 * 60
    fim_min: int = 18 * 60

    @property
    def duracao_min(self) -> int:
        # P16
        return self.fim_min - self.inicio_min

    def contem(self, instante_min: int) -> bool:
        # P16
        return self.inicio_min <= instante_min <= self.fim_min


@dataclass(frozen=True)
class DistanciaKm:
    # P12: distância mensurável, distinta do tempo que leva (P11).
    km: float

    def __post_init__(self):
        if self.km < 0:
            raise ValueError("distância negativa (P12)")


@dataclass(frozen=True)
class PosicaoGPS:
    # P14: posição capturável no cadastro, precisão declarada.
    latitude: float
    longitude: float
    precisao_m: float = 10.0


@dataclass
class Rota:
    # P13: rota é sequência ordenada; a ordem é parte do objeto.
    paradas: list[Cliente] = field(default_factory=list)

    def nomes(self) -> list[str]:
        # P13
        return [c.nome for c in self.paradas]


def custo_atendimento(minutos_por_visita: float = 30.0) -> float:
    # P10: cada visita consome atendimento positivo.
    # H09 (assuma que a média basta) é o parâmetro minutos_por_visita.
    if minutos_por_visita <= 0:
        raise ValueError("atendimento deve ser positivo (P10)")
    return minutos_por_visita


def custo_deslocamento(c: Cliente) -> float:
    # P11: deslocamento mensurável em minutos.
    # H08 (assuma que a estimativa ordena bem) mora no dado do cliente.
    return max(0.0, c.tempo_deslocamento_min)


def custo_visita(c: Cliente, minutos_por_visita: float = 30.0) -> float:
    # T1.17 (de P10+P11): custo total = deslocamento + atendimento.
    return custo_deslocamento(c) + custo_atendimento(minutos_por_visita)


def viavel(clientes: list[Cliente], orcamento: OrcamentoDia,
           janela: JanelaTrabalho | None = None,
           minutos_por_visita: float = 30.0) -> bool:
    # T1.18 (de P09+P16+T1.17): soma dos custos cabe no orçamento/janela.
    total = sum(custo_visita(c, minutos_por_visita) for c in clientes)
    limite = orcamento.minutos_disponiveis
    if janela is not None:
        limite = min(limite, janela.duracao_min)
    return total <= limite


def tempo_livre(clientes_planejados: list[Cliente],
                orcamento: OrcamentoDia,
                minutos_por_visita: float = 30.0) -> float:
    # T1.28 (de P09+T1.17): orçamento menos custos planejados.
    gasto = sum(custo_visita(c, minutos_por_visita)
                for c in clientes_planejados)
    return orcamento.minutos_disponiveis - gasto
