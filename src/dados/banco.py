"""Acesso ao banco SQLite do EcoKimono.

Ideia central: quando duas pessoas clicam ao mesmo tempo, quem decide é o BANCO,
não o Python. O banco faz uma coisa de cada vez e recusa o que repete.
    - número novo?  o banco dá (AUTOINCREMENT)
    - kimono livre? UPDATE ... WHERE status = 'DISPONIVEL' (só um consegue)
    - já existe?    UNIQUE barra o segundo

As regras de negócio (estado do kimono, "não pode doar para si mesmo") continuam
no models.py. Aqui só buscamos e gravamos.
"""
import glob
import os
import sqlite3
import time
from contextlib import contextmanager

from src.regras.models import (kimono as Kimono, atleta as Atleta, repasse as Repasse, statusitem,
                        criar_repasse as regra_criar, concluir_repasse as regra_concluir)

CAMINHO_SCHEMA = os.path.join(os.path.dirname(__file__), "schema.sql")
PASTA_MIGRACOES = os.path.join(os.path.dirname(__file__), "migracoes")
MSG_JA_RESERVADO = "Esse kimono acabou de ser reservado por outra pessoa."
MSG_JA_ENTREGUE = "Essa entrega já foi confirmada."
MSG_EM_ANALISE = "Essa doação ainda está aguardando a aprovação do administrador."


class EnvioRepetido(Exception):
    """O mesmo formulário de doação foi enviado duas vezes."""


# ---------- Conexão e transações ----------
def conectar(caminho):
    """Abre uma conexão. Cada requisição usa a sua (uma conexão não é compartilhada)."""
    conn = sqlite3.connect(caminho, timeout=10, isolation_level=None)  # timeout: espera a vez em vez de falhar
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")      # o SQLite só confere as chaves se pedirmos
    return conn


