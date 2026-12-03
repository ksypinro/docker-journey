FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd journey && mkdir data && chown journey data
COPY app.py greeting.txt ./
USER journey
ENV HOST=0.0.0.0
EXPOSE 8080
CMD ["python", "app.py"]
