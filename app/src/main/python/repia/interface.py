"""Interface gráfica web local do REP-IA (Modo Campo).

Só biblioteca padrão: http.server servindo HTML renderizado no
servidor, com um JavaScript mínimo para os sliders de critérios
recalcularem ao vivo via /api/rota. Nenhuma regra de negócio mora
aqui: cada tela chama os módulos derivados da axiomatização
(painel, rota, relatorios, financeira, sinais, voz, pdv, modulos)
e cita a linhagem do que mostra. A interface é apresentação;
a derivação continua nos módulos (ver ../../axiomatizacao-rep-ia.md).

Estado da sessão (declarado): uma carteira em memória por servidor,
iniciada da instância de T0 (A4.03). Cadastro de PDV (A2.06) e
confirmação de voz (A2.05) alteram essa carteira durante a sessão;
reiniciar o servidor volta a T0. Nada executa sem ato humano (P47):
estruturar voz não confirma, simular pesos não grava (A3.09).
"""
import html
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

from . import (dados, estoque, financeira, mapa, modulos, painel as painel_mod,
               pdv as pdv_mod, relatorios, rota, sinais, voz)
from .eventos import LivroEventos

MINUTOS_DIA = 480.0  # janela do dia de T0 (P09), mesma da CLI

# Nome de exibição e linhagem de cada módulo ligável (P48/A2.19).
MODULOS_INFO = {
    "estoque": ("01 · Previsão de Estoque", "P17–P24 · T1.01–T1.03 · A2.07"),
    "voz": ("02 · Voz Natural", "P33–P35 · T1.08 · A2.05/A2.15"),
    "sinais": ("03 · Sinais do Cliente", "P28/P45 · T1.04 · A2.03 (H05)"),
    "rota": ("04 · Rota Inteligente", "P41–P47 · T1.06/T1.07 · A2.01/A2.02"),
    "pdv": ("05 · Cadastro Rápido de PDV", "P04/P14 · T1.09 · A2.06 (H02/H10)"),
    "financeira": ("06 · Saúde Financeira", "P25–P31 · T1.05/T1.15 · A2.04"),
}

# Critérios da rota (cena 11): campo do Pesos, rótulo, linhagem.
CRITERIOS = [
    ("urgencia", "Urgência de ruptura", "T1.11 · P23"),
    ("proximidade", "Proximidade", "T1.12 · P12"),
    ("ticket", "Ticket / potencial", "T1.13 · P25"),
    ("risco", "Risco financeiro (subtrai)", "T1.14 · P26"),
]


class Estado:
    """Sessão da interface: carteira, pesos aplicados, módulos, voz pendente."""

    def __init__(self):
        self.clientes = dados.carteira_completa()  # A4.03: instância de T0
        self.pesos = rota.Pesos()  # P42: pesos aplicados do representante
        self.modulos = modulos.EstadoModulos()  # P48/A2.19
        self.livro = LivroEventos()  # P36: proveniência dos eventos
        self.voz_pendente = None  # RegistroVisita estruturado, não confirmado
        self.trava = threading.Lock()

    def ativos(self):
        return self.modulos.ativos()

    def buscar(self, nome):
        return next((c for c in self.clientes if c.nome == nome), None)


def esc(valor) -> str:
    return html.escape(str(valor), quote=True)


def moeda(valor) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def selo(texto, classe="") -> str:
    return f'<span class="selo {classe}">{esc(texto)}</span>'


def linhagem(texto) -> str:
    """Citação de origem da tela/número (A4.02: saída cita a linhagem)."""
    return f'<span class="linhagem">{esc(texto)}</span>'


