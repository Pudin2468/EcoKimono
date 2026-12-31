"""Quem está logado, proteção contra formulário forjado (CSRF) e o que todas as páginas recebem."""
import secrets
from functools import wraps

from flask import abort, flash, g, redirect, request, session

from src.dados import banco
from src.dados.administracao import contar_doacoes_pendentes
from src.dados.conexao import db
from src.web.formulario import formatar_telefone
from src.web.seguranca import csrf_valido, endereco_de_login
from src.dados.usuarios import achar_usuario_por_id


def carregar_usuario():
    """Antes de cada página: olha o crachá (sessão) e descobre quem está logado
    e quais atletas ele representa (isso vem do banco, não de uma lista na memória)."""
    if request.endpoint == "static":          # CSS, JS e fotos não precisam saber quem está logado
        g.usuario, g.meus_atletas_ids = None, []
        return
    g.usuario = achar_usuario_por_id(db(), session["usuario_id"]) if "usuario_id" in session else None
    # conta = uma pessoa = um perfil: a lista tem 0 ou 1 número (mantida como lista para as regras de permissão)
    g.meus_atletas_ids = [g.usuario.atleta_id] if g.usuario and g.usuario.atleta_id else []


def conferir_csrf():
    """Todo formulário POST precisa trazer o código secreto da sessão.
    Isso impede que outro site faça a pessoa pedir kimono sem querer (CSRF)."""
    if request.method == "POST":
        if not csrf_valido(request.form.get("csrf", ""), session.get("csrf", "")):
            abort(400)


def _doacoes_pendentes_n():
    usuario = getattr(g, "usuario", None)
    return contar_doacoes_pendentes(db()) if usuario is not None and usuario.eh_admin else 0


def dados_para_as_paginas():
    """Deixa estas coisas disponíveis em TODOS os templates."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return {"usuario": getattr(g, "usuario", None),
            "meus_atletas_ids": getattr(g, "meus_atletas_ids", []),
            "doacoes_pendentes_n": _doacoes_pendentes_n(),      # número no link "Doações" (só o admin vê)
            "csrf_token": session["csrf"],
            "mostrar_telefone": formatar_telefone}   # deixa 11912345678 bonito: (11) 91234-5678


def primeiro_nome(nome):
    """'Ana Paula Souza' -> 'Ana'. Páginas públicas mostram só o primeiro nome das crianças."""
    partes = (nome or "").split()
    return partes[0] if partes else ""


def login_obrigatorio(funcao):
    """Etiqueta @login_obrigatorio: se não estiver logado, vai para /login e,
    depois de entrar, volta para a página que tentava abrir."""
    @wraps(funcao)
    def protegida(*args, **kwargs):
        if g.usuario is None:
            flash("Entre na sua conta para continuar.", "erro")
            return redirect(endereco_de_login(request.path))
        return funcao(*args, **kwargs)
    return protegida


def admin_obrigatorio(funcao):
    """Etiqueta @admin_obrigatorio: visitante vai para o login; quem entrou mas não é admin recebe 403."""
    @wraps(funcao)
    def protegida(*args, **kwargs):
        if g.usuario is None:
            flash("Entre na sua conta para continuar.", "erro")
            return redirect(endereco_de_login(request.path))
        if not g.usuario.eh_admin:
            abort(403)
        return funcao(*args, **kwargs)
    return protegida


def registrar(app):
    """Ordem dos 'antes de cada requisição': primeiro o usuário, depois o CSRF."""
    app.before_request(carregar_usuario)
    app.before_request(conferir_csrf)
    app.context_processor(dados_para_as_paginas)
    app.template_filter("primeiro_nome")(primeiro_nome)


def pode_ver_kimono(kimono):
    """Doação ainda não aprovada: só o administrador e quem doou (responsável da criança doadora) a veem."""
    if not getattr(kimono, "em_analise", False):
        return True
    usuario = getattr(g, "usuario", None)
    return usuario is not None and (usuario.eh_admin or kimono.doador in g.meus_atletas_ids)
