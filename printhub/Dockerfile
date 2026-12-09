# Plain Python image (no HA base): the add-on needs aiohttp, Pillow + DejaVu for the widget card; options come from /data/options.json.
FROM python:3.12-alpine
RUN apk add --no-cache font-dejavu && pip install --no-cache-dir aiohttp pillow tzdata
COPY app /opt/p2st/app
COPY web /opt/p2st/web
COPY run.sh /run.sh
RUN chmod +x /run.sh
WORKDIR /opt/p2st
CMD ["/run.sh"]
