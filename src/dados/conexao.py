"""Conexão com o banco durante cada requisição, e criação das tabelas na primeira vez."""
import threading

from flask import current_app, g

from src.dados import banco, usuarios

_bancos_prontos = set()                           # bancos que já tiveram as tabelas criadas
_trava_inicio = threading.Lock()


def db():
    """A conexão desta requisição (abre na primeira vez que alguém pede)."""
    if "db" not in g:
        g.db = banco.conectar(current_app.config["DATABASE"])
    return g.db


def fechar_db(erro):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


def garantir_banco():
    """Na primeira requisição, cria as tabelas se faltarem."""
    caminho = current_app.config["DATABASE"]
    if caminho not in _bancos_prontos:
        with _trava_inicio:
            if caminho not in _bancos_prontos:
                banco.iniciar(caminho)
                email_admin = current_app.config.get("ADMIN_EMAIL")
                if email_admin:                       # a conta admin vem das variáveis do servidor
                    conn = banco.conectar(caminho)
                    try:
                        usuarios.garantir_admin(conn, email_admin, current_app.config["ADMIN_SENHA"])
                    finally:
                        conn.close()
                _bancos_prontos.add(caminho)


def registrar(app):
    """A ordem importa: este 'antes de cada requisição' precisa vir ANTES dos que usam o banco."""
    app.teardown_appcontext(fechar_db)
    app.before_request(garantir_banco)
