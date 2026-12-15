"""Persistência local e exportação. Linhagem: A3.07, A3.08, P36, P47."""
import json
from dataclasses import asdict
from pathlib import Path
from .modelos import Cliente
from .eventos import Evento, LivroEventos, TipoEvento
from .feedback import CaixaFeedback, Feedback


def _cliente_dict(c: Cliente) -> dict:
    dados = asdict(c)
    if dados["posicao_gps"] is not None:
        dados["posicao_gps"] = list(dados["posicao_gps"])
    return dados


def salvar(caminho: str | Path, clientes: list[Cliente],
           livro: LivroEventos | None = None,
           caixa: CaixaFeedback | None = None, dia: int = 0) -> Path:
    # A3.07 (de P08+P07+P36): estado/eventos/feedback persistem íntegros.
    pacote = {"versao": 1, "dia": dia, "origem": "repia-app (P36)",
              "clientes": [_cliente_dict(c) for c in clientes],
              "eventos": [asdict(e) | {"tipo": e.tipo.value}
                          for e in (livro.eventos if livro else [])],
              "feedback": [asdict(f) for f in (caixa.itens if caixa else [])]}
    destino = Path(caminho)
    destino.write_text(json.dumps(pacote, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    return destino


def carregar(caminho: str | Path):
    # A3.07: recarrega íntegro o que salvar gravou.
    pacote = json.loads(Path(caminho).read_text(encoding="utf-8"))
    clientes = []
    for dados in pacote["clientes"]:
        if dados.get("posicao_gps") is not None:
            dados["posicao_gps"] = tuple(dados["posicao_gps"])
        clientes.append(Cliente(**dados))
    livro = LivroEventos([Evento(TipoEvento(e["tipo"]), e["cliente_id"],
                                 e["dia"], e["detalhe"], e["origem"])
                          for e in pacote.get("eventos", [])])
    caixa = CaixaFeedback([Feedback(**f) for f in pacote.get("feedback", [])])
    return clientes, livro, caixa


def exportar_json(clientes: list[Cliente], dia: int = 0,
                  confirmado: bool = False) -> str:
    # A3.08 (de A3.07+P36+P47): nada sai sem ato do representante.
    if not confirmado:
        raise PermissionError("exportação exige confirmação (A3.08/P47)")
    return json.dumps(
        {"exportado_dia": dia, "proveniencia": "repia-app (P36)",
         "escopo": "assuma que H18", "clientes":
         [_cliente_dict(c) for c in clientes]},
        ensure_ascii=False, indent=1)
