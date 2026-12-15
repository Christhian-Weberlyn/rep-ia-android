"""Módulo 02 — Voz natural.
Linhagem: P33, P34, P35, P47, T1.08, A2.05, A2.15.
Hipótese H03 (assuma que registro corrigido/confirmado é fiel),
H17 (assuma que o representante registra com disciplina mínima).
A voz aqui é a transcrição em texto; reconhecimento de fala é camada
posterior, declarada."""
import re
from dataclasses import dataclass
from .modelos import Cliente, validar_caixas
from .eventos import Evento, LivroEventos, TipoEvento
from . import estoque


@dataclass
class RegistroVisita:
    # P33: campos estruturados do relato, editáveis (P34).
    cliente_nome: str
    quantidade_caixas: int | None = None
    retorno_dia: int | None = None
    observacao: str = ""
    confirmado: bool = False  # P35: confirmação é ato distinto


def estruturar(relato: str, clientes: list[Cliente]) -> RegistroVisita:
    # P33: relato -> campos. O que não reconhece vai para observação;
    # não se inventa campo (P50).
    nome = next((c.nome for c in clientes
                 if c.nome.split()[0].lower() in relato.lower()), "")
    qtd = re.search(r"(\d+)\s*caixas?", relato, re.I)
    ret = re.search(r"(?:volta|retorno|retornar).*?dia\s*(\d+)", relato, re.I)
    return RegistroVisita(
        cliente_nome=nome,
        quantidade_caixas=int(qtd.group(1)) if qtd else None,
        retorno_dia=int(ret.group(1)) if ret else None,
        observacao=relato)


def corrigir_registro(registro: RegistroVisita, **campos) -> RegistroVisita:
    # P34: corrigível pelo representante antes de valer.
    if registro.confirmado:
        raise ValueError("registro confirmado não se corrige; "
                         "registre novo evento (P34/P36)")
    for campo, valor in campos.items():
        if not hasattr(registro, campo):
            raise ValueError(f"campo desconhecido: {campo} (P33)")
        setattr(registro, campo, valor)
    return registro


def confirmar(registro: RegistroVisita, clientes: list[Cliente],
              livro: LivroEventos | None = None,
              dia_atual: int = 0) -> Cliente | None:
    # T1.08 + A2.05 (de P33+P35+P49, assuma que H03/H17): confirmar
    # atualiza estado, agenda retorno e grava evento com proveniência.
    # Sem esta chamada explícita nada muda (P47).
    alvo = next((c for c in clientes if c.nome == registro.cliente_nome), None)
    if alvo is None:
        return None
    registro.confirmado = True  # P35
    if registro.quantidade_caixas:
        validar_caixas(registro.quantidade_caixas)  # P06
        alvo.historico_pedidos.append(registro.quantidade_caixas)  # P20
        estoque.repor(alvo, registro.quantidade_caixas)  # P21/A2.05
        alvo.dias_sem_pedido = 0
    if registro.retorno_dia:
        alvo.retorno_agendado_dia = registro.retorno_dia  # P15/A2.05
    if livro is not None:
        livro.registrar(Evento(TipoEvento.PEDIDO, alvo.id, dia_atual,
                               registro.observacao, origem="voz"))  # P36
    return alvo


def fluxo_voz(relato: str, clientes: list[Cliente],
              correcoes: dict | None = None,
              confirmar_agora: bool = False,
              livro: LivroEventos | None = None,
              dia_atual: int = 0) -> dict:
    # A2.15 (de P33+P34+P35): tocar, falar, corrigir, confirmar.
    registro = estruturar(relato, clientes)
    if correcoes:
        corrigir_registro(registro, **correcoes)
    resultado = {"registro": registro, "executado": False}
    if confirmar_agora:  # P47: só com ato humano
        alvo = confirmar(registro, clientes, livro, dia_atual)
        resultado.update(executado=alvo is not None,
                         cliente=alvo.nome if alvo else None)
    return resultado
