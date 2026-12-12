from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_catalog_service
from app.api.endpoints import router
from app.models.db_exceptions import (
    CatalogDatabaseError,
    ItemInUseError,
    RecordNotFoundError,
)


@pytest.fixture
def service_mock():
    return AsyncMock()


@pytest.fixture
def client(service_mock):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_catalog_service] = lambda: service_mock
    return TestClient(app)


# ---------- delete-item ----------


def test_delete_item_retorna_200_y_mensaje(client):
    response = client.delete("/catalog/delete-item/1")

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "message": "Se ha eliminado la bebida correctamente",
    }


def test_delete_item_llama_al_service_con_id_entero(client, service_mock):
    client.delete("/catalog/delete-item/42")

    service_mock.delete_item_catalog.assert_awaited_once_with(42)


def test_delete_item_id_no_numerico_retorna_422(client, service_mock):
    response = client.delete("/catalog/delete-item/abc")

    assert response.status_code == 422
    service_mock.delete_item_catalog.assert_not_awaited()


def test_delete_item_inexistente_retorna_404(client, service_mock):
    service_mock.delete_item_catalog.side_effect = RecordNotFoundError("no existe")

    response = client.delete("/catalog/delete-item/1")

    assert response.status_code == 404
    assert response.json()["detail"]["status"] == "warning"


def test_delete_item_en_uso_retorna_409(client, service_mock):
    service_mock.delete_item_catalog.side_effect = ItemInUseError("en uso")

    response = client.delete("/catalog/delete-item/1")

    assert response.status_code == 409
    assert response.json()["detail"]["status"] == "warning"


def test_delete_item_error_bd_retorna_500(client, service_mock):
    service_mock.delete_item_catalog.side_effect = CatalogDatabaseError("fallo")

    response = client.delete("/catalog/delete-item/1")

    assert response.status_code == 500
    assert response.json()["detail"]["status"] == "error"


# ---------- delete-menu-item ----------


def test_delete_menu_item_retorna_200_y_mensaje(client):
    response = client.delete("/catalog/delete-menu-item/2")

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "message": "Se ha eliminado la bebida del menú correctamente",
    }


def test_delete_menu_item_llama_al_service_con_id_entero(client, service_mock):
    client.delete("/catalog/delete-menu-item/9")

    service_mock.delete_cobot_catalog.assert_awaited_once_with(9)


def test_delete_menu_item_id_no_numerico_retorna_422(client, service_mock):
    response = client.delete("/catalog/delete-menu-item/abc")

    assert response.status_code == 422
    service_mock.delete_cobot_catalog.assert_not_awaited()


def test_delete_menu_item_inexistente_retorna_404(client, service_mock):
    service_mock.delete_cobot_catalog.side_effect = RecordNotFoundError("no existe")

    response = client.delete("/catalog/delete-menu-item/2")

    assert response.status_code == 404
    assert response.json()["detail"]["status"] == "warning"


def test_delete_menu_item_error_bd_retorna_500(client, service_mock):
    service_mock.delete_cobot_catalog.side_effect = CatalogDatabaseError("fallo")

    response = client.delete("/catalog/delete-menu-item/2")

    assert response.status_code == 500
    assert response.json()["detail"]["status"] == "error"
