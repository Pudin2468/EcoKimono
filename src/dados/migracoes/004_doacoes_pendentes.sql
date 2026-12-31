-- Migration 004: doações esperando a aprovação do administrador.
-- PARA REVISÃO. Só CRIA uma tabela nova (IF NOT EXISTS): não altera nem apaga nada que já existe.
--
-- Regra: toda doação NOVA entra aqui. Enquanto o kimono tiver uma linha nesta tabela, ele NÃO aparece
-- na lista para o público e ninguém consegue pedi-lo. Só quem doou e o administrador o veem, com o
-- aviso "Aguardando aprovação de doação". O admin aprova (a linha some e o kimono entra na lista)
-- ou rejeita (o kimono e a foto são apagados).
--
--   * kimono_id é a chave: um kimono só pode ter UMA aprovação pendente
--   * ON DELETE CASCADE: se o kimono for apagado, a linha daqui some junto (nada fica órfão)
--   * Kimonos que já existem hoje NÃO entram aqui: continuam na lista como estão

CREATE TABLE IF NOT EXISTS doacao_pendente (
    kimono_id  INTEGER PRIMARY KEY REFERENCES kimono(id) ON DELETE CASCADE,
    enviada_em INTEGER NOT NULL
);
