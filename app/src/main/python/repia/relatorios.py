"""Relatórios e fichas. Linhagem: A2.08, A2.09, A2.20, A2.21, A2.22,
A2.23, A3.05, A3.06, A3.11, A3.17."""
from .modelos import Cliente
from . import estoque, financeira, sinais
from .eventos import LivroEventos


def filtrar_carteira(clientes: list[Cliente], filtro: str) -> list[Cliente]:
    # A2.08 (de T1.02+T1.04+T1.05): críticos, em queda, em dia, todos.
    if filtro == "todos":
        return list(clientes)
    if filtro == "criticos":
        return [c for c in clientes if estoque.precisa_repor(c)
                or financeira.faixa(c) is financeira.Faixa.INADIMPLENTE]
    if filtro == "queda":
        return sinais.clientes_em_queda(clientes)
    if filtro == "em_dia":
        return [c for c in clientes
                if financeira.faixa(c) is financeira.Faixa.EM_DIA]
    raise ValueError(f"filtro desconhecido: {filtro} (A2.08)")


def buscar_clientes(clientes: list[Cliente], termo: str) -> list[Cliente]:
    # A2.09 (de P02+P05+P03): busca nome/bairro sem mexer na prioridade.
    alvo = termo.lower()
    return [c for c in clientes
            if alvo in c.nome.lower() or alvo in c.bairro.lower()]


def saude_carteira(clientes: list[Cliente]) -> dict:
    # A2.20 (de T1.15+A2.04): leitura financeira do dia.
    return {"resumo": financeira.resumo_carteira(clientes),
            "concentracao_top10": financeira.concentracao_ticket(clientes),
            "inadimplentes": [c.nome for c in clientes
                              if financeira.faixa(c)
                              is financeira.Faixa.INADIMPLENTE]}


def ficha_estoque(c: Cliente) -> dict:
    # A2.21 (de T1.01+T1.02+T1.03): ruptura, reposição, pedido ajustável.
    return {"cliente": c.nome, "estoque_caixas": c.estoque_caixas,
            "ritmo_caixas_dia": estoque.ritmo_estimado(c),
            "dias_ate_ruptura": estoque.dias_ate_ruptura(c),
            "precisa_repor": estoque.precisa_repor(c),
            "pedido_sugerido_caixas": estoque.pedido_sugerido_caixas(c),
            "cobertura": estoque.cobertura(c)}


def ficha_sinal(c: Cliente) -> dict:
    # A2.22 (de T1.04+A2.03, assuma que H05): causa é hipótese marcada.
    return {"cliente": c.nome,
            "variacao_volume": sinais.variacao_volume(c),
            "queda_absoluta": sinais.queda_absoluta(c),
            "alerta": sinais.alerta(c),
            "causa_sugerida": ("hipótese não decidida: insatisfação, preço "
                               "ou concorrência (Q06) — investigar na visita")}


def ficha_cliente(c: Cliente) -> dict:
    # A2.23 (de P08+T1.05+A2.03+P15): ficha completa do cliente.
    return {"nome": c.nome, "bairro": c.bairro, "categoria": c.categoria,
            "vip": c.vip, "ticket_medio": c.ticket_medio,
            "faixa": financeira.faixa(c).value,
            "acao_recomendada": financeira.acao_recomendada(c),
            "estoque": ficha_estoque(c), "sinal": ficha_sinal(c),
            "retorno_agendado_dia": c.retorno_agendado_dia,
            "dias_sem_pedido": c.dias_sem_pedido,
            "atraso_ciclo_dias": estoque.atraso_ciclo(c),
            "historico_pedidos": list(c.historico_pedidos)}


def inadimplentes(clientes: list[Cliente]) -> list[dict]:
    # A3.05 (de A2.20+A2.04): lista exportável antes da rota.
    return [{"cliente": c.nome, "bairro": c.bairro,
             "ticket_medio": c.ticket_medio,
             "acao": financeira.acao_recomendada(c)}
            for c in clientes
            if financeira.faixa(c) is financeira.Faixa.INADIMPLENTE]


def cobertura_carteira(clientes: list[Cliente], dia_atual: int,
                       janela_dias: int = 14) -> dict:
    # A3.06 (de P03+P40+P24): fração visitada no ciclo; expõe Q05.
    visitados = [c for c in clientes if c.ultimo_checkin_dia is not None
                 and dia_atual - c.ultimo_checkin_dia <= janela_dias]
    pequenos = [c for c in clientes if c.ticket_medio < 2000]
    pequenos_visitados = [c for c in visitados if c.ticket_medio < 2000]
    return {"cobertura": len(visitados) / len(clientes) if clientes else 0.0,
            "visitados": len(visitados), "total": len(clientes),
            "cobertura_pequenos": (len(pequenos_visitados) / len(pequenos)
                                   if pequenos else None)}


def historico_cliente(livro: LivroEventos, cliente_id: int) -> list[dict]:
    # A3.11 (de P20+P36+P07): linha do tempo com proveniência.
    return [{"dia": e.dia, "tipo": e.tipo.value, "detalhe": e.detalhe,
             "origem": e.origem} for e in livro.do_cliente(cliente_id)]


def semana(livro: LivroEventos, clientes: list[Cliente],
           dia_atual: int) -> dict:
    # A3.17 (de A3.04+A3.06+P07): agregação semanal.
    eventos = [e for e in livro.eventos if dia_atual - 7 < e.dia <= dia_atual]
    return {"eventos_semana": len(eventos),
            "checkins": sum(1 for e in eventos if e.tipo.value == "checkin"),
            "pedidos": sum(1 for e in eventos if e.tipo.value == "pedido"),
            "cobertura": cobertura_carteira(clientes, dia_atual)}
