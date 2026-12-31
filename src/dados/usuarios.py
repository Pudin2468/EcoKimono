"""Contas de usuário (quem faz login no EcoKimono), guardadas no banco.

Regra de ouro: a senha NUNCA é guardada como texto. Guardamos só o "hash":
uma versão embaralhada que não dá para desfazer. No login, embaralhamos a
senha digitada e comparamos os dois embaralhados.

Papéis: RESPONSAVEL (pede, doa, confirma) e ADMIN (também administra o site).
Este arquivo não importa o models.py (evita o import circular).
"""
import sqlite3
import time
from dataclasses import dataclass

from werkzeug.security import generate_password_hash, check_password_hash

from src.dados.banco import transacao, chave_nome

RESPONSAVEL = "RESPONSAVEL"
ADMIN = "ADMIN"


class EmailJaCadastrado(Exception):
    """Já existe uma conta com esse e-mail."""


@dataclass
class Usuario:
    """Uma conta = UMA pessoa (adulto ou criança). O perfil (idade, altura) mora na tabela atleta."""
    id: int
    nome: str
    email: str
    senha_hash: str                                   # senha embaralhada, nunca o texto
    papel: str = RESPONSAVEL
    atleta_id: int = None                             # número do perfil (None: ainda sem perfil, ex.: conta antiga)
    idade: int = None
    altura_cm: int = None                             # opcional e privada

    @property
    def eh_admin(self):
        return self.papel == ADMIN


# Hash de mentira, usado quando o e-mail não existe: assim o tempo de resposta é
# o mesmo e ninguém descobre quais e-mails estão cadastrados.
_HASH_FALSO = generate_password_hash("senha-que-ninguem-tem")


# Conta + perfil numa leitura só. O nome mostrado é o do perfil (se houver), para conta e perfil nunca divergirem na tela.
SELECT_USUARIO = ("SELECT u.id, COALESCE(a.nome, u.nome) AS nome, u.email, u.senha_hash, u.papel, "
        "a.id AS atleta_id, a.idade, h.altura_cm "
        "FROM usuario u LEFT JOIN atleta a ON a.responsavel_id = u.id "
        "LEFT JOIN atleta_altura h ON h.atleta_id = a.id")


def _de_linha(linha):
    return Usuario(linha["id"], linha["nome"], linha["email"], linha["senha_hash"], linha["papel"],
            linha["atleta_id"], linha["idade"], linha["altura_cm"])


def normalizar_email(email):
    return (email or "").strip().lower()              # ignora espaços e maiúsculas


def achar_usuario_por_id(conn, usuario_id):
    """Devolve o usuário com esse número, ou None."""
    if not isinstance(usuario_id, int):
        return None
    linha = conn.execute(SELECT_USUARIO + " WHERE u.id = ?", (usuario_id,)).fetchone()
    return _de_linha(linha) if linha else None


def achar_por_email(conn, email):
    linha = conn.execute(SELECT_USUARIO + " WHERE u.email = ?", (normalizar_email(email),)).fetchone()
    return _de_linha(linha) if linha else None


def autenticar(conn, email, senha):
    """Confere e-mail e senha. Devolve o usuário se estiver certo, senão None."""
    achado = achar_por_email(conn, email)
    if achado is None:
        check_password_hash(_HASH_FALSO, senha or "")  # gasta o mesmo tempo
        return None
    if check_password_hash(achado.senha_hash, senha or ""):
        return achado
    return None


def _gravar_perfil(conn, usuario_id, nome, idade, altura_cm):
    """Cria ou atualiza o perfil da conta (nome, idade, altura). Precisa estar dentro de uma transação."""
    chave = chave_nome(nome)
    existe = conn.execute("SELECT id FROM atleta WHERE responsavel_id = ?", (usuario_id,)).fetchone()
    if existe is None:
        numero = conn.execute("INSERT INTO atleta (nome, nome_chave, idade, responsavel_id) VALUES (?, ?, ?, ?)",
                (nome, chave, idade, usuario_id)).lastrowid
    else:
        numero = existe["id"]
        conn.execute("UPDATE atleta SET nome = ?, nome_chave = ?, idade = ? WHERE id = ?", (nome, chave, idade, numero))
    if altura_cm is None:
        conn.execute("DELETE FROM atleta_altura WHERE atleta_id = ?", (numero,))
    else:
        conn.execute("INSERT INTO atleta_altura (atleta_id, altura_cm) VALUES (?, ?) "
                "ON CONFLICT(atleta_id) DO UPDATE SET altura_cm = excluded.altura_cm", (numero, altura_cm))


