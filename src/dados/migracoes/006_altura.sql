-- Migration 006: altura (em cm) de cada criança, preenchida pelo próprio responsável.
-- PARA REVISÃO. Só CRIA uma tabela nova (IF NOT EXISTS): não altera nem apaga nada que já existe.
--
--   * Opcional: criança sem linha aqui = altura não informada
--   * PRIVADA: aparece só na tela "Minha conta" do responsável. Nenhuma página pública mostra altura
--   * CHECK: entre 50 e 230 cm
--   * ON DELETE CASCADE: se a criança for apagada pelo admin, a altura some junto

CREATE TABLE IF NOT EXISTS atleta_altura (
    atleta_id INTEGER PRIMARY KEY REFERENCES atleta(id) ON DELETE CASCADE,
    altura_cm INTEGER NOT NULL CHECK (altura_cm BETWEEN 50 AND 230)
);
