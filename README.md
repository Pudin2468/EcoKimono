# EcoKimono

Um site que facilita a localizar e doar kimonos para membros e pessoas que necessitam e não possuem condições financeiras favoráveis.

Projeto de extensão feito em parceria com a **IBISOCIAL**, instituição que oferece aulas de jiu-jitsu para crianças. Ele ajuda a dar uma segunda vida aos kimonos que os alunos já não usam mais e atende ODS 12 (consumo e produção responsáveis) e ODS 3 (saúde e bem-estar).

**Site no ar:** https://victordaniel.pythonanywhere.com

---

## O problema

As crianças crescem rápido e trocam de tamanho de kimono várias vezes. Muitos kimonos ficam parados em casa, enquanto outras famílias não têm condições de comprar um. O EcoKimono liga quem tem um kimono sobrando a quem precisa de um.

## Como funciona

1. A pessoa cria uma conta e cadastra o perfil do atleta (uma conta = uma pessoa).
2. Quem quer doar cadastra o kimono, com tamanho, cor, estado de conservação e foto.
3. A administração confere e aprova a doação. Até lá ela fica "em análise".
4. Quem precisa pede o kimono, que passa de `DISPONIVEL` para `RESERVADO`.
5. A entrega é confirmada na instituição e somente nela, e o kimono passa para `ENTREGUE`.

## Funcionalidades

- Lista de kimonos disponíveis, com filtro por tamanho
- Guia de tamanhos, pra ajudar a escolher o kimono certo
- Cadastro e login, com senha protegida
- Doação de kimonos, com foto e aprovação da administração
- Pedido de repasse (reserva) de um kimono
- Confirmação de entrega **só dentro da IBISOCIAL**, conferida pela localização do celular (raio de 150 m)
- Só quem reservou o kimono vê o botão de confirmar; a administração também pode confirmar, se for preciso
- Painel de administração: usuários, doações, kimonos e repasses

## Tecnologias

- Python 3 e Flask
- SQLite
- HTML, CSS e JavaScript
- Pytest, para os testes
- Hospedagem no PythonAnywhere

## Segurança e privacidade

- Senhas guardadas com hash
- Proteção contra CSRF
- Limite de tentativas de login
- Cabeçalhos de segurança (CSP e Permissions-Policy)
- O telefone de quem pede o kimono e a altura da criança são dados privados
- A localização só é pedida na hora de confirmar a entrega e não fica guardada

## Estrutura do projeto

```
app.py              ponto de entrada do site
REQUIREMENTS.txt    dependências
pytest.ini          configuração dos testes
src/
  regras/           regras do negócio (modelos, permissões, tamanhos, localização)
  dados/            banco de dados SQLite, schema e migrações
  web/              configuração, segurança, sessão, formulários e fotos
  rotas/            as páginas do site (auth, kimonos, repasses, admin, conta)
templates/
  base/             layout base e componentes
  publico/          páginas para os usuários
  admin/            páginas da administração
static/             CSS e JavaScript
tests/              testes automáticos
exemplos/           exemplo simples de uso das regras
```

## Caso queire rodar localmente

1. Instale o Python 3.
2. Crie e ative um ambiente virtual:
```
python -m venv .venv
.venv\Scripts\activate
```
3. Instale as dependências
```
pip install -r REQUIREMENTS.txt
```
4. Defina as variáveis de ambiente (exemplo no PowerShell):
```
$env:ECOKIMONO_SECRET = "troque-por-uma-chave-secreta"
$env:ECOKIMONO_DEV = "1"
```
5. Inicie o site:
```
flask --app app run
```
6. Abra http://127.0.0.1:5000 no navegador.

## Status

Projeto em uso e em evolução. Ideias para as próximas versões: fotos maiores, botão de doar em destaque e um chatbot para tirar dúvidas no site.

## Variáveis de ambiente

Nenhuma chave ou senha fica escrita no código.

| Variável | Para que serve |
|---|---|
| `ECOKIMONO_SECRET` | Chave que assina o login, texto aleatório de 32+ caracteres (obrigatória no site no ar) |
| `ECOKIMONO_DEV` | `1` liga o modo de teste, só no seu computador (aí a chave pode faltar) |
| `ECOKIMONO_ADMIN_EMAIL` e `ECOKIMONO_ADMIN_SENHA` | Conta de administrador (senha com 10+ caracteres) |
| `ECOKIMONO_LOCAL_LAT` e `ECOKIMONO_LOCAL_LNG` | Localização da instituição, usada na confirmação de entrega |
| `ECOKIMONO_LOCAL_RAIO_M` | Raio permitido em metros (opcional, padrão 150) |
| `ECOKIMONO_DB` | Caminho do arquivo do banco (opcional) |

Sem a latitude e a longitude, ninguém consegue confirmar uma entrega.

## Testes

```
pytest
```
