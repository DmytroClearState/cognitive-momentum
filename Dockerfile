FROM python:3.12-slim
WORKDIR /app
COPY . /app
ENV PORT=8766
EXPOSE 8766
CMD ["python3", "mvp/app.py"]
