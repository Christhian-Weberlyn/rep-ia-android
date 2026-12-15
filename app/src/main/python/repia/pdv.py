"""Módulo 05 — Cadastro rápido de PDV.
Linhagem: P04, P14, P27, P29, T1.09, T1.19, A2.06.
Hipóteses: H02 sem histórico, H10 categoria prevê limite."""
from .modelos import Cliente, CategoriaPDV
from .tempo_espaco import PosicaoGPS

# T1.09: limite inicial por categoria. H10 (assuma que categoria prevê
# limite razoável) mora nesta tabela declarada. Sugestão, não concessão (P47).
LIMITE_POR_CATEGORIA = {"Supermercado": 8000.0, "Padaria": 5000.0,
                        "Mercearia": 3000.0, "Outra": 3000.0}


def limite_sugerido(categoria: str) -> float:
    # T1.09 (de P04+P27+P47): função da categoria (T0: padaria R$ 5.000).
    return LIMITE_POR_CATEGORIA[CategoriaPDV.de_texto(categoria).value]


def cadastrar(nome: str, bairro: str, categoria: str,
              distancia_km: float = 0.0,
              tempo_deslocamento_min: float = 0.0,
              posicao_gps: tuple[float, float] | None = None,
              condicao_comercial: str = "14/21 dias"
              ) -> tuple[Cliente, dict]:
    # A2.06 + T1.19 (de T1.09+P14+P29, H02 declarado): estado inicial
    # ordenável com urgência neutra; sem ritmo inventado (P50).
    gps = PosicaoGPS(*posicao_gps) if posicao_gps else None  # P14
    cliente = Cliente(
        nome=nome, bairro=bairro, categoria=categoria,
        distancia_km=distancia_km,
        tempo_deslocamento_min=tempo_deslocamento_min,
        limite_credito=limite_sugerido(categoria),  # P27/T1.09
        condicao_comercial=condicao_comercial,  # P29
        posicao_gps=(gps.latitude, gps.longitude) if gps else None)
    ficha = {"limite_credito_sugerido": cliente.limite_credito,
             "condicao_comercial": condicao_comercial,
             "gps": ("capturado no cadastro (P14)" if gps
                     else "não capturado — declarado (P50)"),
             "historico": "sem histórico (H02); urgência neutra (T1.11)"}
    return cliente, ficha
