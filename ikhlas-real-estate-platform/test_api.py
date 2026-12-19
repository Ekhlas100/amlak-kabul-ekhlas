from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import OFFICIAL_CONTACTS, create_app


@pytest.fixture
def client(tmp_path: Path):
    api = create_app(tmp_path / "properties.sqlite3", tmp_path / "uploads")
    with TestClient(api) as test_client:
        yield test_client


def create_property(client: TestClient, **overrides):
    payload = {
        "title": "خانه فروشی در خیرخانه",
        "category": "فروشی",
        "district": "خیرخانه",
        "deed": "قباله شرعی",
        "priceUsd": 100000,
        "description": "خانه دو منزله",
        "contact": OFFICIAL_CONTACTS[0],
    }
    payload.update(overrides)
    return client.post("/properties", json=payload)


def test_health_and_create_converts_usd_to_afn(client: TestClient):
    assert client.get("/health").json() == {"status": "ok"}

    response = create_property(client)

    assert response.status_code == 201
    record = response.json()
    assert record["priceAfn"] == 7_000_000
    assert record["images"] == []
    assert record["contact"] == OFFICIAL_CONTACTS[0]


def test_list_filters_and_property_detail(client: TestClient):
    matching = create_property(client).json()
    create_property(
        client,
        title="آپارتمان کرایی",
        category="کرایی",
        district="تایمنی",
        deed="عرفی",
        priceUsd=600,
    )

    filtered = client.get(
        "/properties",
        params={
            "category": "فروشی",
            "district": "خیرخانه",
            "deed": "قباله شرعی",
            "min_price_usd": 90000,
            "max_price_usd": 110000,
        },
    )
    assert filtered.status_code == 200
    assert [record["id"] for record in filtered.json()] == [matching["id"]]
    assert client.get(f"/properties/{matching['id']}").json()["title"] == matching["title"]


def test_upload_images_and_serve_them(client: TestClient):
    property_id = create_property(client).json()["id"]

    response = client.post(
        f"/properties/{property_id}/images",
        files=[("images", ("../../outside.jpg", b"\xff\xd8\xfftest", "image/jpeg"))],
    )

    assert response.status_code == 200
    image_url = response.json()["images"][0]
    assert image_url.startswith("/uploads/")
    assert "/" not in image_url.removeprefix("/uploads/")
    served = client.get(image_url)
    assert served.status_code == 200
    assert served.content == b"\xff\xd8\xfftest"


@pytest.mark.parametrize("filename", ["house.gif", "../../outside.exe", "picture"])
def test_upload_rejects_unsupported_extensions(client: TestClient, filename: str):
    property_id = create_property(client).json()["id"]

    response = client.post(
        f"/properties/{property_id}/images",
        files=[("images", (filename, b"image", "image/jpeg"))],
    )

    assert response.status_code == 400
    assert client.get(f"/properties/{property_id}").json()["images"] == []


def test_update_recalculates_afn_and_delete_removes_property_and_images(client: TestClient):
    record = create_property(client).json()
    uploaded = client.post(
        f"/properties/{record['id']}/images",
        files=[("images", ("house.png", b"\x89PNG\r\n\x1a\ntest", "image/png"))],
    ).json()
    image_url = uploaded["images"][0]

    updated = client.patch(
        f"/properties/{record['id']}",
        json={"priceUsd": 125000, "district": "کارته پروان"},
    )
    assert updated.status_code == 200
    assert updated.json()["priceAfn"] == 8_750_000
    assert updated.json()["district"] == "کارته پروان"
    assert updated.json()["images"] == [image_url]

    assert client.delete(f"/properties/{record['id']}").status_code == 204
    assert client.get(f"/properties/{record['id']}").status_code == 404
    assert client.get(image_url).status_code == 404


def test_missing_property_endpoints_return_404(client: TestClient):
    assert client.get("/properties/999").status_code == 404
    assert client.patch("/properties/999", json={"title": "missing"}).status_code == 404
    assert client.delete("/properties/999").status_code == 404
    response = client.post(
        "/properties/999/images",
        files=[("images", ("house.jpg", b"\xff\xd8\xfftest", "image/jpeg"))],
    )
    assert response.status_code == 404
