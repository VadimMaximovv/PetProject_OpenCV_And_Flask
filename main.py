# Импорт библиотек
from flask import Flask, render_template, url_for, request, make_response, redirect, flash
from werkzeug.utils import secure_filename
import os
import uuid
from flask import Flask
from flask_caching import Cache
import tensorflow as tf
import numpy as np
from PIL import Image

SECRET_KEY = 'sdjfnsdi9723y54in2v12'

# Настройка параметров для сайта
app = Flask(__name__)
app.config["CACHE_TYPE"] = "FileSystemCache"
app.config["CACHE_DIR"] = "/tmp/img-cache"
app.config["CACHE_DEFAULT_TIMEOUT"] = 60*60*24
app.secret_key = SECRET_KEY

cache = Cache(app)

CACHE_FOLDER = "/tmp/img-cache"

os.makedirs(CACHE_FOLDER, exist_ok=True)

# Список ссылок для меню шапки сайта
menu = [{"name": "Распознавание на картинке", "url": "detection-on-image"},
        {"name": "Распознавание на камере", "url": "detection-on-camera"}]

filepath = ""
model = None

# Обработчик загалавной страницы
@app.route("/")
def index():
    return render_template('index.html', menu=menu, title="Main")

# Метод отображения картинки на сайт
@app.route('/loadImage')
def loadImage():
    global filepath
    print("loadImage(), filepath = " + filepath) 
    img = None
    # Если картинка не была загруженна пользовательм, то на сайте будет отображаться заглушка
    if filepath == "":
        try:
            with app.open_resource(app.root_path + url_for('static', filename='images/default.png'), "rb") as f:
                img = f.read()
        except FileNotFoundError as e:
            print("Не найдена картинка по умолчанию: " + str(e))
    # Запись заружаемой пользователем картинки в переменную
    else:
        try:
            with app.open_resource(filepath, "rb") as f:
                img = f.read()

            filepath = ""
        except FileNotFoundError as e:
            print("Не найдена загруженная картинка: " + str(e))

    if not img:
        return ""

    # Отображение картинки на сайте
    h = make_response(img)
    h.headers['Content-Type'] = 'image/png'
    return h

# Метод загрузки картинки пользователя, а также обработки изображения нейросетью
@app.route('/upload', methods=["POST", "GET"])
def upload():
    global filepath
    global model
    if request.method == 'POST':
        file = request.files['file']
        if not file:
            return "Файл не передан", 400

        # Генерируем уникальное имя на диске
        ext = os.path.splitext(file.filename)[1]
        filepath = os.path.join(CACHE_FOLDER, f"{uuid.uuid4().hex}{ext}")
        file.save(filepath)

        # В кэш пишем только путь к файлу
        cache.set(f"filepath:{file.filename}", filepath, timeout=600)

        # Загрузка модели
        if model == None:
            try:
                model = tf.keras.models.load_model('nn_models/model_geometry_figures.keras')
            except:
                flash("Модель не найдена", "error")
                return redirect(url_for('index'))

        # Распознавание фигуры
        prediction = model.predict(prepare_loaded_image(filepath), verbose=0)
                            
        CLASS_NAMES = ['круг', 'квадрат', 'треугольник']

        # Отображение результата распознавания с помощью flash
        answer = np.argmax(prediction)
        flash(f"С вероятностью {prediction[0, answer] * 100:.2f} % это {CLASS_NAMES[answer]}", category="success")
        
        print({"cached_path": filepath})
    return redirect(url_for('index'))

# Поготовка изображения, перед тем как загружать её в нейросеть
def prepare_loaded_image(image):
    img_height = 20
    img_width = 20

    img = Image.open(filepath).convert("L").resize((img_height, img_width))
    img_array = np.array(img, dtype=np.float32) / 255.0
    input_tensor = np.expand_dims(img_array, axis=(0, -1))

    return input_tensor 

if __name__ == "__main__":
    app.run(debug=True)