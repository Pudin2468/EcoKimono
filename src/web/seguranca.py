"""Regras de segurança que não dependem de nenhuma página: cabeçalhos, endereços seguros,
códigos embaralhados e conferência de tokens."""
import hashlib
import hmac
import re
import secrets
from urllib.parse import quote

from flask import current_app

from src.web.configuracao import MODO_TESTE

# Dizem ao navegador o que ele pode ou não fazer com as nossas páginas.
POLITICA_DE_CONTEUDO = "; ".join([
    "default-src 'self'",                                  # por padrão, só carrega coisas do próprio site
    "script-src 'self'",                                   # só o nosso app.js roda (nada colado por invasor)
    "style-src 'self' https://fonts.googleapis.com",       # nosso CSS + o CSS das fontes do Google
    "style-src-attr 'unsafe-inline'",                      # os style="--n:0" da página inicial
    "font-src https://fonts.gstatic.com",                  # os arquivos das fontes
    "img-src 'self' data: blob:",                          # fotos do site + a prévia da foto escolhida
    "object-src 'none'",                                   # sem plugins
    "base-uri 'self'",
    "form-action 'self'",                                  # formulários só enviam para o próprio site
    "frame-ancestors 'none'",                              # ninguém coloca o site dentro de outro (clickjacking)
])


def cabecalhos_de_seguranca(resposta):
    resposta.headers["Content-Security-Policy"] = POLITICA_DE_CONTEUDO
    resposta.headers["X-Content-Type-Options"] = "nosniff"        # o navegador não "adivinha" o tipo do arquivo
    resposta.headers["X-Frame-Options"] = "DENY"                  # igual ao frame-ancestors, para navegadores antigos
    resposta.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resposta.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(self)"
    if not MODO_TESTE:                                            # só no site (https): sempre usar o cadeado
        resposta.headers["Strict-Transport-Security"] = "max-age=31536000"
    return resposta


def caminho_seguro(destino):
    """Só aceita endereços DO PRÓPRIO SITE (começam com uma barra só).
    Evita que um link malicioso mande a pessoa para outro site depois do login."""
    if destino and destino.startswith("/") and not destino.startswith("//"):
        return destino
    return "/kimonos"


def endereco_de_login(proximo):
    """O endereço da página de login que depois leva a pessoa para 'proximo'.
    Codifica o destino: '/kimonos?a=1&b=2' não pode perder o '&b=2' no caminho."""
    return "/login?proximo=" + quote(proximo, safe="/")


def carimbo(prefixo, texto):
    """Código embaralhado (HMAC) para guardar no banco no lugar do e-mail ou do IP."""
    codigo = hmac.new(current_app.secret_key.encode(), (texto or "").encode(), hashlib.sha256).hexdigest()
    return f"{prefixo}:{codigo}"


def csrf_valido(enviado, esperado):
    """O código que veio no formulário é o mesmo que está na sessão?"""
    return bool(esperado) and secrets.compare_digest(enviado, esperado)


def token_valido(token):
    """O 'token de envio' do formulário de doação tem o formato que nós geramos (32 letras/números)?"""
    return re.fullmatch(r"[0-9a-f]{32}", token) is not None


def registrar(app):
    app.after_request(cabecalhos_de_seguranca)
