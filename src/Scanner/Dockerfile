FROM python:3.12-slim
RUN pip install playwright
RUN playwright install --with-deps chromium
COPY scanner.py /app/scanner.py
WORKDIR /app
ENTRYPOINT ["python", "scanner.py"]