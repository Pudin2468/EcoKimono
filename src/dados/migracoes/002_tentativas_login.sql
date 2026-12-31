-- Migration 002: registro de tentativas de login (limite contra "adivinhar a senha").
-- PARA REVISÃO. Só CRIA coisas novas (IF NOT EXISTS): não altera nem apaga nada que já existe.
--
-- Guardamos só um "carimbo" de cada tentativa: um código embaralhado (HMAC) do e-mail ou do IP,
-- nunca o e-mail nem o IP em texto. Linhas com mais de 15 minutos são apagadas pelo próprio app.

CREATE TABLE IF NOT EXISTS tentativa_login (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    chave  TEXT    NOT NULL,     -- 'e:' + código do e-mail   ou   'i:' + código do IP
    quando INTEGER NOT NULL      -- momento da tentativa (segundos desde 1970)
);

CREATE INDEX IF NOT EXISTS idx_tentativa_login ON tentativa_login (chave, quando);
