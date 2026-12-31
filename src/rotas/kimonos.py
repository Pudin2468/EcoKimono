"""Páginas iniciais, lista de kimonos e cadastro de doação."""
import secrets

from flask import abort, current_app, flash, g, redirect, render_template, request

from src.dados import banco
from src.regras import tamanhos
from src.dados.conexao import db
from src.web.formulario import validar_kimono, TAMANHOS, CORES
from src.web.fotos import abrir_foto, gravar_foto, apagar_foto
from src.web.seguranca import token_valido
from src.web.sessao import login_obrigatorio, pode_ver_kimono


def inicio():
    """Página inicial: além do texto, mostra os kimonos disponíveis mais recentes e a tabela de tamanhos."""
    livres = [k for k in banco.listar_kimonos(db()) if k.status.value == "DISPONIVEL" and not k.em_analise]
    destaques = [k for k in reversed(livres) if k.foto][:4]      # os mais novos que têm foto
    disponiveis = {}
    for k in livres:
        disponiveis[k.tamanho] = disponiveis.get(k.tamanho, 0) + 1
    return render_template("publico/inicio.html", destaques=destaques, total_livres=len(livres),
            tabela=tamanhos.linhas(), disponiveis=disponiveis)


def lista_kimonos():
    kimonos = [k for k in banco.listar_kimonos(db()) if pode_ver_kimono(k)]   # doação em espera: só dono e admin
    # ?tamanho=M2 (vem do guia de tamanhos): mostra só esse tamanho. Valor estranho é ignorado.
    tamanho = request.args.get("tamanho", "")
    if tamanho not in TAMANHOS:
        tamanho = ""
    if tamanho:
        kimonos = [k for k in kimonos if k.tamanho == tamanho]
    return render_template("publico/lista.html", kimonos=kimonos, atletas=banco.mapa_atletas(db()), tamanho=tamanho)


def guia_tamanhos():
    """Tabela de tamanhos + calculadora (a conta é feita no navegador, pelo app.js)."""
    disponiveis = {}
    for k in banco.listar_kimonos(db()):
        if k.status.value == "DISPONIVEL" and not k.em_analise:
            disponiveis[k.tamanho] = disponiveis.get(k.tamanho, 0) + 1
    return render_template("publico/guia.html", tabela=tamanhos.linhas(), disponiveis=disponiveis)


@login_obrigatorio
def novo_kimono():
    """Cadastro de um kimono para doação (só usuário logado, em nome do próprio perfil)."""
    if g.usuario.eh_admin:
        flash("Contas de administrador não doam kimonos. Use uma conta de usuário.", "erro")
        return redirect("/kimonos")
    if g.usuario.atleta_id is None:                      # conta sem perfil (idade): completa primeiro
        flash("Antes de doar, informe a sua idade em Minha conta.", "erro")
        return redirect("/conta")
    valores, erros = {}, {}
    token = secrets.token_hex(16)        # "senha de uso único" deste formulário (impede envio duplicado)

    if request.method == "POST":
        token = request.form.get("token_envio", "")
        if not token_valido(token):
            abort(400)                   # formulário sem token válido: não veio da nossa página

        dados, erros = validar_kimono(request.form, com_crianca=False)   # confere os campos de texto
        valores = request.form                            # devolve o que a pessoa já digitou
        imagem = None
        try:
            imagem = abrir_foto(request.files.get("foto"))   # confere a foto de verdade
        except ValueError as erro:
            erros["foto"] = str(erro)

        if not erros:
            pasta = current_app.config["UPLOAD_DIR"]
            foto = gravar_foto(imagem, pasta)
            try:
                banco.cadastrar_kimono(db(), g.usuario.id, dados, foto, token)
            except banco.EnvioRepetido:
                apagar_foto(foto, pasta)                  # o envio igual já tinha vencido: foto não serve
                flash("Esse kimono já foi cadastrado.", "ok")
                return redirect("/kimonos")
            except banco.SemPerfil as erro:                   # perfil sumiu no meio do envio
                apagar_foto(foto, pasta)
                flash(str(erro), "erro")
                return redirect("/conta")
            except ValueError as erro:                        # conta apagada no meio do envio
                apagar_foto(foto, pasta)
                flash(str(erro), "erro")
                return redirect("/login")
            except Exception:
                apagar_foto(foto, pasta)
                raise
            flash("Doação enviada! Aguardando aprovação de doação: o kimono aparece na lista quando o administrador liberar.", "ok")
            return redirect("/kimonos")

        return render_template("publico/nova.html", erros=erros, valores=valores, token_envio=token,
                tamanhos=TAMANHOS, cores=CORES), 400

    return render_template("publico/nova.html", erros=erros, valores=valores, token_envio=token,
            tamanhos=TAMANHOS, cores=CORES)


def registrar(app):
    app.add_url_rule("/", "inicio", inicio)
    app.add_url_rule("/kimonos", "lista_kimonos", lista_kimonos)
    app.add_url_rule("/guia-de-tamanhos", "guia_tamanhos", guia_tamanhos)
    app.add_url_rule("/kimonos/novo", "novo_kimono", novo_kimono, methods=["GET", "POST"])
