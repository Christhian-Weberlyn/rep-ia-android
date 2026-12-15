"""Validação e não-invenção. Linhagem: P50, T1.36, A3.12, A3.15."""
from .modelos import Cliente


def nao_inventar(valor, nome_campo: str):
    # P50: campo desconhecido é declarado desconhecido, nunca fabricado.
    if valor is None:
        return f"{nome_campo}: desconhecido (P50)"
    return valor


def validar_cliente(c: Cliente) -> list[str]:
    # T1.36 (de P17+P26+P06+P50): estado inválido é erro de registro.
    erros = []
    if c.estoque_caixas < 0:
        erros.append(f"{c.nome}: estoque negativo (P17)")
    if not 0.0 <= c.pontualidade <= 1.0:
        erros.append(f"{c.nome}: pontualidade fora de [0,1] (P26)")
    if c.distancia_km < 0 or c.tempo_deslocamento_min < 0:
        erros.append(f"{c.nome}: distância/tempo negativo (P11/P12)")
    if c.ticket_medio < 0:
        erros.append(f"{c.nome}: ticket negativo (P25)")
    return erros


def relatorio_qualidade(clientes: list[Cliente]) -> dict:
    # A3.12 (de T1.36+P50): campos desconhecidos/inválidos por cliente.
    invalidos = [e for c in clientes for e in validar_cliente(c)]
    sem_historico = [c.nome for c in clientes if not c.tem_historico]
    return {"invalidos": invalidos, "sem_historico_H02": sem_historico,
            "total": len(clientes)}


def erro_declarado(mensagem: str) -> ValueError:
    # A3.15 (de P50+T1.36): erro declarado, nunca valor fabricado.
    return ValueError(f"erro declarado: {mensagem} (A3.15/P50)")
