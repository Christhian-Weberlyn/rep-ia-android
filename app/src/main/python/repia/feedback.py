"""Feedback do representante. Linhagem: P37, T1.34, A2.16, A3.16.
Hipótese H11 (assuma que feedback é lido e pode virar mudança)."""
from dataclasses import dataclass, field
from enum import Enum


class TipoFeedback(Enum):
    # P37: sugestão, relato de campo/bug, elogio/caso (cena 13).
    SUGESTAO = "sugestão de melhoria"
    RELATO = "relato de campo/bug"
    ELOGIO = "elogio/caso"


@dataclass
class Feedback:
    # P37: feedback sobre o sistema; relato de visita (P33) é sobre cliente.
    tipo: str
    texto: str
    estrelas: int
    dia: int = 0
    status: str = "em análise"  # T1.34: acompanhável
    anexo: str | None = None

    def __post_init__(self):
        if not 1 <= self.estrelas <= 5:
            raise ValueError("avaliação fora de 1..5 estrelas (P37)")


@dataclass
class CaixaFeedback:
    itens: list[Feedback] = field(default_factory=list)

    def registrar(self, tipo: str, texto: str, estrelas: int,
                  dia: int = 0, anexo: str | None = None) -> Feedback:
        # P37 + H11 (assuma que é lido): entra com status em análise.
        item = Feedback(tipo, texto, estrelas, dia, anexo=anexo)
        self.itens.append(item)
        return item

    def historico(self) -> list[Feedback]:
        # T1.34 (de P37+P07): histórico consultável com status.
        return list(self.itens)


def historico_feedback(caixa: CaixaFeedback) -> list[dict]:
    # T1.34
    return [{"tipo": f.tipo, "texto": f.texto, "estrelas": f.estrelas,
             "dia": f.dia, "status": f.status} for f in caixa.historico()]


def fechar_ciclo(caixa: CaixaFeedback, parametros: dict) -> dict:
    # A2.16 (de P49+P37+P40): feedback atualiza leitura de parâmetros;
    # não autoajusta (P47) — devolve sugestão para decisão humana.
    return {"feedbacks": len(caixa.itens),
            "media_estrelas": (sum(f.estrelas for f in caixa.itens)
                               / len(caixa.itens)) if caixa.itens else None,
            "parametros_vigentes": dict(parametros),
            "sugestao": sugerir_revisao(caixa)}


def sugerir_revisao(caixa: CaixaFeedback,
                    minimo_repeticoes: int = 3) -> str | None:
    # A3.16 (de A2.16+P47): repetição sugere revisão ao humano.
    textos = [f.texto.lower() for f in caixa.itens]
    for texto in set(textos):
        if textos.count(texto) >= minimo_repeticoes:
            return f"revisar parâmetro citado {textos.count(texto)}x: {texto!r}"
    return None
