FROM python:3.13-slim
WORKDIR /workflow
RUN pip install --no-cache-dir temporalio==1.38.0
COPY *.py ./
USER 1000
CMD ["python", "run_worker.py"]
