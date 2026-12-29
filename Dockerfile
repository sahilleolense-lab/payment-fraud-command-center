FROM python:3.11-slim

WORKDIR /app
COPY . .

RUN python3 data/generate_data.py && python3 scripts/build_excel_workbook.py

EXPOSE 8080
CMD ["python3", "server.py"]
