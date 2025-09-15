from flask import Flask, render_template_string, request
from geopy.geocoders import Nominatim
import json
import os
import requests
import threading

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Cambia esto por algo seguro

CLIENT_ID = '7454e299f3324d438ad7cb7ef75536f8'
CLIENT_SECRET = 'beb0a80df132434ab4b13ad3748a6947'
REDIRECT_URI = 'http://127.0.0.1:8888/callback'  # Debe coincidir con el de Spotify Developers
SCOPE = 'user-read-playback-state user-read-currently-playing'

UBICACIONES_FILE = 'ubicaciones_dispositivos.json'
DISPOSITIVOS_FILE = 'dispositivos.json'

def cargar_ubicaciones():
    if os.path.exists(UBICACIONES_FILE):
        with open(UBICACIONES_FILE, 'r') as f:
            return json.load(f)
    return {}

def guardar_ubicacion(device_id, lat, lon):
    ubicaciones = cargar_ubicaciones()
    ubicaciones[device_id] = [lat, lon]
    with open(UBICACIONES_FILE, 'w') as f:
        json.dump(ubicaciones, f)

def cargar_dispositivos():
    if os.path.exists(DISPOSITIVOS_FILE):
        with open(DISPOSITIVOS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def guardar_dispositivos(devices):
    with open(DISPOSITIVOS_FILE, 'w', encoding='utf-8') as f:
        json.dump(devices, f, ensure_ascii=False, indent=2)

def get_spotify_devices(token):
    url = 'https://api.spotify.com/v1/me/player/devices'
    headers = {'Authorization': f'Bearer {token}'}
    r = requests.get(url, headers=headers)
    if r.status_code == 200:
        devices = r.json().get('devices', [])
        guardar_dispositivos(devices)
        return devices
    return []

def refresh_devices_periodically():
    def update():
        token = session.get('access_token')
        if token:
            get_spotify_devices(token)
        threading.Timer(60, update).start()
    update()

@app.route('/')
def index():
    dispositivos = cargar_dispositivos()
    ubicaciones = cargar_ubicaciones()
    mensaje = ''
    geolocator = Nominatim(user_agent="spotty_app")
    ubicaciones_info = {}
    for device_id, coords in ubicaciones.items():
        try:
            location = geolocator.reverse(f"{coords[0]}, {coords[1]}", language='es')
            ubicaciones_info[device_id] = location.address if location else "-"
        except Exception:
            ubicaciones_info[device_id] = "-"
    html = '''
    <html>
    <head>
        <title>Dispositivos Spotify</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body class="bg-dark text-light">
        <div class="container py-4">
            <h1 class="mb-4">Dispositivos Spotify</h1>
            <table class="table table-striped table-dark">
                <thead><tr><th>Nombre</th><th>Tipo</th><th>ID</th><th>Ubicación Actual</th><th>Ciudad/Zona</th></tr></thead>
                <tbody>
                {% for d in dispositivos %}
                <tr>
                    <td>{{ d.name }}</td>
                    <td>{{ d.type }}</td>
                    <td>{{ d.id }}</td>
                    <td>{% if d.id in ubicaciones %}{{ '%.6f'|format(ubicaciones[d.id][0]) }}, {{ '%.6f'|format(ubicaciones[d.id][1]) }}{% else %}-{% endif %}</td>
                    <td>{% if d.id in ubicaciones_info %}{{ ubicaciones_info[d.id] }}{% else %}-{% endif %}</td>
                </tr>
                {% endfor %}
                </tbody>
            </table>
            <h2 class="mt-5">Mapa de dispositivos</h2>
            <iframe src="/mapa" width="100%" height="500" style="border:none;"></iframe>
        </div>
    </body>
    </html>
    '''
    return render_template_string(html, dispositivos=dispositivos, ubicaciones=ubicaciones, ubicaciones_info=ubicaciones_info, mensaje=mensaje)

## Eliminadas rutas de autenticación Spotify

@app.route('/mapa')
def mapa():
    import folium
    ubicaciones = cargar_ubicaciones()
    dispositivos = cargar_dispositivos()
    mapa = folium.Map(location=[4.60971, -74.08175], zoom_start=6)
    for d in dispositivos:
        if d['id'] in ubicaciones:
            folium.Marker(
                location=ubicaciones[d['id']],
                popup=f"{d['name']} ({d['type']})<br>ID: {d['id']}",
                icon=folium.Icon(color='blue', icon='info-sign')
            ).add_to(mapa)
    return mapa._repr_html_()

if __name__ == '__main__':
    import webbrowser
    def open_browser():
        webbrowser.open('http://127.0.0.1:5000')
    threading.Timer(1, open_browser).start()
    app.run(debug=True, port=8888)
