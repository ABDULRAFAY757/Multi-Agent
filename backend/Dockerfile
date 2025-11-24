# FROM python:3.10-slim

# ENV PYTHONDONTWRITEBYTECODE=1
# ENV PYTHONUNBUFFERED=1

# WORKDIR /app

# # Copy requirements and install dependencies
# COPY requirements.txt /app/
# RUN pip install --no-cache-dir -r requirements.txt

# # Copy the entire backend directory structure
# COPY . /app/

# # Set PYTHONPATH so backend modules can be imported
# ENV PYTHONPATH=/app

# EXPOSE 8000

# ENV HOST=0.0.0.0
# ENV PORT=8000

# # Run from the app package directly since we're already in /app
# CMD ["python", "-m", "app"]
FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Copy requirements and install dependencies
COPY backend/requirements.txt /app/

RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire backend directory structure
COPY . /app/

# Set PYTHONPATH so backend modules can be imported
ENV PYTHONPATH=/app

EXPOSE 8000

ENV HOST=0.0.0.0
ENV PORT=8000

# Run from the app package directly since we're already in /app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]