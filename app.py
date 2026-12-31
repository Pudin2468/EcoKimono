"""Ponto de entrada do EcoKimono: monta o site juntando as peças de src/.

    src/web/configuracao.py  opções                         src/rotas/auth.py       entrar e sair
    src/web/seguranca.py     cabeçalhos, tokens            src/rotas/kimonos.py    lista e doação
    src/dados/conexao.py       banco em cada requisição      src/rotas/repasses.py   pedido e entrega
    src/web/sessao.py        quem está logado, CSRF        src/rotas/erros.py      páginas de erro
    src/regras/permissoes.py    quem pode fazer o quê            src/rotas/admin.py      painel do administrador
    src/dados/usuarios.py      contas no banco                  src/dados/administracao.py    o que o admin pode alterar

A Ordem abaixo importa: os "antes de cada requisição" rodam na ordem em que são registrados
Cria o banco primeiro, descobre o usuario e traz o CSRF.
"""
from flask import Flask

from src.dados import conexao
from src.web import seguranca, sessao
from src.web.configuracao import configurar
from src.dados.conexao import _bancos_prontos          # noqa: F401  (os testes usam)
from src.rotas import admin, auth, conta, erros, kimonos, repasses
from src.web.sessao import primeiro_nome             # noqa: F401  (os testes usam)

app = Flask(__name__)       
configurar(app)
seguranca.registrar(app)
conexao.registrar(app)
sessao.registrar(app)
auth.registrar(app)
kimonos.registrar(app)
repasses.registrar(app)
admin.registrar(app)
conta.registrar(app)
erros.registrar(app)
