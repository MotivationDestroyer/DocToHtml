from flask import Flask, request, jsonify
import os
import subprocess
import re
from bs4 import BeautifulSoup
import requests
import time

app = Flask(__name__)

def download_file_from_url(url, retries=3, delay=5):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/87.0.4280.88 Safari/537.36',
        'Referer': url
    }

    for attempt in range(retries):
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            filename = os.path.basename(url)

            if not filename.endswith('.doc'):
                filename += '.doc'

            with open(filename, 'wb') as file:
                file.write(response.content)

            return filename

        except requests.RequestException as e:
            if attempt < retries - 1:
                time.sleep(delay)  # Ждем перед следующей попыткой
            else:
                return None  # Возвращаем None, если все попытки не удались

@app.route('/api/convert_doc_to_html', methods=['POST'])
def convert_doc_to_html():
    if 'url' not in request.form:
        return jsonify({"error": "Не предоставлен URL"}), 400

    url = request.form['url']
    input_path = download_file_from_url(url)

    if input_path is None:
        return jsonify({"error": "Не удалось сохранить файл из URL"}), 500

    output_path = os.path.splitext(input_path)[0] + '.html'

    try:
        subprocess.run(['C:\\unoconv\\unoconv.bat', '-f', 'html', input_path], check=True)

        if not os.path.exists(output_path):
            return jsonify({"error": "Конвертация не удалась, сохраненный файл не найден."}), 500

        try:
            with open(output_path, 'r', encoding='utf-8') as html_file:
                html_content = html_file.read()
        except UnicodeDecodeError:
            with open(output_path, 'r', encoding='windows-1251') as html_file:
                html_content = html_file.read()

        # Очистка html
        html_content = html_content.replace('\n', ' ').replace('\t', ' ')
        html_content = re.sub(r'<!--.*?-->', '', html_content, flags=re.DOTALL)
        html_content = re.sub(r'<!DOCTYPE[^>]*>', '', html_content)

        soup = BeautifulSoup(html_content, 'html.parser')

        for tag in soup.find_all(True):
            if tag.name not in ['span', 'p']:
                tag.unwrap()

        for tag in soup.find_all(['span', 'p']):
            tag.attrs.clear()

        cleaned_html = str(soup)

        # Clean up temporary files
        os.remove(input_path)
        os.remove(output_path)

        return jsonify({"html": cleaned_html}), 200

    except subprocess.CalledProcessError as e:
        return jsonify({"error": f"Ошибка конвертации: {str(e)}. Output: {e.output}"}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
