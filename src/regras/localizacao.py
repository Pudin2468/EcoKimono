"""Confirmar a entrega só vale com a pessoa dentro da instituição (raio ao redor de um ponto no mapa).

Funções simples, sem Flask: recebem números e devolvem números ou levantam ValueError com a frase
que a pessoa vai ler. A localização vem do celular (o navegador pergunta antes); o servidor só confere a conta.
Limite honesto: quem souber mexer nas requisições consegue mandar coordenadas falsas. Serve para o uso
da extensão (evitar confirmação "do sofá"), não como prova à prova de fraude."""
import math

RAIO_TERRA_M = 6_371_000
PRECISAO_MAXIMA_M = 300          # GPS pior que isso (só Wi-Fi/antena) não serve para dizer "está dentro"
RAIO_PADRAO_M = 150
NOME_INSTITUICAO = "IBISOCIAL"


def distancia_m(lat1, lng1, lat2, lng2):
    """Distância em metros entre dois pontos do mapa (fórmula de haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * RAIO_TERRA_M * math.asin(math.sqrt(a))


def _numero(texto, minimo, maximo):
    try:
        valor = float(str(texto).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return valor if math.isfinite(valor) and minimo <= valor <= maximo else None


def ler_coordenadas(form):
    """(latitude, longitude, precisão em metros ou None) vindas do formulário. ValueError se faltar ou for inválida."""
    lat = _numero(form.get("lat"), -90, 90)
    lng = _numero(form.get("lng"), -180, 180)
    if lat is None or lng is None:
        raise ValueError("Não recebemos a sua localização. Permita o acesso à localização no navegador e tente de novo.")
    precisao = None
    if (form.get("precisao") or "").strip():
        precisao = _numero(form.get("precisao"), 0, 1_000_000)
        if precisao is None:
            raise ValueError("Localização inválida. Tente de novo.")
    return lat, lng, precisao


def conferir_presenca(form, instituicao):
    """Levanta ValueError se a pessoa não estiver dentro da instituição. `instituicao` = (lat, lng, raio_m) ou None."""
    if instituicao is None:
        raise ValueError("O local da instituição ainda não foi configurado no site. Avise a administração.")
    lat, lng, precisao = ler_coordenadas(form)
    if precisao is not None and precisao > PRECISAO_MAXIMA_M:
        raise ValueError("A localização do seu aparelho está imprecisa. Ligue o GPS (localização precisa) e tente de novo.")
    alvo_lat, alvo_lng, raio = instituicao
    metros = distancia_m(lat, lng, alvo_lat, alvo_lng)
    if metros > raio:
        distancia = f"{metros / 1000:.1f} km".replace(".", ",") if metros >= 1000 else f"{round(metros)} m"
        raise ValueError(f"A entrega só poderá ser feita na instituição {NOME_INSTITUICAO}. Você está a cerca de {distancia} dela.")
