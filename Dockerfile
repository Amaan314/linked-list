# Use an official lightweight Python image
FROM python:3.11-slim

# Set the working directory inside the container
WORKDIR /app

# Copy the requirements file first to leverage Docker's layer caching
COPY requirements.txt .

# Install the Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the backend application code into the container
COPY . .

# Expose the TCP port for WebSockets and the UDP port for keylogger data
EXPOSE 8000/tcp
EXPOSE 9999/udp

# The command to run when the container starts
# This is the standard way to run a FastAPI app, which Hugging Face understands
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]