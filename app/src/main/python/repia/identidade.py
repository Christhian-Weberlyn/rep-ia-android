"""Autenticação e sessão. Linhagem: P01, P39, T1.33, A2.18."""
from dataclasses import dataclass
from .modelos import Representante


@dataclass
class Sessao:
    # P39: sessão autenticada pertence a P01 e a ninguém mais.
    representante: Representante
    metodo: str = "senha"  # senha | biometria (cena 01)
    ativa: bool = True

    def encerrar(self) -> None:
        # A2.18: sair encerra a sessão.
        self.ativa = False


def abrir_sessao(representante: Representante,
                 metodo: str = "senha") -> Sessao:
    # A2.18 (de P39+P01+T1.33): entrada por senha/biometria.
    if metodo not in ("senha", "biometria"):
        raise ValueError(f"método de autenticação desconhecido: {metodo} (P39)")
    return Sessao(representante, metodo)


def exigir_sessao(sessao: Sessao | None) -> Sessao:
    # T1.33 (de P39+P01+P36): sem sessão ativa, nada se grava.
    if sessao is None or not sessao.ativa:
        raise PermissionError("sessão ausente ou encerrada (T1.33/P39)")
    return sessao
