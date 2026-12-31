"""Guia de tamanhos do kimono: altura e peso de cada tamanho.

As medidas são APROXIMADAS (cada marca corta um pouco diferente). É a mesma tabela que a página
/guia-de-tamanhos mostra e que o app.js usa na calculadora: mude aqui e as duas mudam juntas.

A calculadora roda só no navegador: o peso digitado não é enviado nem guardado em lugar nenhum.
"""
from src.web.formulario import TAMANHOS

# (tamanho, altura mínima, altura máxima em cm, peso mínimo, peso máximo em kg)
TABELA = [
    ("M0", 100, 110, 15, 20),
    ("M1", 110, 120, 20, 25),
    ("M2", 120, 130, 25, 30),
    ("M3", 130, 140, 30, 38),
    ("M4", 140, 150, 38, 45),
    ("A0", 150, 160, 45, 55),
    ("A1", 160, 170, 55, 68),
    ("A2", 170, 180, 68, 80),
    ("A3", 180, 188, 80, 95),
    ("A4", 188, 196, 95, 110),
]

# Rede de segurança: a tabela precisa ter exatamente os tamanhos que o formulário aceita, na mesma ordem.
assert [linha[0] for linha in TABELA] == TAMANHOS, "TABELA e TAMANHOS precisam ter os mesmos tamanhos"


def linhas():
    """A tabela em forma de dicionários, mais fácil de ler no template."""
    return [{"tamanho": t, "alt_min": a1, "alt_max": a2, "peso_min": p1, "peso_max": p2}
            for t, a1, a2, p1, p2 in TABELA]


def _indice(valor, coluna_max):
    """Primeiro tamanho cujo máximo comporta o valor (acima do maior: o maior)."""
    for i, linha in enumerate(TABELA):
        if valor <= linha[coluna_max]:
            return i
    return len(TABELA) - 1


def recomendar(altura_cm, peso_kg):
    """Mesma regra da calculadora do app.js (útil para testes): pela altura e pelo peso, fica o MAIOR,
    para o kimono não ficar curto nem apertado."""
    return TABELA[max(_indice(altura_cm, 2), _indice(peso_kg, 4))][0]
