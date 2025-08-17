# Use official Python 3.13.5 slim image
FROM python:3.13.5-slim

# Set working directory inside the container
WORKDIR /app

# Copy requirements.txt first to leverage Docker cache
COPY requirements.txt .
RUN apt-get update && apt-get install -y git
# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt
RUN playwright install
RUN playwright install-deps
# Copy the rest of the application code
COPY . .

# Command to run your Python script (replace with your script name)
CMD ["sh", "-c", "sleep 5 && python -u connection.py"]