"""Painel do administrador: usuários, crianças, kimonos e repasses. Todas as rotas exigem conta admin."""
from flask import abort, current_app, flash, redirect, render_template, request

from src.dados import administracao, banco, usuarios
from src.dados.conexao import db
from src.web.formulario import (validar_conta, validar_edicao_kimono,
                            formatar_telefone, TAMANHOS, CORES)
from src.web.fotos import apagar_foto
from src.web.sessao import admin_obrigatorio


def _inteiro(texto):
    """'12' -> 12; qualquer outra coisa -> None (o formulário manda texto)."""
    return int(texto) if (texto or "").isdigit() else None


# ---------- Usuários ----------
@admin_obrigatorio
def usuarios_lista():
    return render_template("admin/admin_usuarios.html", contas=usuarios.listar_usuarios(db()),
            sem_dono=administracao.atletas_sem_dono(db()))


@admin_obrigatorio
def usuario_novo():
    erros, valores = {}, {}
    if request.method == "POST":
        dados, erros = validar_conta(request.form, confirmar=False, com_idade=True)
        valores = request.form
        if not erros:
            try:
                usuarios.criar_usuario(db(), dados["nome"], dados["email"], dados["senha"], idade=dados["idade"])
            except usuarios.EmailJaCadastrado:
                erros["email"] = "Esse e-mail já tem conta."
            else:
                flash("Conta criada.", "ok")
                return redirect("/admin/usuarios")
        return render_template("admin/admin_usuario_novo.html", erros=erros, valores=valores), 400
    return render_template("admin/admin_usuario_novo.html", erros=erros, valores=valores)


@admin_obrigatorio
def usuario_editar(usuario_id):
    conta = usuarios.achar_usuario_por_id(db(), usuario_id)
    if conta is None:
        abort(404)
    erros, valores = {}, {"nome": conta.nome, "email": conta.email,
            "idade": conta.idade or "", "altura": conta.altura_cm or ""}
    if request.method == "POST":
        dados, erros = validar_conta(request.form, senha_obrigatoria=False, com_idade=True, com_altura=True)
        valores = request.form
        if not erros:
            try:
                usuarios.atualizar_usuario(db(), usuario_id, dados["nome"], dados["email"], dados["senha"] or None,
                        perfil=(dados["idade"], dados["altura"]))
            except usuarios.EmailJaCadastrado:
                erros["email"] = "Esse e-mail já tem conta."
            except ValueError as erro:
                flash(str(erro), "erro")
                return redirect(f"/admin/usuarios/{usuario_id}")
            else:
                flash("Dados do usuário salvos.", "ok")
                return redirect(f"/admin/usuarios/{usuario_id}")
        return render_template("admin/admin_usuario.html", conta=conta, erros=erros, valores=valores), 400
    return render_template("admin/admin_usuario.html", conta=conta, erros=erros, valores=valores)


@admin_obrigatorio
def usuario_excluir(usuario_id):
    try:
        usuarios.excluir_usuario(db(), usuario_id)
    except ValueError as erro:
        flash(str(erro), "erro")
        return redirect(f"/admin/usuarios/{usuario_id}")
    flash("Conta apagada.", "ok")
    return redirect("/admin/usuarios")


# ---------- Perfis sem dono ----------
@admin_obrigatorio
def atleta_excluir(atleta_id):
    atleta = administracao.achar_atleta(db(), atleta_id)
    if atleta is None:
        abort(404)
    try:
        administracao.excluir_atleta(db(), atleta_id)
    except ValueError as erro:
        flash(str(erro), "erro")
    else:
        flash("Perfil apagado.", "ok")
    return redirect("/admin/usuarios")


# ---------- Kimonos ----------
@admin_obrigatorio
def kimono_editar(kimono_id):
    kimono = banco.achar_kimono(db(), kimono_id)
    if kimono is None:
        abort(404)
    erros = {}
    valores = {"tamanho": kimono.tamanho, "cor": kimono.cor, "tempo_de_uso": kimono.tempo_de_uso,
            "telefone": formatar_telefone(kimono.telefone), "estado_de_conservacao": kimono.estado_de_conservacao}
    if request.method == "POST":
        dados, erros = validar_edicao_kimono(request.form)
        valores = request.form
        if not erros:
            try:
                administracao.editar_kimono(db(), kimono_id, dados)
            except ValueError as erro:
                flash(str(erro), "erro")
                return redirect("/kimonos")
            flash("Kimono salvo.", "ok")
            return redirect("/kimonos")
        return render_template("admin/admin_kimono.html", kimono=kimono, erros=erros, valores=valores,
                tamanhos=TAMANHOS, cores=CORES), 400
    return render_template("admin/admin_kimono.html", kimono=kimono, erros=erros, valores=valores,
            tamanhos=TAMANHOS, cores=CORES)


