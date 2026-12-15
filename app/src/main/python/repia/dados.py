"""A4.03 — instância de T0 reproduzível: dados de exemplo do protótipo Modo Campo.
Carlos Silva, Garanhuns-PE, carteira de 142 contas (105 em dia, 24 em
atenção, 13 inadimplentes = 74/17/9). Os seis clientes nomeados são os
das cenas 02-04; os demais 136 são gerados para fechar a carteira e a
distribuição financeira de T0 — declarados como geração, não como dado."""
import random
from .modelos import Cliente

REPRESENTANTE = "Carlos Silva"
CIDADE = "Garanhuns-PE"


def clientes_nomeados() -> list[Cliente]:
    # Cenas 02-04 de T0, valores do protótipo.
    return [
        # Crítico: estoque para 2 dias (T1.01), pedido sugerido 20 caixas
        # (T1.03: ritmo 2/dia x ciclo 14 - estoque 4... ver nota no teste).
        Cliente("Supermercado Bom Preço", "Rua das Flores", "Supermercado",
                estoque_caixas=4, ritmo_caixas_dia=2.0, ciclo_dias=12,
                dias_sem_pedido=18, ticket_medio=4850, pontualidade=0.55,
                distancia_km=1.2, tempo_deslocamento_min=4,
                volume_medio_historico=100, volume_periodo_atual=92),
        # Queda de 30% (T1.04), 24 dias sem pedido.
        Cliente("Padaria Estrela", "Magano", "Padaria",
                estoque_caixas=30, ritmo_caixas_dia=2.0, ciclo_dias=14,
                dias_sem_pedido=24, ticket_medio=1920, pontualidade=0.78,
                distancia_km=3.5, tempo_deslocamento_min=12,
                volume_medio_historico=100, volume_periodo_atual=70),
        # Ciclo próximo, ruptura em 2 dias.
        Cliente("Mercearia Central", "Centro", "Mercearia",
                estoque_caixas=6, ritmo_caixas_dia=3.0, ciclo_dias=10,
                dias_sem_pedido=9, ticket_medio=2340, pontualidade=0.95,
                distancia_km=0.8, tempo_deslocamento_min=3,
                volume_medio_historico=90, volume_periodo_atual=88),
        Cliente("Panificadora Central", "Centro", "Padaria",
                estoque_caixas=40, ritmo_caixas_dia=2.5, ciclo_dias=14,
                dias_sem_pedido=5, ticket_medio=3100, pontualidade=0.97,
                distancia_km=1.0, tempo_deslocamento_min=4,
                volume_medio_historico=80, volume_periodo_atual=82),
        # Pedido agendado de 10 caixas, retorno dia 20.
        Cliente("Mercadinho Silva", "Heliópolis", "Mercearia",
                estoque_caixas=25, ritmo_caixas_dia=1.5, ciclo_dias=14,
                dias_sem_pedido=7, ticket_medio=1650, pontualidade=0.93,
                distancia_km=2.8, tempo_deslocamento_min=10,
                volume_medio_historico=60, volume_periodo_atual=61,
                retorno_agendado_dia=20),
        Cliente("Empório Café Agreste", "Heliópolis", "Mercearia",
                estoque_caixas=18, ritmo_caixas_dia=1.0, ciclo_dias=21,
                dias_sem_pedido=12, ticket_medio=5400, pontualidade=0.99,
                distancia_km=4.2, tempo_deslocamento_min=15,
                volume_medio_historico=45, volume_periodo_atual=47, vip=True),
    ]


def carteira_completa() -> list[Cliente]:
    # 142 contas de T0: 6 nomeados + 136 gerados (semente fixa, declarado).
    # Distribuição alvo T1.05: 105 em dia / 24 atenção / 13 inadimplentes.
    # Nomeados: 4 em dia, 1 atenção (Estrela), 1 inadimplente (Bom Preço).
    rng = random.Random(20261214)
    clientes = clientes_nomeados()
    bairros = ["Centro", "Heliópolis", "Magano", "Boa Vista", "Cohab II",
               "Santo Antônio", "São José", "Aluísio Pinto"]
    categorias = ["Mercearia", "Padaria", "Supermercado"]
    faixas = ([0.95] * 101) + ([0.75] * 23) + ([0.40] * 12)  # fecha 105/24/13
    for i, pont in enumerate(faixas, start=1):
        ritmo = round(rng.uniform(0.5, 3.0), 2)
        clientes.append(Cliente(
            nome=f"Cliente {i:03d}", bairro=rng.choice(bairros),
            categoria=rng.choice(categorias),
            estoque_caixas=round(rng.uniform(25, 80), 1),
            ritmo_caixas_dia=ritmo, ciclo_dias=rng.choice([10, 14, 21]),
            dias_sem_pedido=rng.randint(1, 30),
            ticket_medio=rng.randint(800, 6000),
            pontualidade=pont,
            distancia_km=round(rng.uniform(0.5, 9.0), 1),
            tempo_deslocamento_min=rng.randint(3, 30),
            volume_medio_historico=100,
            volume_periodo_atual=rng.randint(85, 115)))
    return clientes
