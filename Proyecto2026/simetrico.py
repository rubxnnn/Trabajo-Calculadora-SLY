"""Calculadora de permutaciones"""
# Por defecto, A * B aplica primero A y despues B, como indica la nota final del enunciado.
# Los ejemplos 2, 5 y 6 del PDF usan el orden contrario (right-to-left). Para reproducir sus resultados,
# ejecutar: python simetrico.py --ejemplos-pdf

import argparse
import sys

from sly import Lexer, Parser

class Permutacion:
    """Guarda el destino de cada elemento que cambia, los demas son fijos"""

    def __init__(self, destinos=None):
        self.destinos = {} if destinos is None else destinos

    @classmethod
    def desde_ciclo(cls, elementos):
        vistos = set()
        for elemento in elementos:
            if elemento in vistos:
                raise ValueError(f"El elemento {elemento} esta repetido en el mismo ciclo.")
            vistos.add(elemento)
        if len(elementos) < 2:
            return cls()
        siguientes = elementos[1:] + elementos[:1]
        return cls(dict(zip(elementos, siguientes)))
    
    def producto(self, otra):
        destinos = {}
        for origen in self.destinos.keys() | otra.destinos.keys():
            intermedio = self.destinos.get(origen, origen)
            final = otra.destinos.get(intermedio, intermedio)
            if origen != final:
                destinos[origen] = final
        return Permutacion(destinos)
    
    def ciclos(self):
        visitados = set()
        for inicio in sorted(self.destinos):
            if inicio in visitados:
                continue
            ciclo = []
            actual = inicio
            while actual not in visitados:
                visitados.add(actual)
                ciclo.append(actual)
                actual = self.destinos[actual]
            yield ciclo

    def potencia(self, exponente):
        destinos = {}
        for ciclo in self.ciclos():
            # Un exponente negativo recorre el ciclo en sentido inverso
            paso = exponente % len(ciclo)
            if paso:
                for i, elemento in enumerate(ciclo):
                    destinos[elemento] = ciclo[(i + paso) % len(ciclo)]
        return Permutacion(destinos)
    
def imprimir_bonito(permutacion):
    partes = ["(" + ", ".join(map(str, ciclo)) + ")" for ciclo in permutacion.ciclos()]
    print("=", "".join(partes) or "1")

class PsLexer(Lexer):
    tokens = {CIFRA, UNO, FIN}
    literals = {",", "(", ")", "*", "-", "^"}
    ignore = " \t\r"

    @_(r"[0-9]+")
    def CIFRA(self, t):
        t.value = int(t.value)
        if t.value == 1:
            t.type = "UNO"
        return t
    
    @_(r"\n")
    def FIN(self, t):
        self.lineno += 1
        return t
    
    def error(self, t):
        raise ValueError(f"Caracter no valido: {t.value[0]!r}.")
    
class PsParser(Parser):
    tokens = PsLexer.tokens

    def __init__(self, ejemplos_pdf=False):
        self.ejemplos_pdf = ejemplos_pdf

    @_('producto FIN')
    def linea(self, p):
        return p.producto
    
    @_('potencia')
    def producto(self, p):
        return p.potencia
    
    @_('producto "*" potencia')
    def producto(self, p):
        if self.ejemplos_pdf:
            return p.potencia.producto(p.producto)
        return p.producto.producto(p.potencia)
    
    @_('base')
    def potencia(self, p):
        return p.base
    
    @_('potencia "^" entero')
    def potencia(self, p):
        # P^2^3 significa (P^2)^3, como en el ejemplo del proyecto
        return p.potencia.potencia(p.entero)
    
    @_('numero')
    def entero(self, p):
        return p.numero
    
    @_('"-" numero')
    def entero(self, p):
        return -p.numero
    
    @_('CIFRA', 'UNO')
    def numero(self, p):
        return p[0]
    
    @_('UNO')
    def base(self, p):
        return Permutacion()
    
    @_('"(" CIFRA ")"')
    def base(self, p):
        return Permutacion.desde_ciclo([p.CIFRA])
    
    @_('"(" lista ")"')
    def base(self, p):
        return Permutacion.desde_ciclo(p.lista)
    
    @_('"(" producto ")"')
    def base(self, p):
        return p.producto
    
    @_('numero "," numero')
    def lista(self, p):
        return [p.numero0, p.numero1]
    
    @_('lista "," numero')
    def lista(self, p):
        p.lista.append(p.numero)
        return p.lista
    
    def error(self, t):
        if t is None or t.type == "FIN":
            raise ValueError("Expresion incompleta al final de la linea.")
        raise ValueError(f"Simbolo inesperado: {t.value!r}.")
    
def tokens_de_linea(lexer, texto):
    anterior = None
    for token in lexer.tokenize(texto.rstrip("\r\n") + "\n"):
        if anterior in {"CIFRA", "UNO"} and token.type in {"CIFRA", "UNO"}:
            raise ValueError("Falta una coma entre los elementos del ciclo.")
        yield token
        anterior = token.type

def main():
    opciones = argparse.ArgumentParser(description=__doc__)
    opciones.add_argument("--ejemplos-pdf", action="store_true",
                          help="Multiplica de derecha a izquierda como en los ejemplos iniciales del PDF.")
    lexer = PsLexer()
    parser = PsParser(ejemplos_pdf=opciones.parse_args().ejemplos_pdf)
    interactivo = sys.stdin.isatty()
    if interactivo:
        print("Calculadora simetrica. Ejemplo: (1,2,3,4)^2. Escribe salir para terminar.")
    while True:
        try:
            texto = input("> " if interactivo else "")
        except EOFError:
            break
        if texto.strip().lower() == "salir":
            break
        if texto.strip():
            try:
                imprimir_bonito(parser.parse(tokens_de_linea(lexer, texto)))
            except ValueError as error:
                print(f"Error: {error}")

if __name__ == "__main__":
    main()