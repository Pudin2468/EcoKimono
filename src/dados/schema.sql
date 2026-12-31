-- Esquema do EcoKimono (SQLite). É o esquema que você revisou e aprovou.
-- Única diferença: "IF NOT EXISTS", para poder rodar de novo sem erro.
--
-- As proteções contra pedido duplicado ficam AQUI, no banco:
--   * AUTOINCREMENT        -> o banco dá os números (ninguém calcula "último + 1")
--   * UNIQUE(kimono_id)    -> um kimono só pode ter UM repasse
--   * UNIQUE(token_envio)  -> o mesmo formulário não cadastra o kimono duas vezes
--   * UNIQUE(responsavel_id, nome_chave) -> a mesma criança não é criada duas vezes

CREATE TABLE IF NOT EXISTS atleta (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    nome           TEXT    NOT NULL,
    nome_chave     TEXT    NOT NULL,          -- nome em minúsculas, sem espaços repetidos
    idade          INTEGER NOT NULL,
    responsavel_id INTEGER NOT NULL,          -- número do responsável (as contas seguem no código)
    UNIQUE (responsavel_id, nome_chave)
);

CREATE TABLE IF NOT EXISTS kimono (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    tamanho               TEXT    NOT NULL,
    cor                   TEXT    NOT NULL,
    estado_de_conservacao TEXT    NOT NULL DEFAULT '',
    doador                INTEGER NOT NULL REFERENCES atleta(id),
    status                TEXT    NOT NULL DEFAULT 'DISPONIVEL'
                          CHECK (status IN ('DISPONIVEL', 'RESERVADO', 'ENTREGUE')),
    foto                  TEXT    NOT NULL DEFAULT '',
    tempo_de_uso          TEXT    NOT NULL DEFAULT '',
    telefone              TEXT    NOT NULL DEFAULT '',
    token_envio           TEXT    UNIQUE      -- impede o envio duplicado do formulário
);

CREATE TABLE IF NOT EXISTS repasse (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    kimono_id       INTEGER NOT NULL UNIQUE REFERENCES kimono(id),   -- 1 repasse por kimono
    doador_id       INTEGER NOT NULL REFERENCES atleta(id),
    destinatario_id INTEGER NOT NULL REFERENCES atleta(id)
);
