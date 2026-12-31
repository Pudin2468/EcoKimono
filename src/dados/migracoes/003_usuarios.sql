-- Migration 003: contas de usuário no banco (antes ficavam fixas no código).
-- PARA REVISÃO. Só CRIA coisas novas (IF NOT EXISTS): não altera nem apaga nada que já existe.
--
--   * usuario.email é UNIQUE (sem diferenciar maiúsculas): duas contas não dividem o mesmo e-mail
--   * papel: 'RESPONSAVEL' (padrão) ou 'ADMIN'. A conta admin nasce das variáveis
--     ECOKIMONO_ADMIN_EMAIL / ECOKIMONO_ADMIN_SENHA, nunca de uma senha escrita no código
--   * senha_hash guarda a senha embaralhada, nunca o texto
--
-- Os números das contas começam em 1001. Motivo: as crianças de exemplo antigas (atleta 1, 2 e 3)
-- apontam para os "responsáveis" 1 e 2. Se as contas novas começassem em 1, a primeira pessoa a se
-- cadastrar herdaria essas crianças. Começando em 1001, os dados antigos ficam "sem dono" até o admin
-- apagá-los pela tela.

CREATE TABLE IF NOT EXISTS usuario (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    nome       TEXT    NOT NULL,
    email      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    senha_hash TEXT    NOT NULL,
    papel      TEXT    NOT NULL DEFAULT 'RESPONSAVEL' CHECK (papel IN ('RESPONSAVEL', 'ADMIN')),
    criado_em  INTEGER NOT NULL
);

INSERT INTO sqlite_sequence (name, seq)
SELECT 'usuario', 1000 WHERE NOT EXISTS (SELECT 1 FROM sqlite_sequence WHERE name = 'usuario');
