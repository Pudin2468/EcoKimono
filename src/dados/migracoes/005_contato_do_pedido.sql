-- Migration 005: telefone de contato de quem PEDE o kimono.
-- PARA REVISÃO. Só CRIA uma tabela nova (IF NOT EXISTS): não altera nem apaga nada que já existe.
--
-- Antes, quem pedia só escolhia uma criança já cadastrada. Agora preenche nome, idade e telefone.
-- Nome e idade viram a criança (tabela atleta, como na doação). O telefone fica aqui, ligado ao
-- repasse, e aparece só para o responsável de quem DOOU, enquanto o kimono estiver reservado.
--
--   * repasse_id é a chave: um repasse tem um único contato
--   * ON DELETE CASCADE: se o repasse for excluído (admin libera o kimono), o telefone some junto
--   * Repasses que já existem hoje não têm contato: simplesmente não mostram telefone de quem pediu

CREATE TABLE IF NOT EXISTS repasse_contato (
    repasse_id INTEGER PRIMARY KEY REFERENCES repasse(id) ON DELETE CASCADE,
    telefone   TEXT    NOT NULL
);
