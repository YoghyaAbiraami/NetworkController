FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

COPY controller/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY proto /proto
COPY controller/app ./app
COPY controller/tests ./tests
COPY controller/pytest.ini .

# Generate gRPC stubs at build time (they are not stored in Git).
RUN mkdir -p app/generated \
    && python -m grpc_tools.protoc -I/proto \
         --python_out=app/generated --grpc_python_out=app/generated /proto/device.proto \
    && touch app/generated/__init__.py \
    && sed -i 's/^import device_pb2 as/from . import device_pb2 as/' app/generated/device_pb2_grpc.py

VOLUME /data
EXPOSE 8000
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
