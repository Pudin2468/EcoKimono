"""Configuração do site: modo de teste, chave secreta e opções do Flask."""
import os

from src.regras.localizacao import RAIO_PADRAO_M

# Para rodar no seu computador, sem configurar nada, use o modo de teste: ECOKIMONO_DEV=1.
MODO_TESTE = os.environ.get("ECOKIMONO_DEV") == "1"


def _ler_instituicao():
    """Onde fica a instituição: ECOKIMONO_LOCAL_LAT e ECOKIMONO_LOCAL_LNG (juntas) e, se quiser,
    ECOKIMONO_LOCAL_RAIO_M (padrão 150). Não é segredo, mas fica fora do código para trocar sem mexer nele.
    Sem as duas primeiras ninguém consegue confirmar entrega (o site avisa que falta configurar)."""
    lat = os.environ.get("ECOKIMONO_LOCAL_LAT", "").strip()
    lng = os.environ.get("ECOKIMONO_LOCAL_LNG", "").strip()
    if not lat and not lng:
        return None
    if not (lat and lng):
        raise RuntimeError("Defina ECOKIMONO_LOCAL_LAT e ECOKIMONO_LOCAL_LNG juntas (ou nenhuma das duas).")
    try:
        lat, lng = float(lat.replace(",", ".")), float(lng.replace(",", "."))
        raio = float(os.environ.get("ECOKIMONO_LOCAL_RAIO_M", "").strip() or RAIO_PADRAO_M)
    except ValueError:
        raise RuntimeError("ECOKIMONO_LOCAL_LAT, _LNG e _RAIO_M precisam ser números (ex.: -19.9167).")
    if not (-90 <= lat <= 90 and -180 <= lng <= 180 and 10 <= raio <= 5000):
        raise RuntimeError("Local fora do mapa ou raio fora de 10 a 5000 metros em ECOKIMONO_LOCAL_*.")
    return lat, lng, raio


def configurar(app):
    """Aplica a configuração ao app. Sem chave secreta decente, o site não sobe (fora do modo de teste)."""
    # A chave assina o "crachá" (cookie) do login. Quem souber a chave consegue fabricar um crachá
    # de qualquer pessoa, por isso ela NUNCA fica escrita no código: vem da variável ECOKIMONO_SECRET.
    chave = os.environ.get("ECOKIMONO_SECRET", "")
    if len(chave) < 32:
        if not MODO_TESTE:
            raise RuntimeError(
                "Defina ECOKIMONO_SECRET com um texto aleatório de 32+ caracteres "
                "(ou use ECOKIMONO_DEV=1 só para testar no seu computador).")
        chave = chave or "chave-so-para-testes-locais-nao-use-no-site"
    app.secret_key = chave
    app.config["SESSION_COOKIE_HTTPONLY"] = True      # JavaScript não consegue ler o crachá
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"     # outro site não manda o crachá junto
    app.config["SESSION_COOKIE_SECURE"] = not MODO_TESTE   # no site (https) o crachá nunca viaja sem cadeado
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024        # recusa envios maiores que 5 MB
    app.config["UPLOAD_DIR"] = os.path.join(app.static_folder, "uploads")   # onde ficam as fotos
    app.config["DATABASE"] = os.environ.get("ECOKIMONO_DB", os.path.join(app.root_path, "ecokimono.db"))

    # Conta de administrador: vem de duas variáveis (como a chave secreta), nunca do código.
    # Sem elas, o site funciona normalmente, só que sem administrador.
    email_admin = os.environ.get("ECOKIMONO_ADMIN_EMAIL", "").strip().lower()
    senha_admin = os.environ.get("ECOKIMONO_ADMIN_SENHA", "")
    if bool(email_admin) != bool(senha_admin):
        raise RuntimeError("Defina ECOKIMONO_ADMIN_EMAIL e ECOKIMONO_ADMIN_SENHA juntas (ou nenhuma das duas).")
    if email_admin and ("@" not in email_admin or len(senha_admin) < 10):
        raise RuntimeError("ECOKIMONO_ADMIN_EMAIL precisa ser um e-mail e ECOKIMONO_ADMIN_SENHA ter 10+ caracteres.")
    app.config["INSTITUICAO"] = _ler_instituicao()
    app.config["ADMIN_EMAIL"] = email_admin
    app.config["ADMIN_SENHA"] = senha_admin
