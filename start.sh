#!/bin/zsh

if [ "$1" = "docker" ]; then
    echo "Starting Ollama for Docker mode..."
    ollama serve &
    sleep 2
    echo "Running Docker containers..."
    docker compose up
    wait
    exit 0
fi

echo "Starting DocSense..."

# start Ollama
echo "-> Starting Ollama..."
ollama serve &
sleep 2

# start MLflow
echo "-> Starting MLflow..."
source .venv/bin/activate
mlflow server --host 0.0.0.0 --port 5001 &
sleep 3

# start Backend
echo "-> Starting Backend..."
python -m backend.main &
sleep 2

# start Frontend
echo "-> Starting Frontend..."
cd frontend && npm run dev &
cd ..

echo ""
echo "DocSense is running."
echo "  Frontend: http://localhost:5173"
echo "  Backend: http://localhost:8000"
echo "  MLflow: http://localhost:5001"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait and catch Ctrl+C to kill all background processes
trap 'echo "Stopping all services..."; kill 0' SIGINT
wait