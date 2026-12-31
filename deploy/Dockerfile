# Furnit: one container with the API, the search models and the built front end.
FROM python:3.10-slim
RUN useradd -m -u 1000 user
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
USER user
ENV HOME=/home/user HF_HOME=/home/user/models PYTHONUNBUFFERED=1
COPY --chown=user models.py .
RUN HF_HUB_OFFLINE=0 python models.py
COPY --chown=user . .
RUN tar -xf photos.tar -C data && rm photos.tar
# Visitors' likes live here and are cleared when the host restarts.
ENV FURNIT_DB=/tmp/furnit.db HF_HUB_OFFLINE=1
EXPOSE 7860
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "7860", "--no-access-log"]
