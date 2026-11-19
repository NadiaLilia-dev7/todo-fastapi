"""Tests des routes de l'API, sur la base de test."""
from datetime import date
from typing import Any

from fastapi.testclient import TestClient

TACHE = {"titre": "Courses", "description": "Acheter du pain", "etat": "A faire", "dateEch": "2026-11-20"}


def creer(client: TestClient, **changements: str) -> dict[str, Any]:
    """Crée une tâche par l'API et renvoie la tâche créée."""
    reponse = client.post("/taches/", json={**TACHE, **changements})
    assert reponse.status_code == 201
    return reponse.json()


def test_racine(client: TestClient) -> None:
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert "message" in reponse.json()


def test_creer_une_tache(client: TestClient) -> None:
    reponse = client.post("/taches/", json=TACHE)
    assert reponse.status_code == 201
    tache = reponse.json()
    assert tache["id"] == 1
    assert tache["titre"] == "Courses"
    assert tache["dateCre"] == date.today().isoformat()


def test_creer_refuse_un_titre_vide(client: TestClient) -> None:
    reponse = client.post("/taches/", json={**TACHE, "titre": ""})
    assert reponse.status_code == 422


def test_creer_refuse_un_etat_inconnu(client: TestClient) -> None:
    reponse = client.post("/taches/", json={**TACHE, "etat": "Fini"})
    assert reponse.status_code == 422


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
    reponse = client.put(f"/taches/{tache['id']}", json={**TACHE, "etat": "Terminée"})
    assert reponse.status_code == 200
    assert reponse.json()["etat"] == "Terminée"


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
