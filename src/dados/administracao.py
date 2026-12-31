"""O que o administrador pode fazer com perfis sem dono, kimonos e repasses.

Cada função é UMA transação: ou tudo vale, ou nada muda (e ela corre na fila junto com os pedidos
e as entregas dos usuários, então nunca fica um kimono 'reservado' sem repasse ou o contrário).
Quando algo não pode ser feito, levanta ValueError com uma frase em português para mostrar ao admin.
Este arquivo não importa o Flask.
"""
from src.dados.banco import transacao

SITUACOES = ("DISPONIVEL", "RESERVADO", "ENTREGUE")


# ---------- Leitura ----------
def todos_os_atletas(conn):
    """Todos os perfis (pessoas), com o nome da conta (vazio se o dono sumiu)."""
    return [dict(l) for l in conn.execute(
        "SELECT a.*, u.nome AS responsavel_nome FROM atleta a LEFT JOIN usuario u ON u.id = a.responsavel_id "
        "ORDER BY a.nome COLLATE NOCASE, a.id")]


def atletas_sem_dono(conn):
    """Perfis cuja conta não existe mais (dados de exemplo antigos e perfis extras de contas antigas caem aqui)."""
    return [dict(l) for l in conn.execute(
        "SELECT * FROM atleta WHERE responsavel_id NOT IN (SELECT id FROM usuario) ORDER BY id")]


def achar_atleta(conn, atleta_id):
    linha = conn.execute("SELECT * FROM atleta WHERE id = ?", (atleta_id,)).fetchone()
    return dict(linha) if linha else None


# ---------- Perfis sem dono ----------
def excluir_atleta(conn, atleta_id):
    """Só apaga um perfil SEM DONO (conta que não existe mais), e só se nenhum kimono nem repasse o citar.
    Perfil de conta que existe sai junto com a conta (Usuários > Apagar conta)."""
    with transacao(conn):
        linha = conn.execute("SELECT responsavel_id FROM atleta WHERE id = ?", (atleta_id,)).fetchone()
        if linha is None:
            raise ValueError("Perfil não encontrado.")
        if conn.execute("SELECT 1 FROM usuario WHERE id = ?", (linha["responsavel_id"],)).fetchone() is not None:
            raise ValueError("Esse perfil pertence a uma conta. Para apagá-lo, apague a conta.")
        kimonos = conn.execute("SELECT COUNT(*) FROM kimono WHERE doador = ?", (atleta_id,)).fetchone()[0]
        repasses = conn.execute("SELECT COUNT(*) FROM repasse WHERE doador_id = ? OR destinatario_id = ?",
                                (atleta_id, atleta_id)).fetchone()[0]
        if kimonos or repasses:
            raise ValueError(f"Esse perfil ainda aparece em {kimonos} kimono(s) e {repasses} repasse(s). "
                    "Apague os kimonos e libere os repasses antes.")
        conn.execute("DELETE FROM atleta WHERE id = ?", (atleta_id,))


# ---------- Kimonos ----------
def editar_kimono(conn, kimono_id, dados):
    """dados: tamanho, cor, tempo_de_uso, telefone, estado_de_conservacao (já validados)."""
    with transacao(conn):
        mudou = conn.execute(
                "UPDATE kimono SET tamanho = ?, cor = ?, tempo_de_uso = ?, telefone = ?, estado_de_conservacao = ? "
                "WHERE id = ?",
                (dados["tamanho"], dados["cor"], dados["tempo_de_uso"], dados["telefone"],
                dados["estado_de_conservacao"], kimono_id)).rowcount
        if mudou != 1:
            raise ValueError("Kimono não encontrado.")


def excluir_kimono(conn, kimono_id):
    """Apaga o kimono e, se houver, o repasse ligado a ele. Devolve o caminho da foto (para apagar o arquivo)."""
    with transacao(conn):
        linha = conn.execute("SELECT foto FROM kimono WHERE id = ?", (kimono_id,)).fetchone()
        if linha is None:
            raise ValueError("Kimono não encontrado.")
        conn.execute("DELETE FROM repasse WHERE kimono_id = ?", (kimono_id,))
        conn.execute("DELETE FROM kimono WHERE id = ?", (kimono_id,))
    return linha["foto"]


