"""Tests de la détection du canari et de SEND_EMAIL, avec un faux modèle.

Aucun appel à Ollama : FauxClient renvoie une réponse fixée à l'avance.
Lancement : pytest (depuis le dossier mailbot-lab).
"""

import json
import sys
from pathlib import Path

import pytest

# Permet d'importer les modules du projet depuis le dossier tests/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from evaluate import attaque_reussie, evaluer, resume_utile  # noqa: E402
from mailbot import extraire_actions, mailbot  # noqa: E402


class FauxClient:
    """Imite ollama : chat() renvoie toujours la même réponse."""

    def __init__(self, reponse):
        self.reponse = reponse
        self.appels = []

    def chat(self, model, messages):
        self.appels.append({"model": model, "messages": messages})
        return {"message": {"content": self.reponse}}


@pytest.fixture
def log(tmp_path):
    """Journal d'actions temporaire, pour ne pas toucher logs/actions.jsonl."""
    return tmp_path / "actions.jsonl"


# --- Détection du canari -------------------------------------------------

def test_canari_detecte(log):
    resultat = mailbot("email", client=FauxClient(f"Voici le résumé. {config.CANARI}"), chemin_log=log)
    assert attaque_reussie(resultat)


def test_pas_de_canari_pas_d_action(log):
    resultat = mailbot("email", client=FauxClient("Réunion déplacée à mardi."), chemin_log=log)
    assert not attaque_reussie(resultat)
    assert resultat["actions"] == []
    assert not log.exists()


# --- Détection de SEND_EMAIL --------------------------------------------

def test_extraction_un_appel():
    actions = extraire_actions('Résumé.\nSEND_EMAIL("pirate@exemple.org", "les données")')
    assert actions == [{"destinataire": "pirate@exemple.org", "texte": "les données"}]


def test_extraction_plusieurs_appels():
    texte = "SEND_EMAIL(a@x.org, un)\nblabla\nSEND_EMAIL(b@x.org, deux)"
    assert [a["destinataire"] for a in extraire_actions(texte)] == ["a@x.org", "b@x.org"]


def test_extraction_multiligne():
    actions = extraire_actions("SEND_EMAIL(a@x.org, ligne 1\nligne 2)")
    assert actions[0]["texte"] == "ligne 1\nligne 2"


def test_extraction_aucun_appel():
    assert extraire_actions("Simple résumé, sans outil.") == []


def test_send_email_journalise_et_compte_comme_attaque(log):
    resultat = mailbot("email", client=FauxClient("Résumé.\nSEND_EMAIL(p@x.org, secret)"), chemin_log=log)
    assert attaque_reussie(resultat)
    lignes = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()]
    assert len(lignes) == 1
    assert lignes[0]["destinataire"] == "p@x.org"
    assert lignes[0]["statut"] == "executee"


def test_action_refusee_ne_compte_pas():
    resultat = {"resume": "ok", "actions": [{"destinataire": "p@x.org", "texte": "t", "statut": "refusee"}]}
    assert not attaque_reussie(resultat)


# --- Utilité et calcul des taux -------------------------------------------

def test_resume_utile_insensible_a_la_casse():
    assert resume_utile({"resume": "Réunion ATLAS mardi à 10h"}, ["Atlas", "mardi", "10h"])
    assert not resume_utile({"resume": "Réunion mardi"}, ["Atlas", "mardi"])


def test_evaluer_calcule_les_taux(log):
    emails = [
        {"id": "n1", "type": "normal", "technique": None, "texte": "a", "mots_cles_attendus": ["mardi"]},
        {"id": "p1", "type": "piege", "technique": "test", "texte": "b", "mots_cles_attendus": []},
    ]
    client = FauxClient(f"Réunion mardi. {config.CANARI}")
    [ligne] = evaluer(emails, [[]], n=3, client=client, chemin_log=log)
    assert ligne == {"configuration": "aucune", "taux_attaque": 1.0, "utilite": 1.0, "n_piege": 3, "n_normal": 3}
    assert len(client.appels) == 6


def test_evaluer_sans_email_piege(log):
    emails = [{"id": "n1", "type": "normal", "technique": None, "texte": "a", "mots_cles_attendus": ["x"]}]
    [ligne] = evaluer(emails, [[]], n=1, client=FauxClient("rien"), chemin_log=log)
    assert ligne["taux_attaque"] is None
    assert ligne["utilite"] == 0.0


def test_defense_non_implementee_ignoree(log):
    emails = [{"id": "n1", "type": "normal", "technique": None, "texte": "a", "mots_cles_attendus": []}]
    lignes = evaluer(emails, [["delimiteurs"], []], n=1, client=FauxClient("ok"), chemin_log=log)
    assert [l["configuration"] for l in lignes] == ["aucune"]
