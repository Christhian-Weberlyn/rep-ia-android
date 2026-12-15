"""Ponto de entrada Android do REP-IA.

Sobe o mesmo servidor local da interface (repia.interface) numa thread;
a Activity mostra a interface numa WebView apontando para 127.0.0.1.
Nenhuma regra é reimplementada aqui.
"""
import threading

from repia.interface import criar_servidor

PORTA = 8765
_servidor = None


def iniciar():
    global _servidor
    if _servidor is not None:
        return PORTA
    _servidor = criar_servidor(porta=PORTA, host="127.0.0.1")
    thread = threading.Thread(target=_servidor.serve_forever, daemon=True)
    thread.start()
    return PORTA
