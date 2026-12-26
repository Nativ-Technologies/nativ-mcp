FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
WORKDIR /app
COPY pyproject.toml README.md requirements-hosted.txt ./
RUN pip install --no-cache-dir --require-hashes -r requirements-hosted.txt
COPY src ./src
# The base image comes without compiled files. Without them, every new instance
# compiles the standard library again before it can answer.
RUN pip install --no-cache-dir --no-deps '.[hosted]' \
    && python -m compileall -q "$(python -c 'import os; print(os.path.dirname(os.__file__))')" \
    && useradd --create-home --uid 10001 nativ
USER nativ
EXPOSE 8080
CMD ["nativ-mcp-http"]
