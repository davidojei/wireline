FROM python:3.14-slim
# LightGBM needs the OpenMP library
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
# constraints.txt pins the versions that made the model file
COPY requirements-api.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements-api.txt -c constraints.txt
COPY src ./src
COPY api ./api
ENV PYTHONPATH=/app/src
EXPOSE 8001
# The model and data are mounted at run time, not baked into the image
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8001"]
