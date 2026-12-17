# ServisFlow v2 tanıtım yayını (Render, ücretsiz plan): tek konteyner, tek süreç.
# Veritabanı konteynerin geçici diskinde; konteyner yeniden başlarsa veri demo
# verisine döner. Gerçek müşteri verisi için değildir.
# Derleme bağlamı deponun köküdür: Render'da Dockerfile Path = ./render/Dockerfile
FROM node:22-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
# httpx: seed.py demo iş emirlerini uygulamanın kendi API'sinden yükler (TestClient).
RUN pip install --no-cache-dir -r requirements.txt httpx==0.29.0
COPY src/ src/
COPY render/ render/
COPY --from=frontend /app/frontend/dist frontend/dist
ENV PYTHONPATH=/app/src PYTHONUTF8=1 PORT=10000
EXPOSE 10000
# Tek süreç: oturumlar ve veri tek veritabanında kalır (--workers verilmez).
CMD ["sh", "-c", "exec uvicorn --app-dir render app:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
