from httpx import AsyncClient


async def test_dashboard_groups_taches_by_statut_and_priorite(
    client: AsyncClient, auth_headers: dict
):
    # AC-008
    await client.post(
        "/taches/",
        json={"titre": "T1", "statut": "termine", "priorite": "haute"},
        headers=auth_headers,
    )
    await client.post(
        "/taches/",
        json={"titre": "T2", "statut": "termine", "priorite": "basse"},
        headers=auth_headers,
    )

    response = await client.get("/dashboard/", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()

    statut_counts = {row["statut"]: row["count"] for row in body["taches_par_statut"]}
    assert statut_counts["termine"] == 2
    assert statut_counts["a_faire"] == 0

    priorite_counts = {row["priorite"]: row["count"] for row in body["taches_par_priorite"]}
    assert priorite_counts["haute"] == 1
    assert priorite_counts["basse"] == 1


async def test_dashboard_only_counts_own_items_for_standard_user(
    client: AsyncClient, auth_headers: dict, admin_headers: dict
):
    await client.post("/taches/", json={"titre": "Admin task"}, headers=admin_headers)
    await client.post("/taches/", json={"titre": "User task"}, headers=auth_headers)

    response = await client.get("/dashboard/", headers=auth_headers)
    total = sum(row["count"] for row in response.json()["taches_par_statut"])
    assert total == 1


async def test_admin_can_view_aggregated_dashboard(
    client: AsyncClient, auth_headers: dict, admin_headers: dict
):
    # FR-026
    await client.post("/taches/", json={"titre": "Admin task"}, headers=admin_headers)
    await client.post("/taches/", json={"titre": "User task"}, headers=auth_headers)

    response = await client.get("/dashboard/?all_users=true", headers=admin_headers)
    total = sum(row["count"] for row in response.json()["taches_par_statut"])
    assert total == 2


async def test_dashboard_groups_entreprises_by_tranche_and_activite(
    client: AsyncClient, auth_headers: dict
):
    # FR-038
    await client.post(
        "/entreprises/",
        json={
            "nom": "Acme",
            "siren_siret": "111111111",
            "tranche_effectif": "10 à 19 salariés",
            "activite": "Conseil",
        },
        headers=auth_headers,
    )
    await client.post(
        "/entreprises/",
        json={
            "nom": "Globex",
            "siren_siret": "222222222",
            "tranche_effectif": "10 à 19 salariés",
            "activite": "Conseil",
        },
        headers=auth_headers,
    )
    await client.post(
        "/entreprises/",
        json={
            "nom": "Initech",
            "siren_siret": "333333333",
            "tranche_effectif": "10 à 19 salariés",
            "activite": "Informatique",
        },
        headers=auth_headers,
    )

    response = await client.get("/dashboard/", headers=auth_headers)
    groups = response.json()["entreprises_par_tranche_et_activite"]
    assert len(groups) == 1
    tranche_group = groups[0]
    assert tranche_group["tranche_effectif"] == "10 à 19 salariés"
    assert tranche_group["count"] == 3

    activite_counts = {a["activite"]: a["count"] for a in tranche_group["activites"]}
    assert activite_counts["Conseil"] == 2
    assert activite_counts["Informatique"] == 1

    # FR-040 : trié par nombre décroissant d'entreprises
    assert [a["activite"] for a in tranche_group["activites"]] == ["Conseil", "Informatique"]


async def test_dashboard_entreprise_breakdown_sorts_activites_alphabetically_on_tie(
    client: AsyncClient, auth_headers: dict
):
    # EC-008 : à égalité de nombre, ordre alphabétique, "Non renseigné" en dernier
    await client.post(
        "/entreprises/",
        json={"nom": "Zêta", "siren_siret": "111111111", "activite": "Zoologie"},
        headers=auth_headers,
    )
    await client.post(
        "/entreprises/",
        json={"nom": "Alpha", "siren_siret": "222222222", "activite": "Agriculture"},
        headers=auth_headers,
    )
    await client.post(
        "/entreprises/",
        json={"nom": "Sans activité", "siren_siret": "333333333"},
        headers=auth_headers,
    )

    response = await client.get("/dashboard/", headers=auth_headers)
    tranche_group = response.json()["entreprises_par_tranche_et_activite"][0]
    assert [a["activite"] for a in tranche_group["activites"]] == [
        "Agriculture",
        "Zoologie",
        None,
    ]


async def test_dashboard_entreprise_breakdown_groups_missing_values_as_non_renseigne(
    client: AsyncClient, auth_headers: dict
):
    # FR-039, AC-012, EC-007
    await client.post(
        "/entreprises/",
        json={"nom": "Sans infos", "siren_siret": "444444444"},
        headers=auth_headers,
    )

    response = await client.get("/dashboard/", headers=auth_headers)
    groups = response.json()["entreprises_par_tranche_et_activite"]
    assert len(groups) == 1
    assert groups[0]["tranche_effectif"] is None
    assert groups[0]["count"] == 1
    assert groups[0]["activites"] == [{"activite": None, "count": 1}]


async def test_dashboard_entreprise_breakdown_only_counts_own_entreprises_for_standard_user(
    client: AsyncClient, auth_headers: dict, admin_headers: dict
):
    await client.post(
        "/entreprises/",
        json={"nom": "Admin Co", "siren_siret": "555555555"},
        headers=admin_headers,
    )
    await client.post(
        "/entreprises/",
        json={"nom": "User Co", "siren_siret": "666666666"},
        headers=auth_headers,
    )

    response = await client.get("/dashboard/", headers=auth_headers)
    total = sum(g["count"] for g in response.json()["entreprises_par_tranche_et_activite"])
    assert total == 1


async def test_dashboard_entreprise_breakdown_admin_always_sees_all(
    client: AsyncClient, auth_headers: dict, admin_headers: dict
):
    # FR-004 — pas de bascule all_users pour ce widget, à la différence des tâches/objectifs
    await client.post(
        "/entreprises/",
        json={"nom": "Admin Co", "siren_siret": "777777777"},
        headers=admin_headers,
    )
    await client.post(
        "/entreprises/",
        json={"nom": "User Co", "siren_siret": "888888888"},
        headers=auth_headers,
    )

    response = await client.get("/dashboard/", headers=admin_headers)
    total = sum(g["count"] for g in response.json()["entreprises_par_tranche_et_activite"])
    assert total == 2
