import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated, Iterator, List, Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field


BASE_DIR = Path(__file__).resolve().parent
USD_TO_AFN = float(os.getenv("USD_TO_AFN", "70"))
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024
OFFICIAL_CONTACTS = ("0093787475816", "0093788342180", "0093785644100")


class PropertyFields(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(min_length=1, max_length=160)
    category: str = Field(min_length=1, max_length=80)
    district: str = Field(min_length=1, max_length=100)
    deed: str = Field(min_length=1, max_length=80)
    price_usd: float = Field(alias="priceUsd", ge=0)
    description: str = Field(default="", max_length=4000)
    contact: str = Field(default=OFFICIAL_CONTACTS[0], min_length=3, max_length=32)


class PropertyCreate(PropertyFields):
    pass


class PropertyUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    category: Optional[str] = Field(default=None, min_length=1, max_length=80)
    district: Optional[str] = Field(default=None, min_length=1, max_length=100)
    deed: Optional[str] = Field(default=None, min_length=1, max_length=80)
    price_usd: Optional[float] = Field(default=None, alias="priceUsd", ge=0)
    description: Optional[str] = Field(default=None, max_length=4000)
    contact: Optional[str] = Field(default=None, min_length=3, max_length=32)


class PropertyRecord(PropertyFields):
    id: int
    price_afn: float = Field(alias="priceAfn")
    images: List[str] = Field(default_factory=list)


def create_app(
    database_path: Path | str | None = None,
    upload_dir: Path | str | None = None,
) -> FastAPI:
    db_path = Path(database_path or os.getenv("DATABASE_PATH", BASE_DIR / "properties.db"))
    media_dir = Path(upload_dir or os.getenv("UPLOAD_DIR", BASE_DIR / "uploads"))
    db_path.parent.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect() -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    with connect() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS properties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                district TEXT NOT NULL,
                deed TEXT NOT NULL,
                price_usd REAL NOT NULL,
                price_afn REAL NOT NULL,
                description TEXT NOT NULL,
                contact TEXT NOT NULL,
                images TEXT NOT NULL DEFAULT '[]'
            )"""
        )

    api = FastAPI(title="Ekhlas Real Estates API", version="1.0.0")
    api.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def to_record(row: sqlite3.Row) -> PropertyRecord:
        data = dict(row)
        data["images"] = json.loads(data["images"])
        return PropertyRecord.model_validate(data)

    def get_row(property_id: int) -> sqlite3.Row:
        with connect() as connection:
            row = connection.execute(
                "SELECT * FROM properties WHERE id = ?", (property_id,)
            ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Property not found")
        return row

    def save_fields(fields: dict, existing: Optional[sqlite3.Row] = None) -> dict:
        current = dict(existing) if existing else {}
        current.update(fields)
        if "price_usd" in fields:
            current["price_afn"] = round(fields["price_usd"] * USD_TO_AFN, 2)
        return current

    @api.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @api.get("/properties", response_model=List[PropertyRecord])
    def list_properties(
        category: Optional[str] = None,
        district: Optional[str] = None,
        deed: Optional[str] = None,
        min_price_usd: Optional[float] = Query(default=None, ge=0),
        max_price_usd: Optional[float] = Query(default=None, ge=0),
    ) -> List[PropertyRecord]:
        if min_price_usd is not None and max_price_usd is not None and min_price_usd > max_price_usd:
            raise HTTPException(status_code=422, detail="Minimum price exceeds maximum price")
        clauses = []
        values = []
        for column, value in (("category", category), ("district", district), ("deed", deed)):
            if value is not None:
                clauses.append(f"{column} = ?")
                values.append(value)
        if min_price_usd is not None:
            clauses.append("price_usd >= ?")
            values.append(min_price_usd)
        if max_price_usd is not None:
            clauses.append("price_usd <= ?")
            values.append(max_price_usd)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with connect() as connection:
            rows = connection.execute(
                f"SELECT * FROM properties{where} ORDER BY id DESC", values
            ).fetchall()
        return [to_record(row) for row in rows]

    @api.get("/properties/{property_id}", response_model=PropertyRecord)
    def property_detail(property_id: int) -> PropertyRecord:
        return to_record(get_row(property_id))

    @api.post("/properties", response_model=PropertyRecord, status_code=201)
    def create_property(payload: PropertyCreate) -> PropertyRecord:
        fields = payload.model_dump()
        values = save_fields(fields)
        with connect() as connection:
            cursor = connection.execute(
                """INSERT INTO properties
                   (title, category, district, deed, price_usd, price_afn, description, contact, images)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, '[]')""",
                tuple(values[key] for key in (
                    "title", "category", "district", "deed", "price_usd",
                    "price_afn", "description", "contact"
                )),
            )
            row = connection.execute(
                "SELECT * FROM properties WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        return to_record(row)

    @api.patch("/properties/{property_id}", response_model=PropertyRecord)
    def update_property(property_id: int, payload: PropertyUpdate) -> PropertyRecord:
        existing = get_row(property_id)
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            return to_record(existing)
        values = save_fields(updates, existing)
        columns = list(updates)
        if "price_usd" in updates:
            columns.append("price_afn")
        assignments = ", ".join(f"{column} = ?" for column in columns)
        parameters = [values[column] for column in columns] + [property_id]
        with connect() as connection:
            connection.execute(
                f"UPDATE properties SET {assignments} WHERE id = ?", parameters
            )
            row = connection.execute(
                "SELECT * FROM properties WHERE id = ?", (property_id,)
            ).fetchone()
        return to_record(row)

    @api.delete("/properties/{property_id}", status_code=204)
    def delete_property(property_id: int) -> None:
        row = get_row(property_id)
        with connect() as connection:
            connection.execute("DELETE FROM properties WHERE id = ?", (property_id,))
        for image in json.loads(row["images"]):
            image_path = (media_dir / Path(image).name).resolve()
            if image_path.parent == media_dir.resolve() and image_path.is_file():
                image_path.unlink()

    @api.post("/properties/{property_id}/images", response_model=PropertyRecord)
    async def upload_property_images(
        property_id: int,
        images: Annotated[List[UploadFile], File(min_length=1)],
    ) -> PropertyRecord:
        existing = get_row(property_id)
        prepared = []
        for image in images:
            extension = Path(image.filename or "").suffix.lower()
            if extension not in ALLOWED_IMAGE_EXTENSIONS:
                raise HTTPException(status_code=400, detail="Unsupported image extension")
            content = await image.read(MAX_IMAGE_SIZE_BYTES + 1)
            if not content:
                raise HTTPException(status_code=400, detail="Image file is empty")
            if len(content) > MAX_IMAGE_SIZE_BYTES:
                raise HTTPException(status_code=413, detail="Image exceeds 10 MB limit")
            prepared.append((f"{uuid.uuid4().hex}{extension}", content))

        stored_paths = []
        try:
            for filename, content in prepared:
                target = (media_dir / filename).resolve()
                if target.parent != media_dir.resolve():
                    raise HTTPException(status_code=400, detail="Invalid image path")
                target.write_bytes(content)
                stored_paths.append(f"/uploads/{filename}")
            updated_images = json.loads(existing["images"]) + stored_paths
            with connect() as connection:
                connection.execute(
                    "UPDATE properties SET images = ? WHERE id = ?",
                    (json.dumps(updated_images), property_id),
                )
                row = connection.execute(
                    "SELECT * FROM properties WHERE id = ?", (property_id,)
                ).fetchone()
        except Exception:
            for filename, _ in prepared:
                (media_dir / filename).unlink(missing_ok=True)
            raise
        return to_record(row)

    api.mount("/uploads", StaticFiles(directory=media_dir), name="uploads")
    return api


app = create_app()
