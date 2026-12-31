"""Lista de repasses, pedido de um kimono e confirmação de entrega."""
from flask import abort, current_app, flash, g, redirect, render_template, request

from src.dados import banco
from src.dados.conexao import db
from src.web.formulario import validar_pedido
from src.regras.localizacao import conferir_presenca
from src.regras.permissoes import pode_concluir
from src.web.sessao import login_obrigatorio


def lista_repasse():
    kimono_por_id = {k.id: k for k in banco.listar_kimonos(db())}   # estante com etiquetas
    return render_template("publico/repasses.html", kimonos=kimono_por_id, atletas=banco.mapa_atletas(db()),
            repasses=banco.listar_repasses(db()), contatos=banco.contatos_dos_pedidos(db()))


@login_obrigatorio
def repassar(kimono_id):
    """Pedir um kimono: a própria pessoa (perfil da conta) confirma o telefone de contato."""
    if g.usuario.eh_admin:
        flash("Contas de administrador não pedem kimonos. Use uma conta de usuário.", "erro")
        return redirect("/kimonos")
    if g.usuario.atleta_id is None:                      # conta sem perfil (idade): completa primeiro
        flash("Antes de pedir um kimono, informe a sua idade em Minha conta.", "erro")
        return redirect("/conta")
    kimono_achado = banco.achar_kimono(db(), kimono_id)
    if kimono_achado is not None and kimono_achado.em_analise:     # doação ainda não aprovada: ninguém pede
        kimono_achado = None
    erros, valores = {}, {}

    if request.method == "POST":
        if kimono_achado is None:
            flash("Esse kimono não existe.", "erro")
            return redirect("/kimonos")

        dados, erros = validar_pedido(request.form)
        valores = request.form
        if not erros:
            try:
                banco.pedir_kimono(db(), kimono_id, g.usuario.id, dados)   # o banco decide quem chegou primeiro
            except banco.SemPerfil as erro:
                flash(str(erro), "erro")
                return redirect("/conta")
            except ValueError as erro:                             # regras do models.py ou "já reservado"
                flash(str(erro), "erro")
                return redirect(f"/kimonos/{kimono_id}/repassar")
            flash("Pedido feito! O kimono está reservado.", "ok")
            return redirect("/repasses")
        return render_template("publico/repassar.html", kimono=kimono_achado, erros=erros, valores=valores), 400

    if kimono_achado is None:
        abort(404)                     # abrir a página de um kimono que não existe: "não encontrado"
    return render_template("publico/repassar.html", kimono=kimono_achado, erros=erros, valores=valores)


@login_obrigatorio
def concluir(repasse_id):
    ficha = banco.achar_repasse(db(), repasse_id)
    if ficha is None:
        flash("Repasse não encontrado.", "erro")
        return redirect("/repasses")

    # O administrador confirma quando for preciso (corrigir um caso), sem exigir localização.
    # Quem reservou o kimono confirma, mas só de dentro da instituição. Os demais levam 403.
    if not g.usuario.eh_admin and not pode_concluir(ficha, g.meus_atletas_ids):
        abort(403)

    try:
        if not g.usuario.eh_admin:
            conferir_presenca(request.form, current_app.config["INSTITUICAO"])   # só vale dentro da instituição
        banco.concluir(db(), repasse_id)
    except ValueError as erro:
        flash(str(erro), "erro")
    else:
        flash("Entrega confirmada! Obrigado por repassar.", "ok")
    return redirect("/repasses")


def registrar(app):
    app.add_url_rule("/repasses", "lista_repasse", lista_repasse)
    app.add_url_rule("/kimonos/<int:kimono_id>/repassar", "repassar", repassar, methods=["GET", "POST"])
    app.add_url_rule("/repasses/<int:repasse_id>/concluir", "concluir", concluir, methods=["POST"])   # só POST: entregar muda o estado
