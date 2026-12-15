FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN python -m salary_bench seed

EXPOSE 8000
CMD ["uvicorn", "salary_bench.api:app", "--host", "0.0.0.0", "--port", "8000"]