def criar_usuario(conn, nome, email, senha, papel=RESPONSAVEL, agora=None, idade=None):
    """Cria a conta (e o perfil, se vier a idade) e devolve o número da conta.
    Levanta EmailJaCadastrado se o e-mail já existe. Conta e perfil nascem juntos ou nenhum dos dois."""
    agora = int(time.time()) if agora is None else agora
    try:
        with transacao(conn):
            cursor = conn.execute(
                "INSERT INTO usuario (nome, email, senha_hash, papel, criado_em) VALUES (?, ?, ?, ?, ?)",
                (nome, normalizar_email(email), generate_password_hash(senha), papel, agora))
            if idade is not None:
                _gravar_perfil(conn, cursor.lastrowid, nome, idade, None)
    except sqlite3.IntegrityError:                     # UNIQUE(email): o banco decide, mesmo com 2 cadastros juntos
        raise EmailJaCadastrado()
    return cursor.lastrowid


def atualizar_usuario(conn, usuario_id, nome, email, nova_senha=None, perfil=None):
    """Muda nome, e-mail e (se vier) a senha de um RESPONSAVEL. Levanta ValueError se não puder.
    perfil=(idade, altura_cm): grava também o perfil (e cria, se a conta ainda não tinha)."""
    try:
        with transacao(conn):
            conta = conn.execute("SELECT papel FROM usuario WHERE id = ?", (usuario_id,)).fetchone()
            if conta is None:
                raise ValueError("Usuário não encontrado.")
            if conta["papel"] == ADMIN:
                raise ValueError("A conta de administrador é definida pelas variáveis do servidor.")
            conn.execute("UPDATE usuario SET nome = ?, email = ? WHERE id = ?",
                    (nome, normalizar_email(email), usuario_id))
            if nova_senha:
                conn.execute("UPDATE usuario SET senha_hash = ? WHERE id = ?",
                        (generate_password_hash(nova_senha), usuario_id))
            if perfil is not None:
                _gravar_perfil(conn, usuario_id, nome, *perfil)
            else:                                     # sem perfil novo, o nome do perfil existente acompanha o da conta
                conn.execute("UPDATE atleta SET nome = ?, nome_chave = ? WHERE responsavel_id = ?",
                        (nome, chave_nome(nome), usuario_id))
    except sqlite3.IntegrityError:
        raise EmailJaCadastrado()


def excluir_usuario(conn, usuario_id):
    """Apaga a conta de um RESPONSAVEL e o perfil dela, se nenhum kimono nem repasse citar esse perfil.
    Levanta ValueError se não puder. (Kimonos e repasses nunca somem por tabela: o admin apaga um a um.)"""
    with transacao(conn):
        conta = conn.execute("SELECT papel FROM usuario WHERE id = ?", (usuario_id,)).fetchone()
        if conta is None:
            raise ValueError("Usuário não encontrado.")
        if conta["papel"] == ADMIN:
            raise ValueError("Contas de administrador não podem ser excluídas aqui.")
        perfil = conn.execute("SELECT id FROM atleta WHERE responsavel_id = ?", (usuario_id,)).fetchone()
        if perfil is not None:
            kimonos = conn.execute("SELECT COUNT(*) FROM kimono WHERE doador = ?", (perfil["id"],)).fetchone()[0]
            repasses = conn.execute("SELECT COUNT(*) FROM repasse WHERE doador_id = ? OR destinatario_id = ?",
                                    (perfil["id"], perfil["id"])).fetchone()[0]
            if kimonos or repasses:
                raise ValueError(f"Essa pessoa ainda aparece em {kimonos} kimono(s) e {repasses} repasse(s). "
                        "Apague os kimonos e libere os repasses antes.")
            conn.execute("DELETE FROM atleta WHERE id = ?", (perfil["id"],))      # a altura sai junto (CASCADE)
        conn.execute("DELETE FROM usuario WHERE id = ?", (usuario_id,))


def listar_usuarios(conn):
    """Todas as contas (com idade e altura do perfil), administradores primeiro."""
    return [_de_linha(l) for l in conn.execute(
        SELECT_USUARIO + " ORDER BY u.papel DESC, nome COLLATE NOCASE, u.id")]


def garantir_admin(conn, email, senha):
    """A conta admin vem das variáveis do servidor: cria se faltar e mantém a senha igual à da variável.
    Roda a cada partida do site; se nada mudou, não escreve nada."""
    email = normalizar_email(email)
    with transacao(conn):
        linha = conn.execute("SELECT * FROM usuario WHERE email = ?", (email,)).fetchone()
        if linha is None:
            conn.execute("INSERT INTO usuario (nome, email, senha_hash, papel, criado_em) VALUES (?, ?, ?, ?, ?)",
                    ("Administrador", email, generate_password_hash(senha), ADMIN, int(time.time())))
        elif linha["papel"] != ADMIN or not check_password_hash(linha["senha_hash"], senha):
            conn.execute("UPDATE usuario SET papel = ?, senha_hash = ? WHERE id = ?",
                    (ADMIN, generate_password_hash(senha), linha["id"]))
