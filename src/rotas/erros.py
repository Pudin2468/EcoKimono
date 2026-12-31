"""Páginas de erro."""
from flask import render_template


def nao_achou(e):
    return render_template("base/erro.html"), 404


def sem_permissao(e):
    return render_template("base/erro.html", titulo="Sem permissão",
            mensagem="Você não tem permissão para fazer isso."), 403


def arquivo_grande(e):
    return render_template("base/erro.html", titulo="Arquivo grande demais",
            mensagem="A foto pode ter no máximo 5 MB. Escolha uma menor e tente de novo."), 413


def pedido_invalido(e):
    return render_template("base/erro.html", titulo="Pedido inválido",
            mensagem="Não foi possível concluir. Volte, recarregue a página e tente de novo."), 400


def registrar(app):
    app.register_error_handler(404, nao_achou)
    app.register_error_handler(403, sem_permissao)
    app.register_error_handler(413, arquivo_grande)
    app.register_error_handler(400, pedido_invalido)
