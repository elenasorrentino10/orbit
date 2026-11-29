FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
COPY data ./data
ENV ORBIT_DATA_DIR=/app/data/demo ORBIT_DB=/app/var/orbit.sqlite
EXPOSE 8000
CMD ["uvicorn", "orbit.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
