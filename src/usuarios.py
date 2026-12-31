"""Quem faz login no EcoKimono).

A senha Nunca é guardada como texto. Guardamos só o "hash":
uma versão embaralhada que não dá para desfazer. No login, embaralhamos a
senha digitada e comparamos os dois embaralhados.

Este arquivo não importa o models.py nem o mocks.py (evita o import circular).
"""
import os
from dataclasses import dataclass, field
from werkzeug.security import generate_password_hash, check_password_hash


@dataclass
class usuario:
    id: int
    nome: str
    email: str
    senha_hash: str                                   # senha embaralhada, nunca o texto
    atletas_ids: list = field(default_factory=list)   # números dos atletas pelos quais responde


# Senha das contas de demonstração: vem da variável de ambiente ECOKIMONO_SENHA_DEMO,
# nunca do código. Sem ela o app nem abre, de propósito.
# Quem avalia o projeto recebe essa senha por fora (não pelo GitHub).
SENHA_DEMO = os.environ["ECOKIMONO_SENHA_DEMO"]

USUARIOS = [
    usuario(1, "Marcos", "marcos@exemplo.com",
            generate_password_hash(SENHA_DEMO), [1]),
    usuario(2, "Carla", "carla@exemplo.com",
            generate_password_hash(SENHA_DEMO), [2, 3]),
]

# Hash de mentira, usado quando o e-mail não existe: assim o tempo de resposta é
# o mesmo e ninguém descobre quais e-mails estão cadastrados.
_HASH_FALSO = generate_password_hash("senha-que-ninguem-tem")


def achar_usuario_por_id(usuario_id):
    """Devolve o usuário com esse número, ou None."""
    for u in USUARIOS:
        if u.id == usuario_id:
            return u
    return None


def autenticar(email, senha):
    """Confere e-mail e senha. Devolve o usuário se estiver certo, senão None."""
    email = (email or "").strip().lower()             # ignora espaços e maiúsculas
    achado = None
    for u in USUARIOS:
        if u.email == email:
            achado = u
    if achado is None:
        check_password_hash(_HASH_FALSO, senha or "")  # gasta o mesmo tempo
        return None
    if check_password_hash(achado.senha_hash, senha or ""):
        return achado
    return None
