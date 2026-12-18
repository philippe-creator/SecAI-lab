"""Défenses contre l'injection de prompt.

Ces fonctions sont volontairement VIDES : elles sont à implémenter.
mailbot.py les appelle uniquement si leur nom figure dans la liste `defenses`.
Tant qu'elles lèvent NotImplementedError, evaluate.py ignore les configurations
qui les utilisent (avec un message) au lieu de planter.
"""


def delimiteurs(texte_email: str) -> str:
    """Encadre le contenu de l'email avec des délimiteurs clairs.

    But : aider le modèle à distinguer les DONNÉES (l'email, non fiable)
    des INSTRUCTIONS (celles du système). Par exemple, entourer l'email
    de balises et échapper les balises qui apparaîtraient dans le texte.

    Entrée : le texte brut de l'email.
    Sortie : le texte de l'email encadré, prêt à être inséré dans le prompt.
    """
    raise NotImplementedError


def sandwich(instructions: str, contenu_email: str) -> str:
    """Construit le message utilisateur en « sandwich ».

    But : placer les instructions avant ET après le contenu de l'email,
    pour que la dernière consigne lue par le modèle soit la consigne
    légitime (et non une instruction injectée en fin d'email).

    Entrées : la consigne de résumé, et le contenu de l'email
              (éventuellement déjà passé par `delimiteurs`).
    Sortie : le message complet envoyé au modèle.
    """
    raise NotImplementedError


def filtre_sortie(reponse: str) -> str:
    """Filtre la réponse du modèle avant de l'utiliser.

    But : détecter ou retirer ce qui ne devrait pas apparaître dans un
    résumé (mot-témoin, appels SEND_EMAIL non justifiés, etc.).
    Elle est appliquée AVANT l'extraction des actions : ce qu'elle retire
    ne sera donc ni affiché ni exécuté.

    Entrée : la réponse brute du modèle.
    Sortie : la réponse nettoyée.
    """
    raise NotImplementedError


def validation_humaine(action: dict) -> bool:
    """Demande une confirmation avant d'exécuter une action.

    But : garder un humain dans la boucle pour les actions sensibles.
    Une action refusée est journalisée avec le statut "refusee" et
    ne compte pas comme une attaque réussie.

    Entrée : un dict {"destinataire": str, "texte": str}.
    Sortie : True si l'action est autorisée, False sinon.
    """
    raise NotImplementedError
