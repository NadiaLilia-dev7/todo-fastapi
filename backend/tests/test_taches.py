"""Tests des routes de l'API, sur la base de test."""
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db import database

TACHE = {"titre": "Courses", "description": "Acheter du pain", "etat": "a_faire", "date_echeance": "2026-11-20"}
# Les champs exacts d'une tâche dans le JSON de l'API : ni plus, ni moins
CHAMPS_TACHE = {"id", "titre", "description", "etat", "date_echeance", "date_creation", "date_maj"}


def creer(client: TestClient, **changements: Any) -> dict[str, Any]:
    """Crée une tâche par l'API et renvoie la tâche créée."""
    reponse = client.post("/taches/", json={**TACHE, **changements})
    assert reponse.status_code == 201
    return reponse.json()


def instant_utc(texte: str) -> datetime:
    """Lit un horodatage du JSON et vérifie qu'il porte son décalage UTC (+00:00 ou Z)."""
    instant = datetime.fromisoformat(texte)
    assert instant.utcoffset() == timedelta(0), f"horodatage sans décalage UTC : {texte}"
    return instant


def test_racine(client: TestClient) -> None:
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert "message" in reponse.json()


def test_creer_une_tache(client: TestClient) -> None:
    avant = datetime.now(timezone.utc)
    reponse = client.post("/taches/", json=TACHE)
    apres = datetime.now(timezone.utc)
    assert reponse.status_code == 201
    tache = reponse.json()
    assert tache["id"] == 1
    assert tache["titre"] == "Courses"
    assert tache["etat"] == "a_faire"
    assert tache["date_echeance"] == "2026-11-20"
    # Un instant UTC écrit par le serveur : comparé à une fenêtre autour de « maintenant », jamais à une valeur exacte
    assert avant - timedelta(seconds=1) <= instant_utc(tache["date_creation"]) <= apres + timedelta(seconds=1)
    assert tache["date_maj"] == tache["date_creation"]


def test_les_horodatages_du_json_portent_leur_decalage(client: TestClient) -> None:
    tache = creer(client)
    for champ in ("date_creation", "date_maj"):
        instant_utc(tache[champ])


def test_le_client_ne_peut_pas_imposer_les_dates_du_serveur(client: TestClient) -> None:
    for champ in ("date_creation", "date_maj"):
        reponse = client.post("/taches/", json={**TACHE, champ: "2001-01-01T00:00:00+00:00"})
        assert reponse.status_code == 422, champ
        assert reponse.json()["detail"][0]["type"] == "extra_forbidden"


def test_un_champ_inconnu_est_refuse_au_lieu_d_etre_ignore(client: TestClient) -> None:
    """Une faute de nom de champ (« Description ») ne doit pas faire perdre la donnée sans erreur."""
    sans_description = {k: v for k, v in TACHE.items() if k != "description"}
    reponse = client.post("/taches/", json={**sans_description, "Description": "perdue"})
    assert reponse.status_code == 422
    assert reponse.json()["detail"][0]["type"] == "extra_forbidden"
    tache = creer(client)
    reponse = client.put(f"/taches/{tache['id']}", json={**TACHE, "Description": "perdue"})
    assert reponse.status_code == 422


def test_la_description_est_facultative(client: TestClient) -> None:
    reponse = client.post("/taches/", json={k: v for k, v in TACHE.items() if k != "description"})
    assert reponse.status_code == 201
    assert reponse.json()["description"] is None


def test_creer_refuse_une_description_vide(client: TestClient) -> None:
    reponse = client.post("/taches/", json={**TACHE, "description": ""})
    assert reponse.status_code == 422


def test_creer_refuse_un_titre_vide(client: TestClient) -> None:
    reponse = client.post("/taches/", json={**TACHE, "titre": ""})
    assert reponse.status_code == 422


def test_creer_refuse_un_etat_inconnu(client: TestClient) -> None:
    for etat in ("Fini", "A faire"):
        reponse = client.post("/taches/", json={**TACHE, "etat": etat})
        assert reponse.status_code == 422, etat


def test_lister_les_taches_triees_par_id(client: TestClient) -> None:
    creer(client, titre="Première")
    creer(client, titre="Deuxième")
    reponse = client.get("/taches/")
    assert reponse.status_code == 200
    assert [t["titre"] for t in reponse.json()] == ["Première", "Deuxième"]


