# 1. TEMEL İMAJ: Python 3.12'nin hafif (slim) versiyonunu indiriyoruz. İşletim sistemi Linux Debian tabanlıdır.
FROM python:3.12-slim

# 2. ÇALIŞMA DİZİNİ: Docker içinde kendimize /app adında bir klasör yaratıyoruz. Artık buradayız.
WORKDIR /app

# 3. KOPYALAMA: Bilgisayarımızdaki requirements.txt dosyasını Docker'ın içindeki /app klasörüne kopyala.
COPY requirements.txt .

# 4. KURULUM: Gerekli kütüphaneleri (aiohttp, asyncpg) Docker'ın içine kur.
# --no-cache-dir komutu kalıntı bırakmamasını (imajın küçük olmasını) sağlar.
RUN pip install --no-cache-dir -r requirements.txt

# 5. KOPYALAMA 2: Bilgisayarımızdaki worker.py dosyasını Docker'ın içine kopyala.
COPY worker.py .

# 6. ÇALIŞTIRMA EMRİ: Container ayağa kalktığında terminale "python worker.py" yaz.
CMD ["python", "worker.py"]