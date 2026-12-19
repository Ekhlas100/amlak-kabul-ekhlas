# رهنمای معاملات اخلاص — MVP

پلتفرم موبایل RTL برای املاک خیرخانه، کابل، با API مبتنی بر FastAPI و اپ Expo/React Native. شماره‌های رسمی دفتر: `0093787475816`، `0093788342180`، `0093785644100`.

## API

```bash
cd ikhlas-real-estate-platform
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload
```

تنظیمات اختیاری: `DATABASE_PATH` (پیش‌فرض `properties.db`)، `UPLOAD_DIR` (پیش‌فرض `uploads`) و `USD_TO_AFN` (پیش‌فرض `70`). تصاویر مجاز JPG، PNG و WebP تا ۱۰ MiB هستند. API مدیریت برای شبکهٔ مورد اعتماد دفتر طراحی شده؛ پیش از انتشار عمومی، احراز هویت مدیر و محدودسازی CORS را فعال کنید.

```bash
pytest -q
```

## موبایل

```bash
npm install
EXPO_PUBLIC_API_BASE_URL=http://<reachable-api-host>:8000 \
EXPO_PUBLIC_USD_TO_AFN=70 npm start
```

مقدار `EXPO_PUBLIC_API_BASE_URL` باید از موبایل/شبیه‌ساز قابل دسترسی باشد؛ `localhost` روی دستگاه واقعی به خود دستگاه اشاره می‌کند. تغییر نرخ در کلاینت فقط پیش‌نمایش است و نرخ سرور (`USD_TO_AFN`) مبنای تبدیل ذخیره‌شده است.

```bash
npm run typecheck
```

## API

- `GET /health`
- `GET /properties` با فیلترهای `category`، `district`، `deed`، `min_price_usd` و `max_price_usd`
- `GET /properties/{property_id}`
- `POST /properties`، `PATCH /properties/{property_id}` و `DELETE /properties/{property_id}`
- `POST /properties/{property_id}/images` با فیلدهای multipart به نام `images`
- فایل‌های ذخیره‌شده از `/uploads/{filename}` ارائه می‌شوند.

اطلاعات نقش‌های دفتر و فرایندهای حسابداری در [دفتر عملیات](docs/office-operations.md) آمده است.
