"""Validação do formulário "Doar um kimono".

Regra de ouro: nunca confie no que vem do navegador. O navegador também confere
(required, type="tel"...), mas alguém pode burlar isso. Por isso conferimos aqui de novo.

Este arquivo não importa o Flask: só recebe os dados e devolve (dados, erros).
"""
import re

# Opções aceitas. O formulário mostra estas listas e o servidor só aceita estas.
TAMANHOS = ["M0", "M1", "M2", "M3", "M4", "A0", "A1", "A2", "A3", "A4"]
CORES = ["branco", "azul", "preto", "cinza", "verde", "amarelo",
        "laranja", "vermelho", "rosa", "roxo", "marrom"]

# Letras (com acento), separadas por espaço, apóstrofo ou hífen. Sem números.
_NOME = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$")


def normalizar_telefone(texto):
    """Deixa só os números. Aceita +55, parênteses, traços e espaços.
    Devolve os 10 ou 11 dígitos (DDD + número), ou None se não for um telefone válido."""
    numeros = re.sub(r"\D", "", texto or "")
    if numeros.startswith("55") and len(numeros) in (12, 13):
        numeros = numeros[2:]                       # tira o código do Brasil
    if len(numeros) not in (10, 11):
        return None
    ddd = numeros[:2]
    if ddd[0] == "0" or ddd[1] == "0":              # DDD vai de 11 a 99
        return None
    if len(numeros) == 11 and numeros[2] != "9":    # celular começa com 9
        return None
    if len(numeros) == 10 and numeros[2] == "9":    # fixo não começa com 9
        return None
    return numeros


def formatar_telefone(numeros):
    """'11912345678' -> '(11) 91234-5678'"""
    if not numeros:
        return ""
    if len(numeros) == 11:
        return f"({numeros[:2]}) {numeros[2:7]}-{numeros[7:]}"
    return f"({numeros[:2]}) {numeros[2:6]}-{numeros[6:]}"


# ---- Campos reutilizados pelos formulários (cada um devolve (valor, erro_ou_None)) ----
def _campo_nome(form):
    nome = " ".join((form.get("nome") or "").split())          # tira espaços repetidos
    erro = None
    if not nome:
        erro = "Informe o nome."
    elif len(nome) < 2 or len(nome) > 60 or not _NOME.match(nome):
        erro = "Use só letras, de 2 a 60 caracteres."
    return nome, erro


def _campo_idade(form):
    texto = (form.get("idade") or "").strip()
    if not texto:
        return None, "Informe a idade."
    if not texto.isdigit() or not (3 <= int(texto) <= 99):
        return None, "A idade deve ser um número de 3 a 99."
    return int(texto), None


def _campo_tamanho(form):
    tamanho = (form.get("tamanho") or "").strip().upper()
    return tamanho, (None if tamanho in TAMANHOS else "Escolha um tamanho da lista.")


def _campo_cor(form):
    cor = (form.get("cor") or "").strip().lower()
    return cor, (None if cor in CORES else "Escolha uma cor da lista.")


def _campo_tempo(form):
    tempo = " ".join((form.get("tempo_de_uso") or "").split())
    erro = None
    if not tempo:
        erro = "Campo obrigatório."
    elif len(tempo) < 2 or len(tempo) > 40:
        erro = "Use de 2 a 40 caracteres. Exemplo: 1 ano e meio."
    return tempo, erro


def _campo_telefone(form):
    telefone = normalizar_telefone(form.get("telefone"))
    erro = None
    if not (form.get("telefone") or "").strip():
        erro = "Informe um telefone para contato."
    elif telefone is None:
        erro = "Telefone inválido. Use DDD + número, por exemplo (11) 91234-5678."
    return telefone, erro


def _juntar(campos):
    """Recebe {campo: (valor, erro)} e devolve (dados, erros)."""
    dados = {nome: valor for nome, (valor, _) in campos.items()}
    erros = {nome: erro for nome, (_, erro) in campos.items() if erro}
    return dados, erros


def validar_kimono(form, com_crianca=True):
    """Confere os campos de texto. Devolve (dados, erros).
    - dados: os valores já limpos (só confiáveis se erros estiver vazio)
    - erros: dicionário {campo: mensagem}; vazio quer dizer que está tudo certo
    com_crianca=False: sem nome e idade (a doação usa o perfil da conta)."""
    campos = {"tamanho": _campo_tamanho(form), "cor": _campo_cor(form),
            "tempo_de_uso": _campo_tempo(form), "telefone": _campo_telefone(form)}
    if com_crianca:
        campos = {"nome": _campo_nome(form), "idade": _campo_idade(form), **campos}
    return _juntar(campos)


def _campo_altura(form):
    """Altura em cm, opcional: vazio vale 'não informar'."""
    texto = (form.get("altura") or "").strip()
    if not texto:
        return None, None
    if not texto.isdigit() or not (50 <= int(texto) <= 230):
        return None, "A altura deve ser um número de 50 a 230 (em centímetros)."
    return int(texto), None


def validar_pedido(form):
    """Quem pede o kimono confirma só o telefone de contato (nome e idade vêm do perfil da conta)."""
    return _juntar({"telefone": _campo_telefone(form)})


# ---- Formulários do cadastro de conta e da administração ----
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validar_conta(form, senha_obrigatoria=True, confirmar=False, com_idade=False, com_altura=False):
    """Cadastro de conta (também usado pelo admin). Devolve (dados, erros).
    Se a senha for opcional (edição) e vier vazia, dados['senha'] fica vazio e nada muda."""
    nome, erro_nome = _campo_nome(form)
    email = (form.get("email") or "").strip().lower()
    erro_email = None
    if not email:
        erro_email = "Informe o e-mail."
    elif len(email) > 120 or not _EMAIL.match(email):
        erro_email = "E-mail inválido."

    senha = form.get("senha") or ""
    erro_senha = None
    if not senha and senha_obrigatoria:
        erro_senha = "Escolha uma senha."
    elif senha and not (8 <= len(senha) <= 128):
        erro_senha = "A senha deve ter de 8 a 128 caracteres."
    campos = {"nome": (nome, erro_nome), "email": (email, erro_email), "senha": (senha, erro_senha)}
    if com_idade:                                    # a conta é uma pessoa: a idade faz parte do cadastro
        campos["idade"] = _campo_idade(form)
    if com_altura:
        campos["altura"] = _campo_altura(form)
    if confirmar and not erro_senha and senha != (form.get("confirmar_senha") or ""):
        campos["confirmar_senha"] = ("", "As senhas não são iguais.")
    return _juntar(campos)


def validar_edicao_kimono(form):
    """Edição do kimono pelo admin: os mesmos campos da doação (menos criança e foto) e o estado de conservação."""
    estado = " ".join((form.get("estado_de_conservacao") or "").split())
    erro_estado = "Use no máximo 60 caracteres." if len(estado) > 60 else None
    return _juntar({"tamanho": _campo_tamanho(form), "cor": _campo_cor(form), "tempo_de_uso": _campo_tempo(form),
                    "telefone": _campo_telefone(form), "estado_de_conservacao": (estado, erro_estado)})
