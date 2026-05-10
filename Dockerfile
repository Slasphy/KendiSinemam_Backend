FROM python:3.11
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# Docker içinde Yönetici (Root) olduğumuz için tarayıcıyı ve Linux kütüphanelerini sorunsuzca kuruyoruz
RUN playwright install chromium --with-deps

COPY . .
CMD ["python", "main.py"]
