"""Módulos ligáveis e parâmetros. Linhagem: P48, T1.35, A2.19, A3.13,
A4.10, A4.11."""
from dataclasses import dataclass, field

MODULOS_CONHECIDOS = ["estoque", "voz", "sinais", "rota", "pdv", "financeira"]

# A4.11: mapa de dependências para revisão regressiva operável —
# refutar hipótese desliga só o que dela depende.
DEPENDENCIAS_HIPOTESE = {
    "H01": ["T1.02", "A2.07"], "H02": ["T1.01", "T1.19", "A2.06"],
    "H03": ["T1.08", "A2.05", "A2.15"], "H04": ["A2.11", "A3.09"],
    "H05": ["A2.03", "A2.22"], "H06": ["T1.02"],
    "H07": ["T1.05", "A2.04"], "H08": ["T1.17", "A2.02"],
    "H09": ["T1.17", "T1.18"], "H10": ["T1.09", "A2.06"],
    "H11": ["A2.16", "A3.16"], "H12": ["A2.12", "T1.27"],
    "H13": ["T1.06"], "H14": ["A3.06"], "H15": ["A3.01", "A2.01"],
    "H16": ["T1.01", "T1.03", "A2.07"], "H17": ["P49", "T1.08"],
    "H18": ["A3.14", "A4.06"],
}


@dataclass
class Modulo:
    # P48: módulo lê o mesmo estado (P08), liga/desliga sem quebrar demais.
    nome: str
    ativo: bool = True
    derivacoes: list[str] = field(default_factory=list)


@dataclass
class EstadoModulos:
    modulos: dict[str, Modulo] = field(default_factory=lambda: {
        nome: Modulo(nome) for nome in MODULOS_CONHECIDOS})

    def definir(self, nome: str, ativo: bool) -> Modulo:
        # A2.19 (de P48+T1.35): seis módulos ligáveis.
        if nome not in self.modulos:
            raise ValueError(f"módulo desconhecido: {nome} (P48)")
        self.modulos[nome].ativo = ativo
        return self.modulos[nome]

    def ativos(self) -> list[str]:
        # A2.19
        return [n for n, m in self.modulos.items() if m.ativo]

    def registrar_modulo(self, nome: str, derivacoes: list[str]) -> Modulo:
        # A4.10 (de P48+P49): módulo novo lê P08, escreve via P49;
        # não exige mudar primitivas.
        modulo = Modulo(nome, True, derivacoes)
        self.modulos[nome] = modulo
        return modulo


def estado_modulos(ativos: list[str] | None = None) -> EstadoModulos:
    # A2.19
    estado = EstadoModulos()
    if ativos is not None:
        for nome in MODULOS_CONHECIDOS:
            estado.definir(nome, nome in ativos)
    return estado


def aplicar_modulos(resultado: dict, ativos: list[str],
                    secoes_por_modulo: dict[str, list[str]]) -> dict:
    # T1.35 (de P48+P08): desligar remove só as derivações do módulo.
    saida = dict(resultado)
    for modulo, secoes in secoes_por_modulo.items():
        if modulo not in ativos:
            for secao in secoes:
                saida.pop(secao, None)
    return saida


def parametros(pesos=None, limiar_queda: float = -0.20,
               prazo_entrega_dias: float = 1.0, margem_dias: float = 1.0,
               minutos_por_visita: float = 30.0) -> dict:
    # A3.13 (de P45+P42+P22+T1.02): todos os parâmetros num só lugar,
    # cada um com sua hipótese nomeada (A4.07).
    return {"pesos": pesos, "limiar_queda (H05)": limiar_queda,
            "prazo_entrega_dias (H01)": prazo_entrega_dias,
            "margem_dias (H06)": margem_dias,
            "minutos_por_visita (H09)": minutos_por_visita}


def dependencias(hipotese: str) -> list[str]:
    # A4.11: o que cai se a hipótese for refutada.
    return list(DEPENDENCIAS_HIPOTESE.get(hipotese, []))