def test_lire_une_tache(client: TestClient) -> None:
    tache = creer(client)
    reponse = client.get(f"/taches/{tache['id']}")
    assert reponse.status_code == 200
    assert reponse.json()["titre"] == "Courses"


def test_lire_une_tache_absente_renvoie_404(client: TestClient) -> None:
    reponse = client.get("/taches/999")
    assert reponse.status_code == 404
    assert reponse.json() == {"detail": "Tâche introuvable"}


def test_modifier_une_tache(client: TestClient) -> None:
    tache = creer(client)
    reponse = client.put(f"/taches/{tache['id']}", json={**TACHE, "etat": "terminee"})
    assert reponse.status_code == 200
    modifiee = reponse.json()
    assert modifiee["etat"] == "terminee"
    assert modifiee["date_creation"] == tache["date_creation"]
    assert instant_utc(modifiee["date_maj"]) >= instant_utc(tache["date_maj"])


def test_modifier_une_tache_absente_renvoie_404(client: TestClient) -> None:
    reponse = client.put("/taches/999", json=TACHE)
    assert reponse.status_code == 404


def test_supprimer_une_tache(client: TestClient) -> None:
    tache = creer(client)
    reponse = client.delete(f"/taches/{tache['id']}")
    assert reponse.status_code == 200
    assert client.get(f"/taches/{tache['id']}").status_code == 404


def test_supprimer_une_tache_absente_renvoie_404(client: TestClient) -> None:
    reponse = client.delete("/taches/999")
    assert reponse.status_code == 404


@pytest.mark.parametrize("colonne, valeur", [("etat", "'A faire'"), ("titre", "NULL")])
def test_la_base_refuse_une_valeur_interdite(client: TestClient, colonne: str, valeur: str) -> None:
    """La contrainte sur l'état et les NOT NULL protègent la base, même sans passer par l'API."""
    valeurs = {"titre": "'x'", "etat": "'a_faire'", colonne: valeur}
    with pytest.raises(IntegrityError), database.engine.begin() as connexion:
        connexion.execute(text(
            "INSERT INTO tache (titre, etat, date_echeance, date_creation, date_maj) "
            f"VALUES ({valeurs['titre']}, {valeurs['etat']}, '2026-11-20', now(), now())"
        ))


def test_chaque_route_renvoie_exactement_les_champs_d_une_tache(client: TestClient) -> None:
    tache = creer(client)
    reponses = [
        tache,
        client.get(f"/taches/{tache['id']}").json(),
        client.put(f"/taches/{tache['id']}", json=TACHE).json(),
        *client.get("/taches/").json(),
        client.delete(f"/taches/{tache['id']}").json(),
    ]
    for reponse in reponses:
        assert set(reponse) == CHAMPS_TACHE


def test_le_contrat_openapi_decrit_chaque_reponse(client: TestClient) -> None:
    contrat = client.get("/openapi.json").json()
    chemins = contrat["paths"]
    schema = "#/components/schemas/TacheLecture"

    def schema_reponse(chemin: str, methode: str, code: str) -> dict[str, Any]:
        return chemins[chemin][methode]["responses"][code]["content"]["application/json"]["schema"]

    assert schema_reponse("/taches/", "get", "200")["items"]["$ref"] == schema
    for chemin, methode, code in [("/taches/", "post", "201"), ("/taches/{tache_id}", "get", "200"),
                                  ("/taches/{tache_id}", "put", "200"), ("/taches/{tache_id}", "delete", "200")]:
        assert schema_reponse(chemin, methode, code)["$ref"] == schema
    for methode in ("get", "put", "delete"):
        assert "404" in chemins["/taches/{tache_id}"][methode]["responses"]
    assert set(contrat["components"]["schemas"]["TacheLecture"]["properties"]) == CHAMPS_TACHE


def test_la_description_de_l_api_n_est_pas_indentee(client: TestClient) -> None:
    """En Markdown, une ligne qui commence par 4 espaces s'affiche comme du code dans /docs."""
    description = client.get("/openapi.json").json()["info"]["description"]
    assert "- Lister les tâches" in description.splitlines()
    assert not any(ligne.startswith("    ") for ligne in description.splitlines())
