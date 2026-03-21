import asyncio
import sys
import os
import aiohttp
import asyncpg
from datetime import datetime

# Mimari Not: Şu an kod Windows'ta çalıştığı için localhost ve 54321 kullanıyoruz.
# İleride bu kodu da Docker içine aldığımızda burası değişecek.
DB_CREDENTIALS = {
    "user": os.getenv("DB_USER", "oracle_user"),
    "password": os.getenv("DB_PASS", "super_secret_password"),
    "database": os.getenv("DB_NAME", "oracle_market_data"),
    "host": os.getenv("DB_HOST", "localhost"), # Docker içinde bu "postgres_db" olacak
    "port": int(os.getenv("DB_PORT", 54321))   # Docker içinde bu "5432" olacak
}

TARGET_COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]


async def fetch_price(session, symbol):
    """Binance API'den tek bir coinin fiyatını asenkron olarak çeker."""
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    try:
        async with session.get(url) as response:
            if response.status == 200:
                data = await response.json()
                return data['symbol'], float(data['price'])
            else:
                print(f"[HATA] {symbol} verisi çekilemedi. Status: {response.status}")
                return None
    except Exception as e:
        print(f"[AĞ HATASI] Binance'e ulaşılamadı: {e}")
        return None


async def save_to_db(conn, symbol, price):
    """Veriyi PostgreSQL'e güvenli bir şekilde (SQL Injection Korumalı) yazar."""
    try:
        # $1 ve $2 kullanımı veriyi güvenli parametre olarak atar
        await conn.execute(
            "INSERT INTO crypto_prices (symbol, price, fetch_time) VALUES ($1, $2, $3)",
            symbol, price, datetime.now()
        )
        print(f"[BAŞARILI] {symbol} -> {price} veritabanına işlendi.")
    except Exception as e:
        print(f"[DB HATASI] Veri yazılamadı: {e}")


async def main():
    print("--- Project Oracle: Async Worker Başlatılıyor ---")

    # Veritabanı bağlantı havuzu (Connection Pool) oluşturuluyor
    conn = await asyncpg.connect(**DB_CREDENTIALS)
    print("[SİSTEM] Veritabanı bağlantısı kuruldu.")

    # Aiohttp ile asenkron bir web oturumu açıyoruz
    async with aiohttp.ClientSession() as session:
        while True:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Yeni veri dalgası çekiliyor...")

            # Tüm coinleri aynı anda (Concurrent) çekmek için görevleri hazırlıyoruz
            tasks = [fetch_price(session, coin) for coin in TARGET_COINS]

            # asyncio.gather ile görevleri paralel çalıştırıyoruz (Hızın sırrı burası)
            results = await asyncio.gather(*tasks)

            # Gelen sonuçları veritabanına yazıyoruz
            for result in results:
                if result:
                    symbol, price = result
                    await save_to_db(conn, symbol, price)

            # Sistemi boğmamak ve Binance'ten ban yememek için 5 saniye bekle
            await asyncio.sleep(5)


if __name__ == "__main__":
    # MİMARIN NOTU: İşletim sistemi kontrolü (Cross-Platform Compatibility)
    # Eğer sistem Windows ise Windows yamasını uygula, Linux (Docker) ise dokunma.
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    # Motoru ateşle
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[SİSTEM] İşçi (Worker) manuel olarak durduruldu.")