@contextmanager
def transacao(conn):
    """Tudo dentro do 'with' vale junto ou não vale nada.
    BEGIN IMMEDIATE pede a vez de escrever logo no começo: os outros esperam na fila."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def chave_nome(nome):
    """'  Ana   Paula ' e 'ana paula' são a mesma criança."""
    return " ".join(nome.split()).casefold()


def iniciar(caminho):
    """Cria as tabelas e aplica as migrações (se faltarem). Pode rodar quantas vezes quiser.
    O banco começa VAZIO: sem kimonos nem crianças de exemplo."""
    conn = conectar(caminho)
    try:
        conn.execute("PRAGMA journal_mode = WAL")  # leitores não travam quem escreve
        with open(CAMINHO_SCHEMA, encoding="utf-8") as arquivo:
            conn.executescript(arquivo.read())
        for caminho_sql in sorted(glob.glob(os.path.join(PASTA_MIGRACOES, "*.sql"))):   # 002, 003...
            with open(caminho_sql, encoding="utf-8") as arquivo:
                conn.executescript(arquivo.read())
    finally:
        conn.close()


# ---------- Leitura: linhas do banco viram os objetos do models.py ----------
# Todo kimono é lido junto com "está aguardando aprovação?". A lista pública esconde esses kimonos
# (quem filtra é a rota); aqui só marcamos k.em_analise.
SELECT_KIMONO = ("SELECT k.*, (p.kimono_id IS NOT NULL) AS pendente "
        "FROM kimono k LEFT JOIN doacao_pendente p ON p.kimono_id = k.id")


def _kimono(linha):
    k = Kimono(id=linha["id"], tamanho=linha["tamanho"], cor=linha["cor"],
            estado_de_conservacao=linha["estado_de_conservacao"], doador=linha["doador"],
            status=statusitem(linha["status"]), foto=linha["foto"],
            tempo_de_uso=linha["tempo_de_uso"], telefone=linha["telefone"])
    k.em_analise = bool(linha["pendente"])     # o models.py não muda: o Python aceita o campo extra
    return k


def _repasse(linha):
    return Repasse(linha["id"], linha["kimono_id"], linha["doador_id"], linha["destinatario_id"])


def listar_kimonos(conn):
    return [_kimono(l) for l in conn.execute(SELECT_KIMONO + " ORDER BY k.id")]


def achar_kimono(conn, kimono_id):
    linha = conn.execute(SELECT_KIMONO + " WHERE k.id = ?", (kimono_id,)).fetchone()
    return _kimono(linha) if linha else None


def mapa_atletas(conn):
    """{numero: Atleta}, o mesmo formato do antigo ATLETAS."""
    return {l["id"]: Atleta(l["id"], l["nome"], l["idade"]) for l in conn.execute("SELECT * FROM atleta")}


def ids_atletas_do_responsavel(conn, responsavel_id):
    return [l["id"] for l in conn.execute(
        "SELECT id FROM atleta WHERE responsavel_id = ? ORDER BY id", (responsavel_id,))]


def listar_repasses(conn):
    return [_repasse(l) for l in conn.execute("SELECT * FROM repasse ORDER BY id")]


def achar_repasse(conn, repasse_id):
    linha = conn.execute("SELECT * FROM repasse WHERE id = ?", (repasse_id,)).fetchone()
    return _repasse(linha) if linha else None


# ---------- Escrita ----------
class SemPerfil(ValueError):
    """A conta ainda não tem perfil (idade). A rota manda a pessoa completar em Minha conta."""


def _perfil_da_conta(conn, usuario_id):
    """Número do perfil (atleta) da conta, ou levanta SemPerfil. Conta apagada também cai aqui."""
    if conn.execute("SELECT 1 FROM usuario WHERE id = ?", (usuario_id,)).fetchone() is None:
        raise ValueError("Sua conta não existe mais. Entre de novo.")
    linha = conn.execute("SELECT id FROM atleta WHERE responsavel_id = ?", (usuario_id,)).fetchone()
    if linha is None:
        raise SemPerfil("Antes, informe a sua idade em Minha conta.")
    return linha["id"]


def pedir_kimono(conn, kimono_id, usuario_id, dados):
    """Quem pede (a própria pessoa, pelo perfil da conta) confirma o telefone de contato.
    Reserva o kimono e cria a ficha, tudo numa transação. Devolve o número da ficha ou levanta ValueError.

    Se o kimono já foi levado por outra pessoa, nada fica gravado: o ROLLBACK desfaz.
    Corrida 1: dois pedidos do mesmo kimono. O UPDATE só muda a linha se o status AINDA for DISPONIVEL;
    o primeiro muda e o segundo encontra RESERVADO (0 linhas alteradas)."""
    with transacao(conn):
        destinatario_id = _perfil_da_conta(conn, usuario_id)
        kimono = achar_kimono(conn, kimono_id)
        if kimono is None:
            raise ValueError("Esse kimono não existe.")
        if kimono.em_analise:                        # doação ainda não aprovada: ninguém pode pedir
            raise ValueError(MSG_EM_ANALISE)
        if kimono.status != statusitem.DISPONIVEL:   # já foi reservado/entregue: frase amigável
            raise ValueError(MSG_JA_RESERVADO)
        # regras do models.py (atleta existe, não doa para si mesmo, status permitido).
        # Só mexem neste objeto em memória; quem decide de verdade é o UPDATE abaixo.
        regra_criar(0, kimono, destinatario_id, mapa_atletas(conn))
        alteradas = conn.execute(
            "UPDATE kimono SET status = 'RESERVADO' WHERE id = ? AND status = 'DISPONIVEL'",
            (kimono_id,)).rowcount
        if alteradas != 1:
            raise ValueError(MSG_JA_RESERVADO)
        try:
            cursor = conn.execute(
                "INSERT INTO repasse (kimono_id, doador_id, destinatario_id) VALUES (?, ?, ?)",
                (kimono_id, kimono.doador, destinatario_id))   # o número da ficha vem do banco
        except sqlite3.IntegrityError:                         # UNIQUE(kimono_id): rede de segurança
            raise ValueError(MSG_JA_RESERVADO)
        conn.execute("INSERT INTO repasse_contato (repasse_id, telefone) VALUES (?, ?)",
                (cursor.lastrowid, dados["telefone"]))
    return cursor.lastrowid


def contatos_dos_pedidos(conn):
    """{numero do repasse: telefone de quem pediu}. Repasses antigos não têm."""
    return {l["repasse_id"]: l["telefone"] for l in conn.execute("SELECT repasse_id, telefone FROM repasse_contato")}


def concluir(conn, repasse_id):
    """Confirma a entrega. Levanta ValueError se não puder.

    Corrida 6: duas confirmações ao mesmo tempo. O UPDATE só muda o kimono se ele AINDA
    estiver RESERVADO; a primeira muda, a segunda encontra ENTREGUE (0 linhas alteradas)."""
    ficha = achar_repasse(conn, repasse_id)
    if ficha is None:
        raise ValueError("Repasse não encontrado.")
    kimono = achar_kimono(conn, ficha.kimono_id)
    if kimono.status == statusitem.ENTREGUE:                  # já concluído: frase amigável
        raise ValueError(MSG_JA_ENTREGUE)
    regra_concluir(ficha, kimono)                              # regra do models.py (RESERVADO -> ENTREGUE)
    with transacao(conn):
        alteradas = conn.execute(
            "UPDATE kimono SET status = 'ENTREGUE' WHERE id = ? AND status = 'RESERVADO'",
            (kimono.id,)).rowcount
        if alteradas != 1:                                     # outra confirmação chegou primeiro
            raise ValueError(MSG_JA_ENTREGUE)


def cadastrar_kimono(conn, usuario_id, dados, foto, token):
    """Grava o kimono em nome do perfil da conta (quem doa é a própria pessoa). Devolve o número do kimono.

    Corrida 2 e 3: os números vêm do banco (AUTOINCREMENT), nunca de 'último + 1'.
    Corrida 5: o token do formulário é UNIQUE; o segundo envio com o mesmo token falha."""
    with transacao(conn):
        doador = _perfil_da_conta(conn, usuario_id)
        try:
            cursor = conn.execute(
                    "INSERT INTO kimono (tamanho, cor, estado_de_conservacao, doador, foto, tempo_de_uso, telefone, token_envio) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (dados["tamanho"], dados["cor"], "Não informado", doador, foto,
                    dados["tempo_de_uso"], dados["telefone"], token))
        except sqlite3.IntegrityError as erro:
            if "token_envio" in str(erro):
                raise EnvioRepetido()
            raise
        # doação nova: fica em espera até o administrador aprovar (no mesmo "tudo ou nada" do kimono)
        conn.execute("INSERT INTO doacao_pendente (kimono_id, enviada_em) VALUES (?, ?)",
                (cursor.lastrowid, int(time.time())))
    return cursor.lastrowid


# ---------- Limite de tentativas de login ----------
JANELA_LOGIN = 15 * 60          # segundos que uma tentativa "conta"
LIMITE_POR_EMAIL = 5            # tentativas por e-mail dentro da janela
LIMITE_POR_IP = 50              # tentativas por IP (alto de propósito: vários alunos podem dividir um IP)


def registrar_tentativa_login(conn, chave_email, chave_ip, agora=None):
    """Anota esta tentativa e diz se ela PODE seguir (True) ou está bloqueada (False).

    Anotar e contar acontecem juntos, numa transação: se 50 tentativas chegarem ao mesmo
    tempo, cada uma entra na contagem na sua vez e só as primeiras passam do limite."""
    agora = int(time.time()) if agora is None else agora
    with transacao(conn):
        conn.execute("DELETE FROM tentativa_login WHERE quando < ?", (agora - JANELA_LOGIN,))   # limpeza
        conn.executemany("INSERT INTO tentativa_login (chave, quando) VALUES (?, ?)",
                [(chave_email, agora), (chave_ip, agora)])
        contar = "SELECT COUNT(*) FROM tentativa_login WHERE chave = ?"
        por_email = conn.execute(contar, (chave_email,)).fetchone()[0]
        por_ip = conn.execute(contar, (chave_ip,)).fetchone()[0]
    return por_email <= LIMITE_POR_EMAIL and por_ip <= LIMITE_POR_IP


def limpar_tentativas_login(conn, chave_email):
    """Login certo: zera a contagem daquele e-mail."""
    conn.execute("DELETE FROM tentativa_login WHERE chave = ?", (chave_email,))


LIMITE_CADASTRO_POR_IP = 20     # contas novas por IP dentro da janela (alto: vários alunos podem dividir um IP)


def registrar_tentativa_cadastro(conn, chave_ip, agora=None):
    """Anota esta tentativa de criar conta e diz se ela PODE seguir (True) ou está bloqueada (False).
    Usa a mesma tabela do login e a mesma ideia: anotar e contar numa transação só."""
    agora = int(time.time()) if agora is None else agora
    with transacao(conn):
        conn.execute("DELETE FROM tentativa_login WHERE quando < ?", (agora - JANELA_LOGIN,))
        conn.execute("INSERT INTO tentativa_login (chave, quando) VALUES (?, ?)", (chave_ip, agora))
        quantas = conn.execute("SELECT COUNT(*) FROM tentativa_login WHERE chave = ?", (chave_ip,)).fetchone()[0]
    return quantas <= LIMITE_CADASTRO_POR_IP
