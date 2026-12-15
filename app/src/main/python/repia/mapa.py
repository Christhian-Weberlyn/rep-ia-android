"""Mapa da rota (textual/estruturado). Linhagem: P13, A2.10."""
from .modelos import Cliente
from . import rota as rota_mod


def mapa_rota(caminho: list[Cliente]) -> list[dict]:
    # A2.10 (de P13+T1.30+P40): sequência numerada, distância, motivo,
    # check-in por parada. Mapa viário real é camada posterior declarada.
    return [{"ordem": i, "cliente": c.nome, "bairro": c.bairro,
             "distancia_km": c.distancia_km,
             "tempo_deslocamento_min": c.tempo_deslocamento_min,
             "motivo": rota_mod.motivo(c),
             "checkin_dia": c.ultimo_checkin_dia}
            for i, c in enumerate(caminho, 1)]
