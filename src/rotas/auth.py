"""Páginas de entrar e sair da conta."""
from flask import flash, g, redirect, render_template, request, session

from src.dados import banco
from src.dados.conexao import db
from src.web.seguranca import caminho_seguro, carimbo, endereco_de_login
from src.web.formulario import validar_conta
from src.dados.usuarios import autenticar, criar_usuario, EmailJaCadastrado


def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        chave_email, chave_ip = carimbo("e", email), carimbo("i", request.remote_addr)
        proximo = caminho_seguro(request.form.get("proximo"))

        # Antes de olhar a senha: anota a tentativa e vê se ainda pode tentar (banco decide)
        if not banco.registrar_tentativa_login(db(), chave_email, chave_ip):
            flash("Muitas tentativas de login. Aguarde alguns minutos e tente de novo.", "erro")
            return render_template("publico/login.html", proximo=proximo), 429

        pessoa = autenticar(db(), email, request.form.get("senha"))
        if pessoa is None:
            # mesma frase para e-mail errado e senha errada: não ensina nada a um invasor
            flash("E-mail ou senha incorretos.", "erro")
            return redirect(endereco_de_login(proximo))
        banco.limpar_tentativas_login(db(), chave_email)   # entrou: zera a contagem deste e-mail
        session.clear()                            # crachá novo a cada login
        session["usuario_id"] = pessoa.id
        flash(f"Bem-vindo(a), {pessoa.nome}!", "ok")
        return redirect(proximo)
    return render_template("publico/login.html", proximo=caminho_seguro(request.args.get("proximo")))


def cadastro():
    """Qualquer visitante cria a própria conta de responsável (nunca de administrador)."""
    if g.usuario is not None:
        return redirect("/kimonos")                      # quem já entrou não precisa de conta nova
    if request.method == "POST":
        if not banco.registrar_tentativa_cadastro(db(), carimbo("c", request.remote_addr)):
            flash("Muitas contas criadas deste lugar em pouco tempo. Aguarde alguns minutos e tente de novo.", "erro")
            return render_template("publico/cadastro.html", erros={}, valores={}), 429

        dados, erros = validar_conta(request.form, confirmar=True, com_idade=True)
        if not erros:
            try:
                novo = criar_usuario(db(), dados["nome"], dados["email"], dados["senha"], idade=dados["idade"])
            except EmailJaCadastrado:                    # o banco decide, mesmo com dois cadastros ao mesmo tempo
                erros["email"] = "Esse e-mail já tem conta. Entre ou use outro e-mail."
            else:
                session.clear()                          # crachá novo, já logada
                session["usuario_id"] = novo
                flash(f"Conta criada! Bem-vindo(a), {dados['nome']}!", "ok")
                return redirect("/kimonos")
        return render_template("publico/cadastro.html", erros=erros, valores=request.form), 400
    return render_template("publico/cadastro.html", erros={}, valores={})


def sair():
    session.clear()
    flash("Você saiu da sua conta.", "ok")
    return redirect("/")


def registrar(app):
    # endpoint = nome da função: continua igual ao de antes da refatoração
    app.add_url_rule("/login", "login", login, methods=["GET", "POST"])
    app.add_url_rule("/cadastro", "cadastro", cadastro, methods=["GET", "POST"])
    app.add_url_rule("/sair", "sair", sair, methods=["POST"])
