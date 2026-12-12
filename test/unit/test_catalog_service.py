from unittest.mock import AsyncMock

import pytest

from app.services.catalog_service import CatalogService


@pytest.fixture
def repo_mock():
    return AsyncMock()


@pytest.fixture
def service(repo_mock):
    return CatalogService(repo_mock)


@pytest.mark.asyncio
async def test_delete_item_catalog_delega_al_repositorio(service, repo_mock):
    await service.delete_item_catalog(3)

    repo_mock.delete_item_catalog.assert_awaited_once_with(3)


@pytest.mark.asyncio
async def test_delete_cobot_catalog_delega_al_repositorio(service, repo_mock):
    await service.delete_cobot_catalog(5)

    repo_mock.delete_cobot_catalog.assert_awaited_once_with(5)


@pytest.mark.asyncio
async def test_delete_propaga_el_error_del_repositorio(service, repo_mock):
    repo_mock.delete_item_catalog.side_effect = RuntimeError("fallo")

    with pytest.raises(RuntimeError, match="fallo"):
        await service.delete_item_catalog(3)
