FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 APP_ENV=production
COPY requirements.txt requirements-cloud.txt ./
RUN pip install --no-cache-dir -r requirements-cloud.txt && useradd --create-home student
COPY isear.py server.py storage.py researcher.py speech.py locations.py survey.json ./
COPY static ./static
USER student
CMD ["python","server.py"]