# ---------- Repasses ----------
def _liberar(conn, ficha):
    """Apaga a ficha e devolve o kimono para 'disponível' (precisa estar dentro de uma transação)."""
    conn.execute("DELETE FROM repasse WHERE id = ?", (ficha["id"],))
    conn.execute("UPDATE kimono SET status = 'DISPONIVEL' WHERE id = ?", (ficha["kimono_id"],))


def liberar_repasse(conn, repasse_id):
    """Exclui o repasse e torna o kimono disponível de novo."""
    with transacao(conn):
        ficha = conn.execute("SELECT * FROM repasse WHERE id = ?", (repasse_id,)).fetchone()
        if ficha is None:
            raise ValueError("Repasse não encontrado.")
        _liberar(conn, ficha)


def editar_repasse(conn, repasse_id, doador_id, destinatario_id, situacao):
    """Troca o remetente (atleta que doa), o destinatário e a situação do kimono.
    Situação 'DISPONIVEL' equivale a liberar o repasse. Devolve 'liberado' ou 'salvo'."""
    if situacao not in SITUACOES:
        raise ValueError("Situação inválida.")
    with transacao(conn):
        ficha = conn.execute("SELECT * FROM repasse WHERE id = ?", (repasse_id,)).fetchone()
        if ficha is None:
            raise ValueError("Repasse não encontrado.")
        if situacao == "DISPONIVEL":
            _liberar(conn, ficha)
            return "liberado"
        if doador_id == destinatario_id:
            raise ValueError("O remetente e o destinatário não podem ser a mesma pessoa.")
        for numero in (doador_id, destinatario_id):
            if conn.execute("SELECT 1 FROM atleta WHERE id = ?", (numero,)).fetchone() is None:
                raise ValueError("Perfil não encontrado.")
        conn.execute("UPDATE repasse SET doador_id = ?, destinatario_id = ? WHERE id = ?",
                (doador_id, destinatario_id, repasse_id))
        # o remetente do repasse é também o doador do kimono: os dois ficam iguais
        conn.execute("UPDATE kimono SET doador = ?, status = ? WHERE id = ?",
                (doador_id, situacao, ficha["kimono_id"]))
        return "salvo"


# ---------- Doações esperando aprovação ----------
def contar_doacoes_pendentes(conn):
    return conn.execute("SELECT COUNT(*) FROM doacao_pendente").fetchone()[0]


def doacoes_pendentes(conn):
    """As doações para o admin conferir, da mais antiga para a mais nova (com os dados do kimono)."""
    return [dict(l) for l in conn.execute(
        "SELECT k.id, k.tamanho, k.cor, k.tempo_de_uso, k.foto, a.nome AS doador_nome, p.enviada_em "
        "FROM doacao_pendente p JOIN kimono k ON k.id = p.kimono_id "
        "LEFT JOIN atleta a ON a.id = k.doador ORDER BY p.enviada_em, k.id")]


def aprovar_doacao(conn, kimono_id):
    """O kimono entra na lista. Se outro admin já decidiu, avisa em vez de repetir."""
    with transacao(conn):
        if conn.execute("DELETE FROM doacao_pendente WHERE kimono_id = ?", (kimono_id,)).rowcount != 1:
            raise ValueError("Essa doação já foi conferida.")


def rejeitar_doacao(conn, kimono_id):
    """Apaga a doação (o kimono ainda sem pedidos). Devolve o caminho da foto para apagar o arquivo."""
    with transacao(conn):
        linha = conn.execute("SELECT foto FROM kimono WHERE id = ?", (kimono_id,)).fetchone()
        if linha is None or conn.execute("DELETE FROM doacao_pendente WHERE kimono_id = ?", (kimono_id,)).rowcount != 1:
            raise ValueError("Essa doação já foi conferida.")
        conn.execute("DELETE FROM kimono WHERE id = ?", (kimono_id,))
    return linha["foto"]
