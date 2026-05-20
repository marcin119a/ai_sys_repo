FROM python:3.12-slim 

WORKDIR /app

RUN pip install  --no-cache-dir uv

RUN uv pip install --system fastmcp psutil

COPY . .

EXPOSE 8001

CMD ["uv", "run", "main.py"]