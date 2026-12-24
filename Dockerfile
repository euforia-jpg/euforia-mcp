FROM python:3.12-slim
WORKDIR /app
COPY server.py tours.json ./
ENV PORT=8000
EXPOSE 8000
CMD ["python3", "server.py"]
