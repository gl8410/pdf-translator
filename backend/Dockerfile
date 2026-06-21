FROM docker.m.daocloud.io/library/python:3.12-slim

# Install system dependencies for WeasyPrint, Pillow and fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    python3-dev \
    libcairo2-dev \
    libpango1.0-dev \
    libgif-dev \
    libjpeg-dev \
    libopenjp2-7-dev \
    zlib1g-dev \
    libffi-dev \
    shared-mime-info \
    fontconfig \
    fonts-dejavu-core \
    fonts-freefont-ttf \
    && rm -rf /var/lib/apt/lists/*

# Set up working directory
WORKDIR /workspace

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Expose port (port will be bound based on env, but we export default 7080)
EXPOSE 7080

# Run entry point
CMD ["python", "-m", "app.main"]
