# ServisFlow v2 tanıtım (demo) kurulumu: tek konteyner, SQLite, uydurma veri.
# Gerçek müşteri verisi için değildir; konteyner yeniden başlarsa veri sıfırlanır.
FROM node:22-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt pyproject.toml ./
COPY src/ src/
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir -e .
COPY deploy/ deploy/
COPY --from=frontend /app/frontend/dist frontend/dist
ENV SERVISFLOW_DB_URL=sqlite:////tmp/servisflow-demo.db \
    SERVISFLOW_LINK_KEY_FILE=/tmp/servisflow-link.key \
    PORT=8000
CMD ["sh", "deploy/start.sh"]
