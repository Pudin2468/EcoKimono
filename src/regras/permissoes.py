"""Quem pode fazer o quê. Funções simples, sem Flask: recebem números e devolvem True ou False."""


def pode_pedir(destinatario_id, meus_atletas_ids):
    """Só dá para pedir um kimono PARA um atleta pelo qual o próprio responsável responde.
    (A página só mostra esses atletas, mas alguém pode forjar o pedido: por isso o servidor confere.)"""
    return destinatario_id in meus_atletas_ids


def pode_concluir(ficha, meus_atletas_ids):
    """Só quem reservou o kimono (quem pediu e vai receber) confirma a entrega. Quem doou, outros e visitantes não."""
    return ficha.destinatario_id in meus_atletas_ids
