#!/bin/bash

set -e

PORT=8201
NUM_OF_WORKERS=$(nproc)

venv/bin/python -m uvicorn main:app --port $PORT &

SERVER_PID=$$

sleep 3s

venv/bin/st run http://localhost:$PORT/openapi.json -w $NUM_OF_WORKERS

kill -9 SERVER_PID