def faixa_classe(faixa) -> str:
    return {financeira.Faixa.EM_DIA: "ok",
            financeira.Faixa.ATENCAO: "atencao",
            financeira.Faixa.INADIMPLENTE: "critico"}[faixa]


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{background:#010a08;color:#eafff3;font-family:system-ui,-apple-system,
 'Segoe UI',Roboto,sans-serif;min-height:100vh;display:flex;
 align-items:center;justify-content:center;padding:18px 10px;
 background-image:radial-gradient(900px 500px at 50% -10%,#07382b 0,#010a08 60%)}
.phone{width:min(430px,100%);height:min(920px,96vh);display:flex;
 flex-direction:column;background:#03140f;border:2px solid #0d4d3a;
 border-radius:38px;overflow:hidden;box-shadow:0 24px 70px rgba(0,0,0,.75),
 0 0 0 6px #02100c,0 0 42px rgba(43,255,136,.14)}
.statusbar{display:flex;justify-content:space-between;padding:10px 22px 4px;
 font-size:12px;color:#8fb8a8}
.statusbar .notch{width:110px;height:18px;background:#000;border-radius:10px;
 margin:-4px auto 0}
header.topo{padding:8px 18px 10px;border-bottom:1px solid #0a2e26}
.marca{display:flex;align-items:baseline;gap:10px}
.marca .logo{font-size:26px;font-weight:900;letter-spacing:1px;color:#fff}
.marca .logo b{color:#2bff88}
.marca .modo{font-size:10px;font-weight:700;letter-spacing:1.5px;color:#03140f;
 background:#2bff88;border-radius:20px;padding:3px 9px;text-transform:uppercase}
.sub{color:#8fb8a8;font-size:12.5px;margin-top:3px}
.escopo{color:#ffd166;font-size:11.5px;margin-top:5px}
.chips{display:flex;gap:7px;overflow-x:auto;padding:10px 18px 2px;
 scrollbar-width:none}
.chips::-webkit-scrollbar{display:none}
.chip{flex:0 0 auto;color:#c9f5dd;text-decoration:none;font-size:12px;
 font-weight:600;border:1px solid #14532d;background:#06231b;
 padding:6px 12px;border-radius:20px}
.chip.ativo{background:#2bff88;color:#03140f;border-color:#2bff88}
main{flex:1;overflow-y:auto;padding:14px 16px 20px}
h1.tela{font-size:21px;font-weight:800;margin:2px 0 4px}
h2.secao{font-size:14px;font-weight:800;letter-spacing:.6px;
 text-transform:uppercase;color:#2bff88;margin:18px 0 9px}
p.nota{color:#8fb8a8;font-size:12.5px;line-height:1.5;margin:6px 0}
.linhagem{display:inline-block;color:#5eead4;font-size:10.5px;font-weight:700;
 letter-spacing:.4px;background:rgba(45,212,191,.1);
 border:1px solid rgba(45,212,191,.35);border-radius:6px;padding:1px 6px;
 margin-left:6px;vertical-align:middle;white-space:nowrap}
.card{background:linear-gradient(160deg,#0a2e26,#06231b);
 border:1px solid #14532d;border-radius:18px;padding:14px 15px;margin:10px 0}
.card.destaque{border-color:#2bff88;box-shadow:0 0 18px rgba(43,255,136,.18)}
.card .rotulo{font-size:11px;font-weight:800;letter-spacing:1.2px;
 text-transform:uppercase;color:#8fb8a8}
.card .grande{font-size:19px;font-weight:800;margin:4px 0 2px}
.card .motivo{color:#c9f5dd;font-size:13.5px;line-height:1.45}
.grade{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:10px 0}
.grade .card{margin:0}
.numero{font-size:26px;font-weight:900;color:#2bff88}
.selo{display:inline-block;font-size:10.5px;font-weight:800;letter-spacing:.5px;
 border-radius:20px;padding:2px 9px;text-transform:uppercase;
 background:#123b2f;color:#c9f5dd}
.selo.ok{background:rgba(43,255,136,.16);color:#2bff88}
.selo.atencao{background:rgba(255,209,102,.16);color:#ffd166}
.selo.critico{background:rgba(255,92,92,.16);color:#ff7b7b}
.selo.vip{background:rgba(192,132,252,.18);color:#d8b4fe}
.lista{list-style:none}
.lista li{background:#06231b;border:1px solid #0d3d2f;border-radius:14px;
 padding:11px 13px;margin:8px 0}
.lista .linha1{display:flex;justify-content:space-between;gap:8px;
 align-items:center}
.lista .nome{font-weight:700;font-size:14.5px}
.lista .detalhe{color:#8fb8a8;font-size:12.5px;line-height:1.5;margin-top:2px}
.lista a{color:#eafff3;text-decoration:none}
.ordem{display:inline-flex;align-items:center;justify-content:center;
 width:24px;height:24px;border-radius:50%;background:#2bff88;color:#03140f;
 font-weight:900;font-size:12px;margin-right:8px;flex:0 0 auto}
.barra{display:flex;height:16px;border-radius:9px;overflow:hidden;margin:10px 0}
.barra div{height:100%}
.legenda{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:#c9f5dd}
.ponto{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px}
form .campo{margin:11px 0}
label{display:block;font-size:12px;font-weight:700;letter-spacing:.5px;
 text-transform:uppercase;color:#8fb8a8;margin-bottom:5px}
input[type=text],input[type=number],select,textarea{width:100%;
 background:#02100c;border:1px solid #14532d;border-radius:12px;
 color:#eafff3;font-size:15px;padding:11px 12px;font-family:inherit}
input:focus,select:focus,textarea:focus{outline:2px solid #2bff88;
 border-color:#2bff88}
input[type=range]{width:100%;accent-color:#2bff88;height:28px}
.slider-cab{display:flex;justify-content:space-between;align-items:baseline}
.slider-valor{font-weight:900;color:#2bff88;font-size:16px}
.botoes{display:flex;gap:9px;flex-wrap:wrap;margin-top:14px}
button,.botao{background:#2bff88;color:#03140f;border:0;border-radius:13px;
 font-size:14.5px;font-weight:800;padding:12px 16px;cursor:pointer;
 text-decoration:none;display:inline-block;font-family:inherit}
button.secundario,.botao.secundario{background:transparent;color:#2bff88;
 border:1.5px solid #2bff88}
button.perigo{background:transparent;color:#ff7b7b;border:1.5px solid #ff7b7b}
.aviso{border-radius:14px;padding:12px 14px;margin:12px 0;font-size:13.5px;
 line-height:1.55}
.aviso.ok{background:rgba(43,255,136,.1);border:1px solid #2bff88}
.aviso.atencao{background:rgba(255,209,102,.09);border:1px solid #ffd166}
.aviso.erro{background:rgba(255,92,92,.1);border:1px solid #ff7b7b}
.mic{width:86px;height:86px;border-radius:50%;margin:14px auto;
 background:radial-gradient(circle at 35% 30%,#7dffb8,#2bff88 55%,#0d9d5c);
 display:flex;align-items:center;justify-content:center;font-size:38px;
 box-shadow:0 0 34px rgba(43,255,136,.45)}
.toggle{position:relative;width:54px;height:30px;flex:0 0 auto}
.toggle input{opacity:0;width:100%;height:100%;position:absolute;cursor:pointer;
 margin:0;z-index:2}
.toggle .trilho{position:absolute;inset:0;background:#123b2f;border-radius:20px;
 transition:.2s}
.toggle .trilho:after{content:'';position:absolute;width:24px;height:24px;
 border-radius:50%;background:#8fb8a8;top:3px;left:3px;transition:.2s}
.toggle input:checked + .trilho{background:#2bff88}
.toggle input:checked + .trilho:after{left:27px;background:#03140f}
table{width:100%;border-collapse:collapse;font-size:13px}
td,th{padding:7px 6px;border-bottom:1px solid #0d3d2f;text-align:left}
th{color:#8fb8a8;font-size:11px;text-transform:uppercase;letter-spacing:.6px}
.unidades{font-size:11.5px;color:#8fb8a8;line-height:1.9;word-break:break-word}
nav.inferior{display:flex;border-top:1px solid #0a2e26;background:#02100c;
 padding:8px 6px 14px}
nav.inferior a{flex:1;text-align:center;color:#8fb8a8;text-decoration:none;
 font-size:11px;font-weight:700;padding:4px 2px;border-radius:12px}
nav.inferior a .icone{display:block;font-size:20px;margin-bottom:2px}
nav.inferior a.ativo{color:#2bff88}
nav.inferior a.voz .icone{width:46px;height:46px;margin:-18px auto 2px;
 border-radius:50%;background:#2bff88;color:#03140f;display:flex;
 align-items:center;justify-content:center;font-size:22px;
 box-shadow:0 6px 18px rgba(43,255,136,.4)}
.rodape{color:#5f8577;font-size:11px;line-height:1.6;margin-top:20px;
 border-top:1px solid #0a2e26;padding-top:10px}
"""

JS_CRITERIOS = """
<script>
// Sliders recalculam de verdade: cada movimento pede /api/rota, que
// chama rota.simular_pesos/recalcular_com_pesos (A2.11/A3.09) no
// servidor. Simular não grava; gravar é o botão Aplicar (P47).
(function(){
  var campos = document.querySelectorAll('input.peso');
  if(!campos.length) return;
  var timer = null;
  function valores(){
    var q = new URLSearchParams();
    campos.forEach(function(c){
      q.set(c.name, c.value);
      var saida = document.getElementById('valor-' + c.name);
      if(saida) saida.textContent = Number(c.value).toFixed(2);
    });
    return q;
  }
  function desenhar(d){
    var lista = document.getElementById('sim-lista');
    if(lista){
      lista.innerHTML = '';
      d.rota.forEach(function(item, i){
        var li = document.createElement('li');
        var l1 = document.createElement('div'); l1.className = 'linha1';
        var nome = document.createElement('span'); nome.className = 'nome';
        var ordem = document.createElement('span'); ordem.className = 'ordem';
        ordem.textContent = i + 1;
        nome.appendChild(ordem);
        nome.appendChild(document.createTextNode(item.cliente));
        var score = document.createElement('span'); score.className = 'selo ok';
        score.textContent = 'score ' + item.score.toFixed(3);
        l1.appendChild(nome); l1.appendChild(score);
        var det = document.createElement('div'); det.className = 'detalhe';
        det.textContent = item.motivo;
        li.appendChild(l1); li.appendChild(det); lista.appendChild(li);
      });
    }
    var fila = document.getElementById('sim-fila');
    if(fila) fila.textContent = d.fila;
    var eco = document.getElementById('sim-economia');
    if(eco) eco.textContent = d.economia_min.toFixed(0) + ' min';
    var prox = document.getElementById('sim-proxima');
    if(prox && d.rota.length) prox.textContent = d.rota[0].cliente;
  }
  function recalcular(){
    fetch('/api/rota?' + valores().toString())
      .then(function(r){ return r.json(); }).then(desenhar)
      .catch(function(){ /* sem JS de rede, o formulário GET recalcula */ });
  }
  campos.forEach(function(c){
    c.addEventListener('input', function(){
      valores();
      clearTimeout(timer); timer = setTimeout(recalcular, 160);
    });
  });
})();
</script>
"""


NAV = [("/", "Início", "⌂"), ("/rotas", "Rotas", "➤"),
       ("/voz", "Voz IA", "🎙"), ("/clientes", "Clientes", "👥")]
CHIPS = [("/saude", "Saúde Financeira"), ("/alertas", "Alertas"),
         ("/criterios", "Critérios da Rota"), ("/pdv", "Novo PDV"),
         ("/modulos", "Módulos"), ("/axiomas", "Axiomas")]


def pagina(estado: Estado, titulo: str, corpo: str, ativa: str,
           extra_js: str = "") -> str:
    cab = painel_mod.cabecalho()  # A3.14/A4.06: versão e escopo declarados
    nav = "".join(
        f'<a href="{href}" class="{"ativo " if href == ativa else ""}'
        f'{"voz" if href == "/voz" else ""}">'
        f'<span class="icone">{icone}</span>{rotulo}</a>'
        for href, rotulo, icone in NAV)
    chips = "".join(
        f'<a class="chip {"ativo" if href == ativa else ""}" href="{href}">'
        f'{rotulo}</a>' for href, rotulo in CHIPS)
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)} · REP IA Modo Campo</title><style>{CSS}</style></head>
<body><div class="phone">
<div class="statusbar"><span>09:41</span><span class="notch"></span>
<span>5G ▰▰▰</span></div>
<header class="topo">
<div class="marca"><span class="logo">REP <b>IA</b></span>
<span class="modo">Modo Campo ativo</span></div>
<div class="sub">{esc(cab['versao'])} · {esc(cab['representante'])} ·
{esc(cab['cidade'])} · carteira de {len(estado.clientes)} contas (P03)</div>
<div class="escopo">Escopo: {esc(cab['escopo'])}. Não promete:
{esc(cab['nao_promete'])}.</div>
</header>
<div class="chips">{chips}</div>
<main>{corpo}
<div class="rodape">Interface de apresentação sobre os módulos derivados
da axiomatização (140 unidades). Cada número cita sua linhagem (A4.02).
Estado da sessão em memória, da instância de T0 (A4.03); reiniciar o
servidor volta a T0.</div>
</main>
<nav class="inferior">{nav}</nav>
</div>{extra_js}</body></html>"""


def modulo_desligado(nome: str) -> str:
    rotulo, origem = MODULOS_INFO[nome]
    return f"""<h1 class="tela">{esc(rotulo)}</h1>
<div class="aviso atencao">Módulo desligado pelo representante: suas
derivações saem da tela e as demais continuam (P48 · T1.35 · A2.19).
{linhagem(origem)}</div>
<p><a class="botao" href="/modulos">Ligar em Módulos</a></p>"""


def tela_inicio(estado: Estado) -> str:
    # A3.01/A3.02: painel diário respeitando módulos desligados.
    p = painel_mod.painel(estado.clientes, MINUTOS_DIA, estado.pesos,
                          estado.ativos())
    partes = [f"""<h1 class="tela">Olá, {esc(p['representante'].split()[0])}
{linhagem('A3.01')}</h1>
<p class="nota">Painel diário derivado da carteira: quem visitar, quando
repor, qual risco considerar. Pesos aplicados (P42): urgência
{estado.pesos.urgencia:.2f} · proximidade {estado.pesos.proximidade:.2f} ·
ticket {estado.pesos.ticket:.2f} · risco {estado.pesos.risco:.2f}.</p>"""]
    if "proxima_melhor_acao" in p:
        a = p["proxima_melhor_acao"]
        partes.append(f"""<div class="card destaque">
<div class="rotulo">Próxima melhor ação {linhagem('A2.01')}</div>
<div class="grande">{esc(a['cliente'])}</div>
<div class="motivo">{esc(a['bairro'])} · {a['distancia_km']} km —
motivo derivado: {esc(a['motivo'])} {linhagem('T1.30')}</div>
<div class="botoes"><a class="botao" href="/rotas">Iniciar rota</a>
<a class="botao secundario" href="/voz">Ditar resumo</a></div></div>
<div class="grade">
<div class="card"><div class="numero">{len(p['rota_do_dia'])}</div>
<div class="rotulo">Visitas hoje {linhagem('A2.02')}</div></div>
<div class="card"><div class="numero">{p['fila_declarada']}</div>
<div class="rotulo">Fila declarada {linhagem('P46')}</div></div>
<div class="card"><div class="numero">{p['tempo_livre_min']:.0f} min</div>
<div class="rotulo">Tempo livre estimado {linhagem('T1.28')}</div></div>
<div class="card"><div class="numero">{p['progresso_rota']:.0%}</div>
<div class="rotulo">Rota concluída {linhagem('T1.27')}</div></div>
</div>""")
    if "reposicoes_sugeridas" in p:
        partes.append(f"""<div class="card"><div class="rotulo">Módulo 01 ·
Previsão de Estoque {linhagem('A2.07 · T1.02')}</div>
<div class="grande">{p['reposicoes_sugeridas']} reposições sugeridas</div>
<p class="nota">Clientes no ponto de reposição: dias até a ruptura
(T1.01) dentro de prazo de entrega + margem (assuma que H01/H06).</p></div>""")
    if "saude_financeira" in p:
        saude = p["saude_financeira"]
        partes.append(f"""<div class="card"><div class="rotulo">Módulo 06 ·
Saúde Financeira {linhagem('T1.15 · A2.20')}</div>
<div class="grande">{saude['em dia'][1]}% em dia ·
{saude['atenção'][1]}% atenção · {saude['inadimplente'][1]}% inadimplentes</div>
<div class="botoes"><a class="botao secundario" href="/saude">Ver saúde da
carteira</a></div></div>""")
    if "alertas" in p:
        itens = "".join(
            f"<li><div class='linha1'><span class='nome'>{esc(nome)}</span>"
            f"{selo('queda', 'critico')}</div>"
            f"<div class='detalhe'>{esc(alerta)}</div></li>"
            for nome, alerta in list(p["alertas"].items())[:5])
        partes.append(f"""<h2 class="secao">Sinais do cliente
{linhagem('A2.03 · assuma que H05')}</h2>
<ul class="lista">{itens or '<li><div class=detalhe>Nenhum alerta de queda no limiar declarado (P45).</div></li>'}</ul>
<p><a class="botao secundario" href="/alertas">Alertas consolidados
(A3.10)</a></p>""")
    partes.append(f"""<h2 class="secao">Atalhos</h2><div class="botoes">
<a class="botao secundario" href="/pdv">＋ Novo PDV (A2.06)</a>
<a class="botao secundario" href="/criterios">Critérios da rota (P42)</a>
<a class="botao secundario" href="/modulos">Módulos (P48)</a>
<a class="botao secundario" href="/axiomas">Axiomas</a></div>""")
    return pagina(estado, "Início", "".join(partes), "/")


def _linha_visita(ordem, cliente, pesos, ticket_max):
    faixa = financeira.faixa(cliente)  # T1.05
    return f"""<li><div class="linha1"><span class="nome">
<span class="ordem">{ordem}</span><a href="/clientes?cliente=
{quote(cliente.nome)}">{esc(cliente.nome)}</a></span>
{selo(f"score {rota.score(cliente, pesos, ticket_max):.3f}", "ok")}</div>
<div class="detalhe">{esc(cliente.bairro)} · {cliente.distancia_km} km ·
{cliente.tempo_deslocamento_min:.0f} min de deslocamento (P11/P12) ·
{selo(faixa.value, faixa_classe(faixa))}<br>
Motivo derivado: {esc(rota.motivo(cliente))} {linhagem('T1.30')}</div></li>"""


def tela_rotas(estado: Estado) -> str:
    if "rota" not in estado.ativos():
        return pagina(estado, "Rotas", modulo_desligado("rota"), "/rotas")
    # A2.02: prefixo viável do dia; o resto é fila declarada (P46).
    caminho, fila = rota.rota_do_dia(estado.clientes, MINUTOS_DIA,
                                     estado.pesos)
    ticket_max = max((c.ticket_medio for c in estado.clientes), default=0.0)
    visitas = "".join(_linha_visita(i, c, estado.pesos, ticket_max)
                      for i, c in enumerate(caminho, 1))
    pinos = "".join(
        f"<li><div class='linha1'><span class='nome'>📍 {p['ordem']}. "
        f"{esc(p['cliente'])}</span><span class='selo'>{p['distancia_km']} km"
        f"</span></div><div class='detalhe'>{esc(p['bairro'])} · "
        f"{esc(p['motivo'])} · check-in: "
        f"{'dia ' + str(p['checkin_dia']) if p['checkin_dia'] is not None else 'pendente (P40)'}"
        f"</div></li>" for p in mapa.mapa_rota(caminho))  # A2.10
    fila_nomes = ", ".join(c.nome for c in fila[:10])
    corpo = f"""<h1 class="tela">Rota do dia {linhagem('A2.02')}</h1>
<p class="nota">Ordenação total por score (T1.06/T1.07) com os pesos
aplicados do representante (P42, assuma que H04), cortada pela janela
do dia (P09). A ordem privilegia urgência, não só proximidade.</p>
<div class="grade">
<div class="card"><div class="numero">{len(caminho)}</div>
<div class="rotulo">Visitas na rota</div></div>
<div class="card"><div class="numero">{len(fila)}</div>
<div class="rotulo">Fila declarada {linhagem('P46')}</div></div></div>
<ul class="lista">{visitas}</ul>
<div class="card"><div class="rotulo">Fila declarada — ninguém some
{linhagem('P46')}</div>
<p class="nota">{len(fila)} clientes fora do tempo de hoje, declarados:
{esc(fila_nomes)}{'…' if len(fila) > 10 else ''}</p>
<div class="botoes"><a class="botao secundario" href="/criterios">
Ajustar critérios da rota (cena 11)</a></div></div>
<h2 class="secao">Mapa otimizado, estruturado {linhagem('A2.10')}</h2>
<p class="nota">Sequência numerada com distância, motivo e check-in por
parada. Mapa viário real é camada posterior, declarada (P50).</p>
<ul class="lista">{pinos}</ul>"""
    return pagina(estado, "Rotas", corpo, "/rotas")


FILTROS = [("todos", "Todos"), ("criticos", "Críticos"),
           ("queda", "Em queda"), ("em_dia", "Em dia")]


def _ficha_html(cliente) -> str:
    f = relatorios.ficha_cliente(cliente)  # A2.23
    e, s = f["estoque"], f["sinal"]  # A2.21, A2.22
    dias = ("sem histórico (H02/P50)" if e["dias_ate_ruptura"] is None
            else f"{e['dias_ate_ruptura']:.0f} dia(s)")
    variacao = ("sem média histórica (P50)" if s["variacao_volume"] is None
                else f"{s['variacao_volume']:+.0%}")
    return f"""<div class="card destaque">
<div class="rotulo">Ficha do cliente {linhagem('A2.23')}</div>
<div class="grande">{esc(f['nome'])} {'⭐' if f['vip'] else ''}</div>
<div class="motivo">{esc(f['bairro'])} · {esc(f['categoria'])} ·
ticket médio {moeda(f['ticket_medio'])} (P25) ·
{selo(f['faixa'], faixa_classe(financeira.faixa(cliente)))}</div>
<p class="nota">Ação recomendada: {esc(f['acao_recomendada'])}
{linhagem('A2.04 · P47')}</p></div>
<div class="grade">
<div class="card"><div class="rotulo">Estoque {linhagem('A2.21')}</div>
<p class="nota">Estoque: {e['estoque_caixas']:.0f} caixas (P17)<br>
Ritmo: {e['ritmo_caixas_dia']:.1f} caixas/dia (P19)<br>
Ruptura em: {dias} (T1.01)<br>
Precisa repor: {'sim' if e['precisa_repor'] else 'não'} (T1.02)<br>
Pedido sugerido: {e['pedido_sugerido_caixas']} caixas (T1.03)</p></div>
<div class="card"><div class="rotulo">Sinal {linhagem('A2.22 · H05')}</div>
<p class="nota">Variação de volume: {variacao} (T1.04)<br>
Alerta: {esc(s['alerta'] or 'nenhum no limiar declarado (P45)')}<br>
Causa sugerida: {esc(s['causa_sugerida'])}</p></div></div>
<p class="nota">Dias sem pedido: {f['dias_sem_pedido']} (P20) · atraso de
ciclo: {f['atraso_ciclo_dias']} dia(s) (T1.21) · retorno agendado:
{('dia ' + str(f['retorno_agendado_dia'])) if f['retorno_agendado_dia'] else 'nenhum (P15)'}
· histórico de pedidos: {esc(f['historico_pedidos'] or 'vazio')}</p>"""


def tela_clientes(estado: Estado, filtro: str = "todos",
                  busca: str = "", ficha_nome: str = "") -> str:
    if filtro not in dict(FILTROS):
        filtro = "todos"
    # A2.08 filtra; A2.09 busca sem mexer na prioridade.
    lista = relatorios.filtrar_carteira(estado.clientes, filtro)
    if busca:
        achados = {c.id for c in relatorios.buscar_clientes(
            estado.clientes, busca)}
        lista = [c for c in lista if c.id in achados]
    chips = "".join(
        f'<a class="chip {"ativo" if valor == filtro else ""}" '
        f'href="/clientes?filtro={valor}">{rotulo}</a>'
        for valor, rotulo in FILTROS)
    mostrar = lista[:30]
    itens = ""
    for c in mostrar:
        faixa = financeira.faixa(c)  # T1.05
        alerta = sinais.alerta(c)  # A2.03
        itens += f"""<li><div class="linha1"><span class="nome">
<a href="/clientes?cliente={quote(c.nome)}">{esc(c.nome)}</a>
{'⭐' if c.vip else ''}</span>{selo(faixa.value, faixa_classe(faixa))}</div>
<div class="detalhe">{esc(c.bairro)} · {esc(c.categoria)} ·
{moeda(c.ticket_medio)} · {c.dias_sem_pedido} dia(s) sem pedido (P20)<br>
{esc(rota.motivo(c))} {linhagem('T1.30')}
{'<br>⚠ ' + esc(alerta) if alerta else ''}</div></li>"""
    ficha = ""
    if ficha_nome:
        alvo = estado.buscar(ficha_nome)
        ficha = (_ficha_html(alvo) if alvo else
                 '<div class="aviso erro">Cliente não encontrado — erro '
                 'declarado, sem invenção (A3.15 · P50).</div>')
    corpo = f"""<h1 class="tela">Carteira de clientes {linhagem('P03 · A2.08')}</h1>
<p class="nota">{len(estado.clientes)} contas em Garanhuns-PE. Filtro
derivado de reposição (T1.02), queda (T1.04) e faixa financeira (T1.05).</p>
<div class="chips" style="padding-left:0">{chips}</div>
<form method="get" action="/clientes"><div class="campo">
<label for="q">Buscar por nome ou bairro (A2.09)</label>
<input type="text" id="q" name="q" value="{esc(busca)}"
placeholder="Ex.: Magano, Bom Preço"></div>
<input type="hidden" name="filtro" value="{esc(filtro)}">
<button type="submit" class="secundario">Buscar</button></form>
{ficha}
<h2 class="secao">{len(lista)} cliente(s) no filtro</h2>
<ul class="lista">{itens or '<li><div class="detalhe">Nenhum cliente neste filtro/busca — declarado, sem preenchimento inventado (P50).</div></li>'}</ul>
<p class="nota">Mostrando {len(mostrar)} de {len(lista)}; o restante
permanece declarado, não escondido (espírito de P46).</p>"""
    return pagina(estado, "Clientes", corpo, "/clientes")


def tela_saude(estado: Estado) -> str:
    if "financeira" not in estado.ativos():
        return pagina(estado, "Saúde Financeira",
                      modulo_desligado("financeira"), "/saude")
    saude = relatorios.saude_carteira(estado.clientes)  # A2.20
    resumo = saude["resumo"]  # T1.15
    cores = {"em dia": "#2bff88", "atenção": "#ffd166",
             "inadimplente": "#ff5c5c"}
    barra = "".join(
        f'<div style="width:{pct}%;background:{cores[faixa]}"></div>'
        for faixa, (n, pct) in resumo.items())
    legenda = "".join(
        f'<span><span class="ponto" style="background:{cores[faixa]}"></span>'
        f'{esc(faixa)}: {n} contas ({pct}%)</span>'
        for faixa, (n, pct) in resumo.items())
    linhas = ""
    for faixa in financeira.Faixa:
        exemplo = next((c for c in estado.clientes
                        if financeira.faixa(c) is faixa), None)
        linhas += f"""<tr><td>{selo(faixa.value, faixa_classe(faixa))}</td>
<td>{resumo[faixa.value][0]}</td>
<td>{esc(financeira.acao_recomendada(exemplo)) if exemplo else '—'}</td></tr>"""
    inad = relatorios.inadimplentes(estado.clientes)  # A3.05
    itens_inad = "".join(
        f"<li><div class='linha1'><span class='nome'>{esc(i['cliente'])}"
        f"</span>{selo('inadimplente', 'critico')}</div>"
        f"<div class='detalhe'>{esc(i['bairro'])} · "
        f"{moeda(i['ticket_medio'])} · {esc(i['acao'])}</div></li>"
        for i in inad[:15])
    corpo = f"""<h1 class="tela">Saúde financeira {linhagem('A2.20 · T1.15')}</h1>
<p class="nota">Classificação por pontualidade (P26) com limiares
declarados — assuma que H07: pontualidade passada prediz o próximo
pagamento. Recomendação ao humano, nunca execução (P47).</p>
<div class="card"><div class="barra">{barra}</div>
<div class="legenda">{legenda}</div>
<p class="nota">Concentração dos 10 maiores tickets:
{saude['concentracao_top10']:.0%} da carteira {linhagem('T1.25')}</p></div>
<table><tr><th>Faixa (T1.05)</th><th>Contas</th>
<th>Ação recomendada (A2.04)</th></tr>{linhas}</table>
<h2 class="secao">Inadimplentes antes da rota {linhagem('A3.05')}</h2>
<ul class="lista">{itens_inad}</ul>
<p class="nota">Mostrando {min(15, len(inad))} de {len(inad)}; vender só
à vista e cobrança presencial é recomendação (A2.04), decisão do
representante (P47).</p>"""
    return pagina(estado, "Saúde Financeira", corpo, "/saude")


def tela_alertas(estado: Estado) -> str:
    # A3.10: sinal (A2.03) + ruptura (A2.07) + retorno vencido (T1.26).
    consolidado = painel_mod.alertas_consolidados(estado.clientes)
    itens = ""
    for nome, motivos in consolidado.items():
        c = estado.buscar(nome)
        itens += f"""<li><div class="linha1"><span class="nome">
<a href="/clientes?cliente={quote(nome)}">{esc(nome)}</a></span>
{selo(str(len(motivos)) + ' alerta(s)', 'critico')}</div>
<div class="detalhe">{esc(c.bairro) if c else ''}<br>
{'<br>'.join('⚠ ' + esc(m) for m in motivos)}</div></li>"""
    corpo = f"""<h1 class="tela">Alertas consolidados {linhagem('A3.10')}</h1>
<p class="nota">Queda de volume no limiar declarado (A2.03 · P45, assuma
que H05), reposição por ruptura próxima (A2.07 · T1.01) e retorno
vencido (T1.26), sem duplicar cliente.</p>
<ul class="lista">{itens or '<li><div class="detalhe">Nenhum alerta consolidado agora — declarado (P50).</div></li>'}</ul>"""
    return pagina(estado, "Alertas", corpo, "/alertas")


def _pesos_de(params, padrao: rota.Pesos) -> rota.Pesos:
    """Pesos vindos da tela; ausentes mantêm o aplicado. Negativo é
    recusado por rota.Pesos (P43) e vira erro declarado."""
    valores = {}
    for campo, _, _ in CRITERIOS:
        bruto = params.get(campo, [None])[0]
        valores[campo] = (getattr(padrao, campo) if bruto in (None, "")
                          else float(bruto))
    return rota.Pesos(**valores)  # P42/H04; vip fica 0 (H13)


def _simulacao(estado: Estado, pesos: rota.Pesos) -> dict:
    # A3.09/A2.11: simula e recalcula sem gravar os pesos aplicados.
    resultado = rota.simular_pesos(estado.clientes, pesos)
    ticket_max = max((c.ticket_medio for c in estado.clientes), default=0.0)
    caminho, fila = rota.rota_do_dia(estado.clientes, MINUTOS_DIA, pesos)
    resultado["detalhe"] = [
        {"cliente": c.nome, "motivo": rota.motivo(c),
         "score": rota.score(c, pesos, ticket_max)} for c in caminho]
    resultado["fila_nomes"] = [c.nome for c in fila]
    return resultado


def tela_criterios(estado: Estado, params=None, mensagem: str = "") -> str:
    if "rota" not in estado.ativos():
        return pagina(estado, "Critérios da Rota",
                      modulo_desligado("rota"), "/criterios")
    params = params or {}
    erro = ""
    try:
        pesos = _pesos_de(params, estado.pesos)
    except (ValueError, TypeError) as exc:
        pesos, erro = estado.pesos, str(exc)
    sim = _simulacao(estado, pesos)
    sliders = ""
    for campo, rotulo, origem in CRITERIOS:
        valor = getattr(pesos, campo)
        sliders += f"""<div class="campo"><div class="slider-cab">
<label for="peso-{campo}">{rotulo} {linhagem(origem)}</label>
<span class="slider-valor" id="valor-{campo}">{valor:.2f}</span></div>
<input class="peso" type="range" id="peso-{campo}" name="{campo}"
min="0" max="1" step="0.05" value="{valor:.2f}"></div>"""
    itens = "".join(
        f"<li><div class='linha1'><span class='nome'>"
        f"<span class='ordem'>{i}</span>{esc(d['cliente'])}</span>"
        f"{selo('score ' + format(d['score'], '.3f'), 'ok')}</div>"
        f"<div class='detalhe'>{esc(d['motivo'])}</div></li>"
        for i, d in enumerate(sim["detalhe"], 1))
    aplicado = estado.pesos
    corpo = f"""<h1 class="tela">Critérios da rota {linhagem('P42 · cena 11')}</h1>
<p class="nota">Transparência do algoritmo: o representante pondera os
critérios e a prioridade recalcula de verdade (A2.11, assuma que H04:
os pesos expressam a preferência dele). Mover o slider <b>simula sem
gravar</b> (A3.09); aplicar é ato separado (P47). Peso VIP = 0, assuma
que H13.</p>
{f'<div class="aviso erro">{esc(erro)}</div>' if erro else ''}
{f'<div class="aviso ok">{esc(mensagem)}</div>' if mensagem else ''}
<div class="card"><div class="rotulo">Pesos aplicados agora (P42)</div>
<p class="nota">urgência {aplicado.urgencia:.2f} · proximidade
{aplicado.proximidade:.2f} · ticket {aplicado.ticket:.2f} · risco
{aplicado.risco:.2f}</p></div>
<form method="get" action="/criterios">{sliders}
<div class="botoes">
<button type="submit" class="secundario">Recalcular (simular)</button>
<button type="submit" formmethod="post" formaction="/criterios/aplicar">
Aplicar pesos (gravar)</button>
<a class="botao secundario" href="/criterios?urgencia=0.45&amp;proximidade=0.20&amp;ticket=0.20&amp;risco=0.15">Padrão de T0</a>
</div></form>
<h2 class="secao">Rota simulada {linhagem('A2.11 · A3.09')}</h2>
<p class="nota">Próxima melhor ação simulada:
<b id="sim-proxima">{esc(sim['detalhe'][0]['cliente']) if sim['detalhe'] else '—'}</b>
(A2.01) · fila declarada: <b id="sim-fila">{sim['fila']}</b> (P46) ·
economia de deslocamento vs. ordem ingênua:
<b id="sim-economia">{sim['economia_min']:.0f} min</b> (T1.10) ·
gravado: {'sim' if sim['gravado'] else 'não'} (A3.09)</p>
<ul class="lista" id="sim-lista">{itens}</ul>"""
    return pagina(estado, "Critérios da Rota", corpo, "/criterios",
                  extra_js=JS_CRITERIOS)


def tela_voz(estado: Estado, mensagem: str = "", erro: str = "") -> str:
    if "voz" not in estado.ativos():
        return pagina(estado, "Voz IA", modulo_desligado("voz"), "/voz")
    registro = estado.voz_pendente
    estruturado = ""
    if registro is not None:
        alvo = estado.buscar(registro.cliente_nome)
        opcoes = "".join(
            f'<option value="{esc(c.nome)}"'
            f'{" selected" if c.nome == registro.cliente_nome else ""}>'
            f'{esc(c.nome)}</option>' for c in estado.clientes)
        estruturado = f"""<div class="card destaque">
<div class="rotulo">Registro estruturado, corrigível
{linhagem('P33 · P34')}</div>
<p class="nota">Relato: “{esc(registro.observacao)}”<br>
<b>Nada foi executado.</b> Estruturar não confirma: confirmar é ato
distinto do representante (P35 · P47).
{f"Estoque atual de {esc(alvo.nome)}: {alvo.estoque_caixas:.0f} caixas (P17), intacto até confirmar." if alvo else "Cliente não reconhecido no relato: corrija abaixo, sem invenção (P50)."}</p>
<form method="post" action="/voz/confirmar">
<div class="campo"><label for="cliente">Cliente (P02)</label>
<select id="cliente" name="cliente">{opcoes}</select></div>
<div class="campo"><label for="caixas">Quantidade de caixas (P06)</label>
<input type="number" id="caixas" name="caixas" min="0" step="1"
value="{registro.quantidade_caixas if registro.quantidade_caixas is not None else ''}"></div>
<div class="campo"><label for="retorno">Retorno agendado, dia (P15)</label>
<input type="number" id="retorno" name="retorno" min="1" max="31" step="1"
value="{registro.retorno_dia if registro.retorno_dia is not None else ''}"></div>
<div class="botoes"><button type="submit">Confirmar e executar (P35)</button>
<button type="submit" class="perigo" formaction="/voz/descartar">
Descartar sem executar</button></div></form></div>"""
    corpo = f"""<h1 class="tela">Voz IA {linhagem('A2.15 · P33–P35')}</h1>
<div class="mic">🎙</div>
<p class="nota">Tocar, falar naturalmente, corrigir os campos
estruturados e só então confirmar (A2.15). A voz aqui recebe a
<b>transcrição em texto</b>; reconhecimento de fala é camada posterior,
declarada (P50). Assuma que H03/H17: registro confirmado é fiel e há
disciplina mínima de registro.</p>
{f'<div class="aviso ok">{esc(mensagem)}</div>' if mensagem else ''}
{f'<div class="aviso erro">{esc(erro)}</div>' if erro else ''}
<form method="post" action="/voz/estruturar"><div class="campo">
<label for="relato">Relato da visita (transcrição)</label>
<textarea id="relato" name="relato" rows="3"
placeholder="Ex.: Mercadinho Silva pediu 10 caixas, volta dia 20"></textarea>
</div><button type="submit">Estruturar relato (P33)</button></form>
{estruturado}"""
    return pagina(estado, "Voz IA", corpo, "/voz")


def tela_pdv(estado: Estado, mensagem: str = "", erro: str = "",
             ficha=None, cliente=None) -> str:
    if "pdv" not in estado.ativos():
        return pagina(estado, "Novo PDV", modulo_desligado("pdv"), "/pdv")
    resultado = ""
    if ficha and cliente:
        resultado = f"""<div class="card destaque">
<div class="rotulo">PDV cadastrado {linhagem('A2.06')}</div>
<div class="grande">{esc(cliente.nome)}</div>
<p class="nota">{esc(cliente.bairro)} · {esc(cliente.categoria)}<br>
Limite de crédito <b>sugerido</b>: {moeda(ficha['limite_credito_sugerido'])}
(T1.09, assuma que H10: categoria prevê limite) — sugestão, não
concessão (P47)<br>Condição comercial: {esc(ficha['condicao_comercial'])}
(P29)<br>GPS: {esc(ficha['gps'])}<br>{esc(ficha['historico'])}<br>
Já entra na carteira (P03) e pode aparecer na rota e nos filtros.</p>
<div class="botoes"><a class="botao secundario"
href="/clientes?cliente={quote(cliente.nome)}">Ver ficha (A2.23)</a></div>
</div>"""
    categorias = "".join(f'<option>{c}</option>' for c in
                         pdv_mod.LIMITE_POR_CATEGORIA)
    corpo = f"""<h1 class="tela">Cadastro rápido de PDV
{linhagem('A2.06 · T1.19')}</h1>
<p class="nota">Prospecção em campo: estado inicial ordenável com
urgência neutra, sem ritmo inventado (P50). Sem histórico, assuma que
H02; limite por categoria, assuma que H10.</p>
{f'<div class="aviso ok">{esc(mensagem)}</div>' if mensagem else ''}
{f'<div class="aviso erro">{esc(erro)}</div>' if erro else ''}
{resultado}
<form method="post" action="/pdv">
<div class="campo"><label for="nome">Nome / razão social (P02)</label>
<input type="text" id="nome" name="nome" required
placeholder="Ex.: Padaria Nova"></div>
<div class="campo"><label for="bairro">Bairro (P05)</label>
<input type="text" id="bairro" name="bairro" required
placeholder="Ex.: Boa Vista"></div>
<div class="campo"><label for="categoria">Categoria (P04)</label>
<select id="categoria" name="categoria">{categorias}</select></div>
<div class="campo"><label for="distancia">Distância em km (P12)</label>
<input type="number" id="distancia" name="distancia" min="0" step="0.1"
value="1.0"></div>
<div class="campo"><label for="tempo">Deslocamento em min (P11)</label>
<input type="number" id="tempo" name="tempo" min="0" step="1" value="5"></div>
<div class="campo"><label for="condicao">Condição comercial (P29)</label>
<input type="text" id="condicao" name="condicao" value="14/21 dias"></div>
<button type="submit">Salvar PDV e entrar na carteira</button></form>"""
    return pagina(estado, "Novo PDV", corpo, "/pdv")


def tela_modulos(estado: Estado, mensagem: str = "") -> str:
    itens = ""
    for nome in modulos.MODULOS_CONHECIDOS:
        rotulo, origem = MODULOS_INFO[nome]
        ativo = nome in estado.ativos()
        itens += f"""<li><div class="linha1"><span class="nome">
{esc(rotulo)}</span>
<form method="post" action="/modulos">
<input type="hidden" name="modulo" value="{nome}">
<label class="toggle" aria-label="Ligar ou desligar {esc(rotulo)}">
<input type="checkbox" name="ativo" value="1"
{'checked' if ativo else ''} onchange="this.form.submit()">
<span class="trilho"></span></label>
<noscript><button type="submit" class="secundario">
{'Desligar' if ativo else 'Ligar'}</button></noscript>
</form></div>
<div class="detalhe">{linhagem(origem)} · estado:
{'ligado' if ativo else 'desligado'} (P48)</div></li>"""
    params = modulos.parametros(estado.pesos)  # A3.13/A4.07
    linhas_params = "".join(
        f"<tr><td>{esc(chave)}</td><td>{esc(valor)}</td></tr>"
        for chave, valor in params.items())
    corpo = f"""<h1 class="tela">Módulos de IA {linhagem('P48 · A2.19')}</h1>
<p class="nota">Seis módulos ligáveis sobre o mesmo estado (P08):
desligar um remove só as derivações dele (T1.35) e o painel respeita
(A3.02). Experimente desligar a Rota e voltar ao Início.</p>
{f'<div class="aviso ok">{esc(mensagem)}</div>' if mensagem else ''}
<ul class="lista">{itens}</ul>
<h2 class="secao">Parâmetros declarados {linhagem('A3.13 · A4.07')}</h2>
<p class="nota">Toda hipótese é parâmetro nomeado com “assuma que”, nunca
constante escondida.</p>
<table><tr><th>Parâmetro</th><th>Valor</th></tr>{linhas_params}</table>"""
    return pagina(estado, "Módulos", corpo, "/modulos")


def _manifesto() -> dict:
    # Contagem vem do manifesto da axiomatização, não de número solto.
    caminho = (Path(__file__).resolve().parent.parent.parent
               / "axiomas-manifesto.json")
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"P": [f"P{i:02d}" for i in range(1, 51)],
                "T": [f"T1.{i:02d}" for i in range(1, 37)],
                "A2": [f"A2.{i:02d}" for i in range(1, 25)],
                "A3": [f"A3.{i:02d}" for i in range(1, 19)],
                "A4": [f"A4.{i:02d}" for i in range(1, 13)],
                "Q": [f"Q{i:02d}" for i in range(1, 19)],
                "H": [f"H{i:02d}" for i in range(1, 19)]}


CAMADAS = [
    ("P", "G0 · Axiomas primitivos", "irredutíveis: removido um, cai pelo "
     "menos uma derivação"),
    ("T", "G1 · Teoremas internos", "derivados só de G0"),
    ("A2", "G2 · Teoremas promovidos a axiomas", "próxima ação, rota, "
     "alertas, voz confirmada, PDV"),
    ("A3", "G3 · Painel e relatórios", "painel diário, cobertura, "
     "parâmetros, ordens comparadas"),
    ("A4", "G4 · O app como teorema", "CLI, interface, testes, "
     "correspondência axioma→código"),
    ("Q", "Questões Q", "onde a dedução parou; não se finge resposta"),
    ("H", "Hipóteses “assuma que”", "só onde a dedução parou; H* = H18, "
     "escopo restrito"),
]


def tela_axiomas(estado: Estado) -> str:
    manifesto = _manifesto()
    total = sum(len(manifesto[g]) for g in ("P", "T", "A2", "A3", "A4"))
    cards = ""
    for grupo, titulo, nota in CAMADAS:
        unidades = manifesto.get(grupo, [])
        cards += f"""<div class="card"><div class="rotulo">{esc(titulo)}</div>
<div class="grande">{len(unidades)} unidades</div>
<p class="nota">{esc(nota)}.</p>
<div class="unidades">{esc(' · '.join(unidades))}</div></div>"""
    corpo = f"""<h1 class="tela">Axiomatização recursiva {linhagem('MERAP')}</h1>
<p class="nota">A quantidade de axiomas define proporcionalmente o
código: <b>{total} unidades</b> com correspondência em código, mais
{len(manifesto.get('Q', []))} questões e {len(manifesto.get('H', []))}
hipóteses marcadas. Documento completo:
<code>~/workspace/repia/axiomatizacao-rep-ia.md</code>; manifesto:
<code>axiomas-manifesto.json</code>. O teste de correspondência (A4.05)
verifica que toda unidade aparece citada no código-fonte.</p>
<div class="grade">
<div class="card"><div class="numero">{total}</div>
<div class="rotulo">Unidades G0–G4</div></div>
<div class="card"><div class="numero">{len(manifesto.get('H', []))}</div>
<div class="rotulo">Hipóteses “assuma que”</div></div></div>
{cards}
<div class="aviso atencao">O que <b>não</b> segue de G0, declarado:
aumento de vendas, acerto da previsão, tempo livre virar
relacionamento. Fora do escopo H18, nada se afirma (A3.14 · P50).</div>"""
    return pagina(estado, "Axiomas", corpo, "/axiomas")


# ---------------------------------------------------------------- servidor

class Manipulador(BaseHTTPRequestHandler):
    estado: Estado = None  # injetado por criar_servidor
    server_version = "REP-IA/2.5"

    def log_message(self, formato, *args):  # silêncio no terminal do rep
        pass

    def _responder(self, corpo: str, status: int = 200,
                   tipo: str = "text/html; charset=utf-8"):
        dados_bytes = corpo.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados_bytes)))
        self.end_headers()
        self.wfile.write(dados_bytes)

    def _formulario(self) -> dict:
        tamanho = int(self.headers.get("Content-Length") or 0)
        bruto = self.rfile.read(tamanho).decode("utf-8") if tamanho else ""
        return parse_qs(bruto)

    @staticmethod
    def _campo(form: dict, nome: str, padrao: str = "") -> str:
        return form.get(nome, [padrao])[0].strip()

    def do_GET(self):
        url = urlparse(self.path)
        params = parse_qs(url.query)
        estado = self.estado
        with estado.trava:
            if url.path == "/":
                corpo = tela_inicio(estado)
            elif url.path == "/rotas":
                corpo = tela_rotas(estado)
            elif url.path == "/clientes":
                corpo = tela_clientes(
                    estado, self._campo(params, "filtro", "todos"),
                    self._campo(params, "q"),
                    self._campo(params, "cliente"))
            elif url.path == "/saude":
                corpo = tela_saude(estado)
            elif url.path == "/alertas":
                corpo = tela_alertas(estado)
            elif url.path == "/criterios":
                corpo = tela_criterios(estado, params)
            elif url.path == "/voz":
                corpo = tela_voz(estado)
            elif url.path == "/pdv":
                corpo = tela_pdv(estado)
            elif url.path == "/modulos":
                corpo = tela_modulos(estado)
            elif url.path == "/axiomas":
                corpo = tela_axiomas(estado)
            elif url.path == "/api/rota":
                return self._api_rota(estado, params)
            elif url.path == "/api/painel":
                p = painel_mod.painel(estado.clientes, MINUTOS_DIA,
                                      estado.pesos, estado.ativos())
                return self._responder(
                    json.dumps(p, ensure_ascii=False, default=str),
                    tipo="application/json; charset=utf-8")
            else:
                return self._responder(
                    pagina(estado, "Não encontrado",
                           '<h1 class="tela">Página não encontrada</h1>'
                           '<p class="nota">Erro declarado, sem invenção '
                           '(A3.15 · P50).</p>', ""), status=404)
        self._responder(corpo)

    def _api_rota(self, estado: Estado, params: dict):
        # A2.11/A3.09: recálculo real dos sliders, sem gravar pesos.
        try:
            pesos = _pesos_de(params, estado.pesos)
        except (ValueError, TypeError) as exc:
            return self._responder(
                json.dumps({"erro": str(exc)}, ensure_ascii=False),
                status=400, tipo="application/json; charset=utf-8")
        sim = _simulacao(estado, pesos)
        self._responder(json.dumps(
            {"rota": sim["detalhe"], "fila": sim["fila"],
             "economia_min": sim["economia_min"],
             "gravado": sim["gravado"],
             "pesos": {c: getattr(pesos, c) for c, _, _ in CRITERIOS}},
            ensure_ascii=False), tipo="application/json; charset=utf-8")

    def do_POST(self):
        url = urlparse(self.path)
        form = self._formulario()
        estado = self.estado
        with estado.trava:
            if url.path == "/criterios/aplicar":
                corpo = self._aplicar_pesos(estado, form)
            elif url.path == "/voz/estruturar":
                corpo = self._voz_estruturar(estado, form)
            elif url.path == "/voz/confirmar":
                corpo = self._voz_confirmar(estado, form)
            elif url.path == "/voz/descartar":
                estado.voz_pendente = None
                corpo = tela_voz(estado, mensagem=(
                    "Registro descartado sem executar nada (P47)."))
            elif url.path == "/pdv":
                corpo = self._cadastrar_pdv(estado, form)
            elif url.path == "/modulos":
                corpo = self._alternar_modulo(estado, form)
            else:
                return self._responder(
                    pagina(estado, "Não encontrado",
                           '<h1 class="tela">Ação não encontrada</h1>'
                           '<p class="nota">Erro declarado (A3.15).</p>', ""),
                    status=404)
        self._responder(corpo)

    def _aplicar_pesos(self, estado, form):
        # P47: gravar os pesos é ato humano separado da simulação (A3.09).
        try:
            estado.pesos = _pesos_de(form, estado.pesos)
        except (ValueError, TypeError) as exc:
            return tela_criterios(estado, form, mensagem=f"Erro: {exc}")
        return tela_criterios(estado, form, mensagem=(
            "Pesos aplicados e gravados na sessão (P42). Painel e rota já "
            "usam estes pesos; simular de novo não grava (A3.09)."))

    def _voz_estruturar(self, estado, form):
        relato = self._campo(form, "relato")
        if not relato:
            return tela_voz(estado, erro="Relato vazio: nada a estruturar "
                                         "(P33/P50).")
        # A2.15 sem confirmar: estrutura e para. Nada executa (P47).
        resultado = voz.fluxo_voz(relato, estado.clientes)
        estado.voz_pendente = resultado["registro"]
        return tela_voz(estado, mensagem=(
            "Relato estruturado (P33). Confira e corrija os campos; só "
            "executa ao confirmar (P35)."))

    def _voz_confirmar(self, estado, form):
        registro = estado.voz_pendente
        if registro is None:
            return tela_voz(estado, erro=(
                "Nenhum registro estruturado aguardando confirmação — "
                "estruture um relato primeiro (A2.15)."))
        try:
            correcoes = {"cliente_nome": self._campo(form, "cliente")}
            caixas = self._campo(form, "caixas")
            retorno = self._campo(form, "retorno")
            correcoes["quantidade_caixas"] = int(caixas) if caixas else None
            correcoes["retorno_dia"] = int(retorno) if retorno else None
            voz.corrigir_registro(registro, **correcoes)  # P34
        except ValueError as exc:
            return tela_voz(estado, erro=str(exc))
        antes = estado.buscar(registro.cliente_nome)
        estoque_antes = antes.estoque_caixas if antes else None
        alvo = voz.confirmar(registro, estado.clientes, estado.livro)  # A2.05
        estado.voz_pendente = None
        if alvo is None:
            return tela_voz(estado, erro=(
                "Cliente não encontrado na carteira: nada executado "
                "(P50). Corrija o nome e estruture de novo."))
        return tela_voz(estado, mensagem=(
            f"Confirmado e executado (P35 · A2.05, assuma que H03): "
            f"{alvo.nome} — estoque {estoque_antes:.0f} → "
            f"{alvo.estoque_caixas:.0f} caixas (P21), retorno agendado: "
            f"{('dia ' + str(alvo.retorno_agendado_dia)) if alvo.retorno_agendado_dia else 'nenhum'} "
            f"(P15). Evento gravado com proveniência (P36)."))

    def _cadastrar_pdv(self, estado, form):
        nome = self._campo(form, "nome")
        bairro = self._campo(form, "bairro")
        if not nome or not bairro:
            return tela_pdv(estado, erro=(
                "Nome e bairro são obrigatórios (P02/P05): cadastro sem "
                "identidade não entra (P50)."))
        if estado.buscar(nome):
            return tela_pdv(estado, erro=(
                f"Já existe cliente chamado {nome} na carteira: "
                "identidade não se duplica (P02/P03)."))
        try:
            cliente, ficha = pdv_mod.cadastrar(  # A2.06
                nome, bairro, self._campo(form, "categoria", "Mercearia"),
                distancia_km=float(self._campo(form, "distancia", "0") or 0),
                tempo_deslocamento_min=float(
                    self._campo(form, "tempo", "0") or 0),
                condicao_comercial=self._campo(
                    form, "condicao", "14/21 dias"))
        except ValueError as exc:
            return tela_pdv(estado, erro=str(exc))
        estado.clientes.append(cliente)  # P03: entra na carteira da sessão
        return tela_pdv(estado, ficha=ficha, cliente=cliente)

    def _alternar_modulo(self, estado, form):
        nome = self._campo(form, "modulo")
        ativo = self._campo(form, "ativo") == "1"
        try:
            estado.modulos.definir(nome, ativo)  # A2.19
        except ValueError as exc:
            return tela_modulos(estado, mensagem=f"Erro: {exc}")
        rotulo = MODULOS_INFO.get(nome, (nome, ""))[0]
        return tela_modulos(estado, mensagem=(
            f"{rotulo}: {'ligado' if ativo else 'desligado'} (P48). "
            "O painel já reflete (A3.02/T1.35)."))


def criar_servidor(porta: int = 8765, host: str = "127.0.0.1",
                   estado: Estado | None = None) -> ThreadingHTTPServer:
    """Servidor local da interface; porta 0 = efêmera (testes)."""
    manipulador = type("ManipuladorSessao", (Manipulador,),
                       {"estado": estado or Estado()})
    return ThreadingHTTPServer((host, porta), manipulador)


def servir(porta: int = 8765, host: str = "127.0.0.1") -> None:
    servidor = criar_servidor(porta, host)
    print(f"REP IA Modo Campo — interface em http://{host}:{porta} "
          f"(Ctrl+C para parar)", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nInterface encerrada; estado da sessão descartado (T0).")
    finally:
        servidor.server_close()
