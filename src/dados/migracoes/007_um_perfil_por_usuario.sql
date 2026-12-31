-- Migration 007: cada conta é UMA pessoa (adulto ou criança), com um único perfil (nome, idade, altura).
-- PARA REVISÃO. Não cria tabela nova: mexe na tabela atleta (o "perfil") de duas formas, abaixo.
--
-- Antes, um responsável podia ter várias crianças. Agora, uma conta = uma pessoa = um perfil.
--
--   1) Quem hoje tem 2 ou mais perfis fica com o de MENOR número (o primeiro cadastrado).
--      Os outros NÃO são apagados (kimonos e repasses antigos continuam citando eles): só perdem o dono,
--      ganhando responsavel_id negativo. A tela de administração os lista em "sem responsável"
--      e o admin apaga um a um, se quiser.
--   2) Cria um índice UNIQUE: o banco passa a recusar um segundo perfil para a mesma conta.
--
-- Pode rodar de novo sem efeito: depois da primeira vez não sobra conta com 2 perfis, e o índice já existe.
-- Nenhum nome é reescrito: se o nome da conta for diferente do nome do perfil, o site mostra o do perfil.

UPDATE atleta
   SET responsavel_id = -id
 WHERE responsavel_id > 0
   AND id NOT IN (SELECT MIN(id) FROM atleta WHERE responsavel_id > 0 GROUP BY responsavel_id);

CREATE UNIQUE INDEX IF NOT EXISTS atleta_um_perfil_por_conta ON atleta (responsavel_id);
