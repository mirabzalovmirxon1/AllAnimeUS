# 🎌 Anime Telegram Bot

Majburiy obuna va anime katalogi tizimi bilan ishlaydi.

---

## 📁 Loyiha tuzilmasi

```
anime_bot/
├── bot.py              # Asosiy bot fayli
├── config.py           # Konfiguratsiya
├── database.py         # Ma'lumotlar bazasi modellari
├── crud.py             # Database operatsiyalari
├── subscription.py     # Obuna tekshirish
├── handlers/
│   ├── __init__.py
│   ├── user.py         # Foydalanuvchi handlerlari
│   └── admin.py        # Admin handlerlari
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example        # .env namunasi
└── .gitignore
```

---

## ⚙️ O'rnatish

### 1. Bot yarating
[@BotFather](https://t.me/BotFather) ga boring va yangi bot yarating. Token oling.

### 2. Admin ID olish
[@userinfobot](https://t.me/userinfobot) ga `/start` yuboring — sizning Telegram ID ni ko'rsatadi.

### 3. .env fayl yarating
```bash
cp .env.example .env
```
`.env` faylni tahrirlang:
```
BOT_TOKEN=your_bot_token_here
ADMIN_IDS=123456789
DATABASE_URL=sqlite+aiosqlite:////app/data/anime_bot.db
```

### 4. Botni kanalga qo'shing
- Botni kanalingizga **admin** sifatida qo'shing
- Kanal ID sini olish: [@username_to_id_bot](https://t.me/username_to_id_bot)

---

## 🚀 Ishga tushirish (Docker)

```bash
# Build qilish
docker-compose build

# Ishga tushirish
docker-compose up -d

# Loglarni ko'rish
docker-compose logs -f
```

---

## 🛠 Admin buyruqlari

Botga `/admin` yuboring. Admin panelida:

### 📢 Kanallar
- **Kanal qo'shish** — bot admin bo'lgan kanallarni qo'shing (3-4 ta)
- **Kanal o'chirish** — majburiy kanallarni o'chiring
- **Barcha kanallar** — ro'yxatni ko'ring

### 🎌 Animalar
1. **Anime qo'shish** → kod (AOT) + nom + tavsif
2. **Sezon qo'shish** → animeni tanlang → sezon raqami
3. **Epizod qo'shish** → sezonga epizodlar qo'shing
4. **Tahrirlash** — nom, kod, tavsifni o'zgartiring
5. **O'chirish** — animeni arxivlash

---

## 👤 Foydalanuvchi uchun

- `/start` — Botni ishga tushirish (obuna tekshiradi)
- Anime nomini yoki kodini yozing → natijalar chiqadi
- Animeni tanlang → sezonlar ko'rinadi
- Sezonni tanlang → epizodlar ro'yxati chiqadi

> ⚠️ Foydalanuvchilar hech qanday fayl yuklab ololmaydi — faqat ma'lumot ko'radi.

---

## 🔒 Xavfsizlik

- Faqat `.env` dagi `ADMIN_IDS` dagi foydalanuvchilar admin panel ishlatishi mumkin
- `.env` fayl `.gitignore` ga qo'shilgan — git ga tushmaydi
- Database `/app/data/` papkada Docker volumeda saqlanadi

---

## 📦 Yangilash

```bash
git pull
docker-compose build
docker-compose up -d
```
