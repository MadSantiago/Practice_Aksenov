FROM python:3.12-slim
RUN useradd --create-home --uid 10001 relqueue
WORKDIR /app
COPY component/ /app/
RUN pip install --no-cache-dir . pytest && python -m pytest -q && pip uninstall -y pytest
USER relqueue
EXPOSE 8081
HEALTHCHECK --interval=15s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8081/health')"
ENTRYPOINT ["relqueue"]
CMD ["serve", "--port", "8081"]
