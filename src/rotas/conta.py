"""Minha conta: cada pessoa edita os próprios dados (nome, idade, altura, e-mail e senha)."""
from flask import flash, g, redirect, render_template, request

from src.dados import banco
from src.dados.conexao import db
from src.web.formulario import validar_conta
from src.web.seguranca import carimbo
from src.web.sessao import login_obrigatorio
from src.dados.usuarios import atualizar_usuario, autenticar, EmailJaCadastrado


def _pagina(erros=None, valores=None, status=200):
    return render_template("publico/conta.html", erros=erros or {}, valores=valores or {}), status


@login_obrigatorio
def conta():
    """A conta é UMA pessoa. Trocar e-mail ou senha exige a senha atual."""
    if request.method == "GET":
        return _pagina(valores={"nome": g.usuario.nome, "email": g.usuario.email,
                                "idade": g.usuario.idade or "", "altura": g.usuario.altura_cm or ""})
    if g.usuario.eh_admin:
        flash("A conta de administrador é definida pelas variáveis do servidor.", "erro")
        return redirect("/conta")

    dados, erros = validar_conta(request.form, senha_obrigatoria=False, confirmar=True, com_idade=True, com_altura=True)
    muda_acesso = dados["email"] != g.usuario.email or bool(dados["senha"])
    if not erros and muda_acesso:
        # Mexer no acesso (e-mail ou senha) pede a senha atual, para quem achar o celular aberto não sequestrar a conta.
        # Conta como tentativa de login (mesmo limite), pois é um jeito de "adivinhar a senha".
        if not banco.registrar_tentativa_login(db(), carimbo("e", g.usuario.email), carimbo("i", request.remote_addr)):
            flash("Muitas tentativas. Aguarde alguns minutos e tente de novo.", "erro")
            return _pagina(valores=request.form, status=429)
        if autenticar(db(), g.usuario.email, request.form.get("senha_atual")) is None:
            erros["senha_atual"] = "Senha atual incorreta."
        else:
            banco.limpar_tentativas_login(db(), carimbo("e", g.usuario.email))
    if not erros:
        try:
            atualizar_usuario(db(), g.usuario.id, dados["nome"], dados["email"], dados["senha"] or None,
                    perfil=(dados["idade"], dados["altura"]))
        except EmailJaCadastrado:
            erros["email"] = "Esse e-mail já tem conta."
        except ValueError as erro:
            flash(str(erro), "erro")
            return redirect("/conta")
        else:
            flash("Seus dados foram salvos.", "ok")
            return redirect("/conta")
    return _pagina(erros=erros, valores=request.form, status=400)


def registrar(app):
    app.add_url_rule("/conta", "conta", conta, methods=["GET", "POST"])
