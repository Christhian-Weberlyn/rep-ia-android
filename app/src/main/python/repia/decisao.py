"""Decisão humana final. Linhagem: P47, P50."""
from dataclasses import dataclass


@dataclass
class Recomendacao:
    # P47: sistema recomenda, representante decide; nada se executa
    # sem confirmação dele. Recomendação carrega motivo e linhagem (P50).
    acao: str
    motivo: str
    linhagem: str
    confirmada: bool = False

    def confirmar(self) -> "Recomendacao":
        # P47: ato humano que faz a recomendação valer.
        self.confirmada = True
        return self

    def executar_se_confirmada(self, funcao):
        # P47: sem confirmação, execução é recusada, não adiada em silêncio.
        if not self.confirmada:
            raise PermissionError(
                "recomendação não confirmada pelo representante (P47)")
        return funcao()