@admin_obrigatorio
def kimono_excluir(kimono_id):
    try:
        foto = administracao.excluir_kimono(db(), kimono_id)
    except ValueError as erro:
        flash(str(erro), "erro")
        return redirect("/kimonos")
    if foto:
        apagar_foto(foto, current_app.config["UPLOAD_DIR"])      # o arquivo só sai depois que o banco confirmou
    flash("Kimono apagado (e o repasse ligado a ele, se havia).", "ok")
    return redirect("/kimonos")


# ---------- Repasses ----------
@admin_obrigatorio
def repasse_editar(repasse_id):
    ficha = banco.achar_repasse(db(), repasse_id)
    if ficha is None:
        abort(404)
    kimono = banco.achar_kimono(db(), ficha.kimono_id)
    atletas = administracao.todos_os_atletas(db())
    if request.method == "POST":
        doador, destinatario = _inteiro(request.form.get("doador_id")), _inteiro(request.form.get("destinatario_id"))
        if doador is None or destinatario is None:
            flash("Escolha o remetente e o destinatário.", "erro")
            return redirect(f"/admin/repasses/{repasse_id}")
        try:
            resultado = administracao.editar_repasse(db(), repasse_id, doador, destinatario,
                    request.form.get("situacao", ""))
        except ValueError as erro:
            flash(str(erro), "erro")
            return redirect(f"/admin/repasses/{repasse_id}")
        flash("Repasse excluído e kimono disponível de novo." if resultado == "liberado" else "Repasse salvo.", "ok")
        return redirect("/repasses")
    return render_template("admin/admin_repasse.html", ficha=ficha, kimono=kimono, atletas=atletas)


@admin_obrigatorio
def repasse_liberar(repasse_id):
    try:
        administracao.liberar_repasse(db(), repasse_id)
    except ValueError as erro:
        flash(str(erro), "erro")
    else:
        flash("Repasse excluído e kimono disponível de novo.", "ok")
    return redirect("/repasses")


# ---------- Doações aguardando aprovação ----------
@admin_obrigatorio
def doacoes_lista():
    return render_template("admin/admin_doacoes.html", doacoes=administracao.doacoes_pendentes(db()))


@admin_obrigatorio
def doacao_aprovar(kimono_id):
    try:
        administracao.aprovar_doacao(db(), kimono_id)
    except ValueError as erro:
        flash(str(erro), "erro")
    else:
        flash("Doação aprovada: o kimono já aparece na lista.", "ok")
    return redirect("/admin/doacoes")


@admin_obrigatorio
def doacao_rejeitar(kimono_id):
    try:
        foto = administracao.rejeitar_doacao(db(), kimono_id)
    except ValueError as erro:
        flash(str(erro), "erro")
    else:
        apagar_foto(foto, current_app.config["UPLOAD_DIR"])       # o arquivo só sai depois que o banco confirmou
        flash("Doação rejeitada: o kimono e a foto foram apagados.", "ok")
    return redirect("/admin/doacoes")


def registrar(app):
    regras = [
        ("/admin/usuarios", "usuarios_lista", usuarios_lista, ["GET"]),
        ("/admin/usuarios/novo", "usuario_novo", usuario_novo, ["GET", "POST"]),
        ("/admin/usuarios/<int:usuario_id>", "usuario_editar", usuario_editar, ["GET", "POST"]),
        ("/admin/usuarios/<int:usuario_id>/excluir", "usuario_excluir", usuario_excluir, ["POST"]),
        ("/admin/criancas/<int:atleta_id>/excluir", "atleta_excluir", atleta_excluir, ["POST"]),
        ("/admin/kimonos/<int:kimono_id>", "kimono_editar", kimono_editar, ["GET", "POST"]),
        ("/admin/kimonos/<int:kimono_id>/excluir", "kimono_excluir", kimono_excluir, ["POST"]),
        ("/admin/repasses/<int:repasse_id>", "repasse_editar", repasse_editar, ["GET", "POST"]),
        ("/admin/repasses/<int:repasse_id>/liberar", "repasse_liberar", repasse_liberar, ["POST"]),
        ("/admin/doacoes", "doacoes_lista", doacoes_lista, ["GET"]),
        ("/admin/doacoes/<int:kimono_id>/aprovar", "doacao_aprovar", doacao_aprovar, ["POST"]),
        ("/admin/doacoes/<int:kimono_id>/rejeitar", "doacao_rejeitar", doacao_rejeitar, ["POST"]),
    ]
    for caminho, endpoint, funcao, metodos in regras:
        app.add_url_rule(caminho, endpoint, funcao, methods=metodos)
