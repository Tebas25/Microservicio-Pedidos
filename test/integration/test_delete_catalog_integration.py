import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import text

from app.api.dependencies import get_catalog_service
from app.api.endpoints import router
from app.repositories.catalog_respository import CatalogRepository  # ajusta
from app.services.catalog_service import CatalogService  # ajusta


@pytest.fixture
def repo(db_session):
    return CatalogRepository(db_session)  # ajusta si el constructor es distinto


@pytest_asyncio.fixture
async def api(db_session, repo):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_catalog_service] = lambda: CatalogService(
        repo
    )  # ajusta

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def _scalar(session, sql, **params):
    result = await session.execute(text(sql), params)
    return result.scalar()


@pytest_asyncio.fixture
async def ids(seed_data, db_session):
    id_item = await _scalar(
        db_session, "SELECT id_item FROM catalog_item WHERE nombre_item = 'Mojito'"
    )
    id_cobot_catalog = await _scalar(
        db_session,
        "SELECT id_cobot_catalog FROM cobot_catalog WHERE id_item = :i",
        i=id_item,
    )
    await db_session.rollback()  # cierra la transacción implícita del SELECT
    return {"id_item": id_item, "id_cobot_catalog": id_cobot_catalog}


# ---------- delete-menu-item (cobot_catalog) ----------


@pytest.mark.asyncio
async def test_delete_menu_item_elimina_el_registro(api, db_session, ids):
    response = await api.delete(f"/catalog/delete-menu-item/{ids['id_cobot_catalog']}")

    assert response.status_code == 200
    assert response.json()["status"] == "success"

    # Verifica que el DELETE quedó confirmado (este es el bug del ROLLBACK silencioso)
    remaining = await _scalar(
        db_session,
        "SELECT COUNT(*) FROM cobot_catalog WHERE id_cobot_catalog = :i",
        i=ids["id_cobot_catalog"],
    )
    assert remaining == 0


@pytest.mark.asyncio
async def test_delete_menu_item_no_borra_el_item_maestro(api, db_session, ids):
    await api.delete(f"/catalog/delete-menu-item/{ids['id_cobot_catalog']}")

    item_count = await _scalar(
        db_session,
        "SELECT COUNT(*) FROM catalog_item WHERE id_item = :i",
        i=ids["id_item"],
    )
    assert item_count == 1


@pytest.mark.asyncio
async def test_delete_menu_item_inexistente_retorna_404(api, ids):
    response = await api.delete("/catalog/delete-menu-item/999999")

    assert response.status_code == 404
    assert response.json()["detail"]["status"] == "warning"


# ---------- delete-item (catalog_item) ----------


@pytest.mark.asyncio
async def test_delete_item_elimina_el_registro(api, db_session, ids):
    # Primero se quita la asignación al cobot, si no la FK impide borrar el item
    await api.delete(f"/catalog/delete-menu-item/{ids['id_cobot_catalog']}")

    response = await api.delete(f"/catalog/delete-item/{ids['id_item']}")

    assert response.status_code == 200
    remaining = await _scalar(
        db_session,
        "SELECT COUNT(*) FROM catalog_item WHERE id_item = :i",
        i=ids["id_item"],
    )
    assert remaining == 0


@pytest.mark.asyncio
async def test_delete_item_asignado_a_cobot_retorna_409_y_no_borra(
    api, db_session, ids
):
    response = await api.delete(f"/catalog/delete-item/{ids['id_item']}")

    assert response.status_code == 409
    assert response.json()["detail"]["status"] == "warning"

    remaining = await _scalar(
        db_session,
        "SELECT COUNT(*) FROM catalog_item WHERE id_item = :i",
        i=ids["id_item"],
    )
    assert remaining == 1


@pytest.mark.asyncio
async def test_delete_item_inexistente_retorna_404(api):
    response = await api.delete("/catalog/delete-item/999999")

    assert response.status_code == 404
    assert response.json()["detail"]["status"] == "warning"
