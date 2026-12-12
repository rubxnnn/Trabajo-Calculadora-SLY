from sly import Lexer, Parser

# False: A * B aplica primero A y despues B, como en la nota final.
# True: usa el orden de los ejemplos 2, 5 y 6 del PDF
EJEMPLOS_PDF = False


class Permutacion:
    def __init__(self, destinos=None):
        self.destinos = {} if destinos is None else destinos

    def multiplicar(self, otra):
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

    def elevar(self, exponente):
        destinos = {}
        for ciclo in self.ciclos():
            #Un exponente negativo recorre el ciclo en sentido inverso
            paso = exponente % len(ciclo)
            if paso:
                for i, elemento in enumerate(ciclo):
                    destinos[elemento] = ciclo[(i + paso) % len(ciclo)]
        return Permutacion(destinos)


def desde_ciclo(elementos):
    destinos = {}
    if len(elementos) < 2:
        return Permutacion()

    for i, elemento in enumerate(elementos):
        if elemento in destinos:
            raise ValueError(f"El elemento {elemento} esta repetido en el mismo ciclo.")
        siguiente = elementos[(i + 1) % len(elementos)]
        destinos[elemento] = siguiente
    return Permutacion(destinos)


def imprimir_bonito(permutacion):
    partes = []
    for ciclo in permutacion.ciclos():
        partes.append("(" + ", ".join(map(str, ciclo)) + ")")

    if partes:
        print("=", "".join(partes))
    else:
        print("= 1")


class PsLexer(Lexer):
    tokens = {CIFRA, UNO, FIN, ERROR}
    literals = {",", "(", ")", "*", "-", "^"}
    ignore = " \t\r"

    def tokenize(self, text, lineno=1, index=0):
        if not text.endswith("\n"):
            text += "\n"
        return super().tokenize(text, lineno, index)

    @_(r"[0-9]+")
    def CIFRA(self, t):
        try:
            t.value = int(t.value)
        except ValueError:
            t.type = "ERROR"
            t.value = "Numero demasiado largo."
            return t
        if t.value == 1:
            t.type = "UNO"
        return t

    @_(r"\n")
    def FIN(self, t):
        inicio = self.text.rfind("\n", 0, t.index) + 1
        t.value = self.text[inicio:t.index].strip()
        self.lineno += 1
        return t

    def error(self, t):
        t.value = f"Caracter no valido: {t.value[0]!r}."
        self.index += 1
        return t


class PsParser(Parser):
    tokens = PsLexer.tokens
    debugfile = "salida.out"
    mensaje = None

    @_("", "retahila linea")
    def retahila(self, p):
        if len(p) == 2 and p.linea is not None:
            imprimir_bonito(p.linea)
            return p.linea

    @_('expr FIN', 'error FIN', 'inicio_invalido FIN', 'inicio_invalido error FIN')
    def linea(self, p):
        if __name__ == "__main__":
            print(p.FIN)
        if self.mensaje:
            #Descartamos la cuenta incorrecta y seguimos en la siguiente linea
            print(f"Error: {self.mensaje}")
            self.mensaje = None
            self.errok()
            return None
        return p[0]

    @_('FIN')
    def linea(self, p):
        return None

    @_('CIFRA', '","', '")"', '"*"', '"^"', '"-"')
    def inicio_invalido(self, p):
        self.mensaje = f"Simbolo inesperado: {p[0]!r}."

    @_('ERROR')
    def inicio_invalido(self, p):
        self.mensaje = p.ERROR

    @_('potencia')
    def expr(self, p):
        return p.potencia

    @_('expr "*" potencia')
    def expr(self, p):
        izquierda = p.expr      # Lo que hay antes del *
        derecha = p.potencia    # Lo que hay despues del *

        if izquierda is None or derecha is None:
            return None
        if EJEMPLOS_PDF:
            return derecha.multiplicar(izquierda)
        return izquierda.multiplicar(derecha)

    @_('base')
    def potencia(self, p):
        return p.base

    @_('potencia "^" entero')
    def potencia(self, p):
        #P^2^3 significa (P^2)^3, como en el ejemplo del proyecto
        if p.potencia is not None:
            return p.potencia.elevar(p.entero)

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
        return desde_ciclo([p.CIFRA])

    @_('"(" lista ")"')
    def base(self, p):
        try:
            return desde_ciclo(p.lista)
        except ValueError as error:
            self.mensaje = str(error)

    @_('"(" expr ")"')
    def base(self, p):
        return p.expr

    @_('numero "," numero')
    def lista(self, p):
        return [p.numero0, p.numero1]

    @_('lista "," numero')
    def lista(self, p):
        p.lista.append(p.numero)
        return p.lista

    def error(self, t):
        if t is None or t.type == "FIN":
            self.mensaje = "Expresion incompleta al final de la linea."
        elif t.type == "ERROR":
            self.mensaje = t.value
        elif t.type in ("CIFRA", "UNO"):
            self.mensaje = "Falta una coma entre los elementos del ciclo."
        else:
            self.mensaje = f"Simbolo inesperado: {t.value!r}."


codigo = """(1,2,3,4)^2
((6,9)*(3,9))^2
(6,9)^2*(3,9)^2
(3,11,24,2)^-1
(3,6,7,2)^-1*(3,6)*(6,7)*(7,2)
(1,2,3,4,5)*(10,9,8,7,6)*(1,13)*(2,7,4)*(3,12,8)*((1,2,3,4,5)*(10,9,8,7,6))^-1
(1,9,15,12,3,7,21,6,2,24,10,8)^3
(1,9,15,12,3,7,21,6,2,24,10,8)^2^3
(1,9,15,12,3,7,21,6,2,24,10,8)^8
(4, 12, 5, 3, 12)
(1, 2 3)
(1, 2, @3)
"""

if __name__ == "__main__":
    PsParser().parse(PsLexer().tokenize(codigo))