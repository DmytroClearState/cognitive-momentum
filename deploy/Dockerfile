FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY mvp/ ./mvp/
COPY landing/ ./landing/
COPY gen_invite.py verify_e2e.py ./
EXPOSE 8766
CMD ["python3", "mvp/app.py"]
